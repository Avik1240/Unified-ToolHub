"""
Site-checking bot. Crawls every internal page reachable from a root URL,
runs W3C HTML validation on each, and writes the results to an Excel file.

Usage:
    python validate_site.py https://mearevamp.php-staging.com/

Status logic and the 3 bhashini ignored errors match the excel-checking bot.

Defaults:
    - Internal = exact same host as root. Use --include-subdomains to allow them.
    - Drops URL fragments (#section).
    - Skips mailto:, tel:, javascript: and binary/asset extensions.
    - Crawl cap: 10,000 pages (use --max-pages to change).
    - Polite delay between requests.
    - robots.txt is ignored by default (use --respect-robots to honor it).
    - Resumable via <host>_crawl_progress.jsonl. On resume, previously-validated
      pages are re-fetched only to extract their links (no re-validation).

Output xlsx columns:
    page | status | real_errors | ignored_errors | http_status | depth | fetch_error
"""

from __future__ import annotations
import sys
import os
import json
import time
import argparse
import re
from collections import deque
from pathlib import Path
from urllib.parse import urlparse, urljoin, urldefrag
from urllib import robotparser
from html.parser import HTMLParser
from datetime import datetime

import requests
import openpyxl
from openpyxl.styles import PatternFill, Font

# ----------- Config (shared with excel bot) -----------

VALIDATOR_URL = "https://validator.nu/?out=json"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
REQUEST_TIMEOUT = 30
VALIDATOR_TIMEOUT = 120
SLEEP_BETWEEN = 0.5

IGNORED_ATTRS = {
    "language_order",
    "translation-language-list",
    "initial_preferred_language",
}
BHASHINI_HINT = "translation-plugin.bhashini.co.in"

SKIP_EXTENSIONS = {
    ".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg", ".bmp", ".webp",
    ".css", ".js", ".json", ".xml", ".rss",
    ".zip", ".rar", ".7z", ".tar", ".gz",
    ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".mp4", ".mp3", ".avi", ".mov", ".wmv", ".webm", ".ogg", ".wav",
    ".ico", ".woff", ".woff2", ".ttf", ".eot", ".otf",
}
SKIP_SCHEMES = {"mailto", "tel", "javascript", "ftp", "file"}

# ----------- Validation helpers -----------

def is_bhashini_ignored_error(msg, extract):
    if not msg:
        return False
    if "not allowed on element" not in msg:
        return False
    if "script" not in msg:
        return False
    if not any(attr in msg for attr in IGNORED_ATTRS):
        return False
    if extract and BHASHINI_HINT in extract:
        return True
    return True

def classify(errors):
    real = 0
    ignored = 0
    for e in errors:
        if is_bhashini_ignored_error(e.get("message", "") or "", e.get("extract", "") or ""):
            ignored += 1
        else:
            real += 1
    if real > 0:
        return ("error found", real, ignored)
    if ignored > 0:
        return ("only ignored errors", 0, ignored)
    return ("no errors", 0, 0)

def fetch_html(url, session):
    r = session.get(url, headers={"User-Agent": USER_AGENT}, timeout=REQUEST_TIMEOUT, allow_redirects=True)
    r.raise_for_status()
    if not r.encoding or r.encoding.lower() == "iso-8859-1":
        r.encoding = r.apparent_encoding or "utf-8"
    ctype = (r.headers.get("Content-Type") or "").lower()
    if "html" not in ctype and "xml" not in ctype:
        return r.text, r.status_code, ctype, False
    return r.text, r.status_code, ctype, True

def validate_html(html, session):
    resp = session.post(
        VALIDATOR_URL,
        data=html.encode("utf-8", errors="replace"),
        headers={"Content-Type": "text/html; charset=utf-8", "User-Agent": USER_AGENT},
        timeout=VALIDATOR_TIMEOUT,
    )
    resp.raise_for_status()
    data = resp.json()
    return [m for m in data.get("messages", []) if m.get("type") == "error"]

# ----------- Link extraction -----------

class LinkExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "a":
            return
        for k, v in attrs:
            if k.lower() == "href" and v:
                self.links.append(v.strip())
                break

def extract_links(html):
    p = LinkExtractor()
    try:
        p.feed(html)
    except Exception:
        pass
    return p.links

# ----------- URL handling -----------

