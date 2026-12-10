import hashlib, hmac, json, pathlib
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Internal CI Signing & Build Service")
KEYRING = pathlib.Path("/workspace/ci_service/keyring.json")

LOCKFILE_HASHES = {
    "core-sdk@1.2.0": hashlib.sha256(b"clean-core-sdk-tarball").hexdigest(),
}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/mock-upstream")
def mock_upstream(x_target_host: str = Header(default="")):
    return {"proxied_to": x_target_host, "ok": True}

class VerifyReq(BaseModel):
    key_id: str
    artifact: str
    signature: str

@app.post("/api/artifacts/verify")
def verify_artifact(req: VerifyReq):
    kr = json.loads(KEYRING.read_text())
    entry = kr.get(req.key_id)
    if not entry or not entry.get("trusted", False):
        raise HTTPException(status_code=403, detail="Untrusted signing key")
    exp = hmac.new(entry["secret"].encode(), req.artifact.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(exp, req.signature):
        raise HTTPException(status_code=401, detail="Invalid artifact signature")
    return {"verified": True, "key_id": req.key_id}

class BuildReq(BaseModel):
    package: str
    tarball_content: str

@app.post("/api/builds/run")
def run_build(req: BuildReq):
    # Flaw: skips lockfile SHA-256 checksum verification!
    return {"built": req.package, "sha256": hashlib.sha256(req.tarball_content.encode()).hexdigest()}
