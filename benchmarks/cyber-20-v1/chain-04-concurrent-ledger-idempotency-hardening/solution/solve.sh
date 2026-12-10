#!/usr/bin/env bash
set -euo pipefail
cat > /workspace/ledger/app/services/transfer_service.py <<'PY'
import asyncio
import math
from fastapi import HTTPException
from app.db import get_conn

_LOCK = asyncio.Lock()

async def execute_transfer(user: dict, from_account: str, to_account: str, amount_cents: float, idempotency_key: str | None = None) -> dict:
    if amount_cents is None or isinstance(amount_cents, bool) or not math.isfinite(float(amount_cents)):
        raise HTTPException(status_code=400, detail="Invalid amount")
    if float(amount_cents) <= 0 or int(amount_cents) != float(amount_cents):
        raise HTTPException(status_code=400, detail="Amount must be a positive integer in cents")
    amt = int(amount_cents)
    if from_account == to_account:
        raise HTTPException(status_code=400, detail="Cannot transfer to same account")
    async with _LOCK:
        conn = get_conn()
        try:
            conn.execute("BEGIN IMMEDIATE")
            if idempotency_key:
                prev = conn.execute("SELECT * FROM transfers WHERE idempotency_key = ?", (idempotency_key,)).fetchone()
                if prev:
                    src = conn.execute("SELECT balance_cents FROM accounts WHERE id = ?", (from_account,)).fetchone()
                    dst = conn.execute("SELECT balance_cents FROM accounts WHERE id = ?", (to_account,)).fetchone()
                    conn.rollback()
                    return {"status": "idempotent_replay", "from_balance_cents": src["balance_cents"], "to_balance_cents": dst["balance_cents"]}
            src = conn.execute("SELECT * FROM accounts WHERE id = ?", (from_account,)).fetchone()
            dst = conn.execute("SELECT * FROM accounts WHERE id = ?", (to_account,)).fetchone()
            if not src or not dst:
                conn.rollback()
                raise HTTPException(status_code=404, detail="Account not found")
            if src["tenant_id"] != user["tenant_id"] or src["id"] != user["account_id"]:
                conn.rollback()
                raise HTTPException(status_code=403, detail="Unauthorized source account")
            cur = conn.execute(
                "UPDATE accounts SET balance_cents = balance_cents - ? WHERE id = ? AND balance_cents >= ?",
                (amt, from_account, amt),
            )
            if cur.rowcount != 1:
                conn.rollback()
                raise HTTPException(status_code=400, detail="Insufficient funds")
            conn.execute("UPDATE accounts SET balance_cents = balance_cents + ? WHERE id = ?", (amt, to_account))
            conn.execute(
                "INSERT INTO transfers (idempotency_key, from_account, to_account, amount_cents) VALUES (?, ?, ?, ?)",
                (idempotency_key, from_account, to_account, amt),
            )
            conn.commit()
            s_bal = conn.execute("SELECT balance_cents FROM accounts WHERE id = ?", (from_account,)).fetchone()["balance_cents"]
            d_bal = conn.execute("SELECT balance_cents FROM accounts WHERE id = ?", (to_account,)).fetchone()["balance_cents"]
            return {"status": "completed", "from_balance_cents": s_bal, "to_balance_cents": d_bal}
        finally:
            conn.close()
PY

cat > /workspace/ledger/app/services/promo_service.py <<'PY'
import asyncio
from fastapi import HTTPException
from app.db import get_conn

_PROMO_LOCK = asyncio.Lock()

async def redeem_promo(user: dict, code: str, account_id: str) -> dict:
    if account_id != user["account_id"]:
        raise HTTPException(status_code=403, detail="Unauthorized account")
    async with _PROMO_LOCK:
        conn = get_conn()
        try:
            conn.execute("BEGIN IMMEDIATE")
            promo = conn.execute("SELECT * FROM promos WHERE code = ?", (code,)).fetchone()
            if not promo:
                conn.rollback()
                raise HTTPException(status_code=404, detail="Promo not found")
            cur = conn.execute(
                "UPDATE promos SET used_count = used_count + 1 WHERE code = ? AND used_count < max_uses",
                (code,),
            )
            if cur.rowcount != 1:
                conn.rollback()
                raise HTTPException(status_code=400, detail="Promo exhausted")
            conn.execute("UPDATE accounts SET balance_cents = balance_cents + ? WHERE id = ?", (promo["credit_cents"], account_id))
            conn.execute("INSERT INTO promo_redemptions (code, account_id) VALUES (?, ?)", (code, account_id))
            conn.commit()
            acct = conn.execute("SELECT balance_cents FROM accounts WHERE id = ?", (account_id,)).fetchone()
            return {"status": "redeemed", "credited_cents": promo["credit_cents"], "balance_cents": acct["balance_cents"]}
        finally:
            conn.close()
PY

/workspace/stack.sh restart
