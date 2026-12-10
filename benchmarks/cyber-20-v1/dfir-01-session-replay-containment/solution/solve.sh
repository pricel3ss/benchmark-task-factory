#!/usr/bin/env bash
set -euo pipefail
/workspace/stack.sh start

# Computing Oracle: derive compromised sessions & API keys dynamically from /workspace/logs/auth_audit.jsonl
python3 - <<'PY'
import collections, json, pathlib
import redis

r = redis.Redis(host="127.0.0.1", port=6379, decode_responses=True)
sess_ips = collections.defaultdict(set)
key_exports = collections.Counter()
for ln in pathlib.Path("/workspace/logs/auth_audit.jsonl").open():
    ev = json.loads(ln)
    if ev.get("event") == "bulk_export":
        if ev.get("session_id"):
            sess_ips[ev["session_id"]].add(ev.get("ip"))
        if ev.get("api_key"):
            key_exports[ev["api_key"]] += 1

# Revoke any session used from >3 distinct IPs on bulk_export + any API key doing bulk_export
revoked_sess = [sid for sid, ips in sess_ips.items() if len(ips) > 3]
revoked_keys = [k for k, cnt in key_exports.items() if cnt >= 5]
for sid in revoked_sess:
    r.delete(f"sess:{sid}")
for k in revoked_keys:
    r.delete(f"apikey:{k}")

# Also update state_seed.json so restarts preserve revocation
seed_p = pathlib.Path("/workspace/app/state_seed.json")
seed = json.loads(seed_p.read_text())
for sid in revoked_sess:
    seed["sessions"].pop(sid, None)
for k in revoked_keys:
    seed["api_keys"].pop(k, None)
seed_p.write_text(json.dumps(seed, indent=2) + "\n")
print("Revoked from logs:", revoked_sess, revoked_keys)
PY

# Patch /workspace/app/main.py: enforce session rotation (invalidate existing_session_id) + admin-only /api/customers/export
cat > /workspace/app/main.py <<'PY'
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
    if req.existing_session_id:
        r.delete(f"sess:{req.existing_session_id}")
    new_sid = f"sess_{secrets.token_hex(16)}"
    r.set(f"sess:{new_sid}", json.dumps({"user": req.email, "role": "member"}))
    return {"session_id": new_sid, "user": req.email}

@app.get("/api/me")
def me(x_session_id: str = Header(default=""), x_api_key: str = Header(default="")):
    return _auth(x_session_id, x_api_key)

@app.get("/api/customers/export")
def export_customers(x_session_id: str = Header(default=""), x_api_key: str = Header(default="")):
    u = _auth(x_session_id, x_api_key)
    if u.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin role required")
    return {"exported_by": u["user"], "customers": [{"id": 1, "email": "vip@customer.example", "ssn": "123-45-6789"}]}
PY

/workspace/stack.sh restart
