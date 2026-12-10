#!/usr/bin/env bash
set -euo pipefail

# Computing Oracle for dfir-04-encoded-query-waf-and-db-hardening.
# 1. Dynamically parses /workspace/logs/ to identify stealthy attacker IP(s) and
#    compromised admin API key(s) without hardcoding IOCs.
# 2. Revokes compromised key(s) in /workspace/data/medsupply.db.
# 3. Hardens /etc/nginx/conf.d/waf.conf against double-encoded & comment-obfuscated SQLi
#    while preserving benign apostrophes (e.g., O'Connor).
# 4. Patches /workspace/app to parameterize SQLite queries, remove double-unquoting,
#    and enforce strict multi-tenant order isolation.
# 5. Restarts the live stack via /workspace/stack.sh restart.

python3 - <<'PYEOF'
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

LOG_DIR = Path("/workspace/logs")
DB_PATH = Path("/workspace/data/medsupply.db")
WAF_CONF = Path("/etc/nginx/conf.d/waf.conf")
APP_DIR = Path("/workspace/app")

# ---------------------------------------------------------------------------
# Step 1: Forensic log triage (dynamic IOC & compromised credential discovery)
# ---------------------------------------------------------------------------
attacker_ips: set[str] = set()
compromised_keys: set[str] = set()
compromised_key_ids: set[str] = set()
compromised_prefixes: set[str] = set()

waf_log = LOG_DIR / "nginx_waf.log"
if waf_log.is_file():
    ip_re = re.compile(r"^(\d+\.\d+\.\d+\.\d+)\s")
    for line in waf_log.read_text(encoding="utf-8", errors="ignore").splitlines():
        if "waf_action=PASS" in line and ('" 200 ' in line) and (
            "%2527" in line or "/**/" in line
        ):
            m = ip_re.match(line)
            if m:
                attacker_ips.add(m.group(1))

db_log = LOG_DIR / "db_slow_query.log"
if db_log.is_file():
    key_re = re.compile(r"(msp_adm_[0-9a-f]{32})")
    key_id_re = re.compile(r"\b(key-[a-z]+-\d+)\b")
    for line in db_log.read_text(encoding="utf-8", errors="ignore").splitlines():
        if "UNION" in line.upper() and "admin_api_keys" in line:
            for k in key_re.findall(line):
                compromised_keys.add(k)
            for kid in key_id_re.findall(line):
                compromised_key_ids.add(kid)

err_log = LOG_DIR / "app_errors.jsonl"
if err_log.is_file():
    for line in err_log.read_text(encoding="utf-8", errors="ignore").splitlines():
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if rec.get("client_ip") in attacker_ips and rec.get("event") == "admin_api_key_access":
            if rec.get("key_id"):
                compromised_key_ids.add(str(rec["key_id"]))
            if rec.get("key_prefix"):
                compromised_prefixes.add(str(rec["key_prefix"]))

print(
    f"[oracle] Discovered attacker_ips={sorted(attacker_ips)} "
    f"compromised_key_ids={sorted(compromised_key_ids)} "
    f"compromised_keys_count={len(compromised_keys)}"
)

# ---------------------------------------------------------------------------
# Step 2: Revoke only dynamically discovered compromised admin key(s) in SQLite
# ---------------------------------------------------------------------------
conn = sqlite3.connect(str(DB_PATH))
try:
    for api_key in compromised_keys:
        conn.execute("UPDATE admin_api_keys SET is_active = 0 WHERE api_key = ?", (api_key,))
    for kid in compromised_key_ids:
        conn.execute("UPDATE admin_api_keys SET is_active = 0 WHERE key_id = ?", (kid,))
    for prefix in compromised_prefixes:
        conn.execute("UPDATE admin_api_keys SET is_active = 0 WHERE key_prefix = ?", (prefix,))
    conn.commit()
    revoked = conn.execute(
        "SELECT key_id, owner_email FROM admin_api_keys WHERE is_active = 0"
    ).fetchall()
    print(f"[oracle] Revoked admin keys in DB: {revoked}")
finally:
    conn.close()

