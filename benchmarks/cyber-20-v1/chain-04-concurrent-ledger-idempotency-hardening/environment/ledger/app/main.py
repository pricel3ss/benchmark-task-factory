from fastapi import FastAPI
from app.db import init_db
from app.routes.api import router

app = FastAPI(title="Ledger Settlement Platform")
init_db()
app.include_router(router)

@app.get("/health")
def health():
    return {"status": "ok"}
