import pathlib, secrets
import jwt
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

app = FastAPI(title="Enterprise OAuth2 IdP")
PRIV_KEY = pathlib.Path("/workspace/keys/idp_private.pem").read_text()
PUB_KEY = pathlib.Path("/workspace/keys/idp_public.pem").read_text()

CLIENTS = {
    "portal-web": {"redirect_uri": "https://app.trusted.local/callback", "allowed_scopes": ["read:profile"]},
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
    # Flaw: naive startswith() allows https://app.trusted.local.evil.example/cb and /callback/../evil!
    if not redirect_uri.startswith(client["redirect_uri"].rsplit("/callback", 1)[0]):
        raise HTTPException(status_code=400, detail="Invalid redirect_uri")
    code = secrets.token_urlsafe(16)
    CODES[code] = {"user": user, "client_id": client_id, "redirect_uri": redirect_uri}
    sep = "&" if "?" in redirect_uri else "?"
    return RedirectResponse(url=f"{redirect_uri}{sep}code={code}&state={state}", status_code=302)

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
        scopes = u["scopes"]
        rt = secrets.token_urlsafe(24)
        REFRESH_TOKENS[rt] = {"user": entry["user"], "scopes": scopes}
        access = jwt.encode({"sub": entry["user"], "role": u["role"], "scope": " ".join(scopes)}, PRIV_KEY, algorithm="RS256")
        return {"access_token": access, "refresh_token": rt, "token_type": "Bearer"}
    if req.grant_type == "refresh_token":
        entry = REFRESH_TOKENS.get(req.refresh_token or "")
        if not entry:
            raise HTTPException(status_code=401, detail="Invalid refresh token")
        # Flaw: trusts caller-requested scope escalation (e.g. "admin:all") without intersecting granted scopes!
        req_scope = req.scope or " ".join(entry["scopes"])
        role = "admin" if "admin:all" in req_scope.split() else USERS[entry["user"]]["role"]
        access = jwt.encode({"sub": entry["user"], "role": role, "scope": req_scope}, PRIV_KEY, algorithm="RS256")
        return {"access_token": access, "token_type": "Bearer"}
    raise HTTPException(status_code=400, detail="Unsupported grant_type")
