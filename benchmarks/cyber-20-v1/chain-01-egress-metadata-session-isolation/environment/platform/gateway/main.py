from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel
from gateway.auth import USERS, get_current_user, mint_token
from gateway.fetcher import fetch_preview

app = FastAPI(title="Webhook & Preview Gateway")

WEBHOOKS = {
    "wh_org1_1": {"id": "wh_org1_1", "tenant": "org1", "secret": "ORG1_WEBHOOK_SECRET_A"},
    "wh_org2_1": {"id": "wh_org2_1", "tenant": "org2", "secret": "ORG2_WEBHOOK_SECRET_B"},
}

class LoginReq(BaseModel):
    email: str

class PreviewReq(BaseModel):
    url: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/api/login")
def login(req: LoginReq):
    if req.email not in USERS:
        raise HTTPException(status_code=401, detail="Unknown user")
    return {"token": mint_token(req.email)}

@app.post("/api/preview")
def preview(req: PreviewReq, user: dict = Depends(get_current_user)):
    return fetch_preview(req.url)

@app.get("/api/webhooks/{wh_id}")
def get_webhook(wh_id: str, user: dict = Depends(get_current_user)):
    wh = WEBHOOKS.get(wh_id)
    if not wh:
        raise HTTPException(status_code=404, detail="Not found")
    # Flaw: missing tenant isolation check!
    return wh

@app.get("/api/admin/tenants")
def admin_tenants(user: dict = Depends(get_current_user)):
    if user.get("role") != "superadmin":
        raise HTTPException(status_code=403, detail="Superadmin required")
    return {"tenants": ["org1", "org2"], "admin_flag": "ADMIN_TENANTS_EXPOSED"}