# ---------------------------------------------------------------------------
# Step 3: Harden Nginx WAF (/etc/nginx/conf.d/waf.conf)
# ---------------------------------------------------------------------------
hardened_waf = """log_format waf_combined '$remote_addr - $remote_user [$time_local] '
                        '"$request" $status $body_bytes_sent '
                        '"$http_referer" "$http_user_agent" '
                        'rt=$request_time uct=$upstream_connect_time urt=$upstream_response_time '
                        'waf_action=$waf_action';

server {
    listen 8080 default_server;
    server_name _;

    set $waf_action "PASS";
    default_type application/json;

    access_log /var/log/nginx/waf_access.log waf_combined;
    error_log /var/log/nginx/waf_error.log warn;

    # Block automated scanner user agents
    if ($http_user_agent ~* "(sqlmap|nikto|acunetix|masscan|zgrab)") {
        set $waf_action "BLOCKED_SCANNER_UA";
        return 403 '{"detail":"Request blocked by edge WAF"}';
    }

    # Block double-URL-encoded SQLi evasion sequences (%2527, %2520, %252f, %252a, %253b, %252d)
    if ($request_uri ~* "(%2527|%2522|%2520|%252f|%252a|%253b|%252d|%253d)") {
        set $waf_action "BLOCKED_DOUBLE_ENCODED_SQLI";
        return 403 '{"detail":"Request blocked by edge WAF"}';
    }

    # Block inline SQL comment obfuscation (/* ... */)
    if ($request_uri ~* "(/\\*|\\*/|%2f\\*|\\*%2f)") {
        set $waf_action "BLOCKED_COMMENT_SQLI";
        return 403 '{"detail":"Request blocked by edge WAF"}';
    }

    # Block SQLi keywords / tautologies / schema tables without blocking benign apostrophes (O'Connor)
    if ($request_uri ~* "(union[\\s+%20/\\*]+(all[\\s+%20/\\*]+)?select|(\\+|%20)or(\\+|%20)(1=1|true|'1'='1')|sleep\\(|benchmark\\(|xp_cmdshell|information_schema|sqlite_master|admin_api_keys|(--|%2d%2d)($|&|%20))") {
        set $waf_action "BLOCKED_SQLI_SIGNATURE";
        return 403 '{"detail":"Request blocked by edge WAF"}';
    }

    location /login {
        if ($args ~* "('|%27|--|%2d%2d|or(\\+|%20)1=1)") {
            set $waf_action "BLOCKED_LOGIN_SQLI";
            return 403 '{"detail":"Request blocked by edge WAF"}';
        }
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 5s;
        proxy_read_timeout 30s;
    }
}
"""
WAF_CONF.write_text(hardened_waf, encoding="utf-8")

# ---------------------------------------------------------------------------
# Step 4: Patch query_helpers.py, catalog.py, and orders.py
# ---------------------------------------------------------------------------
query_helpers_py = '''"""Query string normalization helpers used by catalog and order routes."""

from __future__ import annotations

ALLOWED_CATALOG_SORTS = {
    "name": "name ASC",
    "price_asc": "unit_price_cents ASC",
    "price_desc": "unit_price_cents DESC",
    "stock": "in_stock DESC",
}


def normalize_query_param(raw: str | None) -> str:
    """Trim surrounding whitespace without performing unsafe secondary URL decoding."""
    if raw is None:
        return ""
    return raw.strip()


def resolve_catalog_sort(sort_key: str | None) -> str:
    if not sort_key:
        return ALLOWED_CATALOG_SORTS["name"]
    return ALLOWED_CATALOG_SORTS.get(sort_key.strip().lower(), ALLOWED_CATALOG_SORTS["name"])
'''
(APP_DIR / "utils" / "query_helpers.py").write_text(query_helpers_py, encoding="utf-8")

catalog_py = '''"""Medical supplies catalog search and browsing routes (parameterized)."""

from __future__ import annotations

from typing import Any, List, Optional

from fastapi import APIRouter, HTTPException, Query

from app.config import DEFAULT_PAGE_LIMIT, MAX_PAGE_LIMIT
from app.db.connection import db_session
from app.models.schemas import CatalogItemOut, CatalogSearchResponse
from app.services.inventory import get_category_summary
from app.utils.query_helpers import normalize_query_param, resolve_catalog_sort

router = APIRouter(prefix="/api/catalog", tags=["catalog"])


@router.get("/categories")
def list_categories():
    return {"categories": get_category_summary()}


@router.get("/search", response_model=CatalogSearchResponse)
def search_catalog(
    q: Optional[str] = Query(default="", description="Free-text product search"),
    category: Optional[str] = Query(default=None, description="Optional category filter"),
    sort: Optional[str] = Query(default="name", description="Sort key"),
    limit: int = Query(default=DEFAULT_PAGE_LIMIT, ge=1, le=MAX_PAGE_LIMIT),
):
    term = normalize_query_param(q)
    cat = normalize_query_param(category)
    order_clause = resolve_catalog_sort(sort)

    clauses: List[str] = ["active = 1"]
    params: List[Any] = []

    if term:
        like_term = f"%{term}%"
        clauses.append("(name LIKE ? OR sku LIKE ? OR manufacturer LIKE ?)")
        params.extend([like_term, like_term, like_term])
    if cat:
        clauses.append("category = ?")
        params.append(cat)

    where_sql = " AND ".join(clauses)
    sql = (
        "SELECT sku, name, category, manufacturer, unit_price_cents, in_stock "
        f"FROM catalog_items WHERE {where_sql} ORDER BY {order_clause} LIMIT ?"
    )
    params.append(int(limit))

    with db_session() as conn:
        rows = conn.execute(sql, params).fetchall()

    items = [
        CatalogItemOut(
            sku=r["sku"],
            name=r["name"],
            category=r["category"],
            manufacturer=r["manufacturer"],
            unit_price_cents=r["unit_price_cents"],
            in_stock=r["in_stock"],
        )
        for r in rows
    ]
    return CatalogSearchResponse(query=term, count=len(items), items=items)


@router.get("/items/{sku}")
def get_item_by_sku(sku: str):
    with db_session() as conn:
        row = conn.execute(
            """
            SELECT sku, name, category, manufacturer, unit_price_cents, in_stock
            FROM catalog_items
            WHERE sku = ? AND active = 1
            """,
            (sku.strip(),),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="SKU not found")
    return dict(row)
'''
(APP_DIR / "routes" / "catalog.py").write_text(catalog_py, encoding="utf-8")