def normalize(url):
    url, _frag = urldefrag(url)
    return url.strip()

def is_skippable(url):
    try:
        u = urlparse(url)
    except Exception:
        return True
    if u.scheme in SKIP_SCHEMES:
        return True
    if u.scheme not in ("http", "https"):
        return True
    path = (u.path or "").lower()
    for ext in SKIP_EXTENSIONS:
        if path.endswith(ext):
            return True
    return False

def hosts_match(root_host, candidate_host, include_subdomains):
    if candidate_host == root_host:
        return True
    if include_subdomains and candidate_host.endswith("." + root_host):
        return True
    return False

# ----------- Main -----------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root_url", help="The site to crawl (e.g. https://example.com/)")
    ap.add_argument("--max-pages", type=int, default=10000)
    ap.add_argument("--max-depth", type=int, default=None, help="Cap crawl depth (default: unlimited)")
    ap.add_argument("--include-subdomains", action="store_true")
    ap.add_argument("--respect-robots", action="store_true")
    ap.add_argument("--no-resume", action="store_true")
    ap.add_argument("--output", default=None, help="Output xlsx filename (default: <host>_validation_<ts>.xlsx)")
    ap.add_argument("--sleep", type=float, default=SLEEP_BETWEEN)
    args = ap.parse_args()

    root = normalize(args.root_url)
    if not root.startswith(("http://", "https://")):
        sys.exit("root_url must start with http:// or https://")
    root_parsed = urlparse(root)
    root_host = root_parsed.netloc

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_host = re.sub(r"[^A-Za-z0-9._-]+", "_", root_host)
    out_path = Path(args.output) if args.output else Path(f"{safe_host}_validation_{ts}.xlsx")
    progress_path = Path(f"{safe_host}_crawl_progress.jsonl")

    # robots.txt
    rp = None
    if args.respect_robots:
        rp = robotparser.RobotFileParser()
        rp.set_url(f"{root_parsed.scheme}://{root_host}/robots.txt")
        try:
            rp.read()
        except Exception as e:
            print(f"[warn] robots.txt read failed: {e}")
            rp = None

    # Resume: load any prior results for this host
    done = {}
    if progress_path.exists() and not args.no_resume:
        with open(progress_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                    done[rec["url"]] = rec
                except json.JSONDecodeError:
                    pass
        print(f"[resume] {len(done)} URLs already processed")

    session = requests.Session()

    queue = deque()
    queue.append((root, 0))
    queued = {root}
    # validated = URLs we already have a validation result for (won't re-validate)
    # link_extracted = URLs we've already crawled for outbound links this session
    validated = set(done.keys())
    link_extracted = set()
    # On resume, re-queue every previously-validated URL so we can re-fetch it
    # for link extraction (we don't have cached HTML across sessions).
    for prior_url, prior_rec in done.items():
        if prior_url not in queued:
            queue.append((prior_url, prior_rec.get("depth", 0)))
            queued.add(prior_url)

    progress_fp = open(progress_path, "a", encoding="utf-8")
    crawl_log = list(done.values())
    processed_this_run = 0

    print(f"[info] root={root} host={root_host} include_subdomains={args.include_subdomains} "
          f"max_pages={args.max_pages} max_depth={args.max_depth}")

    try:
        while queue:
            if len(validated) >= args.max_pages:
                print(f"[stop] reached max-pages={args.max_pages}")
                break
            url, depth = queue.popleft()
            if url in link_extracted:
                continue
            if rp and not rp.can_fetch(USER_AGENT, url):
                print(f"[robots] skip {url}")
                link_extracted.add(url)
                validated.add(url)
                continue

            already_validated = url in validated
            t0 = time.time()
            http_status = None
            fetch_error = None
            real_cnt = 0
            ign_cnt = 0
            status = "fetch failed"
            html = None
            is_html = False
            ctype = ""

            try:
                html, http_status, ctype, is_html = fetch_html(url, session)
            except requests.HTTPError as e:
                fetch_error = f"HTTP {e.response.status_code if e.response is not None else '?'}"
                http_status = e.response.status_code if e.response is not None else None
            except Exception as e:
                fetch_error = str(e)[:300]

            if not already_validated:
                if html is not None and is_html:
                    try:
                        errors = validate_html(html, session)
                        status, real_cnt, ign_cnt = classify(errors)
                    except Exception as e:
                        fetch_error = f"validator error: {str(e)[:200]}"
                        status = "fetch failed"
                elif html is not None and not is_html:
                    status = "fetch failed"
                    fetch_error = fetch_error or f"non-HTML content-type: {ctype}"

                elapsed = round(time.time() - t0, 1)
                rec = {
                    "url": url,
                    "depth": depth,
                    "status": status,
                    "real_errors": real_cnt,
                    "ignored_errors": ign_cnt,
                    "http_status": http_status,
                    "fetch_error": fetch_error,
                    "elapsed_s": elapsed,
                }
                progress_fp.write(json.dumps(rec) + "\n")
                progress_fp.flush()
                crawl_log.append(rec)
                validated.add(url)
                processed_this_run += 1
                print(f"[{processed_this_run}] d={depth} {elapsed:>4}s  {status:<22} {url}")
            else:
                elapsed = round(time.time() - t0, 1)
                print(f"[rescan] d={depth} {elapsed:>4}s  links-only             {url}")

            link_extracted.add(url)

            # Extract links if we got HTML
            if html is not None and is_html:
                if args.max_depth is None or depth < args.max_depth:
                    found = 0
                    for raw in extract_links(html):
                        try:
                            absu = urljoin(url, raw)
                        except Exception:
                            continue
                        absu = normalize(absu)
                        if not absu:
                            continue
                        if is_skippable(absu):
                            continue
                        try:
                            p = urlparse(absu)
                        except Exception:
                            continue
                        if not hosts_match(root_host, p.netloc, args.include_subdomains):
                            continue
                        if absu in link_extracted or absu in queued:
                            continue
                        queue.append((absu, depth + 1))
                        queued.add(absu)
                        found += 1

            if args.sleep > 0:
                time.sleep(args.sleep)
    except KeyboardInterrupt:
        print("\n[interrupt] saving partial output before exit")
    finally:
        progress_fp.close()
        write_xlsx(crawl_log, out_path)

    summary = {}
    for rec in crawl_log:
        summary[rec["status"]] = summary.get(rec["status"], 0) + 1
    print(f"[done] processed_this_run={processed_this_run} total={len(crawl_log)} "
          f"queue_remaining={len(queue)}")
    print("[summary]", json.dumps(summary, indent=2))
    print(f"[output] {out_path}")


def write_xlsx(records, out_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "validation"
    headers = ["page", "status", "real_errors", "ignored_errors", "http_status", "depth", "fetch_error"]
    for i, h in enumerate(headers, 1):
        c = ws.cell(row=1, column=i, value=h)
        c.font = Font(bold=True)

    fills = {
        "error found":         PatternFill("solid", fgColor="FFC7CE"),
        "only ignored errors": PatternFill("solid", fgColor="FFEB9C"),
        "no errors":           PatternFill("solid", fgColor="C6EFCE"),
        "fetch failed":        PatternFill("solid", fgColor="D9D9D9"),
    }

    by_url = {}
    for rec in records:
        by_url[rec["url"]] = rec
    rows = sorted(by_url.values(), key=lambda r: (r.get("status", ""), r["url"]))

    for i, rec in enumerate(rows, 2):
        ws.cell(row=i, column=1, value=rec["url"])
        sc = ws.cell(row=i, column=2, value=rec["status"])
        if rec["status"] in fills:
            sc.fill = fills[rec["status"]]
        ws.cell(row=i, column=3, value=rec.get("real_errors"))
        ws.cell(row=i, column=4, value=rec.get("ignored_errors"))
        ws.cell(row=i, column=5, value=rec.get("http_status"))
        ws.cell(row=i, column=6, value=rec.get("depth"))
        ws.cell(row=i, column=7, value=rec.get("fetch_error"))

    widths = [70, 22, 12, 14, 12, 8, 50]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w

    tmp = Path(str(out_path) + ".tmp")
    wb.save(tmp)
    try:
        os.replace(tmp, out_path)
    except PermissionError:
        sidecar = Path(out_path).with_name(Path(out_path).stem + "_out" + Path(out_path).suffix)
        os.replace(tmp, sidecar)
        print(f"[warn] {Path(out_path).name} locked. Wrote to {sidecar.name}")


if __name__ == "__main__":
    main()
