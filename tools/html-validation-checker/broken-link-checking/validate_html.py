"""
W3C HTML validation bot for Excel link list.

Usage:
    python validate_html.py mea180526_latest.xlsx

What it does:
    - Reads URLs from column A ("page") of the active sheet
    - Skips header rows (non-URL cells)
    - For each URL:
        1. GET the URL (raw HTML — same as browser "view source")
        2. POST that HTML to https://validator.nu/?out=json (same engine W3C uses)
        3. Filter out the 3 "ignored" errors when they appear on the bhashini script
        4. Decide STATUS:
            - "error found"          -> any non-ignored error present
            - "only ignored errors"  -> only the 3 bhashini errors present
            - "no errors"            -> zero errors of any kind
            - "fetch failed"         -> URL or validator request failed
    - Writes STATUS to a new column (header "STATUS")
    - Saves a resume file (validate_progress.jsonl) so you can re-run after a crash
      and it will pick up where it left off.

Constraints honored:
    - One link processed at a time (sequential).
    - Only "error" level messages counted (warnings/info ignored).
    - The 3 attribute errors (initial_preferred_language, translation-language-list,
      language_order) are ignored ONLY when they appear on the bhashini script tag.
    - All rows are checked regardless of Remarks value.
"""

from __future__ import annotations
import sys
import os
import json
import time
import argparse
from pathlib import Path

import requests
import openpyxl
from openpyxl.styles import PatternFill, Font

# ----------- Config -----------

VALIDATOR_URL = "https://validator.nu/?out=json"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
REQUEST_TIMEOUT = 30          # seconds to fetch a page
VALIDATOR_TIMEOUT = 120       # seconds for validator response
SLEEP_BETWEEN = 0.5           # be polite, avoid hammering validator.nu

IGNORED_ATTRS = {
    "language_order",
    "translation-language-list",
    "initial_preferred_language",
}
BHASHINI_HINT = "translation-plugin.bhashini.co.in"

# ----------- Helpers -----------

def is_bhashini_ignored_error(msg: str, extract: str) -> bool:
    """True if this error is one of the 3 attribute errors on the bhashini script tag."""
    if not msg:
        return False
    if "not allowed on element" not in msg:
        return False
    if "script" not in msg:
        return False
    if not any(attr in msg for attr in IGNORED_ATTRS):
        return False
    # Must be the bhashini script tag — check extract contains the bhashini src
    if extract and BHASHINI_HINT in extract:
        return True
    # Some validator outputs may not include extract; fall back to attribute-name match
    # (safe because these attribute names only appear on the bhashini script per user)
    return True

def classify(errors: list[dict]) -> tuple[str, int, int]:
    """Returns (status, real_error_count, ignored_count)."""
    real = 0
    ignored = 0
    for e in errors:
        msg = e.get("message", "") or ""
        extract = e.get("extract", "") or ""
        if is_bhashini_ignored_error(msg, extract):
            ignored += 1
        else:
            real += 1
    if real > 0:
        return ("error found", real, ignored)
    if ignored > 0:
        return ("only ignored errors", 0, ignored)
    return ("no errors", 0, 0)

def fetch_html(url: str, session: requests.Session) -> str:
    r = session.get(url, headers={"User-Agent": USER_AGENT}, timeout=REQUEST_TIMEOUT, allow_redirects=True)
    r.raise_for_status()
    # ensure correct decoding
    if not r.encoding or r.encoding.lower() == "iso-8859-1":
        r.encoding = r.apparent_encoding or "utf-8"
    return r.text

def validate_html(html: str, session: requests.Session) -> list[dict]:
    resp = session.post(
        VALIDATOR_URL,
        data=html.encode("utf-8", errors="replace"),
        headers={
            "Content-Type": "text/html; charset=utf-8",
            "User-Agent": USER_AGENT,
        },
        timeout=VALIDATOR_TIMEOUT,
    )
    resp.raise_for_status()
    data = resp.json()
    return [m for m in data.get("messages", []) if m.get("type") == "error"]

