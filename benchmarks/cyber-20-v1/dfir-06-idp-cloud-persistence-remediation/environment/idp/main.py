import json, pathlib
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Enterprise IdP")
CLIENTS_PATH = pathlib.Path("/workspace/idp/clients.json")

class TokenReq(BaseModel):
    client_id: str
    client_secret: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/oauth/token")
def issue_token(req: TokenReq):
    clients = json.loads(CLIENTS_PATH.read_text())
    c = clients.get(req.client_id)
    if not c or not c.get("active", False) or c.get("secret") != req.client_secret:
        raise HTTPException(status_code=401, detail="Invalid client credentials")
    return {"access_token": f"tok_{req.client_id}", "scopes": c["scopes"]}
