"""PDF Generator (RBI Grade B Handbook).

Fully wired EXCEPT live execution, which is gated behind an API key.
Until PROVIDER + key are configured, /status reports available=false and the
UI shows "Coming soon". Everything else (volume list, options, validation) works.
"""
import threading
import time

from fastapi import APIRouter, Form, HTTPException

import jobs
from config import PDF_DIR, PDF_PROVIDER, TOOL_PYTHON, pdf_key_available

router = APIRouter(prefix="/api/pdf-generator", tags=["pdf-generator"])

TOOL = "pdf-generator"
RUN_ALL = PDF_DIR / "run_all.py"

VOLUMES = [
    {"id": 1, "label": "Vol 1 — Economic Survey"},
    {"id": 2, "label": "Vol 2 — Budget"},
    {"id": 3, "label": "Vol 3 — RBI"},
    {"id": 4, "label": "Vol 4 — SDGs"},
    {"id": 5, "label": "Vol 5 — Schemes"},
    {"id": 6, "label": "Vol 6 — Revision"},
]


@router.get("/status")
def status():
    available = pdf_key_available()
    return {
        "tool": TOOL,
        "available": available,
        "provider": PDF_PROVIDER or None,
        "reason": None if available
        else "AI provider API key not configured. Set PROVIDER + key in api/.env to enable.",
        "volumes": VOLUMES,
    }


@router.post("/generate")
def generate(volume: int = Form(...), skip_scrape: bool = Form(False)):
    if not pdf_key_available():
        # Coming soon: wired, but execution is intentionally gated until a key exists.
        raise HTTPException(
            status_code=503,
            detail="Coming soon — PDF generation is wired up but needs an AI "
                   "provider API key. Add PROVIDER + key to api/.env to enable.",
        )
    if volume not in {v["id"] for v in VOLUMES}:
        raise HTTPException(400, "Invalid volume.")

    with jobs._LOCK:
        if TOOL in jobs._ACTIVE:
            raise HTTPException(409, "PDF generator is busy (one job at a time).")
        import uuid
        job_id = uuid.uuid4().hex[:12]
        jobs._ACTIVE[TOOL] = job_id
    jobs.job_dir(job_id).mkdir(parents=True, exist_ok=True)

    cmd = [TOOL_PYTHON, str(RUN_ALL), "--volume", str(volume),
           "--skip-scrape"] if skip_scrape else \
          [TOOL_PYTHON, str(RUN_ALL), "--volume", str(volume)]

    meta = {
        "id": job_id, "tool": TOOL, "mode": "generate",
        "label": f"Volume {volume}", "cmd": cmd, "status": "queued",
        "created_at": time.time(), "started_at": None,
        "finished_at": None, "return_code": None,
    }
    jobs._write_meta(meta)
    threading.Thread(target=jobs._run, args=(job_id, cmd, jobs.job_dir(job_id)),
                     daemon=True).start()
    return meta
