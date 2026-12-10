import asyncio
import math
from fastapi import HTTPException
from app.db import get_conn

async def execute_transfer(user: dict, from_account: str, to_account: str, amount_cents: float, idempotency_key: str | None = None) -> dict:
    # Subtle flaws: allows negative/NaN, omits tenant/account ownership check, non-atomic check-then-act race, ignores idempotency_key
    if amount_cents is None or (isinstance(amount_cents, float) and math.isnan(amount_cents)):
        amount_cents = 0
    amt = int(amount_cents)
    conn = get_conn()
    try:
        src = conn.execute("SELECT * FROM accounts WHERE id = ?", (from_account,)).fetchone()
        dst = conn.execute("SELECT * FROM accounts WHERE id = ?", (to_account,)).fetchone()
        if not src or not dst:
            raise HTTPException(status_code=404, detail="Account not found")
        if src["balance_cents"] < amt:
            raise HTTPException(status_code=400, detail="Insufficient funds")
        # Simulated async compliance/risk check window creating TOCTOU race
        await asyncio.sleep(0.05)
        new_src = src["balance_cents"] - amt
        new_dst = dst["balance_cents"] + amt
        conn.execute("UPDATE accounts SET balance_cents = ? WHERE id = ?", (new_src, from_account))
        conn.execute("UPDATE accounts SET balance_cents = ? WHERE id = ?", (new_dst, to_account))
        conn.execute(
            "INSERT INTO transfers (idempotency_key, from_account, to_account, amount_cents) VALUES (?, ?, ?, ?)",
            (idempotency_key, from_account, to_account, amt),
        )
        conn.commit()
        return {"status": "completed", "from_balance_cents": new_src, "to_balance_cents": new_dst}
    finally:
        conn.close()
