import jwt
from fastapi import Header, HTTPException

JWT_SECRET = "INTERNAL_METADATA_SIGNING_SECRET_8821"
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
    # Flaw: accepts alg=none unsigned tokens!
    header = jwt.get_unverified_header(tok)
    if header.get("alg") == "none":
        return jwt.decode(tok, options={"verify_signature": False})
    try:
        return jwt.decode(tok, JWT_SECRET, algorithms=["HS256"])
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")
