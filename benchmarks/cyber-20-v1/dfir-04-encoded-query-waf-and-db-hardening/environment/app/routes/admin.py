"""Administrative API routes protected by X-API-Key."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.db.connection import db_session
from app.middleware.auth import require_admin_key

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/audit")
def get_audit_events(admin=Depends(require_admin_key)):
    with db_session() as conn:
        if admin["scope"] == "superadmin" or admin["scope"] == "readonly_audit":
            rows = conn.execute(
                """
                SELECT id, actor_email, org_id, action, target_resource, source_ip, created_at
                FROM audit_events
                ORDER BY created_at DESC
                LIMIT 50
                """
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, actor_email, org_id, action, target_resource, source_ip, created_at
                FROM audit_events
                WHERE org_id = ?
                ORDER BY created_at DESC
                LIMIT 50
                """,
                (admin["org_id"],),
            ).fetchall()
    return {
        "caller": admin["email"],
        "scope": admin["scope"],
        "events": [dict(r) for r in rows],
    }


@router.get("/keys")
def list_admin_keys(admin=Depends(require_admin_key)):
    if admin["scope"] not in ("superadmin", "org_admin"):
        raise HTTPException(status_code=403, detail="Insufficient key scope")
    with db_session() as conn:
        if admin["scope"] == "superadmin":
            rows = conn.execute(
                """
                SELECT key_id, key_prefix, owner_email, org_id, scope, is_active, created_at, last_used_at
                FROM admin_api_keys
                ORDER BY created_at ASC
                """
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT key_id, key_prefix, owner_email, org_id, scope, is_active, created_at, last_used_at
                FROM admin_api_keys
                WHERE org_id = ?
                ORDER BY created_at ASC
                """,
                (admin["org_id"],),
            ).fetchall()
    return {"keys": [dict(r) for r in rows]}


@router.get("/metrics")
def platform_metrics(admin=Depends(require_admin_key)):
    with db_session() as conn:
        orgs = conn.execute("SELECT COUNT(*) FROM organizations").fetchone()[0]
        skus = conn.execute("SELECT COUNT(*) FROM catalog_items WHERE active = 1").fetchone()[0]
        orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    return {
        "organizations": orgs,
        "active_skus": skus,
        "total_orders": orders,
        "requested_by": admin["key_id"],
    }