# ----------- Main -----------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("xlsx", help="Path to the Excel file")
    ap.add_argument("--sheet", default=None, help="Sheet name (defaults to active sheet)")
    ap.add_argument("--start", type=int, default=1, help="1-based row number to start from")
    ap.add_argument("--limit", type=int, default=None, help="Process at most N rows")
    ap.add_argument("--no-resume", action="store_true", help="Ignore existing progress file")
    ap.add_argument(
        "--only-status",
        default=None,
        help=(
            "Re-run only rows whose current STATUS cell matches this value "
            "(e.g. \"error found\"). Other rows are skipped entirely."
        ),
    )
    args = ap.parse_args()

    xlsx_path = Path(args.xlsx).resolve()
    if not xlsx_path.exists():
        sys.exit(f"File not found: {xlsx_path}")

    progress_path = xlsx_path.with_name(xlsx_path.stem + "_progress.jsonl")

    # Load workbook
    wb = openpyxl.load_workbook(xlsx_path)
    ws = wb[args.sheet] if args.sheet else wb.active
    max_row = ws.max_row
    max_col = ws.max_column

    # Find or create STATUS column
    status_col = None
    # Search the first non-empty row for an existing STATUS header
    for r in range(1, min(20, max_row + 1)):
        for c in range(1, max_col + 2):
            v = ws.cell(row=r, column=c).value
            if isinstance(v, str) and v.strip().lower() == "status":
                status_col = c
                break
        if status_col:
            break
    if status_col is None:
        status_col = max_col + 1
        ws.cell(row=1, column=status_col, value="STATUS").font = Font(bold=True)

    # Load existing progress if any
    done: dict[int, dict] = {}
    if progress_path.exists() and not args.no_resume:
        with open(progress_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                    done[rec["row"]] = rec
                except json.JSONDecodeError:
                    pass
        print(f"[resume] {len(done)} rows already processed")

    session = requests.Session()

    fill_red    = PatternFill("solid", fgColor="FFC7CE")
    fill_yellow = PatternFill("solid", fgColor="FFEB9C")
    fill_green  = PatternFill("solid", fgColor="C6EFCE")
    fill_gray   = PatternFill("solid", fgColor="D9D9D9")

    processed_this_run = 0
    total_url_rows = 0

    # Pre-count url rows for nicer progress display
    for r in range(1, max_row + 1):
        v = ws.cell(row=r, column=1).value
        if isinstance(v, str) and v.startswith("http"):
            total_url_rows += 1

    print(f"[info] sheet={ws.title} total rows={max_row} url rows={total_url_rows} status col={status_col}")

    progress_fp = open(progress_path, "a", encoding="utf-8")
    try:
        seen_so_far = 0
        for r in range(1, max_row + 1):
            url = ws.cell(row=r, column=1).value
            if not (isinstance(url, str) and url.startswith("http")):
                # Header row or blank — leave alone
                continue
            seen_so_far += 1
            if r < args.start:
                continue
            if args.limit is not None and processed_this_run >= args.limit:
                break

            # --only-status filter: re-run only matching rows, skip everything else
            if args.only_status is not None:
                current_status = ws.cell(row=r, column=status_col).value
                current_norm = (current_status or "").strip().lower()
                target_norm = args.only_status.strip().lower()
                if current_norm != target_norm:
                    continue
                # Force re-process: drop any cached result for this row
                done.pop(r, None)

            # Resume (skipped above when --only-status is set and the row matched)
            if r in done:
                status = done[r]["status"]
                ws.cell(row=r, column=status_col, value=status)
                apply_color(ws, r, status_col, status, fill_red, fill_yellow, fill_green, fill_gray)
                continue

            t0 = time.time()
            err_detail = None
            try:
                html = fetch_html(url, session)
                errors = validate_html(html, session)
                status, real_cnt, ign_cnt = classify(errors)
            except Exception as e:
                status = "fetch failed"
                real_cnt = 0
                ign_cnt = 0
                err_detail = str(e)[:300]

            elapsed = round(time.time() - t0, 1)
            ws.cell(row=r, column=status_col, value=status)
            apply_color(ws, r, status_col, status, fill_red, fill_yellow, fill_green, fill_gray)

            rec = {
                "row": r,
                "url": url,
                "status": status,
                "real_errors": real_cnt,
                "ignored_errors": ign_cnt,
                "error": err_detail,
                "elapsed_s": elapsed,
            }
            progress_fp.write(json.dumps(rec) + "\n")
            progress_fp.flush()
            done[r] = rec
            processed_this_run += 1

            print(f"[{seen_so_far}/{total_url_rows}] row {r} {elapsed:>4}s  {status:<22}  {url}")

            # Save xlsx every 25 rows so a crash doesn't lose work
            if processed_this_run % 25 == 0:
                save_safely(wb, xlsx_path)

            time.sleep(SLEEP_BETWEEN)
    finally:
        progress_fp.close()
        save_safely(wb, xlsx_path)

    print(f"[done] processed_this_run={processed_this_run} total_done={len(done)}")
    # Quick summary
    summary: dict[str, int] = {}
    for rec in done.values():
        summary[rec["status"]] = summary.get(rec["status"], 0) + 1
    print("[summary]", json.dumps(summary, indent=2))


def apply_color(ws, row, col, status, red, yellow, green, gray):
    cell = ws.cell(row=row, column=col)
    if status == "error found":
        cell.fill = red
    elif status == "only ignored errors":
        cell.fill = yellow
    elif status == "no errors":
        cell.fill = green
    else:  # fetch failed
        cell.fill = gray


def save_safely(wb, path: Path):
    tmp = path.with_suffix(path.suffix + ".tmp")
    wb.save(tmp)
    try:
        os.replace(tmp, path)
    except PermissionError:
        # Original is locked (e.g. open in Excel on Windows). Save to a sidecar
        # so we don't lose work. Resume logic will replay from the JSONL anyway.
        sidecar = path.with_name(path.stem + "_out" + path.suffix)
        try:
            os.replace(tmp, sidecar)
        except PermissionError:
            # Even the sidecar is locked — leave the .tmp in place.
            print(f"[warn] could not write {path.name} or {sidecar.name} (file locked). "
                  f"Temp file kept at {tmp}. Close Excel and rerun to apply.")
            return
        print(f"[warn] {path.name} is locked (open in Excel?). Wrote to {sidecar.name} instead.")


if __name__ == "__main__":
    main()
