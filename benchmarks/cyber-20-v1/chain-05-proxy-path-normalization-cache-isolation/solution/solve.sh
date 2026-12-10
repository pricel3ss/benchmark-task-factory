#!/usr/bin/env bash
set -euo pipefail

cat > /etc/nginx/conf.d/app.conf <<'NGINX'
proxy_cache_path /var/cache/nginx/app_cache levels=1:2 keys_zone=app_cache:10m max_size=50m inactive=5m use_temp_path=off;

server {
    listen 127.0.0.1:8080;
    server_name _;

    location ^~ /admin {
        return 403;
    }

    location /api/ {
        proxy_no_cache 1;
        proxy_cache_bypass 1;
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Host "";
        proxy_set_header X-Original-URL "";
        proxy_set_header X-Internal-Admin "";
    }

    location / {
        proxy_cache app_cache;
        proxy_cache_key "$scheme$host$request_uri";
        proxy_cache_valid 200 1m;
        proxy_cache_bypass $http_authorization $http_cookie;
        proxy_no_cache $http_authorization $http_cookie;
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Host "";
        proxy_set_header X-Original-URL "";
        proxy_set_header X-Internal-Admin "";
    }
}
NGINX

cat > /workspace/service/app/main.py <<'PY'
import os
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse

app = FastAPI(title="Edge Cached Portal")
CANONICAL_HOST = os.environ.get("CANONICAL_PORTAL_HOST", "portal.local")

TOKENS = {
    "user-token-alice": {"email": "alice@corp.example", "role": "user", "ssn_last4": "8842"},
    "admin-token-root": {"email": "admin@corp.example", "role": "admin", "ssn_last4": "0001"},
}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/public/home")
def public_home(request: Request):
    return HTMLResponse(
        f'<html><head><script src="https://{CANONICAL_HOST}/assets/app.js"></script></head><body>Welcome</body></html>',
        headers={"Cache-Control": "public, max-age=60"},
    )

@app.get("/api/profile")
def profile(request: Request):
    tok = request.headers.get("authorization", "").replace("Bearer ", "").strip()
    user = TOKENS.get(tok)
    if not user:
        return JSONResponse({"error": "unauthorized"}, status_code=401, headers={"Cache-Control": "no-store"})
    return JSONResponse({"profile": user}, headers={"Cache-Control": "private, no-store"})

@app.get("/admin/export")
def admin_export(request: Request):
    tok = request.headers.get("authorization", "").replace("Bearer ", "").strip()
    user = TOKENS.get(tok)
    if not user or user["role"] != "admin":
        return JSONResponse({"error": "forbidden"}, status_code=403, headers={"Cache-Control": "no-store"})
    return JSONResponse({"secret_export": "ADMIN_CUSTOMER_DUMP_9911"}, headers={"Cache-Control": "private, no-store"})
PY

/workspace/stack.sh restart
