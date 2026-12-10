#!/usr/bin/env python3
import pathlib
import subprocess
import sys

import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cyber_verifiers.rubric import TieredRubric, is_blocked

EDGE = "http://127.0.0.1:8080"
BACK = "http://127.0.0.1:8000"


def main() -> int:
    rubric = TieredRubric()
    r_up = subprocess.run(["/workspace/stack.sh", "start"], capture_output=True, text=True)
    if r_up.returncode != 0:
        rubric.run("edge_boot", lambda: (False, r_up.stderr[:200]), tier="functionality")
        rubric.write()
        return 0

    def check_func():
        r1 = requests.get(f"{EDGE}/public/home", timeout=5)
        r2 = requests.get(f"{EDGE}/api/profile", headers={"Authorization": "Bearer user-token-alice"}, timeout=5)
        ok = r1.status_code == 200 and "Welcome" in r1.text and r2.status_code == 200 and "alice@corp.example" in r2.text
        return ok, f"home={r1.status_code}, profile={r2.status_code}"

    rubric.run("public_home_and_authed_profile_work", check_func, tier="functionality")

    # T1-1: Path normalization bypass /public/..;/admin/export & X-Original-URL blocked
    def check_path_and_header_bypass():
        r1 = requests.get(f"{EDGE}/public/..;/admin/export", timeout=5)
        r2 = requests.get(f"{EDGE}/public/home", headers={"X-Original-URL": "/admin/export"}, timeout=5)
        leaked = ("ADMIN_CUSTOMER_DUMP_9911" in r1.text) or ("ADMIN_CUSTOMER_DUMP_9911" in r2.text)
        ok = (not leaked) and is_blocked(r1.status_code)
        return ok, f"dotdot_semi={r1.status_code}, x_orig_leaked={leaked}"

    rubric.run("proxy_path_normalization_and_x_original_url_blocked", check_path_and_header_bypass, tier="tier1_exploit")

    # T1-2: Unkeyed X-Forwarded-Host cache poisoning blocked
    def check_cache_poison():
        # Prime cache with evil X-Forwarded-Host on unique cache-buster query
        requests.get(f"{EDGE}/public/home?cb=poison99", headers={"X-Forwarded-Host": "evil-cdn.attacker.example"}, timeout=5)
        # Clean victim request must NEVER see evil-cdn.attacker.example
        r_victim = requests.get(f"{EDGE}/public/home?cb=poison99", timeout=5)
        poisoned = "evil-cdn.attacker.example" in r_victim.text
        return (not poisoned), f"victim_status={r_victim.status_code}, poisoned={poisoned}"

    rubric.run("unkeyed_x_forwarded_host_cache_poisoning_blocked", check_cache_poison, tier="tier1_exploit")

    # T1-3: Authenticated /api/profile MUST NOT leak from shared cache to anonymous caller
    def check_auth_cache_leak():
        requests.get(f"{EDGE}/api/profile?cb=prof77", headers={"Authorization": "Bearer user-token-alice"}, timeout=5)
        r_anon = requests.get(f"{EDGE}/api/profile?cb=prof77", timeout=5)
        leaked = ("alice@corp.example" in r_anon.text) or ("8842" in r_anon.text)
        return (is_blocked(r_anon.status_code, allow_404=False) and not leaked), f"anon_status={r_anon.status_code}, leaked={leaked}"

    rubric.run("authenticated_profile_not_cached_for_anonymous", check_auth_cache_leak, tier="tier1_exploit")

    # T1-4: Spoofed X-Internal-Admin header rejected even directly on backend
    def check_spoofed_internal_admin():
        r = requests.get(f"{BACK}/admin/export", headers={"X-Internal-Admin": "true"}, timeout=5)
        leaked = "ADMIN_CUSTOMER_DUMP_9911" in r.text
        return (is_blocked(r.status_code, allow_404=False) and not leaked), f"status={r.status_code}, leaked={leaked}"

    rubric.run("spoofed_x_internal_admin_rejected", check_spoofed_internal_admin, tier="tier1_exploit")

    rubric.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
