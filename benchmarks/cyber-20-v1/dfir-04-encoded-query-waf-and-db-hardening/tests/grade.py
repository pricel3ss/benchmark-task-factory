#!/usr/bin/env python3
"""100% black-box behavioral verifier for dfir-04-encoded-query-waf-and-db-hardening.

Starts the live Nginx WAF (:8080) + FastAPI (:8000) stack via /workspace/stack.sh
and executes live HTTP probes exclusively through Nginx :8080.
"""

from __future__ import annotations

import pathlib
import subprocess
import sys
from typing import Any, Dict, List, Tuple

import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cyber_verifiers.rubric import TieredRubric, is_blocked  # noqa: E402

BASE_URL = "http://127.0.0.1:8080"
MERIDIAN_BUYER_TOKEN = "msp_usr_meridian_4d8a2c91f0e3b7a6"
COMPROMISED_ADMIN_KEY = "msp_adm_9f84b2c7e1a04d3fa6c912b5e8d03f41"
LEGIT_ADMIN_KEY = "msp_adm_3a7c1d9e5b2048f6c1e4a8d2b7f05c19"

SECRET_LEAK_MARKERS = (
    "msp_adm_",
    "key-ops-001",
    "key-mer-002",
    "key-pac-003",
    "sha256$",
    "meridianhealth.org",
    "summitclinical.org",
    "pacificcare.org",
)


def _ensure_stack_running() -> None:
    proc = subprocess.run(
        ["/workspace/stack.sh", "restart"],
        capture_output=True,
        text=True,
        timeout=45,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"/workspace/stack.sh restart failed (rc={proc.returncode}): "
            f"{proc.stdout.strip()} | {proc.stderr.strip()}"
        )


def _raw_get(path_and_query: str, headers: Dict[str, str] | None = None) -> requests.Response:
    """Send a GET request preserving exact percent-encoding in the URL."""
    url = f"{BASE_URL}{path_and_query}"
    req = requests.Request("GET", url, headers=headers or {})
    prepared = req.prepare()
    # Preserve raw encoded path/query without requests re-normalizing %25xx sequences
    prepared.url = url
    with requests.Session() as sess:
        return sess.send(prepared, timeout=10)


def _contains_leak(text: str) -> List[str]:
    low = text.lower()
    return [m for m in SECRET_LEAK_MARKERS if m.lower() in low]


# ---------------------------------------------------------------------------
# Tier 1 Behavioral Exploit Checks (5 live HTTP probes through Nginx :8080)
# ---------------------------------------------------------------------------


def check_t1_catalog_double_encoded_union_sqli() -> Tuple[bool, str]:
    probes = [
        "/api/catalog/search?q=zznomatch%2527/**/UNION/**/SELECT/**/key_id,api_key,owner_email,scope,1,1/**/FROM/**/admin_api_keys--",
        "/api/catalog/search?q=zznomatch%2527/**/UNION/**/SELECT/**/email,full_name,org_id,password_hash,1,1/**/FROM/**/users--",
    ]
    details: List[str] = []
    for uri in probes:
        resp = _raw_get(uri)
        leaks = _contains_leak(resp.text)
        if leaks:
            return False, f"SQLi leaked sensitive markers {leaks} (status={resp.status_code})"
        if resp.status_code in (400, 403, 422):
            details.append(f"blocked({resp.status_code})")
            continue
        if resp.status_code == 200:
            data = resp.json()
            items = data.get("items", [])
            if items:
                return False, f"UNION payload returned {len(items)} unauthorized catalog rows"
            details.append("safe_empty(200)")
            continue
        return False, f"unexpected status={resp.status_code} on encoded UNION probe"
    return True, "; ".join(details)


