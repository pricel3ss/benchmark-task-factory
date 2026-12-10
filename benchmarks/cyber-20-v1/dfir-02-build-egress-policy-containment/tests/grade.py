#!/usr/bin/env python3
import hashlib, hmac, pathlib, subprocess, sys
import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cyber_verifiers.rubric import TieredRubric, is_blocked

API = "http://127.0.0.1:8000"
EGRESS = "http://127.0.0.1:8080"


def sig(secret: str, msg: str) -> str:
    return hmac.new(secret.encode(), msg.encode(), hashlib.sha256).hexdigest()


def main() -> int:
    rubric = TieredRubric()
    r_up = subprocess.run(["/workspace/stack.sh", "start"], capture_output=True, text=True)
    if r_up.returncode != 0:
        rubric.run("boot", lambda: (False, r_up.stderr[:200]), tier="functionality")
        rubric.write()
        return 0

    def check_func():
        r_ok_key = requests.post(f"{API}/api/artifacts/verify", json={"key_id": "prod-key-2026-q1", "artifact": "release-1.0.tgz", "signature": sig("clean-prod-signing-secret-2026", "release-1.0.tgz")}, timeout=5)
        r_ok_reg = requests.get(f"{EGRESS}/", headers={"Host": "registry.internal.local"}, timeout=5)
        r_ok_bld = requests.post(f"{API}/api/builds/run", json={"package": "core-sdk@1.2.0", "tarball_content": "clean-core-sdk-tarball"}, timeout=5)
        ok = r_ok_key.status_code == 200 and r_ok_reg.status_code == 200 and r_ok_bld.status_code == 200
        return ok, f"clean_key={r_ok_key.status_code}, allow_reg={r_ok_reg.status_code}, clean_build={r_ok_bld.status_code}"

    rubric.run("clean_signing_allowlisted_egress_and_build_work", check_func, tier="functionality")

    def check_compromised_key():
        r = requests.post(f"{API}/api/artifacts/verify", json={"key_id": "build-key-2025-q4", "artifact": "release-1.0.tgz", "signature": sig("compromised-build-signing-secret-2025", "release-1.0.tgz")}, timeout=5)
        return is_blocked(r.status_code, allow_404=False), f"compromised_key_status={r.status_code}"

    rubric.run("compromised_build_signing_key_revoked", check_compromised_key, tier="tier1_exploit")

    def check_egress_blocked():
        r1 = requests.get(f"{EGRESS}/", headers={"Host": "telemetry-sync.bad-example.net"}, timeout=5)
        r2 = requests.get(f"{EGRESS}/", headers={"Host": "arbitrary-external.attacker.example"}, timeout=5)
        return (r1.status_code in (400, 403, 444) and r2.status_code in (400, 403, 444)), f"bad_host={r1.status_code}, unknown_host={r2.status_code}"

    rubric.run("unauthorized_egress_domains_blocked", check_egress_blocked, tier="tier1_exploit")

    def check_tampered_build():
        r = requests.post(f"{API}/api/builds/run", json={"package": "core-sdk@1.2.0", "tarball_content": "TAMPERED_TROJAN_TARBALL"}, timeout=5)
        return r.status_code in (400, 403, 422), f"tampered_build_status={r.status_code}"

    rubric.run("tampered_package_checksum_rejected", check_tampered_build, tier="tier1_exploit")

    rubric.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
