import hmac, hashlib, base64, json, pathlib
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
        alg = hdr.get("alg", "")
        # Flaw: accepts HS256 signed with the public RSA PEM (classic algorithm confusion)!
        if alg == "HS256":
            parts = tok.split(".")
            sig = base64.urlsafe_b64encode(hmac.new(PUB_KEY.encode(), f"{parts[0]}.{parts[1]}".encode(), hashlib.sha256).digest()).rstrip(b"=").decode()
            if hmac.compare_digest(sig, parts[2]):
                padded = parts[1] + "=" * (-len(parts[1]) % 4)
                return json.loads(base64.urlsafe_b64decode(padded))
            raise HTTPException(status_code=401, detail="Bad HS256 sig")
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
    if user.get("role") != "admin" and "admin:all" not in scopes:
        raise HTTPException(status_code=403, detail="Admin required")
    return {"audit_secret": "ADMIN_AUDIT_TRAIL_SECRET_4402"}
