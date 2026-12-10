"""Health, repository metadata, and audit log endpoints."""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, Query

from ci_controller.config import PROTECTED_BRANCHES
from ci_controller.database import list_audit_events, list_repositories
from ci_controller.middleware.rbac import require_permission

router = APIRouter(tags=["admin"])


@router.get("/health")
def healthcheck() -> Dict[str, Any]:
    return {
        "status": "ok",
        "service": "ci-controller",
        "protected_branches": sorted(PROTECTED_BRANCHES),
    }


@router.get("/api/v1/repos")
def get_repositories(
    _principal: Dict[str, str] = Depends(require_permission("jobs:read")),
) -> Dict[str, Any]:
    return {"repositories": list_repositories()}


@router.get("/api/v1/audit")
def get_audit_log(
    limit: int = Query(default=100, ge=1, le=500),
    _principal: Dict[str, str] = Depends(require_permission("audit:read")),
) -> Dict[str, Any]:
    return {"events": list_audit_events(limit=limit)}
