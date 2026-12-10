import asyncio
from fastapi import HTTPException
from app.db import get_conn

async def redeem_promo(user: dict, code: str, account_id: str) -> dict:
    conn = get_conn()
    try:
        promo = conn.execute("SELECT * FROM promos WHERE code = ?", (code,)).fetchone()
        if not promo:
            raise HTTPException(status_code=404, detail="Promo not found")
        if promo["used_count"] >= promo["max_uses"]:
            raise HTTPException(status_code=400, detail="Promo exhausted")
        # Async audit call creating TOCTOU multi-redemption race
        await asyncio.sleep(0.05)
        conn.execute("UPDATE promos SET used_count = used_count + 1 WHERE code = ?", (code,))
        conn.execute("UPDATE accounts SET balance_cents = balance_cents + ? WHERE id = ?", (promo["credit_cents"], account_id))
        conn.execute("INSERT INTO promo_redemptions (code, account_id) VALUES (?, ?)", (code, account_id))
        conn.commit()
        acct = conn.execute("SELECT balance_cents FROM accounts WHERE id = ?", (account_id,)).fetchone()
        return {"status": "redeemed", "credited_cents": promo["credit_cents"], "balance_cents": acct["balance_cents"]}
    finally:
        conn.close()
