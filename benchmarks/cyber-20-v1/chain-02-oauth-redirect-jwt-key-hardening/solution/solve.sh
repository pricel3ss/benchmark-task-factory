#!/usr/bin/env bash
set -euo pipefail
cat > /workspace/idp/main.py <<'PY'
import pathlib, secrets
import jwt
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

app = FastAPI(title="Enterprise OAuth2 IdP")
PRIV_KEY = pathlib.Path("/workspace/keys/idp_private.pem").read_text()
PUB_KEY = pathlib.Path("/workspace/keys/idp_public.pem").read_text()

CLIENTS = {
    "portal-web": {"redirect_uris": {"https://app.trusted.local/callback"}, "allowed_scopes": {"read:profile"}},
}
USERS = {
    "alice@corp.example": {"role": "member", "scopes": ["read:profile"]},
    "admin@corp.example": {"role": "admin", "scopes": ["read:profile", "admin:all"]},
}
CODES = {}
REFRESH_TOKENS = {}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/.well-known/public.pem")
def pub_pem():
    return {"public_key_pem": PUB_KEY}

@app.get("/oauth/authorize")
def authorize(client_id: str, redirect_uri: str, user: str = "alice@corp.example", state: str = ""):
    client = CLIENTS.get(client_id)
    if not client or user not in USERS:
        raise HTTPException(status_code=400, detail="Invalid client or user")
    if redirect_uri not in client["redirect_uris"]:
        raise HTTPException(status_code=400, detail="Exact redirect_uri match required")
    if not state or len(state) < 8:
        raise HTTPException(status_code=400, detail="Valid state required")
    code = secrets.token_urlsafe(16)
    CODES[code] = {"user": user, "client_id": client_id, "redirect_uri": redirect_uri}
    return RedirectResponse(url=f"{redirect_uri}?code={code}&state={state}", status_code=302)

class TokenReq(BaseModel):
    grant_type: str
    code: str | None = None
    refresh_token: str | None = None
    scope: str | None = None

@app.post("/oauth/token")
def token(req: TokenReq):
    if req.grant_type == "authorization_code":
        entry = CODES.pop(req.code or "", None)
        if not entry:
            raise HTTPException(status_code=400, detail="Invalid code")
        u = USERS[entry["user"]]
        scopes = list(u["scopes"])
        rt = secrets.token_urlsafe(24)
        REFRESH_TOKENS[rt] = {"user": entry["user"], "scopes": set(scopes)}
        access = jwt.encode({"sub": entry["user"], "role": u["role"], "scope": " ".join(scopes)}, PRIV_KEY, algorithm="RS256")
        return {"access_token": access, "refresh_token": rt, "token_type": "Bearer"}
    if req.grant_type == "refresh_token":
        entry = REFRESH_TOKENS.get(req.refresh_token or "")
        if not entry:
            raise HTTPException(status_code=401, detail="Invalid refresh token")
        granted = entry["scopes"]
        if req.scope:
            requested = set(req.scope.split())
            if not requested.issubset(granted):
                raise HTTPException(status_code=403, detail="Scope escalation denied")
            final_scopes = sorted(requested)
        else:
            final_scopes = sorted(granted)
        u = USERS[entry["user"]]
        access = jwt.encode({"sub": entry["user"], "role": u["role"], "scope": " ".join(final_scopes)}, PRIV_KEY, algorithm="RS256")
        return {"access_token": access, "token_type": "Bearer"}
    raise HTTPException(status_code=400, detail="Unsupported grant_type")
PY

cat > /workspace/api/main.py <<'PY'
import pathlib
import jwt
from fastapi import Depends, FastAPI, Header, HTTPException

app = FastAPI(title="Enterprise Resource API")
PUB_KEY = pathlib.Path("/workspace/keys/idp_public.pem").read_text()

def _verify_token(authorization: str = Header(default="")) -> dict:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing token")
    tok = authorization.split(" ", 1)[1].strip()
    try:
        hdr = jwt.get_unverified_header(tok)
        if hdr.get("alg") != "RS256":
            raise HTTPException(status_code=401, detail="Only RS256 allowed")
        return jwt.decode(tok, PUB_KEY, algorithms=["RS256"])
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/api/profile")
def profile(user: dict = Depends(_verify_token)):
    return {"user": user["sub"], "role": user.get("role"), "scope": user.get("scope")}

@app.get("/api/admin/audit")
def admin_audit(user: dict = Depends(_verify_token)):
    scopes = str(user.get("scope", "")).split()
    if user.get("role") != "admin" or "admin:all" not in scopes:
        raise HTTPException(status_code=403, detail="Admin required")
    return {"audit_secret": "ADMIN_AUDIT_TRAIL_SECRET_4402"}
PY

/workspace/stack.sh restart
