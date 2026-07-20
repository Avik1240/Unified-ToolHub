"""HTML Validation Checker — 4 modes wrapped as background jobs.

  validate_xlsx : W3C-validate every URL in an uploaded .xlsx (writes STATUS col)
  site_crawl    : crawl a site + validate each page
  broken_links  : crawl a site + find broken links
  compliance    : crawl a site + run compliance audit
"""
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

import jobs
from config import HVC_DIR

router = APIRouter(prefix="/api/html-validation", tags=["html-validation"])

TOOL = "html-validation-checker"

SCRIPTS = {
    "validate_xlsx": HVC_DIR / "validate_html.py",
    "site_crawl": HVC_DIR / "site-checking" / "validate_site.py",
    "broken_links": HVC_DIR / "broken-link-checking" / "find_broken_links.py",
    "compliance": HVC_DIR / "compliance-checker" / "compliance_audit.py",
}

from config import TOOL_PYTHON


@router.get("/modes")
def modes():
    return {
        "tool": TOOL,
        "modes": [
            {"id": "validate_xlsx", "label": "Validate URLs in Excel",
             "needs_upload": True,
             "desc": "W3C-validate every URL listed in an .xlsx and write a STATUS column."},
            {"id": "site_crawl", "label": "Crawl + validate a site",
             "needs_upload": False,
             "desc": "Crawl a whole site and validate each page's HTML."},
            {"id": "broken_links", "label": "Find broken links",
             "needs_upload": False,
             "desc": "Crawl a site and report broken/dead links."},
            {"id": "compliance", "label": "Compliance audit",
             "needs_upload": False,
             "desc": "Crawl a site and run an accessibility/compliance audit."},
        ],
    }


@router.post("/validate_xlsx")
async def validate_xlsx(
    file: UploadFile = File(...),
    start: int = Form(1),
    limit: int | None = Form(None),
):
    if not file.filename.endswith(".xlsx"):
        raise HTTPException(400, "Please upload an .xlsx file.")
    meta = _prepare(TOOL, "validate_xlsx")  # reserve + create dir
    dest = jobs.job_dir(meta["id"]) / file.filename
    dest.write_bytes(await file.read())
    cmd = [TOOL_PYTHON, str(SCRIPTS["validate_xlsx"]), file.filename,
           "--start", str(start)]
    if limit:
        cmd += ["--limit", str(limit)]
    return _launch(meta, cmd, label=file.filename)


@router.post("/site_crawl")
def site_crawl(root_url: str = Form(...), max_pages: int = Form(200)):
    return _url_job("site_crawl", root_url, max_pages)


@router.post("/broken_links")
def broken_links(root_url: str = Form(...), max_pages: int = Form(200)):
    return _url_job("broken_links", root_url, max_pages)


@router.post("/compliance")
def compliance(root_url: str = Form(...), max_pages: int = Form(200)):
    meta = _prepare(TOOL, "compliance")
    out = "audit.xlsx"
    cmd = [TOOL_PYTHON, str(SCRIPTS["compliance"]), root_url, out,
           "--max-pages", str(max_pages)]
    return _launch(meta, cmd, label=root_url)


def _url_job(mode: str, root_url: str, max_pages: int):
    meta = _prepare(TOOL, mode)
    cmd = [TOOL_PYTHON, str(SCRIPTS[mode]), root_url, "--max-pages", str(max_pages)]
    return _launch(meta, cmd, label=root_url)


# --- helpers: reserve a job dir before writing uploads, then launch ---
import uuid


def _prepare(tool: str, mode: str) -> dict:
    with jobs._LOCK:
        if tool in jobs._ACTIVE:
            raise HTTPException(409, f"{tool} is busy (one job at a time).")
        job_id = uuid.uuid4().hex[:12]
        jobs._ACTIVE[tool] = job_id
    jobs.job_dir(job_id).mkdir(parents=True, exist_ok=True)
    meta = {"id": job_id, "tool": tool, "mode": mode}
    return meta


def _launch(meta: dict, cmd: list[str], label: str):
    import time
    full = {
        "id": meta["id"], "tool": meta["tool"], "mode": meta["mode"],
        "label": label, "cmd": cmd, "status": "queued",
        "created_at": time.time(), "started_at": None,
        "finished_at": None, "return_code": None,
    }
    jobs._write_meta(full)
    import threading
    threading.Thread(target=jobs._run, args=(meta["id"], cmd, jobs.job_dir(meta["id"])),
                     daemon=True).start()
    return full
