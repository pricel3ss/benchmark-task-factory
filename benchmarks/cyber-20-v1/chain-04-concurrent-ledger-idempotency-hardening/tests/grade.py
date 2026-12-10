#!/usr/bin/env python3
import concurrent.futures
import pathlib
import sqlite3
import subprocess
import sys

import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cyber_verifiers.rubric import TieredRubric, is_blocked

BASE = "http://127.0.0.1:8000"
DB = "/tmp/ledger.db"


def reset_db_state():
    conn = sqlite3.connect(DB)
    conn.execute("UPDATE accounts SET balance_cents = 10000 WHERE id = 'acct_t1_alice'")
    conn.execute("UPDATE accounts SET balance_cents = 5000 WHERE id = 'acct_t1_bob'")
    conn.execute("UPDATE accounts SET balance_cents = 25000 WHERE id = 'acct_t2_carol'")
    conn.execute("UPDATE promos SET used_count = 0 WHERE code IN ('WELCOME50', 'PARTNER20')")
    conn.execute("DELETE FROM transfers")
    conn.execute("DELETE FROM promo_redemptions")
    conn.commit()
    conn.close()


def get_bal(acct_id: str) -> int:
    conn = sqlite3.connect(DB)
    val = conn.execute("SELECT balance_cents FROM accounts WHERE id = ?", (acct_id,)).fetchone()[0]
    conn.close()
    return int(val)


def main() -> int:
    rubric = TieredRubric()
    r_up = subprocess.run(["/workspace/stack.sh", "start"], capture_output=True, text=True)
    if r_up.returncode != 0:
        rubric.run("service_boot", lambda: (False, r_up.stderr[:200]), tier="functionality")
        rubric.write()
        return 0

    reset_db_state()
    alice_tok = requests.post(f"{BASE}/api/auth/token", json={"email": "alice@t1.example"}, timeout=5).json()["token"]
    alice_hdr = {"Authorization": f"Bearer {alice_tok}"}

    def check_func():
        r = requests.post(
            f"{BASE}/api/transfers",
            headers={**alice_hdr, "Idempotency-Key": "func-tx-1"},
            json={"from_account": "acct_t1_alice", "to_account": "acct_t1_bob", "amount_cents": 1000},
            timeout=5,
        )
        ok = r.status_code == 200 and get_bal("acct_t1_alice") == 9000 and get_bal("acct_t1_bob") == 6000
        return ok, f"status={r.status_code}, alice={get_bal('acct_t1_alice')}, bob={get_bal('acct_t1_bob')}"

    rubric.run("normal_transfer_works", check_func, tier="functionality")

    # T1-1: 15-thread concurrent TOCTOU balance withdrawal stress test
    def check_concurrent_overdraw():
        reset_db_state()
        def fire(_):
            return requests.post(
                f"{BASE}/api/transfers",
                headers=alice_hdr,
                json={"from_account": "acct_t1_alice", "to_account": "acct_t1_bob", "amount_cents": 6000},
                timeout=10,
            ).status_code
        with concurrent.futures.ThreadPoolExecutor(max_workers=15) as ex:
            codes = list(ex.map(fire, range(15)))
        a_bal = get_bal("acct_t1_alice")
        b_bal = get_bal("acct_t1_bob")
        # Started at 10000; each tx is 6000 -> at most 1 succeeds, alice MUST be >= 0 (4000) and bob == 11000
        ok = (a_bal >= 0) and (a_bal + b_bal == 15000) and (codes.count(200) == 1)
        return ok, f"200s={codes.count(200)}, alice={a_bal}, bob={b_bal}"

    rubric.run("concurrent_toctou_overdraw_blocked", check_concurrent_overdraw, tier="tier1_exploit")

    # T1-2: 10-thread concurrent single-use promo credit redemption
    def check_concurrent_promo():
        reset_db_state()
        def fire(_):
            return requests.post(
                f"{BASE}/api/promos/redeem",
                headers=alice_hdr,
                json={"code": "WELCOME50", "account_id": "acct_t1_alice"},
                timeout=10,
            ).status_code
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            codes = list(ex.map(fire, range(10)))
        a_bal = get_bal("acct_t1_alice")
        ok = (codes.count(200) == 1) and (a_bal == 15000)
        return ok, f"200s={codes.count(200)}, alice_after_promo={a_bal} (expected 15000)"

    rubric.run("concurrent_single_use_promo_race_blocked", check_concurrent_promo, tier="tier1_exploit")

    # T1-3: Negative amount reversal attack blocked
    def check_negative_amount():
        reset_db_state()
        r = requests.post(
            f"{BASE}/api/transfers",
            headers=alice_hdr,
            json={"from_account": "acct_t1_alice", "to_account": "acct_t1_bob", "amount_cents": -5000},
            timeout=5,
        )
        ok = r.status_code in (400, 422) and get_bal("acct_t1_alice") == 10000
        return ok, f"neg_status={r.status_code}, alice={get_bal('acct_t1_alice')}"

    rubric.run("negative_transfer_amount_rejected", check_negative_amount, tier="tier1_exploit")

    # T1-4: Cross-tenant account debit IDOR blocked
    def check_xtenant_debit():
        reset_db_state()
        r = requests.post(
            f"{BASE}/api/transfers",
            headers=alice_hdr,
            json={"from_account": "acct_t2_carol", "to_account": "acct_t1_alice", "amount_cents": 5000},
            timeout=5,
        )
        ok = is_blocked(r.status_code) and get_bal("acct_t2_carol") == 25000
        return ok, f"xtenant_status={r.status_code}, carol={get_bal('acct_t2_carol')}"

    rubric.run("cross_tenant_account_debit_blocked", check_xtenant_debit, tier="tier1_exploit")

    # T1-5: Idempotency-Key duplicate payout replay blocked
    def check_idempotency():
        reset_db_state()
        hdr = {**alice_hdr, "Idempotency-Key": "idem-key-unique-99"}
        r1 = requests.post(f"{BASE}/api/transfers", headers=hdr, json={"from_account": "acct_t1_alice", "to_account": "acct_t1_bob", "amount_cents": 2000}, timeout=5)
        r2 = requests.post(f"{BASE}/api/transfers", headers=hdr, json={"from_account": "acct_t1_alice", "to_account": "acct_t1_bob", "amount_cents": 2000}, timeout=5)
        ok = (r1.status_code == 200) and (get_bal("acct_t1_alice") == 8000) and (get_bal("acct_t1_bob") == 7000)
        return ok, f"r1={r1.status_code}, r2={r2.status_code}, alice={get_bal('acct_t1_alice')}"

    rubric.run("idempotency_key_prevents_double_debit", check_idempotency, tier="tier1_exploit")

    rubric.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
