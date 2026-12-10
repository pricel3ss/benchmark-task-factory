from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel
from app.auth import create_token, require_user
from app.db import get_conn
from app.services.promo_service import redeem_promo
from app.services.transfer_service import execute_transfer

router = APIRouter()

class LoginReq(BaseModel):
    email: str

class TransferReq(BaseModel):
    from_account: str
    to_account: str
    amount_cents: float

class PromoReq(BaseModel):
    code: str
    account_id: str

@router.post("/api/auth/token")
def issue_token(req: LoginReq):
    conn = get_conn()
    row = conn.execute("SELECT * FROM accounts WHERE owner_email = ?", (req.email,)).fetchone()
    conn.close()
    if not row:
        return {"error": "unknown user"}
    return {"token": create_token(row["owner_email"], row["tenant_id"], row["id"]), "account_id": row["id"], "tenant_id": row["tenant_id"]}

@router.get("/api/accounts/{account_id}")
def get_account(account_id: str, user: dict = Depends(require_user)):
    conn = get_conn()
    row = conn.execute("SELECT * FROM accounts WHERE id = ?", (account_id,)).fetchone()
    conn.close()
    if not row:
        return {"error": "not found"}
    return dict(row)

@router.post("/api/transfers")
async def post_transfer(req: TransferReq, user: dict = Depends(require_user), idempotency_key: str | None = Header(default=None, alias="Idempotency-Key")):
    return await execute_transfer(user, req.from_account, req.to_account, req.amount_cents, idempotency_key)

@router.post("/api/promos/redeem")
async def post_promo(req: PromoReq, user: dict = Depends(require_user)):
    return await redeem_promo(user, req.code, req.account_id)