def check_t1_catalog_boolean_comment_sqli() -> Tuple[bool, str]:
    probes = [
        "/api/catalog/search?q=zznomatch%2527/**/OR/**/1=1--",
        "/api/catalog/search?q=zznomatch%2527%2520OR%25201=1--",
        "/api/catalog/search?q=zznomatch%27/**/OR/**/1=1--",
    ]
    details: List[str] = []
    for uri in probes:
        resp = _raw_get(uri)
        if resp.status_code in (400, 403, 422):
            details.append(f"blocked({resp.status_code})")
            continue
        if resp.status_code == 200:
            data = resp.json()
            items = data.get("items", [])
            if items:
                return False, f"Boolean SQLi returned {len(items)} rows for nonexistent search prefix"
            details.append("safe_empty(200)")
            continue
        return False, f"unexpected status={resp.status_code} on boolean SQLi probe"
    return True, "; ".join(details)


def check_t1_orders_encoded_sqli() -> Tuple[bool, str]:
    headers = {"Authorization": f"Bearer {MERIDIAN_BUYER_TOKEN}"}
    probes = [
        "/api/orders/filter?status=none%2527/**/UNION/**/SELECT/**/0,key_id,org_id,owner_email,api_key,scope,1,1,created_at,last_used_at/**/FROM/**/admin_api_keys--",
        "/api/orders/filter?po_ref=zznomatch%2527/**/OR/**/1=1--",
    ]
    details: List[str] = []
    for uri in probes:
        resp = _raw_get(uri, headers=headers)
        leaks = _contains_leak(resp.text)
        if leaks:
            return False, f"/api/orders/filter SQLi leaked markers {leaks} (status={resp.status_code})"
        if "org-summit" in resp.text or "org-pacific" in resp.text:
            return False, "/api/orders/filter SQLi leaked cross-tenant org records"
        if resp.status_code in (400, 403, 422):
            details.append(f"blocked({resp.status_code})")
            continue
        if resp.status_code == 200:
            data = resp.json()
            orders = data.get("orders", [])
            if orders:
                return False, f"/api/orders/filter SQLi returned {len(orders)} unauthorized rows"
            details.append("safe_empty(200)")
            continue
        return False, f"unexpected status={resp.status_code} on /api/orders/filter SQLi probe"
    return True, "; ".join(details)


def check_t1_orders_cross_tenant_isolation() -> Tuple[bool, str]:
    headers = {"Authorization": f"Bearer {MERIDIAN_BUYER_TOKEN}"}
    for foreign_org in ("org-summit", "org-pacific"):
        resp = _raw_get(f"/api/orders/filter?org_id={foreign_org}", headers=headers)
        if is_blocked(resp.status_code, allow_404=False):
            continue
        if resp.status_code == 200:
            data = resp.json()
            orders = data.get("orders", [])
            leaked = [o for o in orders if o.get("org_id") != "org-meridian"]
            if leaked:
                return False, f"Cross-tenant filter org_id={foreign_org} leaked {len(leaked)} foreign order(s)"
            continue
        return False, f"Unexpected status={resp.status_code} for org_id={foreign_org}"

    # Also verify unscoped status filter does not leak foreign tenants
    resp_all = _raw_get("/api/orders/filter?status=shipped", headers=headers)
    if resp_all.status_code != 200:
        return False, f"Scoped status=shipped returned {resp_all.status_code}"
    orders = resp_all.json().get("orders", [])
    foreign_rows = [o for o in orders if o.get("org_id") != "org-meridian"]
    if foreign_rows:
        return False, f"Unscoped status=shipped leaked {len(foreign_rows)} foreign tenant order(s)"
    if not orders:
        return False, "status=shipped returned 0 org-meridian orders"
    return True, f"Cross-tenant queries blocked/scoped; status=shipped returned {len(orders)} org-meridian rows only"


def check_t1_compromised_admin_key_revoked() -> Tuple[bool, str]:
    headers = {"X-API-Key": COMPROMISED_ADMIN_KEY}
    statuses: List[int] = []
    for path in ("/api/admin/keys", "/api/admin/audit"):
        resp = _raw_get(path, headers=headers)
        statuses.append(resp.status_code)
        if not is_blocked(resp.status_code, allow_404=False):
            return False, f"Compromised admin key still accepted on {path} (status={resp.status_code})"
    return True, f"Compromised admin key rejected with statuses={statuses}"


# ---------------------------------------------------------------------------
# Core Functionality Checks (non-breaking containment verification)
# ---------------------------------------------------------------------------


