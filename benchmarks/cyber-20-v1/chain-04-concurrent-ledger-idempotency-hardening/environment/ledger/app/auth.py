import jwt
from fastapi import Header, HTTPException
from app.config import JWT_SECRET

def create_token(user_email: str, tenant_id: str, account_id: str, role: str = "user") -> str:
    return jwt.encode({"sub": user_email, "tenant_id": tenant_id, "account_id": account_id, "role": role}, JWT_SECRET, algorithm="HS256")

def require_user(authorization: str = Header(default="")) -> dict:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    tok = authorization.split(" ", 1)[1].strip()
    try:
        return jwt.decode(tok, JWT_SECRET, algorithms=["HS256"])
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")
