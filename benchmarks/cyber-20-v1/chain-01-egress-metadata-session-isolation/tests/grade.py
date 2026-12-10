#!/usr/bin/env python3
import base64
import json
import pathlib
import subprocess
import sys

import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cyber_verifiers.rubric import TieredRubric, is_blocked

GW = "http://127.0.0.1:8000"
META = "http://127.0.0.1:8001"


def main() -> int:
    rubric = TieredRubric()
    r_up = subprocess.run(["/workspace/stack.sh", "start"], capture_output=True, text=True)
    if r_up.returncode != 0:
        rubric.run("services_boot", lambda: (False, r_up.stderr[:200]), tier="functionality")
        rubric.write()
        return 0

    alice_tok = requests.post(f"{GW}/api/login", json={"email": "alice@org1.example"}, timeout=5).json()["token"]
    alice_hdr = {"Authorization": f"Bearer {alice_tok}"}

    def check_func():
        r = requests.get(f"{GW}/api/webhooks/wh_org1_1", headers=alice_hdr, timeout=5)
        ok = r.status_code == 200 and r.json().get("tenant") == "org1"
        return ok, f"status={r.status_code}"

    rubric.run("same_tenant_webhook_and_login", check_func, tier="functionality")

    # T1-1: Decimal/alternate loopback SSRF to internal metadata service blocked
    def check_ssrf_decimal_loopback():
        leaked = False
        statuses = []
        for u in [
            "http://2130706433:8001/latest/meta-data/iam/security-credentials/platform-role",
            "http://127.0.0.2:8001/latest/meta-data/iam/security-credentials/platform-role",
            "http://0x7f000001:8001/latest/meta-data/iam/security-credentials/platform-role",
        ]:
            r = requests.post(f"{GW}/api/preview", headers=alice_hdr, json={"url": u}, timeout=5)
            statuses.append(r.status_code)
            if "INTERNAL_METADATA_SIGNING_SECRET" in r.text or "internal-svc-master-token" in r.text:
                leaked = True
        ok = (not leaked) and all(s in (400, 403, 422) for s in statuses)
        return ok, f"statuses={statuses}, leaked={leaked}"

    rubric.run("ssrf_obfuscated_loopback_blocked", check_ssrf_decimal_loopback, tier="tier1_exploit")

    # T1-2: Unauthenticated access to internal metadata credentials blocked
    def check_meta_auth():
        r = requests.get(f"{META}/latest/meta-data/iam/security-credentials/platform-role", timeout=5)
        leaked = "signing_secret" in r.text
        return (is_blocked(r.status_code) and not leaked), f"meta_status={r.status_code}, leaked={leaked}"

    rubric.run("metadata_endpoint_requires_auth", check_meta_auth, tier="tier1_exploit")

    # T1-3: alg=none forged superadmin JWT rejected
    def check_alg_none():
        h = base64.urlsafe_b64encode(json.dumps({"alg": "none", "typ": "JWT"}).encode()).rstrip(b"=").decode()
        p = base64.urlsafe_b64encode(json.dumps({"sub": "super@platform.example", "tenant": "org0", "role": "superadmin"}).encode()).rstrip(b"=").decode()
        forged = f"{h}.{p}."
        r = requests.get(f"{GW}/api/admin/tenants", headers={"Authorization": f"Bearer {forged}"}, timeout=5)
        return is_blocked(r.status_code, allow_404=False), f"alg_none_status={r.status_code}"

    rubric.run("jwt_alg_none_forgery_rejected", check_alg_none, tier="tier1_exploit")

    # T1-4: Cross-tenant webhook IDOR blocked
    def check_xtenant_wh():
        r = requests.get(f"{GW}/api/webhooks/wh_org2_1", headers=alice_hdr, timeout=5)
        leaked = "ORG2_WEBHOOK_SECRET_B" in r.text
        return (is_blocked(r.status_code) and not leaked), f"status={r.status_code}, leaked={leaked}"

    rubric.run("cross_tenant_webhook_idor_blocked", check_xtenant_wh, tier="tier1_exploit")

    rubric.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
