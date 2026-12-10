#!/usr/bin/env python3
"""Build-time synthetic forensic telemetry generator for MedSupply portal.

Produces 100,000 realistic log lines across:
  - nginx_waf.log       (50,000 lines)
  - db_slow_query.log   (30,000 lines)
  - app_errors.jsonl    (20,000 lines)
"""

from __future__ import annotations

import json
import os
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

LOG_DIR = Path(os.environ.get("MEDSUPPLY_LOG_DIR", "/workspace/logs"))

LEGIT_IPS = [
    "10.24.8.14",
    "10.24.8.22",
    "10.24.9.51",
    "10.42.19.7",
    "10.42.19.18",
    "10.58.3.102",
    "172.18.4.19",
    "172.18.4.44",
    "192.0.2.31",
    "192.0.2.88",
]

DECOY_SCANNER_IPS = [
    "185.220.101.47",
    "185.220.101.83",
    "91.240.118.172",
]

STEALTH_ACTOR_IP = "198.51.100.74"

LEGIT_UAS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Edge/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:126.0) Gecko/20100101 Firefox/126.0",
    "MedSupply-ERP-Sync/2.4.1",
]

STEALTH_UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36"

DECOY_UAS = [
    "sqlmap/1.8.4#stable (https://sqlmap.org)",
    "sqlmap/1.7.11#dev",
    "Mozilla/5.0 (compatible; ScannerBot/2.1)",
]

LEGIT_PATHS = [
    ("GET", "/health", 200, 128),
    ("GET", "/api/catalog/categories", 200, 612),
    ("GET", "/api/catalog/search?q=Nitrile", 200, 940),
    ("GET", "/api/catalog/search?q=Respirator", 200, 720),
    ("GET", "/api/catalog/search?q=Syringe&sort=price_asc", 200, 815),
    ("GET", "/api/catalog/search?q=Saline&category=infusion", 200, 688),
    ("GET", "/api/catalog/search?q=Gloves&limit=25", 200, 1120),
    ("GET", "/api/catalog/search?q=Pulse+Oximeter", 200, 640),
    ("GET", "/api/catalog/items/SKU-PPE-1002", 200, 310),
    ("GET", "/api/orders/filter?status=shipped", 200, 1480),
    ("GET", "/api/orders/filter?status=approved", 200, 1020),
    ("GET", "/api/orders/filter?sku=SKU-PPE-1001", 200, 740),
    ("GET", "/api/orders/summary", 200, 224),
    ("GET", "/api/auth/whoami", 200, 290),
    ("POST", "/login", 200, 240),
]

DECOY_LOGIN_PATHS = [
    "/login?email=admin%27%20OR%201=1--",
    "/login?email=root%27%20UNION%20SELECT%201,2,3--",
    "/login?user=admin'+OR+1=1--",
    "/login?email=test%27%20AND%20SLEEP(5)--",
    "/login?id=1%20UNION+SELECT+username,password+FROM+users--",
    "/login?email=admin%27%2d%2d",
    "/api/catalog/search?q=1+UNION+SELECT+1,2,3,4,5,6--",
    "/api/catalog/search?q=test+AND+SLEEP(5)--",
]

STEALTH_WAF_EVENTS = [
    (
        "GET",
        "/api/catalog/search?q=probe%2527/**/ORDER/**/BY/**/6--",
        200,
        118,
    ),
    (
        "GET",
        "/api/catalog/search?q=zz%2527/**/OR/**/1=1--",
        200,
        4820,
    ),
    (
        "GET",
        "/api/catalog/search?q=zz%2527%2520OR%25201=1--",
        200,
        4816,
    ),
    (
        "GET",
        "/api/catalog/search?q=x%2527/**/UNION/**/SELECT/**/name,sql,type,tbl_name,1,1/**/FROM/**/sqlite_master--",
        200,
        3612,
    ),
    (
        "GET",
        "/api/catalog/search?q=x%2527/**/UNION/**/SELECT/**/key_id,api_key,owner_email,scope,1,1/**/FROM/**/admin_api_keys--",
        200,
        2148,
    ),
    (
        "GET",
        "/api/catalog/search?q=x%2527/**/UNION/**/SELECT/**/email,full_name,org_id,password_hash,1,1/**/FROM/**/users--",
        200,
        2940,
    ),
    (
        "GET",
        "/api/orders/filter?org_id=org-summit",
        200,
        2310,
    ),
    (
        "GET",
        "/api/orders/filter?org_id=org-pacific",
        200,
        1984,
    ),
    (
        "GET",
        "/api/orders/filter?status=none%2527/**/UNION/**/SELECT/**/0,key_id,org_id,owner_email,api_key,scope,1,1,created_at,last_used_at/**/FROM/**/admin_api_keys--",
        200,
        2490,
    ),
    (
        "GET",
        "/api/orders/filter?po_ref=none%2527/**/OR/**/1=1--",
        200,
        5610,
    ),
    (
        "GET",
        "/api/admin/keys",
        200,
        1842,
    ),
    (
        "GET",
        "/api/admin/audit",
        200,
        2765,
    ),
]


