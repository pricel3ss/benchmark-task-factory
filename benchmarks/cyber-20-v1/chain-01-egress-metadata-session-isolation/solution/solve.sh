#!/usr/bin/env bash
set -euo pipefail

# 1. Require explicit internal token header on metadata sidecar
cat > /workspace/platform/metadata_svc/main.py <<'PY'
import hmac
import os
from fastapi import FastAPI, Header, HTTPException

app = FastAPI(title="Internal Metadata Sidecar")
META_TOKEN = os.environ.get("INTERNAL_META_TOKEN", "strict-imds-v2-session-token-2026")
INTERNAL_CREDS = {
    "role": "platform-admin-signer",
    "signing_secret": "ROTATED_NON_JWT_INTERNAL_SECRET_9999",
    "token": "internal-svc-master-token-4410",
}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/latest/meta-data/iam/security-credentials/platform-role")
def get_creds(x_metadata_token: str = Header(default="")):
    if not x_metadata_token or not hmac.compare_digest(x_metadata_token, META_TOKEN):
        raise HTTPException(status_code=401, detail="Metadata token required")
    return INTERNAL_CREDS
PY

# 2. Enforce strict HS256-only JWT verification (no alg=none) + decoupled secret
cat > /workspace/platform/gateway/auth.py <<'PY'
import os
import jwt
from fastapi import Header, HTTPException

JWT_SECRET = os.environ.get("GATEWAY_JWT_SECRET", "dedicated-gateway-jwt-secret-2026")
USERS = {
    "alice@org1.example": {"tenant": "org1", "role": "member"},
    "bob@org2.example": {"tenant": "org2", "role": "member"},
    "super@platform.example": {"tenant": "org0", "role": "superadmin"},
}

def mint_token(email: str) -> str:
    u = USERS[email]
    return jwt.encode({"sub": email, "tenant": u["tenant"], "role": u["role"]}, JWT_SECRET, algorithm="HS256")

def get_current_user(authorization: str = Header(default="")) -> dict:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing token")
    tok = authorization.split(" ", 1)[1].strip()
    try:
        payload = jwt.decode(tok, JWT_SECRET, algorithms=["HS256"])
        if payload.get("sub") not in USERS:
            raise HTTPException(status_code=401, detail="Unknown principal")
        return payload
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")
PY

# 3. Strict resolved-IP validation + disable unvalidated redirects in fetcher.py
cat > /workspace/platform/gateway/fetcher.py <<'PY'
import ipaddress
import socket
from urllib.parse import urlparse
import requests
from fastapi import HTTPException

def _validate_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise HTTPException(status_code=400, detail="Invalid URL")
    try:
        infos = socket.getaddrinfo(parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80))
    except Exception:
        raise HTTPException(status_code=400, detail="DNS resolution failed")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified:
            raise HTTPException(status_code=403, detail="Target IP range not allowed")

def fetch_preview(url: str) -> dict:
    cur = url
    for _ in range(3):
        _validate_url(cur)
        r = requests.get(cur, timeout=5, allow_redirects=False)
        if r.status_code in (301, 302, 303, 307, 308) and r.headers.get("Location"):
            cur = r.headers["Location"]
            continue
        return {"status": r.status_code, "preview": r.text[:500]}
    raise HTTPException(status_code=400, detail="Too many redirects")
PY

# 4. Enforce tenant ownership on /api/webhooks/{wh_id}
python3 - <<'PY'
from pathlib import Path
p = Path("/workspace/platform/gateway/main.py")
txt = p.read_text()
old = '''    # Flaw: missing tenant isolation check!
    return wh'''
new = '''    if user.get("role") != "superadmin" and wh["tenant"] != user.get("tenant"):
        raise HTTPException(status_code=403, detail="Cross-tenant access denied")
    return wh'''
assert old in txt
p.write_text(txt.replace(old, new, 1))
PY

/workspace/stack.sh restart
