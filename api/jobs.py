"""Filesystem-backed job runner. No DB.

Each job lives in api/jobs/<id>/:
  - meta.json   : status record
  - run.log     : combined stdout/stderr
  - <inputs/outputs the wrapped tool writes here>
A job runs the wrapped tool as a subprocess with cwd set to its job dir, so the
tool's own output + JSONL progress files land inside the job dir untouched.
"""
import json
import subprocess
import threading
import time
import uuid
from pathlib import Path
from typing import Optional

from config import JOBS_DIR

_LOCK = threading.Lock()
# one active job per tool (the wrapped tools assume single-flight)
_ACTIVE: dict[str, str] = {}


def _meta_path(job_id: str) -> Path:
    return JOBS_DIR / job_id / "meta.json"


def _write_meta(meta: dict) -> None:
    p = _meta_path(meta["id"])
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(meta, indent=2))


def read_meta(job_id: str) -> Optional[dict]:
    p = _meta_path(job_id)
    if not p.exists():
        return None
    return json.loads(p.read_text())


def list_jobs(tool: Optional[str] = None) -> list[dict]:
    out = []
    for d in sorted(JOBS_DIR.glob("*"), reverse=True):
        m = read_meta(d.name)
        if m and (tool is None or m.get("tool") == tool):
            out.append(m)
    return out


def job_dir(job_id: str) -> Path:
    return JOBS_DIR / job_id


def list_outputs(job_id: str) -> list[dict]:
    """Files the tool produced (xlsx/pdf/logs), excluding internal job files."""
    d = job_dir(job_id)
    if not d.exists():
        return []
    skip = {"meta.json", "run.log"}
    files = []
    for f in sorted(d.rglob("*")):
        if f.is_file() and f.name not in skip and not f.name.endswith("_progress.jsonl"):
            files.append({
                "name": str(f.relative_to(d)),
                "size": f.stat().st_size,
            })
    return files


def _run(job_id: str, cmd: list[str], cwd: Path) -> None:
    meta = read_meta(job_id)
    meta["status"] = "running"
    meta["started_at"] = time.time()
    _write_meta(meta)
    log_path = job_dir(job_id) / "run.log"
    try:
        with open(log_path, "w") as log:
            proc = subprocess.Popen(
                cmd, cwd=str(cwd), stdout=log, stderr=subprocess.STDOUT,
            )
            rc = proc.wait()
        meta = read_meta(job_id)
        meta["return_code"] = rc
        meta["status"] = "succeeded" if rc == 0 else "failed"
    except Exception as e:  # noqa: BLE001
        meta = read_meta(job_id)
        meta["status"] = "failed"
        meta["error"] = str(e)
    finally:
        meta["finished_at"] = time.time()
        _write_meta(meta)
        with _LOCK:
            if _ACTIVE.get(meta["tool"]) == job_id:
                _ACTIVE.pop(meta["tool"], None)


def submit(tool: str, mode: str, cmd: list[str], label: str = "") -> dict:
    """Create + launch a job. Raises RuntimeError if the tool is already busy."""
    with _LOCK:
        if tool in _ACTIVE:
            raise RuntimeError(
                f"{tool} already has an active job ({_ACTIVE[tool]}). "
                "These tools run one at a time."
            )
        job_id = uuid.uuid4().hex[:12]
        _ACTIVE[tool] = job_id
    d = job_dir(job_id)
    d.mkdir(parents=True, exist_ok=True)
    meta = {
        "id": job_id,
        "tool": tool,
        "mode": mode,
        "label": label,
        "cmd": cmd,
        "status": "queued",
        "created_at": time.time(),
        "started_at": None,
        "finished_at": None,
        "return_code": None,
    }
    _write_meta(meta)
    threading.Thread(target=_run, args=(job_id, cmd, d), daemon=True).start()
    return meta


def tail_log(job_id: str, max_bytes: int = 20000) -> str:
    p = job_dir(job_id) / "run.log"
    if not p.exists():
        return ""
    data = p.read_bytes()
    return data[-max_bytes:].decode("utf-8", errors="replace")
