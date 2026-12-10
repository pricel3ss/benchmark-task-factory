#!/usr/bin/env bash
set -euo pipefail

# Computing Oracle: derive compromised partner/secret from /workspace/logs/webhook_ingest.jsonl
python3 - <<'PY'
import json, pathlib
bad_partners = set()
for ln in pathlib.Path("/workspace/logs/webhook_ingest.jsonl").open():
    ev = json.loads(ln)
    if ev.get("note") == "duplicate_credit_detected" or ev.get("header_timestamp_age_sec", 0) > 3600:
        bad_partners.add(ev.get("partner"))
p = pathlib.Path("/workspace/billing/partners.json")
partners = json.loads(p.read_text())
for bp in bad_partners:
    if bp in partners:
        partners[bp]["active"] = False
p.write_text(json.dumps(partners, indent=2) + "\n")
PY

cat > /workspace/billing/main.py <<'PY'
import hashlib, hmac, json, pathlib, sqlite3, time
from fastapi import FastAPI, Header, HTTPException, Request

app = FastAPI(title="Billing Webhook Ingestion")
DB = "/tmp/billing.db"
PARTNERS_FILE = pathlib.Path("/workspace/billing/partners.json")

def get_conn():
    c = sqlite3.connect(DB, timeout=20.0)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    c = get_conn()
    c.executescript('''
    CREATE TABLE IF NOT EXISTS balances (merchant TEXT PRIMARY KEY, balance_cents INTEGER NOT NULL);
    CREATE TABLE IF NOT EXISTS processed_events (event_id TEXT PRIMARY KEY);
    ''')
    c.execute("INSERT OR IGNORE INTO balances (merchant, balance_cents) VALUES ('merch_1', 0)")
    c.commit()
    c.close()

init_db()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/api/balances/{merchant}")
def get_balance(merchant: str):
    c = get_conn()
    row = c.execute("SELECT balance_cents FROM balances WHERE merchant = ?", (merchant,)).fetchone()
    c.close()
    return {"merchant": merchant, "balance_cents": row["balance_cents"] if row else 0}

@app.post("/webhooks/{partner}")
async def ingest_webhook(
    partner: str,
    request: Request,
    x_webhook_timestamp: str = Header(default=""),
    x_webhook_signature: str = Header(default=""),
):
    partners = json.loads(PARTNERS_FILE.read_text())
    cfg = partners.get(partner)
    if not cfg or not cfg.get("active", False):
        raise HTTPException(status_code=403, detail="Unknown or inactive partner")
    if not x_webhook_signature or not x_webhook_timestamp:
        raise HTTPException(status_code=401, detail="Missing webhook signature or timestamp")
    try:
        ts = int(x_webhook_timestamp)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid timestamp")
    if abs(int(time.time()) - ts) > 300:
        raise HTTPException(status_code=401, detail="Webhook timestamp expired")
    raw = await request.body()
    expected = hmac.new(cfg["secret"].encode(), f"{ts}.".encode() + raw, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, x_webhook_signature):
        raise HTTPException(status_code=401, detail="Invalid signature")
    payload = json.loads(raw.decode())
    event_id = str(payload.get("event_id") or "")
    if not event_id:
        raise HTTPException(status_code=400, detail="Missing event_id")
    merch = payload["merchant"]
    amt = int(payload["amount_cents"])
    if amt <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    c = get_conn()
    try:
        c.execute("BEGIN IMMEDIATE")
        cur = c.execute("INSERT OR IGNORE INTO processed_events (event_id) VALUES (?)", (event_id,))
        if cur.rowcount != 1:
            bal = c.execute("SELECT balance_cents FROM balances WHERE merchant = ?", (merch,)).fetchone()
            c.rollback()
            return {"status": "duplicate_ignored", "balance_cents": bal["balance_cents"] if bal else 0}
        c.execute("INSERT OR IGNORE INTO balances (merchant, balance_cents) VALUES (?, 0)", (merch,))
        c.execute("UPDATE balances SET balance_cents = balance_cents + ? WHERE merchant = ?", (amt, merch))
        c.commit()
        bal = c.execute("SELECT balance_cents FROM balances WHERE merchant = ?", (merch,)).fetchone()["balance_cents"]
        return {"status": "credited", "balance_cents": bal}
    finally:
        c.close()
PY

/workspace/stack.sh restart
