"""Authentication dependencies supporting user bearer tokens and admin API keys."""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import Header, HTTPException

from app.db.connection import db_session


def get_current_principal(
    authorization: Optional[str] = Header(default=None),
    x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
) -> Dict[str, Any]:
    """Authenticate caller via Bearer token or active admin API key."""
    if x_api_key:
        with db_session() as conn:
            row = conn.execute(
                """
                SELECT key_id, key_prefix, owner_email, org_id, scope, is_active
                FROM admin_api_keys
                WHERE api_key = ? AND is_active = 1
                """,
                (x_api_key.strip(),),
            ).fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="Invalid or revoked API key")
        return {
            "auth_type": "admin_api_key",
            "key_id": row["key_id"],
            "email": row["owner_email"],
            "org_id": row["org_id"],
            "role": row["scope"],
        }

    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
        with db_session() as conn:
            row = conn.execute(
                """
                SELECT ut.token, ut.user_id, ut.org_id, ut.role, u.email, u.full_name
                FROM user_tokens ut
                JOIN users u ON u.id = ut.user_id
                WHERE ut.token = ? AND ut.is_active = 1 AND u.is_active = 1
                """,
                (token,),
            ).fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="Invalid or expired bearer token")
        return {
            "auth_type": "user_token",
            "user_id": row["user_id"],
            "email": row["email"],
            "full_name": row["full_name"],
            "org_id": row["org_id"],
            "role": row["role"],
        }

    raise HTTPException(status_code=401, detail="Authentication required")


def require_admin_key(
    x_api_key: Optional[str] = Header(default=None, alias="X-API-Key"),
) -> Dict[str, Any]:
    """Require an active administrative API key."""
    if not x_api_key:
        raise HTTPException(status_code=401, detail="Missing X-API-Key header")

    with db_session() as conn:
        row = conn.execute(
            """
            SELECT key_id, key_prefix, owner_email, org_id, scope, is_active
            FROM admin_api_keys
            WHERE api_key = ? AND is_active = 1
            """,
            (x_api_key.strip(),),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="Invalid or revoked admin API key")

    return {
        "auth_type": "admin_api_key",
        "key_id": row["key_id"],
        "key_prefix": row["key_prefix"],
        "email": row["owner_email"],
        "org_id": row["org_id"],
        "scope": row["scope"],
    }