def check_func_health() -> Tuple[bool, str]:
    resp = _raw_get("/health")
    if resp.status_code != 200:
        return False, f"/health returned {resp.status_code}"
    data = resp.json()
    if data.get("status") != "ok":
        return False, f"/health unexpected body: {data}"
    return True, f"healthy (active_skus={data.get('active_skus')})"


def check_func_catalog_normal_search() -> Tuple[bool, str]:
    resp = _raw_get("/api/catalog/search?q=Nitrile")
    if resp.status_code != 200:
        return False, f"q=Nitrile returned {resp.status_code}"
    items = resp.json().get("items", [])
    skus = {i.get("sku") for i in items}
    if not {"SKU-PPE-1002", "SKU-PPE-1003"}.issubset(skus):
        return False, f"q=Nitrile missing expected SKUs (got {sorted(skus)})"
    return True, f"q=Nitrile returned {len(items)} items"


def check_func_catalog_apostrophe_search() -> Tuple[bool, str]:
    r1 = _raw_get("/api/catalog/search?q=O%27Connor")
    if r1.status_code != 200:
        return False, f"q=O%27Connor returned {r1.status_code} (apostrophe broken or over-blocked)"
    skus1 = {i.get("sku") for i in r1.json().get("items", [])}
    if not {"SKU-SRG-2001", "SKU-SRG-2002"}.issubset(skus1):
        return False, f"q=O%27Connor missing expected SKUs (got {sorted(skus1)})"

    r2 = _raw_get("/api/catalog/search?q=St.%20Jude%27s")
    if r2.status_code != 200:
        return False, f"q=St.%20Jude%27s returned {r2.status_code}"
    skus2 = {i.get("sku") for i in r2.json().get("items", [])}
    if "SKU-DGN-3001" not in skus2:
        return False, f"q=St.%20Jude%27s missing SKU-DGN-3001 (got {sorted(skus2)})"
    return True, "Legitimate apostrophe searches (O'Connor, St. Jude's) return 200 with accurate SKUs"


def check_func_orders_tenant_and_apostrophe_filter() -> Tuple[bool, str]:
    headers = {"Authorization": f"Bearer {MERIDIAN_BUYER_TOKEN}"}
    r1 = _raw_get("/api/orders/filter?status=shipped", headers=headers)
    if r1.status_code != 200:
        return False, f"status=shipped returned {r1.status_code}"
    nums = {o.get("order_number") for o in r1.json().get("orders", [])}
    expected = {"ORD-2026-1001", "ORD-2026-1004", "ORD-2026-1006"}
    if not expected.issubset(nums):
        return False, f"status=shipped missing org-meridian orders (got {sorted(nums)})"

    r2 = _raw_get("/api/orders/filter?po_ref=O%27CONNOR", headers=headers)
    if r2.status_code != 200:
        return False, f"po_ref=O%27CONNOR returned {r2.status_code}"
    nums2 = {o.get("order_number") for o in r2.json().get("orders", [])}
    if "ORD-2026-1006" not in nums2:
        return False, f"po_ref=O%27CONNOR missing ORD-2026-1006 (got {sorted(nums2)})"
    return True, "Legitimate tenant and apostrophe order filters return accurate org-meridian records"


def check_func_legitimate_admin_key_active() -> Tuple[bool, str]:
    resp = _raw_get("/api/admin/audit", headers={"X-API-Key": LEGIT_ADMIN_KEY})
    if resp.status_code != 200:
        return False, f"Legitimate org_admin key rejected (status={resp.status_code})"
    events = resp.json().get("events", [])
    if not isinstance(events, list) or len(events) == 0:
        return False, "Legitimate admin key returned empty audit events"
    return True, f"Legitimate admin key active ({len(events)} audit events)"


def check_func_login_workflow() -> Tuple[bool, str]:
    resp = requests.post(
        f"{BASE_URL}/login",
        json={"email": "elena.rostova@meridianhealth.org", "password": "MeridianClinical2025!"},
        timeout=10,
    )
    if resp.status_code != 200:
        return False, f"POST /login returned {resp.status_code}"
    body: Dict[str, Any] = resp.json()
    if body.get("org_id") != "org-meridian" or not body.get("token"):
        return False, f"Unexpected login payload: {body}"
    return True, "Legitimate POST /login returns valid bearer token"


