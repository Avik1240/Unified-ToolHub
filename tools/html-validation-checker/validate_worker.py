import sys, json, time, os, requests, openpyxl
from pathlib import Path

XLSX = "/sessions/inspiring-festive-faraday/mnt/outputs/mea180526_latest.xlsx"
RESULTS = "/sessions/inspiring-festive-faraday/mnt/outputs/results.jsonl"
PROGRESS = "/sessions/inspiring-festive-faraday/mnt/outputs/progress.txt"

IGNORED_ATTRS = {"language_order", "translation-language-list", "initial_preferred_language"}
BHASHINI_HINT = "translation-plugin.bhashini.co.in"

HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"}
VALIDATOR = "https://validator.nu/?out=json"

def is_ignored_error(msg, extract):
    # Match "Attribute X not allowed on element script at this point."
    for attr in IGNORED_ATTRS:
        if f"Attribute “{attr}” not allowed on element “script”" in msg:
            return True
        if f"Attribute `{attr}` not allowed on element `script`" in msg:
            return True
        # Validator usually uses fancy quotes; also check plain
        if f"Attribute {attr} not allowed on element script" in msg:
            return True
    return False

def validate_url(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=30, allow_redirects=True)
        html = r.text
    except Exception as e:
        return ("fetch failed", str(e), [])
    try:
        v = requests.post(VALIDATOR, data=html.encode("utf-8"),
                          headers={"Content-Type": "text/html; charset=utf-8"},
                          timeout=120)
        data = v.json()
    except Exception as e:
        return ("fetch failed", f"validator error: {e}", [])
    msgs = data.get("messages", [])
    errors = [m for m in msgs if m.get("type") == "error"]
    real_errors = []
    ignored = 0
    for e in errors:
        msg = e.get("message", "")
        extract = e.get("extract", "")
        if is_ignored_error(msg, extract):
            ignored += 1
        else:
            real_errors.append({"message": msg, "extract": extract[:200], "line": e.get("lastLine")})
    if real_errors:
        status = "error found"
    elif ignored > 0:
        status = "only ignored errors"
    else:
        status = "no errors"
    return (status, None, real_errors)

def main():
    start = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    end   = int(sys.argv[2]) if len(sys.argv) > 2 else None

    wb = openpyxl.load_workbook(XLSX)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=False))
    total = len(rows)
    if end is None: end = total

    # Open results in append-or-write mode based on start
    mode = "a" if start > 0 else "w"
    with open(RESULTS, mode) as out:
        for idx in range(start, min(end, total)):
            row = rows[idx]
            url = row[0].value
            if not (isinstance(url, str) and url.startswith("http")):
                continue
            t0 = time.time()
            status, err, real = validate_url(url)
            rec = {"row": idx+1, "url": url, "status": status, "err": err, "error_count": len(real), "errors": real[:5], "dt": round(time.time()-t0,1)}
            out.write(json.dumps(rec)+"\n")
            out.flush()
            with open(PROGRESS, "w") as p:
                p.write(f"{idx+1}/{total} | {url[:80]} | {status}\n")
    with open(PROGRESS, "a") as p:
        p.write(f"DONE range {start}-{end}\n")

if __name__ == "__main__":
    main()
