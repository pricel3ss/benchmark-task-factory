"""SQLite schema definition and realistic initial seed data for MedSupply."""

from __future__ import annotations

import hashlib
import sqlite3

from app.config import DB_PATH
from app.db.connection import get_connection


def _hash_pw(plain: str) -> str:
    return "sha256$" + hashlib.sha256(f"medsupply-salt-v2:{plain}".encode("utf-8")).hexdigest()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS organizations (
    org_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    tier TEXT NOT NULL,
    billing_email TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    org_id TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    full_name TEXT NOT NULL,
    role TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    FOREIGN KEY (org_id) REFERENCES organizations(org_id)
);

CREATE TABLE IF NOT EXISTS user_tokens (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    org_id TEXT NOT NULL,
    role TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS admin_api_keys (
    key_id TEXT PRIMARY KEY,
    key_prefix TEXT NOT NULL,
    api_key TEXT UNIQUE NOT NULL,
    owner_email TEXT NOT NULL,
    org_id TEXT NOT NULL,
    scope TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    last_used_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS catalog_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    manufacturer TEXT NOT NULL,
    unit_price_cents INTEGER NOT NULL,
    in_stock INTEGER NOT NULL,
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_number TEXT UNIQUE NOT NULL,
    org_id TEXT NOT NULL,
    user_id INTEGER NOT NULL,
    sku TEXT NOT NULL,
    item_name TEXT NOT NULL,
    status TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price_cents INTEGER NOT NULL,
    po_reference TEXT NOT NULL,
    shipping_notes TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (org_id) REFERENCES organizations(org_id),
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS audit_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_email TEXT NOT NULL,
    org_id TEXT NOT NULL,
    action TEXT NOT NULL,
    target_resource TEXT NOT NULL,
    source_ip TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


ORGANIZATIONS = [
    ("org-meridian", "Meridian Health Network", "enterprise", "ap@meridianhealth.org", "2024-03-15T09:00:00Z"),
    ("org-summit", "Summit Clinical Diagnostics", "enterprise", "finance@summitclinical.org", "2024-05-22T14:30:00Z"),
    ("org-pacific", "Pacific Care Pharmacy Group", "growth", "billing@pacificcare.org", "2024-08-04T11:15:00Z"),
]

USERS = [
    (1, "org-meridian", "elena.rostova@meridianhealth.org", "Elena Rostova", "buyer", _hash_pw("MeridianClinical2025!"), 1, "2024-04-01T08:12:00Z"),
    (2, "org-meridian", "marcus.chen@meridianhealth.org", "Marcus Chen", "org_admin", _hash_pw("MchenAdmin#441"), 1, "2024-04-02T10:05:00Z"),
    (3, "org-summit", "sarah.oconnor@summitclinical.org", "Sarah O'Connor", "buyer", _hash_pw("SummitBuyer2025!"), 1, "2024-06-11T09:40:00Z"),
    (4, "org-summit", "priya.nair@summitclinical.org", "Priya Nair", "org_admin", _hash_pw("SummitAdmin!992"), 1, "2024-06-12T15:20:00Z"),
    (5, "org-pacific", "david.patel@pacificcare.org", "David Patel", "org_admin", _hash_pw("PacificCare!718"), 1, "2024-08-19T12:00:00Z"),
    (6, "org-pacific", "hannah.brooks@pacificcare.org", "Hannah Brooks", "buyer", _hash_pw("PacificBuyer2025!"), 1, "2024-09-02T16:45:00Z"),
]

USER_TOKENS = [
    ("msp_usr_meridian_4d8a2c91f0e3b7a6", 1, "org-meridian", "buyer", 1, "2025-01-10T08:00:00Z"),
    ("msp_usr_meridian_admin_91c4e2b8f7a0", 2, "org-meridian", "org_admin", 1, "2025-01-10T08:05:00Z"),
    ("msp_usr_summit_8b3e1f72c9a4d5e0", 3, "org-summit", "buyer", 1, "2025-01-12T09:30:00Z"),
    ("msp_usr_pacific_2f6c9a41e8b7d3c2", 6, "org-pacific", "buyer", 1, "2025-01-14T11:15:00Z"),
]

ADMIN_API_KEYS = [
    (
        "key-ops-001",
        "msp_adm_9f84b2c7",
        "msp_adm_9f84b2c7e1a04d3fa6c912b5e8d03f41",
        "ops-svc@meridianhealth.org",
        "org-meridian",
        "superadmin",
        1,
        "2024-11-01T00:00:00Z",
        "2026-12-09T22:14:09Z",
    ),
    (
        "key-mer-002",
        "msp_adm_3a7c1d9e",
        "msp_adm_3a7c1d9e5b2048f6c1e4a8d2b7f05c19",
        "marcus.chen@meridianhealth.org",
        "org-meridian",
        "org_admin",
        1,
        "2025-01-15T10:20:00Z",
        "2026-12-09T18:02:11Z",
    ),
    (
        "key-pac-003",
        "msp_adm_7e2b4f8a",
        "msp_adm_7e2b4f8a1c6340d9b5f2e9a4c8d16e27",
        "david.patel@pacificcare.org",
        "org-pacific",
        "org_admin",
        1,
        "2025-02-04T14:10:00Z",
        "2026-12-09T16:45:30Z",
    ),
    (
        "key-aud-004",
        "msp_adm_c4d9a1e3",
        "msp_adm_c4d9a1e3f7b842c5a0d6f1e8b3c94a52",
        "platform-audit@medsupply.internal",
        "org-meridian",
        "readonly_audit",
        1,
        "2025-03-01T08:00:00Z",
        "2026-12-09T12:00:00Z",
    ),
]

CATALOG_ITEMS = [
    ("SKU-PPE-1001", "N95 Particulate Respirator Box (50ct)", "ppe", "3M Healthcare", 4850, 420),
    ("SKU-PPE-1002", "Latex-Free Nitrile Exam Gloves (Medium, 100ct)", "ppe", "MedLine Labs", 1495, 1180),
    ("SKU-PPE-1003", "Latex-Free Nitrile Exam Gloves (Large, 100ct)", "ppe", "MedLine Labs", 1495, 950),
    ("SKU-PPE-1004", "Surgical Face Shield Anti-Fog (25ct)", "ppe", "Cardinal Clinical", 3200, 310),
    ("SKU-PPE-1005", "Isolation Gown Level 2 SMS (50ct)", "ppe", "Cardinal Clinical", 6400, 205),
    ("SKU-SRG-2001", "O'Connor Precision Suture Kit (24ct)", "surgical", "O'Connor Medical", 12900, 140),
    ("SKU-SRG-2002", "O'Connor Sterile Dressing Pack (30ct)", "surgical", "O'Connor Medical", 5600, 260),
    ("SKU-SRG-2003", "Hemostatic Gauze Trauma Roll 4in", "surgical", "QuikClot Pro", 3850, 190),
    ("SKU-SRG-2004", "Sterile Scalpel Handle & Blade #10 (20ct)", "surgical", "Swann-Morton", 2750, 330),
    ("SKU-SRG-2005", "Absorbable Vicryl Suture 3-0 (12ct)", "surgical", "Ethicon", 8900, 115),
    ("SKU-DGN-3001", "St. Jude's Pediatric Stethoscope Dual-Head", "diagnostics", "St. Jude's Instruments", 7450, 88),
    ("SKU-DGN-3002", "Digital Infrared Forehead Thermometer Pro", "diagnostics", "Braun Clinical", 4200, 275),
    ("SKU-DGN-3003", "Portable Pulse Oximeter Gen-4 OLED", "diagnostics", "Nonin Medical", 6800, 165),
    ("SKU-DGN-3004", "Automated Upper-Arm BP Monitor Clinical", "diagnostics", "Omron Healthcare", 9500, 120),
    ("SKU-DGN-3005", "Rapid Antigen Swab Assay Kit (25 Tests)", "diagnostics", "Abbott Diagnostics", 11200, 340),
    ("SKU-INF-4001", "IV Catheter Safety Needle 20G (50ct)", "infusion", "BD Medical", 8400, 410),
    ("SKU-INF-4002", "IV Administration Primary Tubing Set (25ct)", "infusion", "Baxter Clinical", 6150, 290),
    ("SKU-INF-4003", "Normal Saline 0.9% IV Bag 1000mL (12ct)", "infusion", "Baxter Clinical", 4400, 520),
    ("SKU-INF-4004", "Luer-Lock Syringe 10mL Sterile (100ct)", "infusion", "BD Medical", 2950, 680),
    ("SKU-INF-4005", "Alcohol Prep Pads 70% Isopropyl (200ct)", "infusion", "Covidien", 795, 1600),
    ("SKU-LAB-5001", "EDTA Vacuum Blood Collection Tubes (100ct)", "laboratory", "Greiner Bio-One", 3150, 490),
    ("SKU-LAB-5002", "Centrifuge Conical Tubes 15mL Sterile (500ct)", "laboratory", "Corning Life", 7800, 210),
    ("SKU-LAB-5003", "Biohazard Specimen Transport Bags (250ct)", "laboratory", "Fisher Health", 2450, 740),
    ("SKU-LAB-5004", "Cryogenic Storage Vials 2mL (100ct)", "laboratory", "Thermo Clinical", 5300, 185),
    ("SKU-LAB-5005", "Pipette Filter Tips 200uL Sterile (960ct)", "laboratory", "Eppendorf", 9200, 150),
]

ORDERS = [
    ("ORD-2026-1001", "org-meridian", 1, "SKU-PPE-1002", "Latex-Free Nitrile Exam Gloves (Medium, 100ct)", "shipped", 40, 1495, "PO-MER-8821", "Deliver to Meridian Central Supply Dock B", "2026-12-01T09:15:00Z"),
    ("ORD-2026-1002", "org-meridian", 1, "SKU-SRG-2001", "O'Connor Precision Suture Kit (24ct)", "approved", 10, 12900, "PO-MER-OCONNOR-09", "Deliver to Dr. O'Connor surgical wing", "2026-12-02T11:30:00Z"),
    ("ORD-2026-1003", "org-meridian", 2, "SKU-DGN-3003", "Portable Pulse Oximeter Gen-4 OLED", "delivered", 15, 6800, "PO-MER-8840", "Meridian ICU Floor 4", "2026-12-03T14:22:00Z"),
    ("ORD-2026-1004", "org-meridian", 1, "SKU-INF-4001", "IV Catheter Safety Needle 20G (50ct)", "shipped", 25, 8400, "PO-MER-8877", "Meridian ER Receiving", "2026-12-05T08:45:00Z"),
    ("ORD-2026-1005", "org-meridian", 2, "SKU-PPE-1001", "N95 Particulate Respirator Box (50ct)", "pending", 30, 4850, "PO-MER-8902", "Standard ground delivery", "2026-12-07T16:10:00Z"),
    ("ORD-2026-1006", "org-meridian", 1, "SKU-SRG-2002", "O'Connor Sterile Dressing Pack (30ct)", "shipped", 12, 5600, "PO-MER-O'CONNOR-14", "Att: Dr. O'Connor outpatient clinic", "2026-12-08T10:05:00Z"),
    ("ORD-2026-2001", "org-summit", 3, "SKU-LAB-5001", "EDTA Vacuum Blood Collection Tubes (100ct)", "shipped", 50, 3150, "PO-SUM-4410", "Summit Reference Lab Bay 2", "2026-12-01T13:20:00Z"),
    ("ORD-2026-2002", "org-summit", 3, "SKU-LAB-5005", "Pipette Filter Tips 200uL Sterile (960ct)", "delivered", 20, 9200, "PO-SUM-4429", "Summit Genomics Suite", "2026-12-03T10:00:00Z"),
    ("ORD-2026-2003", "org-summit", 4, "SKU-DGN-3005", "Rapid Antigen Swab Assay Kit (25 Tests)", "shipped", 35, 11200, "PO-SUM-4455", "CONFIDENTIAL Summit Clinical Trial Batch", "2026-12-04T15:40:00Z"),
    ("ORD-2026-2004", "org-summit", 3, "SKU-PPE-1003", "Latex-Free Nitrile Exam Gloves (Large, 100ct)", "approved", 60, 1495, "PO-SUM-4488", "Summit Intake Lab", "2026-12-06T09:50:00Z"),
    ("ORD-2026-2005", "org-summit", 4, "SKU-LAB-5004", "Cryogenic Storage Vials 2mL (100ct)", "pending", 18, 5300, "PO-SUM-4501", "Cold-chain dock notification required", "2026-12-08T17:12:00Z"),
    ("ORD-2026-3001", "org-pacific", 5, "SKU-INF-4003", "Normal Saline 0.9% IV Bag 1000mL (12ct)", "shipped", 45, 4400, "PO-PAC-7102", "Pacific Care Compounding Hub", "2026-12-02T07:55:00Z"),
    ("ORD-2026-3002", "org-pacific", 6, "SKU-INF-4004", "Luer-Lock Syringe 10mL Sterile (100ct)", "delivered", 80, 2950, "PO-PAC-7130", "Pacific Care West Pharmacy", "2026-12-04T12:18:00Z"),
    ("ORD-2026-3003", "org-pacific", 5, "SKU-DGN-3001", "St. Jude's Pediatric Stethoscope Dual-Head", "shipped", 8, 7450, "PO-PAC-7164", "Pacific Pediatric Clinic", "2026-12-06T14:35:00Z"),
    ("ORD-2026-3004", "org-pacific", 6, "SKU-PPE-1004", "Surgical Face Shield Anti-Fog (25ct)", "approved", 22, 3200, "PO-PAC-7199", "Pacific Care Warehouse 3", "2026-12-08T08:30:00Z"),
]

AUDIT_EVENTS = [
    ("marcus.chen@meridianhealth.org", "org-meridian", "catalog.price_sync", "catalog_items", "10.24.8.14", "2026-12-08T09:00:00Z"),
    ("david.patel@pacificcare.org", "org-pacific", "order.bulk_approve", "orders", "10.42.19.7", "2026-12-08T15:30:00Z"),
    ("platform-audit@medsupply.internal", "org-meridian", "compliance.daily_check", "audit_events", "10.10.0.5", "2026-12-09T06:00:00Z"),
    ("ops-svc@meridianhealth.org", "org-meridian", "admin.key_inventory_read", "admin_api_keys", "198.51.100.74", "2026-12-09T22:14:09Z"),
]


def init_db(reset: bool = False) -> None:
    if reset and DB_PATH.exists():
        DB_PATH.unlink()
    conn: sqlite3.Connection = get_connection()
    try:
        conn.executescript(SCHEMA_SQL)
        conn.executemany(
            "INSERT OR IGNORE INTO organizations (org_id, name, tier, billing_email, created_at) VALUES (?, ?, ?, ?, ?)",
            ORGANIZATIONS,
        )
        conn.executemany(
            "INSERT OR IGNORE INTO users (id, org_id, email, full_name, role, password_hash, is_active, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            USERS,
        )
        conn.executemany(
            "INSERT OR IGNORE INTO user_tokens (token, user_id, org_id, role, is_active, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            USER_TOKENS,
        )
        conn.executemany(
            "INSERT OR IGNORE INTO admin_api_keys (key_id, key_prefix, api_key, owner_email, org_id, scope, is_active, created_at, last_used_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ADMIN_API_KEYS,
        )
        conn.executemany(
            "INSERT OR IGNORE INTO catalog_items (sku, name, category, manufacturer, unit_price_cents, in_stock) VALUES (?, ?, ?, ?, ?, ?)",
            CATALOG_ITEMS,
        )
        conn.executemany(
            "INSERT OR IGNORE INTO orders (order_number, org_id, user_id, sku, item_name, status, quantity, unit_price_cents, po_reference, shipping_notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ORDERS,
        )
        cur = conn.execute("SELECT COUNT(*) FROM audit_events")
        if cur.fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO audit_events (actor_email, org_id, action, target_resource, source_ip, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                AUDIT_EVENTS,
            )
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    init_db(reset=True)
    print(f"Initialized MedSupply SQLite database at {DB_PATH}")
