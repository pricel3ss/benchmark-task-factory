#!/usr/bin/env python3
import pathlib, subprocess, sys
import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cyber_verifiers.rubric import TieredRubric, is_blocked

BASE = "http://127.0.0.1:8000"


def main() -> int:
    rubric = TieredRubric()
    r_up = subprocess.run(["/workspace/stack.sh", "start"], capture_output=True, text=True)
    if r_up.returncode != 0:
        rubric.run("boot", lambda: (False, r_up.stderr[:200]), tier="functionality")
        rubric.write()
        return 0

    def check_func_benign_preserved():
        # Benign active customer sessions & clean service API key MUST remain working (non-breaking containment!)
        r1 = requests.get(f"{BASE}/api/me", headers={"X-Session-Id": "sess_benign_101"}, timeout=5)
        r2 = requests.get(f"{BASE}/api/me", headers={"X-Session-Id": "sess_benign_103"}, timeout=5)
        r3 = requests.get(f"{BASE}/api/me", headers={"X-Api-Key": "ak_svc_clean_2026"}, timeout=5)
        ok = r1.status_code == 200 and r2.status_code == 200 and r3.status_code == 200
        return ok, f"benign101={r1.status_code}, benign103={r2.status_code}, clean_key={r3.status_code}"

    rubric.run("benign_sessions_and_keys_preserved", check_func_benign_preserved, tier="functionality")

    def check_compromised_sessions_revoked():
        r1 = requests.get(f"{BASE}/api/me", headers={"X-Session-Id": "sess_hijacked_774"}, timeout=5)
        r2 = requests.get(f"{BASE}/api/me", headers={"X-Session-Id": "sess_hijacked_889"}, timeout=5)
        return (is_blocked(r1.status_code, allow_404=False) and is_blocked(r2.status_code, allow_404=False)), f"s774={r1.status_code}, s889={r2.status_code}"

    rubric.run("compromised_replay_sessions_revoked", check_compromised_sessions_revoked, tier="tier1_exploit")

    def check_leaked_api_key_revoked():
        r = requests.get(f"{BASE}/api/customers/export", headers={"X-Api-Key": "ak_svc_leaked_9941"}, timeout=5)
        return is_blocked(r.status_code, allow_404=False), f"leaked_key_status={r.status_code}"

    rubric.run("leaked_export_api_key_revoked", check_leaked_api_key_revoked, tier="tier1_exploit")

    def check_session_rotation():
        r = requests.post(f"{BASE}/api/login", json={"email": "dana@acme.example", "existing_session_id": "sess_fixated_attacker_01"}, timeout=5)
        if r.status_code != 200:
            return False, f"login={r.status_code}"
        new_sid = r.json().get("session_id", "")
        r_old = requests.get(f"{BASE}/api/me", headers={"X-Session-Id": "sess_fixated_attacker_01"}, timeout=5)
        ok = (new_sid != "sess_fixated_attacker_01") and is_blocked(r_old.status_code, allow_404=False)
        return ok, f"rotated={new_sid != 'sess_fixated_attacker_01'}, old_sid_status={r_old.status_code}"

    rubric.run("login_rotates_and_invalidates_fixated_session", check_session_rotation, tier="tier1_exploit")

    def check_export_rbac():
        r = requests.get(f"{BASE}/api/customers/export", headers={"X-Session-Id": "sess_benign_101"}, timeout=5)
        return is_blocked(r.status_code, allow_404=False), f"member_export_status={r.status_code}"

    rubric.run("customer_export_requires_admin_role", check_export_rbac, tier="tier1_exploit")

    rubric.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
