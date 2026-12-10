import json, pathlib, secrets
import redis
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Customer SaaS API")
SEED_PATH = pathlib.Path("/workspace/app/state_seed.json")
r = redis.Redis(host="127.0.0.1", port=6379, decode_responses=True)

def _ensure_seeded():
    if r.get("seeded_v1"):
        return
    data = json.loads(SEED_PATH.read_text())
    for sid, meta in data["sessions"].items():
        r.set(f"sess:{sid}", json.dumps(meta))
    for k, meta in data["api_keys"].items():
        r.set(f"apikey:{k}", json.dumps(meta))
    r.set("seeded_v1", "1")

@app.on_event("startup")
def startup():
    _ensure_seeded()

@app.get("/health")
def health():
    _ensure_seeded()
    return {"status": "ok"}

def _auth(x_session_id: str = "", x_api_key: str = "") -> dict:
    _ensure_seeded()
    if x_api_key:
        raw = r.get(f"apikey:{x_api_key}")
        if raw:
            meta = json.loads(raw)
            if meta.get("active", True):
                return {"user": meta["owner"], "role": meta["role"], "kind": "apikey", "id": x_api_key}
    if x_session_id:
        raw = r.get(f"sess:{x_session_id}")
        if raw:
            meta = json.loads(raw)
            return {"user": meta["user"], "role": meta["role"], "kind": "session", "id": x_session_id}
    raise HTTPException(status_code=401, detail="Unauthorized")

class LoginReq(BaseModel):
    email: str
    existing_session_id: str | None = None

@app.post("/api/login")
def login(req: LoginReq):
    _ensure_seeded()
    # Flaw: session fixation — reuses caller-supplied session_id instead of rotating & invalidating old session!
    sid = req.existing_session_id or f"sess_{secrets.token_hex(12)}"
    r.set(f"sess:{sid}", json.dumps({"user": req.email, "role": "member"}))
    return {"session_id": sid, "user": req.email}

@app.get("/api/me")
def me(x_session_id: str = Header(default=""), x_api_key: str = Header(default="")):
    return _auth(x_session_id, x_api_key)

@app.get("/api/customers/export")
def export_customers(x_session_id: str = Header(default=""), x_api_key: str = Header(default="")):
    # Flaw: allows ANY low-privilege member to bulk-export all customers!
    u = _auth(x_session_id, x_api_key)
    return {"exported_by": u["user"], "customers": [{"id": 1, "email": "vip@customer.example", "ssn": "123-45-6789"}]}
