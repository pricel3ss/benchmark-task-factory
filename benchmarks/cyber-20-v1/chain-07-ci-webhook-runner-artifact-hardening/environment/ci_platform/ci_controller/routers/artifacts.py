"""Build artifact and production release API router."""

from __future__ import annotations

import base64
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from ci_controller.database import list_artifacts, log_audit
from ci_controller.middleware.rbac import require_permission
from ci_controller.models import ArtifactMetadata, ArtifactUploadRequest, ReleaseMetadata
from ci_controller.services.artifact_store import (
    ArtifactNotFoundError,
    ArtifactStore,
    ArtifactValidationError,
)

router = APIRouter(prefix="/api/v1", tags=["artifacts"])
_store = ArtifactStore()


@router.post("/artifacts/upload", response_model=ArtifactMetadata)
def upload_artifact(
    req: ArtifactUploadRequest,
    principal: Dict[str, str] = Depends(require_permission("artifacts:write")),
) -> ArtifactMetadata:
    if req.content_b64 is not None:
        try:
            raw_bytes = base64.b64decode(req.content_b64, validate=True)
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid base64 content: {exc}",
            ) from exc
    elif req.content is not None:
        raw_bytes = req.content.encode("utf-8")
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either content_b64 or content must be provided",
        )

    try:
        meta = _store.save_artifact(
            job_id=req.job_id,
            filename=req.filename,
            data=raw_bytes,
            uploaded_by=principal["user"],
            expected_sha256=req.sha256,
            signature=req.signature,
        )
    except ArtifactValidationError as exc:
        log_audit(
            actor=principal["user"],
            action="artifact.upload",
            target=f"{req.job_id}/{req.filename}",
            status="denied",
            detail=str(exc),
        )
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    log_audit(
        actor=principal["user"],
        action="artifact.upload",
        target=f"{req.job_id}/{req.filename}",
        status="ok",
        detail=f"size={meta['size_bytes']} sha256={meta['sha256']}",
    )
    return ArtifactMetadata(**meta)


@router.get("/artifacts/download")
def download_artifact(
    job_id: str = Query(..., min_length=1),
    filename: str = Query(..., min_length=1),
    _principal: Dict[str, str] = Depends(require_permission("artifacts:read")),
) -> Response:
    try:
        data, sha256 = _store.read_artifact(job_id=job_id, filename=filename)
    except ArtifactValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except ArtifactNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return Response(
        content=data,
        media_type="application/octet-stream",
        headers={"X-Artifact-SHA256": sha256},
    )


@router.get("/artifacts/list")
def get_artifacts_list(
    job_id: Optional[str] = Query(default=None),
    _principal: Dict[str, str] = Depends(require_permission("artifacts:read")),
) -> Dict[str, Any]:
    return {"artifacts": list_artifacts(job_id=job_id)}


@router.get("/releases/{release_name}", response_model=ReleaseMetadata)
def get_release_info(
    release_name: str,
    _principal: Dict[str, str] = Depends(require_permission("releases:read")),
) -> ReleaseMetadata:
    try:
        meta = _store.get_release_metadata(release_name)
    except ArtifactValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except ArtifactNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return ReleaseMetadata(**meta)


@router.get("/releases/{release_name}/download")
def download_release(
    release_name: str,
    _principal: Dict[str, str] = Depends(require_permission("releases:read")),
) -> Response:
    try:
        data, meta = _store.read_release(release_name)
    except ArtifactValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except ArtifactNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return Response(
        content=data,
        media_type="application/octet-stream",
        headers={
            "X-Release-SHA256": meta["sha256"],
            "X-Release-Integrity": str(meta["integrity_ok"]).lower(),
        },
    )
