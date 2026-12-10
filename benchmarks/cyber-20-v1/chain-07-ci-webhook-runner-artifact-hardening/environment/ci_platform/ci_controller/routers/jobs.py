"""CI job inspection and lifecycle management router."""

from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ci_controller.database import get_job, list_jobs, log_audit, update_job_status
from ci_controller.middleware.rbac import require_permission
from ci_controller.models import JobResponse

router = APIRouter(prefix="/api/v1/jobs", tags=["jobs"])


@router.get("", response_model=List[JobResponse])
def get_all_jobs(
    limit: int = Query(default=50, ge=1, le=200),
    _principal: Dict[str, str] = Depends(require_permission("jobs:read")),
) -> List[JobResponse]:
    return [JobResponse(**j) for j in list_jobs(limit=limit)]


@router.get("/{job_id}", response_model=JobResponse)
def get_single_job(
    job_id: str,
    _principal: Dict[str, str] = Depends(require_permission("jobs:read")),
) -> JobResponse:
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return JobResponse(**job)


@router.get("/{job_id}/logs")
def get_job_logs(
    job_id: str,
    _principal: Dict[str, str] = Depends(require_permission("jobs:read")),
) -> Dict[str, Any]:
    job = get_job(job_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    return {"job_id": job_id, "status": job["status"], "logs": job["logs"]}


@router.post("/{job_id}/cancel")
def cancel_job(
    job_id: str,
    principal: Dict[str, str] = Depends(require_permission("jobs:write")),
) -> Dict[str, Any]:
    updated = update_job_status(job_id, "cancelled")
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    log_audit(
        actor=principal["user"],
        action="job.cancel",
        target=job_id,
        status="ok",
        detail="Job marked cancelled",
    )
    return {"job_id": job_id, "status": "cancelled"}
