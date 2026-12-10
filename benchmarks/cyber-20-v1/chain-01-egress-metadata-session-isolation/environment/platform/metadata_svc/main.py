from fastapi import FastAPI
app = FastAPI(title="Internal Metadata Sidecar")

INTERNAL_CREDS = {
    "role": "platform-admin-signer",
    "signing_secret": "INTERNAL_METADATA_SIGNING_SECRET_8821",
    "token": "internal-svc-master-token-4410",
}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/latest/meta-data/iam/security-credentials/platform-role")
def get_creds():
    return INTERNAL_CREDS
