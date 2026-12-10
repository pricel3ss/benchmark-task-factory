"""Health and operational status endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.config import APP_ENV, APP_NAME, APP_VERSION
from app.db.connection import db_session

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check():
    with db_session() as conn:
        sku_count = conn.execute("SELECT COUNT(*) FROM catalog_items WHERE active = 1").fetchone()[0]
    return {
        "status": "ok",
        "service": APP_NAME,
        "version": APP_VERSION,
        "environment": APP_ENV,
        "active_skus": sku_count,
    }


@router.get("/api/status")
def api_status():
    return {"status": "operational", "version": APP_VERSION}
