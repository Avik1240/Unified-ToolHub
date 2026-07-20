"""
Broken-link checker bot. Crawls every internal page of a site, finds every
link on each page (internal, external, PDF, etc.), checks each link's status,
and writes the broken ones to an Excel file with page-of-origin context.

Usage:
    python find_broken_links.py https://meaaws.php-staging.com/

Defaults:
    - Crawl scope = same host as root (subdomains excluded; --include-subdomains to flip).
    - All link types are checked: internal pages, external sites, PDFs, images, scripts.
      mailto:/tel:/javascript: are reported as "unchecked" not broken.
    - Broken = HTTP status >= 400, connection error, timeout, DNS failure, SSL error.
    - HEAD first, GET fallback for servers that don't support HEAD.
    - Cap: 10,000 crawled pages (use --max-pages). No cap on links checked.
    - Resumable via <host>_brokenlinks_progress.jsonl.

Output xlsx columns:
    page | broken_link | anchor_text | status_code | error | link_type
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
from html.parser import HTMLParser
from datetime import datetime

import requests
import openpyxl
from openpyxl.styles import PatternFill, Font

# ----------- Config -----------

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
PAGE_TIMEOUT = 30
LINK_TIMEOUT = 20
SLEEP_BETWEEN_PAGES = 0.3
SLEEP_BETWEEN_LINKS = 0.05

# Schemes we can't HTTP-check
UNCHECKABLE_SCHEMES = {"mailto", "tel", "javascript", "ftp", "file", "data", "sms"}

# ----------- Link extraction -----------

class LinkExtractor(HTMLParser):
    """Pulls <a href> with anchor text, and resource refs (<img src>, <script src>,
       <link href>, <iframe src>). Anchor text only applies to <a>."""

    def __init__(self):
        super().__init__()
        # (href, anchor_text, tag)
        self.links: list[tuple[str, str, str]] = []
        self._in_a = False
        self._a_href = None
        self._a_text_parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        attrs_d = {k.lower(): v for k, v in attrs if v is not None}
        tag = tag.lower()
        if tag == "a":
            href = attrs_d.get("href")
            if href:
                self._in_a = True
                self._a_href = href.strip()
                self._a_text_parts = []
        elif tag in ("img", "iframe", "script", "source", "video", "audio", "embed"):
            src = attrs_d.get("src")
            if src:
                self.links.append((src.strip(), "", tag))
        elif tag == "link":
            href = attrs_d.get("href")
            if href:
                self.links.append((href.strip(), "", "link"))

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self._in_a and self._a_href:
            text = " ".join("".join(self._a_text_parts).split())[:200]
            self.links.append((self._a_href, text, "a"))
            self._in_a = False
            self._a_href = None
            self._a_text_parts = []

    def handle_data(self, data):
        if self._in_a:
            self._a_text_parts.append(data)

def extract_all_links(html):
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

def hosts_match(root_host, candidate_host, include_subdomains):
    if candidate_host == root_host:
        return True
    if include_subdomains and candidate_host.endswith("." + root_host):
        return True
    return False

def looks_like_pdf(url):
    return urlparse(url).path.lower().endswith(".pdf")

# ----------- Link checking -----------

def check_link(url, session):
    """Returns dict: {status_code, error, link_type, broken}"""
    try:
        u = urlparse(url)
    except Exception as e:
        return {"status_code": None, "error": f"invalid url: {e}", "link_type": "invalid", "broken": True}

    if u.scheme in UNCHECKABLE_SCHEMES:
        return {"status_code": None, "error": "scheme not http(s)", "link_type": u.scheme, "broken": False, "unchecked": True}
    if u.scheme not in ("http", "https"):
        return {"status_code": None, "error": f"unsupported scheme: {u.scheme}", "link_type": u.scheme or "?", "broken": True}

    link_type = "pdf" if looks_like_pdf(url) else "http"

    # HEAD first
    try:
        r = session.head(url, headers={"User-Agent": USER_AGENT}, timeout=LINK_TIMEOUT, allow_redirects=True)
        sc = r.status_code
        if sc in (405, 501, 403) or sc >= 400:
            # Some servers return junk on HEAD; retry with GET to be sure
            r = session.get(url, headers={"User-Agent": USER_AGENT}, timeout=LINK_TIMEOUT,
                            allow_redirects=True, stream=True)
            sc = r.status_code
            r.close()
        broken = sc >= 400
        return {"status_code": sc, "error": None if not broken else f"HTTP {sc}", "link_type": link_type, "broken": broken}
    except requests.exceptions.SSLError as e:
        return {"status_code": None, "error": f"SSL error: {str(e)[:120]}", "link_type": link_type, "broken": True}
    except requests.exceptions.ConnectionError as e:
        return {"status_code": None, "error": f"connection error: {str(e)[:120]}", "link_type": link_type, "broken": True}
    except requests.exceptions.Timeout:
        return {"status_code": None, "error": "timeout", "link_type": link_type, "broken": True}
    except Exception as e:
        return {"status_code": None, "error": str(e)[:160], "link_type": link_type, "broken": True}

# ----------- Page crawl helper -----------

def fetch_page(url, session):
    r = session.get(url, headers={"User-Agent": USER_AGENT}, timeout=PAGE_TIMEOUT, allow_redirects=True)
    r.raise_for_status()
    if not r.encoding or r.encoding.lower() == "iso-8859-1":
        r.encoding = r.apparent_encoding or "utf-8"
    ctype = (r.headers.get("Content-Type") or "").lower()
    if "html" not in ctype and "xml" not in ctype:
        return r.text, False
    return r.text, True

# ----------- Main -----------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root_url")
    ap.add_argument("--max-pages", type=int, default=10000)
    ap.add_argument("--max-depth", type=int, default=None)
    ap.add_argument("--include-subdomains", action="store_true")
    ap.add_argument("--no-resume", action="store_true")
    ap.add_argument("--output", default=None)
    ap.add_argument("--report-unchecked", action="store_true",
                    help="Also include mailto:/tel:/javascript: links in the output xlsx")
    args = ap.parse_args()

    root = normalize(args.root_url)
    if not root.startswith(("http://", "https://")):
        sys.exit("root_url must start with http:// or https://")
    root_parsed = urlparse(root)
    root_host = root_parsed.netloc

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_host = re.sub(r"[^A-Za-z0-9._-]+", "_", root_host)
    out_path = Path(args.output) if args.output else Path(f"{safe_host}_brokenlinks_{ts}.xlsx")
    progress_path = Path(f"{safe_host}_brokenlinks_progress.jsonl")
    linkcache_path = Path(f"{safe_host}_linkcache.jsonl")

    # Load progress (which pages we've already crawled) and link cache (URL -> result)
    pages_done = {}
    link_cache = {}
    if not args.no_resume:
        if progress_path.exists():
            with open(progress_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                        pages_done[rec["page"]] = rec
                    except json.JSONDecodeError:
                        pass
            print(f"[resume] {len(pages_done)} pages already crawled")
        if linkcache_path.exists():
            with open(linkcache_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        rec = json.loads(line)
                        link_cache[rec["url"]] = rec
                    except json.JSONDecodeError:
                        pass
            print(f"[resume] {len(link_cache)} link statuses cached")

    session = requests.Session()

    queue = deque()
    queue.append((root, 0))
    queued = {root}
    visited = set()
    # On resume, re-queue previously crawled pages so we can re-fetch them
    # for link extraction (we don't cache HTML across sessions).
    for prior_url, rec in pages_done.items():
        if prior_url not in queued:
            queue.append((prior_url, rec.get("depth", 0)))
            queued.add(prior_url)

    progress_fp = open(progress_path, "a", encoding="utf-8")
    linkcache_fp = open(linkcache_path, "a", encoding="utf-8")

    broken_records: list[dict] = []  # final output rows
    # Replay any prior broken records the user might have so we still have them in the xlsx
    for rec in pages_done.values():
        for b in rec.get("broken", []):
            broken_records.append({**b, "page": rec["page"]})

    pages_processed = 0

    print(f"[info] root={root} host={root_host} max_pages={args.max_pages} "
          f"include_subdomains={args.include_subdomains}")

    try:
        while queue:
            if len(visited) >= args.max_pages:
                print(f"[stop] reached max-pages={args.max_pages}")
                break
            page_url, depth = queue.popleft()
            if page_url in visited:
                continue
            visited.add(page_url)

            already = page_url in pages_done
            t0 = time.time()
            try:
                html, is_html = fetch_page(page_url, session)
            except Exception as e:
                # Page itself failed — still log so we know
                if not already:
                    rec = {"page": page_url, "depth": depth, "page_error": str(e)[:200],
                           "broken": [], "checked": 0, "elapsed_s": round(time.time()-t0,1)}
                    progress_fp.write(json.dumps(rec) + "\n"); progress_fp.flush()
                    pages_done[page_url] = rec
                print(f"[page-err] {page_url}: {str(e)[:120]}")
                continue

            if not is_html:
                continue

            links = extract_all_links(html)
            checked_this_page = 0
            broken_this_page: list[dict] = []
            seen_on_page = set()

            for href, anchor, tag in links:
                try:
                    absu = urljoin(page_url, href)
                except Exception:
                    continue
                absu = normalize(absu)
                if not absu:
                    continue
                if absu in seen_on_page:
                    continue
                seen_on_page.add(absu)

                # Check cache or run the check
                if absu in link_cache:
                    result = link_cache[absu]
                else:
                    result = check_link(absu, session)
                    link_cache[absu] = result
                    linkcache_fp.write(json.dumps({"url": absu, **result}) + "\n")
                    linkcache_fp.flush()
                    if SLEEP_BETWEEN_LINKS > 0:
                        time.sleep(SLEEP_BETWEEN_LINKS)

                checked_this_page += 1

                if result.get("broken"):
                    rec = {
                        "broken_link": absu,
                        "anchor_text": anchor,
                        "raw_href": href,
                        "tag": tag,
                        "status_code": result.get("status_code"),
                        "error": result.get("error"),
                        "link_type": result.get("link_type"),
                    }
                    broken_this_page.append(rec)
                    broken_records.append({**rec, "page": page_url})
                elif args.report_unchecked and result.get("unchecked"):
                    rec = {
                        "broken_link": absu,
                        "anchor_text": anchor,
                        "raw_href": href,
                        "tag": tag,
                        "status_code": None,
                        "error": result.get("error"),
                        "link_type": result.get("link_type"),
                    }
                    broken_this_page.append(rec)
                    broken_records.append({**rec, "page": page_url})

            # Page record
            if not already:
                rec = {
                    "page": page_url,
                    "depth": depth,
                    "checked": checked_this_page,
                    "broken_count": len(broken_this_page),
                    "broken": broken_this_page,
                    "elapsed_s": round(time.time() - t0, 1),
                }
                progress_fp.write(json.dumps(rec) + "\n")
                progress_fp.flush()
                pages_done[page_url] = rec
                pages_processed += 1

            print(f"[{pages_processed}] d={depth} {round(time.time()-t0,1):>4}s  "
                  f"checked={checked_this_page} broken={len(broken_this_page):>3}  {page_url}")

            # Enqueue internal links for further crawling
            if args.max_depth is None or depth < args.max_depth:
                for href, _, _ in links:
                    try:
                        absu = normalize(urljoin(page_url, href))
                    except Exception:
                        continue
                    if not absu:
                        continue
                    try:
                        p = urlparse(absu)
                    except Exception:
                        continue
                    if p.scheme not in ("http", "https"):
                        continue
                    if not hosts_match(root_host, p.netloc, args.include_subdomains):
                        continue
                    # don't enqueue non-HTML assets as pages to crawl
                    if any(p.path.lower().endswith(ext) for ext in
                           (".pdf", ".jpg", ".jpeg", ".png", ".gif", ".svg", ".css",
                            ".js", ".zip", ".doc", ".docx", ".xls", ".xlsx", ".ppt",
                            ".pptx", ".mp4", ".mp3", ".ico", ".woff", ".woff2", ".ttf")):
                        continue
                    if absu in visited or absu in queued:
                        continue
                    queue.append((absu, depth + 1))
                    queued.add(absu)

            if SLEEP_BETWEEN_PAGES > 0:
                time.sleep(SLEEP_BETWEEN_PAGES)
    except KeyboardInterrupt:
        print("\n[interrupt] saving partial output before exit")
    finally:
        progress_fp.close()
        linkcache_fp.close()
        write_xlsx(broken_records, out_path)

    print(f"[done] pages_crawled={len(pages_done)} broken_rows={len(broken_records)} "
          f"links_in_cache={len(link_cache)} queue_remaining={len(queue)}")
    print(f"[output] {out_path}")


def write_xlsx(broken_records, out_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "broken_links"
    headers = ["page", "broken_link", "anchor_text", "raw_href", "tag",
               "status_code", "error", "link_type"]
    for i, h in enumerate(headers, 1):
        c = ws.cell(row=1, column=i, value=h)
        c.font = Font(bold=True)

    red = PatternFill("solid", fgColor="FFC7CE")

    # Sort by page, then broken_link
    rows = sorted(broken_records, key=lambda r: (r.get("page", ""), r.get("broken_link", "")))
    for i, rec in enumerate(rows, 2):
        ws.cell(row=i, column=1, value=rec.get("page"))
        ws.cell(row=i, column=2, value=rec.get("broken_link")).fill = red
        ws.cell(row=i, column=3, value=rec.get("anchor_text"))
        ws.cell(row=i, column=4, value=rec.get("raw_href"))
        ws.cell(row=i, column=5, value=rec.get("tag"))
        ws.cell(row=i, column=6, value=rec.get("status_code"))
        ws.cell(row=i, column=7, value=rec.get("error"))
        ws.cell(row=i, column=8, value=rec.get("link_type"))

    widths = [60, 60, 35, 60, 8, 12, 40, 12]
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
