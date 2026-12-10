import hashlib, hmac, json, pathlib, sqlite3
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
    if not cfg or not cfg.get("active", True):
        raise HTTPException(status_code=403, detail="Unknown or inactive partner")
    raw = await request.body()
    # Flaws: (1) accepts unsigned when x_webhook_signature empty; (2) no timestamp freshness check; (3) no event_id replay deduplication!
    if x_webhook_signature:
        expected = hmac.new(cfg["secret"].encode(), f"{x_webhook_timestamp}.".encode() + raw, hashlib.sha256).hexdigest()
        if expected != x_webhook_signature:
            raise HTTPException(status_code=401, detail="Invalid signature")
    payload = json.loads(raw.decode())
    merch = payload["merchant"]
    amt = int(payload["amount_cents"])
    c = get_conn()
    c.execute("INSERT OR IGNORE INTO balances (merchant, balance_cents) VALUES (?, 0)", (merch,))
    c.execute("UPDATE balances SET balance_cents = balance_cents + ? WHERE merchant = ?", (amt, merch))
    c.commit()
    bal = c.execute("SELECT balance_cents FROM balances WHERE merchant = ?", (merch,)).fetchone()["balance_cents"]
    c.close()
    return {"status": "credited", "balance_cents": bal}
