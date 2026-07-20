"""Generic job status / log / output download — shared by all wrapped tools."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse

import jobs

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.get("")
def all_jobs(tool: str | None = None):
    return jobs.list_jobs(tool)


@router.get("/{job_id}")
def get_job(job_id: str):
    meta = jobs.read_meta(job_id)
    if not meta:
        raise HTTPException(404, "No such job.")
    meta["outputs"] = jobs.list_outputs(job_id)
    return meta


@router.get("/{job_id}/log", response_class=PlainTextResponse)
def get_log(job_id: str):
    if not jobs.read_meta(job_id):
        raise HTTPException(404, "No such job.")
    return jobs.tail_log(job_id)


@router.get("/{job_id}/download")
def download(job_id: str, name: str):
    if not jobs.read_meta(job_id):
        raise HTTPException(404, "No such job.")
    d = jobs.job_dir(job_id)
    target = (d / name).resolve()
    # path-traversal guard
    if not str(target).startswith(str(d.resolve())) or not target.is_file():
        raise HTTPException(404, "No such output file.")
    return FileResponse(str(target), filename=target.name)