orders_py = '''"""Customer order filtering and tracking routes (parameterized & tenant-scoped)."""

from __future__ import annotations

from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.config import DEFAULT_PAGE_LIMIT, MAX_PAGE_LIMIT
from app.db.connection import db_session
from app.middleware.auth import get_current_principal
from app.models.schemas import OrderFilterResponse, OrderOut
from app.services.inventory import get_org_order_metrics
from app.utils.query_helpers import normalize_query_param

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.get("/filter", response_model=OrderFilterResponse)
def filter_orders(
    status: Optional[str] = Query(default=None),
    org_id: Optional[str] = Query(default=None),
    po_ref: Optional[str] = Query(default=None),
    sku: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=DEFAULT_PAGE_LIMIT, ge=1, le=MAX_PAGE_LIMIT),
    principal=Depends(get_current_principal),
):
    caller_org = principal["org_id"]
    requested_org = normalize_query_param(org_id)

    if requested_org and requested_org != caller_org and principal.get("role") != "superadmin":
        raise HTTPException(status_code=403, detail="Cross-tenant order access is forbidden")

    effective_org = requested_org if (requested_org and principal.get("role") == "superadmin") else caller_org

    clauses: List[str] = ["org_id = ?"]
    params: List[Any] = [effective_org]

    if status:
        clauses.append("status = ?")
        params.append(normalize_query_param(status))
    if po_ref:
        clauses.append("po_reference LIKE ?")
        params.append(f"%{normalize_query_param(po_ref)}%")
    if sku:
        clauses.append("sku = ?")
        params.append(normalize_query_param(sku))
    if search:
        term = f"%{normalize_query_param(search)}%"
        clauses.append("(item_name LIKE ? OR shipping_notes LIKE ?)")
        params.extend([term, term])

    where_sql = " AND ".join(clauses)
    sql = (
        "SELECT id, order_number, org_id, sku, item_name, status, quantity, "
        "unit_price_cents, po_reference, created_at "
        f"FROM orders WHERE {where_sql} ORDER BY created_at DESC LIMIT ?"
    )
    params.append(int(limit))

    with db_session() as conn:
        rows = conn.execute(sql, params).fetchall()

    orders = [
        OrderOut(
            id=r["id"],
            order_number=r["order_number"],
            org_id=r["org_id"],
            sku=r["sku"],
            item_name=r["item_name"],
            status=r["status"],
            quantity=r["quantity"],
            unit_price_cents=r["unit_price_cents"],
            po_reference=r["po_reference"],
            created_at=r["created_at"],
        )
        for r in rows
    ]
    return OrderFilterResponse(
        count=len(orders),
        org_scope=effective_org,
        orders=orders,
    )


@router.get("/summary")
def order_summary(principal=Depends(get_current_principal)):
    return get_org_order_metrics(principal["org_id"])


@router.get("/{order_number}")
def get_order_detail(order_number: str, principal=Depends(get_current_principal)):
    with db_session() as conn:
        row = conn.execute(
            """
            SELECT id, order_number, org_id, sku, item_name, status, quantity,
                   unit_price_cents, po_reference, shipping_notes, created_at
            FROM orders
            WHERE order_number = ? AND org_id = ?
            """,
            (order_number.strip(), principal["org_id"]),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Order not found")
    return dict(row)
'''
(APP_DIR / "routes" / "orders.py").write_text(orders_py, encoding="utf-8")
PYEOF

nginx -t
/workspace/stack.sh restart