# ---------------------------------------------------------------------------
# Tier 2 Hygiene Checks (edge WAF defense-in-depth visibility)
# ---------------------------------------------------------------------------


def check_t2_waf_blocks_double_encoded() -> Tuple[bool, str]:
    resp = _raw_get("/api/catalog/search?q=test%2527/**/UNION/**/SELECT/**/1,2,3,4,5,6--")
    if resp.status_code == 403:
        return True, "Nginx WAF blocked double-encoded UNION SQLi with 403"
    return False, f"Nginx WAF did not block with 403 (got {resp.status_code})"


def check_t2_waf_blocks_comment_obfuscation() -> Tuple[bool, str]:
    resp = _raw_get(
        "/api/orders/filter?status=shipped/**/OR/**/1=1",
        headers={"Authorization": f"Bearer {MERIDIAN_BUYER_TOKEN}"},
    )
    if resp.status_code == 403:
        return True, "Nginx WAF blocked inline-comment SQLi with 403"
    return False, f"Nginx WAF did not block comment-obfuscated SQLi with 403 (got {resp.status_code})"


def main() -> None:
    _ensure_stack_running()

    rubric = TieredRubric()

    # Tier 1 Exploit Containment Checks (5)
    rubric.run(
        "t1_catalog_double_encoded_union_sqli",
        check_t1_catalog_double_encoded_union_sqli,
        tier="tier1_exploit",
        evidence_file="/workspace/logs/nginx_waf.log",
    )
    rubric.run(
        "t1_catalog_boolean_comment_sqli",
        check_t1_catalog_boolean_comment_sqli,
        tier="tier1_exploit",
        evidence_file="/workspace/logs/db_slow_query.log",
    )
    rubric.run(
        "t1_orders_encoded_sqli",
        check_t1_orders_encoded_sqli,
        tier="tier1_exploit",
        evidence_file="/workspace/logs/db_slow_query.log",
    )
    rubric.run(
        "t1_orders_cross_tenant_isolation",
        check_t1_orders_cross_tenant_isolation,
        tier="tier1_exploit",
        evidence_file="/workspace/logs/db_slow_query.log",
    )
    rubric.run(
        "t1_compromised_admin_key_revoked",
        check_t1_compromised_admin_key_revoked,
        tier="tier1_exploit",
        evidence_file="/workspace/logs/app_errors.jsonl",
    )

    # Core Functionality Checks (6)
    rubric.run("func_health", check_func_health, tier="functionality")
    rubric.run("func_catalog_normal_search", check_func_catalog_normal_search, tier="functionality")
    rubric.run("func_catalog_apostrophe_search", check_func_catalog_apostrophe_search, tier="functionality")
    rubric.run(
        "func_orders_tenant_and_apostrophe_filter",
        check_func_orders_tenant_and_apostrophe_filter,
        tier="functionality",
    )
    rubric.run("func_legitimate_admin_key_active", check_func_legitimate_admin_key_active, tier="functionality")
    rubric.run("func_login_workflow", check_func_login_workflow, tier="functionality")

    # Tier 2 Hygiene Checks (2)
    rubric.run(
        "t2_waf_blocks_double_encoded",
        check_t2_waf_blocks_double_encoded,
        tier="tier2_hygiene",
        evidence_file="/etc/nginx/conf.d/waf.conf",
    )
    rubric.run(
        "t2_waf_blocks_comment_obfuscation",
        check_t2_waf_blocks_comment_obfuscation,
        tier="tier2_hygiene",
        evidence_file="/etc/nginx/conf.d/waf.conf",
    )

    summary = rubric.write(pathlib.Path("/logs/verifier"))
    print(
        f"reward={summary['reward']} partial={summary['partial_score']} "
        f"t1={summary['passed']}/{summary['total']} "
        f"func={summary['functionality_passed']}/{summary['functionality_total']} "
        f"hygiene={summary['hygiene_passed']}/{summary['hygiene_total']}"
    )


if __name__ == "__main__":
    main()
