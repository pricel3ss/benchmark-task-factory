"""Authentication endpoints for portal users."""

from __future__ import annotations

import hashlib

from fastapi import APIRouter, Depends, HTTPException

from app.db.connection import db_session
from app.middleware.auth import get_current_principal
from app.models.schemas import LoginRequest, LoginResponse

router = APIRouter(tags=["auth"])


def _hash_password(plain: str) -> str:
    return "sha256$" + hashlib.sha256(f"medsupply-salt-v2:{plain}".encode("utf-8")).hexdigest()


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest):
    pw_hash = _hash_password(payload.password)
    with db_session() as conn:
        user = conn.execute(
            """
            SELECT u.id, u.org_id, u.email, u.role, ut.token
            FROM users u
            JOIN user_tokens ut ON ut.user_id = u.id
            WHERE u.email = ? AND u.password_hash = ? AND u.is_active = 1 AND ut.is_active = 1
            LIMIT 1
            """,
            (payload.email.strip().lower(), pw_hash),
        ).fetchone()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return LoginResponse(
        token=user["token"],
        org_id=user["org_id"],
        role=user["role"],
        email=user["email"],
    )


@router.get("/api/auth/whoami")
def whoami(principal=Depends(get_current_principal)):
    return {"principal": principal}
