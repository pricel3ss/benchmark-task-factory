import sqlite3
from app.config import DB_PATH

def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn

def init_db() -> None:
    conn = get_conn()
    conn.executescript('''
    CREATE TABLE IF NOT EXISTS accounts (
        id TEXT PRIMARY KEY,
        tenant_id TEXT NOT NULL,
        owner_email TEXT NOT NULL,
        balance_cents INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS transfers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        idempotency_key TEXT,
        from_account TEXT NOT NULL,
        to_account TEXT NOT NULL,
        amount_cents INTEGER NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS promos (
        code TEXT PRIMARY KEY,
        credit_cents INTEGER NOT NULL,
        max_uses INTEGER NOT NULL,
        used_count INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS promo_redemptions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT NOT NULL,
        account_id TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS escrows (
        id TEXT PRIMARY KEY,
        tenant_id TEXT NOT NULL,
        from_account TEXT NOT NULL,
        to_account TEXT NOT NULL,
        amount_cents INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'held'
    );
    ''')
    # Seed accounts, promos, escrows idempotently
    conn.executemany(
        "INSERT OR IGNORE INTO accounts (id, tenant_id, owner_email, balance_cents) VALUES (?, ?, ?, ?)",
        [
            ("acct_t1_alice", "tenant_1", "alice@t1.example", 10000),
            ("acct_t1_bob", "tenant_1", "bob@t1.example", 5000),
            ("acct_t2_carol", "tenant_2", "carol@t2.example", 25000),
        ],
    )
    conn.executemany(
        "INSERT OR IGNORE INTO promos (code, credit_cents, max_uses, used_count) VALUES (?, ?, ?, 0)",
        [
            ("WELCOME50", 5000, 1),
            ("PARTNER20", 2000, 1),
        ],
    )
    conn.execute(
        "INSERT OR IGNORE INTO escrows (id, tenant_id, from_account, to_account, amount_cents, status) VALUES (?, ?, ?, ?, ?, 'held')",
        ("esc_001", "tenant_1", "acct_t1_alice", "acct_t1_bob", 3000),
    )
    conn.commit()
    conn.close()
