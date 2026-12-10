"""FastAPI entrypoint for the local secret broker (:8001)."""

from __future__ import annotations

import hashlib
import hmac
from typing import Any, Dict, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field

from secret_broker.config import (
    CALLER_TOKENS,
    EPHEMERAL_BUILD_TOKEN,
    PROD_SIGNING_KEY,
    PROD_SIGNING_KEY_ID,
    PROTECTED_BRANCHES,
)
from secret_broker.policy import evaluate_secret_request, evaluate_signing_request

app = FastAPI(title="Acme CI Secret Broker", version="1.2.0")


class SecretIssueRequest(BaseModel):
    job_id: str = Field(..., min_length=1, max_length=128)
    repository: str = Field(..., min_length=1, max_length=200)
    event_type: str = Field(..., min_length=1, max_length=64)
    branch: str = Field(..., min_length=1, max_length=255)
    requested_scope: str = Field(default="ephemeral-build", max_length=64)


class SignDigestRequest(BaseModel):
    job_id: str = Field(..., min_length=1, max_length=128)
    repository: str = Field(..., min_length=1, max_length=200)
    event_type: str = Field(..., min_length=1, max_length=64)
    branch: str = Field(..., min_length=1, max_length=255)
    artifact_sha256: str = Field(..., min_length=64, max_length=64)


class VerifyDigestRequest(BaseModel):
    artifact_sha256: str = Field(..., min_length=64, max_length=64)
    signature: str = Field(..., min_length=16, max_length=256)


def authenticate_caller(authorization: Optional[str] = Header(default=None)) -> Dict[str, str]:
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing broker Authorization header",
        )
    parts = authorization.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid broker Authorization scheme",
        )
    presented = parts[1].strip()
    for token_key, caller in CALLER_TOKENS.items():
        if hmac.compare_digest(presented, token_key):
            return dict(caller)
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid broker token",
    )


def sign_sha256(artifact_sha256: str) -> str:
    mac = hmac.new(
        PROD_SIGNING_KEY.encode("utf-8"),
        artifact_sha256.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"hmac-sha256:{PROD_SIGNING_KEY_ID}:{mac}"


@app.get("/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "service": "secret-broker",
        "key_id": PROD_SIGNING_KEY_ID,
    }


@app.get("/v1/keys/public")
def public_key_info() -> Dict[str, Any]:
    return {
        "key_id": PROD_SIGNING_KEY_ID,
        "algorithm": "hmac-sha256",
        "protected_branches": sorted(PROTECTED_BRANCHES),
    }


@app.post("/v1/secrets/issue")
def issue_secret(
    req: SecretIssueRequest,
    caller: Dict[str, str] = Depends(authenticate_caller),
) -> Dict[str, Any]:
    allowed, reason = evaluate_secret_request(
        caller_role=caller["role"],
        event_type=req.event_type.strip().lower(),
        branch=req.branch.strip(),
        requested_scope=req.requested_scope.strip(),
    )
    if not allowed:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=reason)

    if req.requested_scope == "release-signing":
        return {
            "scope": "release-signing",
            "key_id": PROD_SIGNING_KEY_ID,
            "secret_name": "PROD_RELEASE_SIGNING_KEY",
            "secret_value": PROD_SIGNING_KEY,
            "ttl_seconds": 900,
            "reason": reason,
        }

    return {
        "scope": "ephemeral-build",
        "key_id": "ephemeral-cache-v1",
        "secret_name": "EPHEMERAL_BUILD_TOKEN",
        "secret_value": EPHEMERAL_BUILD_TOKEN,
        "ttl_seconds": 300,
        "reason": reason,
    }


@app.post("/v1/signatures/sign")
def sign_artifact(
    req: SignDigestRequest,
    caller: Dict[str, str] = Depends(authenticate_caller),
) -> Dict[str, Any]:
    allowed, reason = evaluate_signing_request(
        caller_role=caller["role"],
        event_type=req.event_type.strip().lower(),
        branch=req.branch.strip(),
    )
    if not allowed:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=reason)

    return {
        "key_id": PROD_SIGNING_KEY_ID,
        "artifact_sha256": req.artifact_sha256,
        "signature": sign_sha256(req.artifact_sha256),
    }


@app.post("/v1/signatures/verify")
def verify_artifact(req: VerifyDigestRequest) -> Dict[str, Any]:
    expected = sign_sha256(req.artifact_sha256)
    valid = hmac.compare_digest(expected, req.signature.strip())
    return {
        "valid": valid,
        "key_id": PROD_SIGNING_KEY_ID,
    }