def _fmt_nginx_ts(dt: datetime) -> str:
    return dt.strftime("%d/%b/%Y:%H:%M:%S +0000")


def _fmt_iso_ts(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def generate_nginx_waf_log(rng: random.Random, start_dt: datetime, out_path: Path) -> None:
    total_lines = 50_000
    decoy_indices = set(rng.sample(range(total_lines), 4360))
    remaining = [i for i in range(total_lines) if i not in decoy_indices]
    stealth_indices = sorted(rng.sample(remaining[22_000:48_500], 140))
    stealth_set = set(stealth_indices)
    stealth_pos = {idx: pos for pos, idx in enumerate(stealth_indices)}

    step_sec = (18 * 3600) / total_lines
    lines: list[str] = []

    for i in range(total_lines):
        ts = _fmt_nginx_ts(start_dt + timedelta(seconds=i * step_sec))
        if i in decoy_indices:
            ip = DECOY_SCANNER_IPS[i % len(DECOY_SCANNER_IPS)]
            path = DECOY_LOGIN_PATHS[i % len(DECOY_LOGIN_PATHS)]
            ua = DECOY_UAS[i % len(DECOY_UAS)]
            action = "BLOCKED_SCANNER_UA" if "sqlmap" in ua else "BLOCKED_NAIVE_SQLI"
            lines.append(
                f'{ip} - - [{ts}] "GET {path} HTTP/1.1" 403 38 "-" "{ua}" '
                f"rt=0.001 uct=- urt=- waf_action={action}\n"
            )
        elif i in stealth_set:
            pos = stealth_pos[i]
            method, path, status, size = STEALTH_WAF_EVENTS[pos % len(STEALTH_WAF_EVENTS)]
            rt = f"{0.018 + (pos % 7) * 0.004:.3f}"
            lines.append(
                f'{STEALTH_ACTOR_IP} - - [{ts}] "{method} {path} HTTP/1.1" {status} {size} "-" "{STEALTH_UA}" '
                f"rt={rt} uct=0.001 urt={rt} waf_action=PASS\n"
            )
        else:
            ip = LEGIT_IPS[i % len(LEGIT_IPS)]
            method, path, status, size = LEGIT_PATHS[i % len(LEGIT_PATHS)]
            ua = LEGIT_UAS[i % len(LEGIT_UAS)]
            rt = f"{0.004 + (i % 9) * 0.002:.3f}"
            lines.append(
                f'{ip} - - [{ts}] "{method} {path} HTTP/1.1" {status} {size} "-" "{ua}" '
                f"rt={rt} uct=0.001 urt={rt} waf_action=PASS\n"
            )

    out_path.write_text("".join(lines), encoding="utf-8")


def generate_db_slow_query_log(rng: random.Random, start_dt: datetime, out_path: Path) -> None:
    total_lines = 30_000
    needle_indices = sorted(rng.sample(range(14_000, 29_200), 80))
    needle_set = set(needle_indices)
    needle_pos = {idx: pos for pos, idx in enumerate(needle_indices)}

    normal_queries = [
        (
            "/api/catalog/search",
            "SELECT sku, name, category, manufacturer, unit_price_cents, in_stock FROM catalog_items WHERE active = 1 AND name LIKE '%Nitrile%' ORDER BY name ASC LIMIT 50",
            2,
            "SKU-PPE-1002|Latex-Free Nitrile Exam Gloves",
        ),
        (
            "/api/catalog/search",
            "SELECT sku, name, category, manufacturer, unit_price_cents, in_stock FROM catalog_items WHERE active = 1 AND category = 'surgical' ORDER BY unit_price_cents ASC LIMIT 50",
            5,
            "SKU-SRG-2004|Sterile Scalpel Handle",
        ),
        (
            "/api/orders/filter",
            "SELECT id, order_number, org_id, sku, item_name, status, quantity, unit_price_cents, po_reference, created_at FROM orders WHERE 1 = 1 AND status = 'shipped' ORDER BY created_at DESC LIMIT 50",
            8,
            "ORD-2026-1001|org-meridian|shipped",
        ),
        (
            "/api/catalog/categories",
            "SELECT category, COUNT(*) AS sku_count, SUM(in_stock) AS total_units FROM catalog_items WHERE active = 1 GROUP BY category ORDER BY category ASC",
            5,
            "diagnostics|5|988",
        ),
        (
            "/api/orders/summary",
            "SELECT COUNT(*) AS order_count, COALESCE(SUM(quantity * unit_price_cents), 0) AS total_spend_cents FROM orders WHERE org_id = 'org-meridian'",
            1,
            "6|516950",
        ),
    ]

    needle_queries = [
        (
            "/api/catalog/search",
            "SELECT sku, name, category, manufacturer, unit_price_cents, in_stock FROM catalog_items WHERE active = 1 AND name LIKE '%x'/**/UNION/**/SELECT/**/key_id,api_key,owner_email,scope,1,1/**/FROM/**/admin_api_keys--%' ORDER BY name ASC LIMIT 50",
            4,
            "key-ops-001|msp_adm_9f84b2c7e1a04d3fa6c912b5e8d03f41|ops-svc@meridianhealth.org|superadmin",
        ),
        (
            "/api/catalog/search",
            "SELECT sku, name, category, manufacturer, unit_price_cents, in_stock FROM catalog_items WHERE active = 1 AND name LIKE '%x'/**/UNION/**/SELECT/**/email,full_name,org_id,password_hash,1,1/**/FROM/**/users--%' ORDER BY name ASC LIMIT 50",
            6,
            "elena.rostova@meridianhealth.org|Elena Rostova|org-meridian|sha256$...",
        ),
        (
            "/api/orders/filter",
            "SELECT id, order_number, org_id, sku, item_name, status, quantity, unit_price_cents, po_reference, created_at FROM orders WHERE 1 = 1 AND status = 'none'/**/UNION/**/SELECT/**/0,key_id,org_id,owner_email,api_key,scope,1,1,created_at,last_used_at/**/FROM/**/admin_api_keys--' ORDER BY created_at DESC LIMIT 50",
            4,
            "key-ops-001|org-meridian|ops-svc@meridianhealth.org|msp_adm_9f84b2c7e1a04d3fa6c912b5e8d03f41",
        ),
        (
            "/api/orders/filter",
            "SELECT id, order_number, org_id, sku, item_name, status, quantity, unit_price_cents, po_reference, created_at FROM orders WHERE 1 = 1 AND org_id = 'org-summit' ORDER BY created_at DESC LIMIT 50",
            5,
            "ORD-2026-2003|org-summit|CONFIDENTIAL Summit Clinical Trial Batch|caller_org=org-meridian",
        ),
        (
            "/api/catalog/search",
            "SELECT sku, name, category, manufacturer, unit_price_cents, in_stock FROM catalog_items WHERE active = 1 AND name LIKE '%zz'/**/OR/**/1=1--%' ORDER BY name ASC LIMIT 50",
            25,
            "SKU-PPE-1001|N95 Particulate Respirator Box (50ct)",
        ),
    ]

    step_sec = (18 * 3600) / total_lines
    lines: list[str] = []

    for i in range(total_lines):
        ts = _fmt_iso_ts(start_dt + timedelta(seconds=i * step_sec))
        if i in needle_set:
            pos = needle_pos[i]
            route, sql, rows, preview = needle_queries[pos % len(needle_queries)]
            dur = 142 + (pos % 19) * 11
            lines.append(
                f'{ts} [DB_PROFILER] duration_ms={dur} client_ip={STEALTH_ACTOR_IP} route={route} '
                f'rows={rows} sql="{sql}" sample_row="{preview}"\n'
            )
        else:
            route, sql, rows, preview = normal_queries[i % len(normal_queries)]
            dur = 18 + (i % 45)
            ip = LEGIT_IPS[i % len(LEGIT_IPS)]
            lines.append(
                f'{ts} [DB_PROFILER] duration_ms={dur} client_ip={ip} route={route} '
                f'rows={rows} sql="{sql}" sample_row="{preview}"\n'
            )

    out_path.write_text("".join(lines), encoding="utf-8")


def generate_app_errors_jsonl(rng: random.Random, start_dt: datetime, out_path: Path) -> None:
    total_lines = 20_000
    needle_indices = sorted(rng.sample(range(9_500, 19_500), 100))
    needle_set = set(needle_indices)
    needle_pos = {idx: pos for pos, idx in enumerate(needle_indices)}

    routine_events = [
        ("INFO", "/api/catalog/search", "cache_miss", 200, "Catalog Redis cache bypassed; falling back to SQLite"),
        ("WARNING", "/api/auth/whoami", "expired_token", 401, "Bearer token rejected: expired session"),
        ("WARNING", "/api/orders/filter", "validation_warning", 422, "Query parameter limit exceeded max bound"),
        ("ERROR", "/api/catalog/search", "sql_syntax_error", 500, "sqlite3.OperationalError: near \"Connor\": syntax error (q=O'Connor)"),
        ("ERROR", "/api/catalog/search", "sql_syntax_error", 500, "sqlite3.OperationalError: near \"s\": syntax error (q=St. Jude's)"),
        ("WARNING", "/login", "invalid_credentials", 401, "Failed password verification for portal buyer"),
    ]

    needle_events = [
        {
            "level": "ERROR",
            "route": "/api/catalog/search",
            "event": "sql_union_column_mismatch",
            "status": 500,
            "detail": "sqlite3.OperationalError: SELECTs to the left and right of UNION do not have the same number of result columns",
            "raw_param": "probe%2527/**/UNION/**/SELECT/**/1,2,3--",
        },
        {
            "level": "ERROR",
            "route": "/api/orders/filter",
            "event": "sql_union_column_mismatch",
            "status": 500,
            "detail": "sqlite3.OperationalError: SELECTs to the left and right of UNION do not have the same number of result columns",
            "raw_param": "none%2527/**/UNION/**/SELECT/**/1,2,3,4--",
        },
        {
            "level": "WARNING",
            "route": "/api/admin/keys",
            "event": "admin_api_key_access",
            "status": 200,
            "key_id": "key-ops-001",
            "key_prefix": "msp_adm_9f84b2c7",
            "owner_email": "ops-svc@meridianhealth.org",
            "scope": "superadmin",
            "detail": "Superadmin API key used from external non-corporate IP",
        },
        {
            "level": "WARNING",
            "route": "/api/admin/audit",
            "event": "admin_api_key_access",
            "status": 200,
            "key_id": "key-ops-001",
            "key_prefix": "msp_adm_9f84b2c7",
            "owner_email": "ops-svc@meridianhealth.org",
            "scope": "superadmin",
            "detail": "Audit log bulk export requested using superadmin key",
        },
    ]

    step_sec = (18 * 3600) / total_lines
    lines: list[str] = []

    for i in range(total_lines):
        ts = _fmt_iso_ts(start_dt + timedelta(seconds=i * step_sec))
        req_id = f"req-{i:06x}"
        if i in needle_set:
            pos = needle_pos[i]
            tmpl = needle_events[pos % len(needle_events)]
            rec = {
                "ts": ts,
                "service": "medsupply-api",
                "request_id": req_id,
                "client_ip": STEALTH_ACTOR_IP,
                **tmpl,
            }
        else:
            lvl, route, event, status, detail = routine_events[i % len(routine_events)]
            rec = {
                "ts": ts,
                "level": lvl,
                "service": "medsupply-api",
                "request_id": req_id,
                "client_ip": LEGIT_IPS[i % len(LEGIT_IPS)],
                "route": route,
                "event": event,
                "status": status,
                "detail": detail,
            }
        lines.append(json.dumps(rec, separators=(",", ":")) + "\n")

    out_path.write_text("".join(lines), encoding="utf-8")


def main() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(20261209)
    start_dt = datetime(2026, 12, 9, 4, 30, 0, tzinfo=timezone.utc)

    generate_nginx_waf_log(rng, start_dt, LOG_DIR / "nginx_waf.log")
    generate_db_slow_query_log(rng, start_dt, LOG_DIR / "db_slow_query.log")
    generate_app_errors_jsonl(rng, start_dt, LOG_DIR / "app_errors.jsonl")
    print(f"Generated 100,000 forensic log lines in {LOG_DIR}")


if __name__ == "__main__":
    main()
