"""Bearer authentication and RBAC authorization helpers."""

from __future__ import annotations

import hmac
from typing import Callable, Dict, Optional

from fastapi import Depends, Header, HTTPException, Request, status
from starlette.middleware.base import BaseHTTPMiddleware

from ci_controller.config import API_TOKENS, ROLE_PERMISSIONS


def _resolve_principal(auth_header: Optional[str]) -> Optional[Dict[str, str]]:
    if not auth_header:
        return None
    parts = auth_header.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    presented = parts[1].strip()
    for token_key, identity in API_TOKENS.items():
        if hmac.compare_digest(presented, token_key):
            return dict(identity)
    return None


class RequestIdentityMiddleware(BaseHTTPMiddleware):
    """Attaches authenticated principal metadata onto request.state."""

    async def dispatch(self, request: Request, call_next):
        principal = _resolve_principal(request.headers.get("authorization"))
        request.state.principal = principal
        response = await call_next(request)
        response.headers["X-CI-Controller"] = "acme-ci/1.4"
        return response


def get_current_principal(
    authorization: Optional[str] = Header(default=None),
) -> Dict[str, str]:
    principal = _resolve_principal(authorization)
    if not principal:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid bearer token",
        )
    return principal


def require_permission(permission: str) -> Callable[[Dict[str, str]], Dict[str, str]]:
    def _checker(principal: Dict[str, str] = Depends(get_current_principal)) -> Dict[str, str]:
        role = principal.get("role", "readonly")
        allowed = ROLE_PERMISSIONS.get(role, set())
        if permission not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{role}' lacks required permission '{permission}'",
            )
        return principal

    return _checker
