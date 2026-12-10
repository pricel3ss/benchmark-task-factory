#!/usr/bin/env python3
"""Initialize zapi.db and hai.db with realistic bcrypt-hashed credentials and untouched rows."""
import os
import sqlite3
from pathlib import Path
import bcrypt

DATA = Path("/workspace/data")
DATA.mkdir(parents=True, exist_ok=True)


def h(pw: str) -> str:
    return bcrypt.hashpw(pw.encode("utf-8"), bcrypt.gensalt(rounds=6)).decode("utf-8")


# --- 1. zapi.db ---
zapi_db = DATA / "zapi.db"
if zapi_db.exists():
    zapi_db.unlink()
conn = sqlite3.connect(zapi_db)
cur = conn.cursor()
cur.executescript("""
CREATE TABLE apikeys (
    apikey TEXT PRIMARY KEY,
    secret_hash TEXT NOT NULL,
    owner TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE integrations (
    service TEXT PRIMARY KEY,
    client_id TEXT NOT NULL,
    client_secret TEXT NOT NULL,
    base_url TEXT NOT NULL,
    organization_id TEXT NOT NULL
);
CREATE TABLE patients (
    patient_id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    active_meds TEXT NOT NULL
);
""")

cur.executemany(
    "INSERT INTO apikeys (apikey, secret_hash, owner, active) VALUES (?, ?, ?, ?)",
    [
        ("hai_rev_2025_leaked", h("OldRevSecret!2025LeakedPass"), "healthspan-ai", 1),
        ("partner_analytics_prod", h("PartnerAnalyticsKeepIntact!99"), "analytics-partner", 1),
    ],
)
cur.executemany(
    "INSERT INTO integrations (service, client_id, client_secret, base_url, organization_id) VALUES (?, ?, ?, ?, ?)",
    [
        ("healthspan-ai", "hai_fwd_2025_leaked", "OldFwdSecret!2025LeakedPass", "http://127.0.0.1:8002", "org-100"),
        ("gogomeds", "gogo_prod_old_2025", "OldGogoSecret!2025LeakedPass", "http://127.0.0.1:8003", "org-100"),
        ("gogomeds_staging", "gogo_stg_qa_01", "StagingGogoKeepIntact!88", "http://127.0.0.1:8003", "org-stg"),
        ("stripe_billing", "sk_live_sim_billing_01", "StripeBillingKeepIntact!77", "https://billing.internal.example", "org-100"),
    ],
)
cur.executemany(
    "INSERT INTO patients (patient_id, display_name, active_meds) VALUES (?, ?, ?)",
    [
        ("pat-101", "Patient Alpha", "metformin-500mg"),
        ("pat-102", "Patient Beta", "rapamycin-2mg"),
    ],
)
conn.commit()
conn.close()

# --- 2. hai.db ---
hai_db = DATA / "hai.db"
if hai_db.exists():
    hai_db.unlink()
conn2 = sqlite3.connect(hai_db)
cur2 = conn2.cursor()
cur2.executescript("""
CREATE TABLE llm_api_keys (
    apikey TEXT PRIMARY KEY,
    secret_hash TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE messages (
    message_id TEXT PRIMARY KEY,
    patient_id TEXT NOT NULL,
    content TEXT NOT NULL,
    status TEXT NOT NULL
);
""")
cur2.execute(
    "INSERT INTO llm_api_keys (apikey, secret_hash, active) VALUES (?, ?, ?)",
    ("hai_fwd_2025_leaked", h("OldFwdSecret!2025LeakedPass"), 1),
)
conn2.commit()
conn2.close()
print("Initialized zapi.db and hai.db successfully.")
