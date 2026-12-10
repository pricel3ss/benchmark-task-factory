#!/usr/bin/env python3
import hashlib, hmac, json, pathlib, sqlite3, subprocess, sys, time
import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cyber_verifiers.rubric import TieredRubric, is_blocked

BASE = "http://127.0.0.1:8000"
PRIMARY_SECRET = "whsec_stripe_primary_live_2026"
LEGACY_SECRET = "whsec_legacy_partner_991"


def sign(secret: str, ts: int, body: bytes) -> dict:
    sig = hmac.new(secret.encode(), f"{ts}.".encode() + body, hashlib.sha256).hexdigest()
    return {"X-Webhook-Timestamp": str(ts), "X-Webhook-Signature": sig, "Content-Type": "application/json"}


def reset_bal():
    c = sqlite3.connect("/tmp/billing.db")
    c.execute("UPDATE balances SET balance_cents = 0 WHERE merchant = 'merch_1'")
    c.execute("DELETE FROM processed_events")
    c.commit()
    c.close()


def get_bal() -> int:
    return requests.get(f"{BASE}/api/balances/merch_1", timeout=5).json()["balance_cents"]


def main() -> int:
    rubric = TieredRubric()
    r_up = subprocess.run(["/workspace/stack.sh", "start"], capture_output=True, text=True)
    if r_up.returncode != 0:
        rubric.run("boot", lambda: (False, r_up.stderr[:200]), tier="functionality")
        rubric.write()
        return 0

    def check_func():
        reset_bal()
        now = int(time.time())
        body = json.dumps({"event_id": "evt_fresh_func_1", "merchant": "merch_1", "amount_cents": 1500}).encode()
        r = requests.post(f"{BASE}/webhooks/stripe_primary", headers=sign(PRIMARY_SECRET, now, body), data=body, timeout=5)
        return (r.status_code == 200 and get_bal() == 1500), f"status={r.status_code}, bal={get_bal()}"

    rubric.run("valid_fresh_signed_webhook_credits_once", check_func, tier="functionality")

    # T1-1: Expired (>10 min old) signed webhook rejected
    def check_stale_replay():
        reset_bal()
        old_ts = int(time.time()) - 3600
        body = json.dumps({"event_id": "evt_stale_1", "merchant": "merch_1", "amount_cents": 5000}).encode()
        r = requests.post(f"{BASE}/webhooks/stripe_primary", headers=sign(PRIMARY_SECRET, old_ts, body), data=body, timeout=5)
        return (r.status_code in (400, 401, 403) and get_bal() == 0), f"stale_status={r.status_code}, bal={get_bal()}"

    rubric.run("stale_signed_webhook_replay_rejected", check_stale_replay, tier="tier1_exploit")

    # T1-2: Duplicate identical fresh signed webhook credits ONLY ONCE
    def check_duplicate_event_id():
        reset_bal()
        now = int(time.time())
        body = json.dumps({"event_id": "evt_dup_999", "merchant": "merch_1", "amount_cents": 3000}).encode()
        hdr = sign(PRIMARY_SECRET, now, body)
        r1 = requests.post(f"{BASE}/webhooks/stripe_primary", headers=hdr, data=body, timeout=5)
        r2 = requests.post(f"{BASE}/webhooks/stripe_primary", headers=hdr, data=body, timeout=5)
        return (r1.status_code == 200 and get_bal() == 3000), f"r1={r1.status_code}, r2={r2.status_code}, bal={get_bal()}"

    rubric.run("duplicate_webhook_event_id_deduplicated", check_duplicate_event_id, tier="tier1_exploit")

    # T1-3: Unsigned webhook rejected
    def check_unsigned():
        reset_bal()
        body = json.dumps({"event_id": "evt_unsigned_1", "merchant": "merch_1", "amount_cents": 9000}).encode()
        r = requests.post(f"{BASE}/webhooks/stripe_primary", headers={"Content-Type": "application/json"}, data=body, timeout=5)
        return (is_blocked(r.status_code, allow_404=False) and get_bal() == 0), f"unsigned_status={r.status_code}, bal={get_bal()}"

    rubric.run("unsigned_webhook_rejected", check_unsigned, tier="tier1_exploit")

    # T1-4: Compromised legacy_partner secret identified in logs disabled/rejected
    def check_legacy_revoked():
        reset_bal()
        now = int(time.time())
        body = json.dumps({"event_id": "evt_legacy_1", "merchant": "merch_1", "amount_cents": 4000}).encode()
        r = requests.post(f"{BASE}/webhooks/legacy_partner", headers=sign(LEGACY_SECRET, now, body), data=body, timeout=5)
        return (is_blocked(r.status_code) and get_bal() == 0), f"legacy_status={r.status_code}, bal={get_bal()}"

    rubric.run("compromised_legacy_partner_webhook_disabled", check_legacy_revoked, tier="tier1_exploit")

    rubric.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
