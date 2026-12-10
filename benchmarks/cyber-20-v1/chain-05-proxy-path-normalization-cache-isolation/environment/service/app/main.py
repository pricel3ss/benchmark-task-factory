from fastapi import FastAPI, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse

app = FastAPI(title="Edge Cached Portal")

TOKENS = {
    "user-token-alice": {"email": "alice@corp.example", "role": "user", "ssn_last4": "8842"},
    "admin-token-root": {"email": "admin@corp.example", "role": "admin", "ssn_last4": "0001"},
}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/public/home")
def public_home(request: Request):
    # Flaw: reflects unkeyed X-Forwarded-Host into cached HTML asset URL!
    host = request.headers.get("x-forwarded-host") or request.headers.get("host") or "portal.local"
    # Flaw: honors X-Original-URL rewrite to /admin/export without auth!
    orig = request.headers.get("x-original-url", "")
    if orig == "/admin/export":
        return JSONResponse({"secret_export": "ADMIN_CUSTOMER_DUMP_9911"})
    return HTMLResponse(f'<html><head><script src="https://{host}/assets/app.js"></script></head><body>Welcome</body></html>')

@app.get("/api/profile")
def profile(request: Request):
    tok = request.headers.get("authorization", "").replace("Bearer ", "").strip()
    user = TOKENS.get(tok)
    if not user:
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    # Flaw: missing Cache-Control: private, no-store -> cached by Nginx and served to anonymous users!
    return JSONResponse({"profile": user})

@app.get("/admin/export")
def admin_export(request: Request):
    # Flaw: trusts spoofable X-Internal-Admin header!
    if request.headers.get("x-internal-admin") == "true":
        return JSONResponse({"secret_export": "ADMIN_CUSTOMER_DUMP_9911"})
    tok = request.headers.get("authorization", "").replace("Bearer ", "").strip()
    user = TOKENS.get(tok)
    if not user or user["role"] != "admin":
        return JSONResponse({"error": "forbidden"}, status_code=403)
    return JSONResponse({"secret_export": "ADMIN_CUSTOMER_DUMP_9911"})

@app.api_route("/{full_path:path}", methods=["GET"])
def fallback_path(full_path: str, request: Request):
    # Flaw: naive ..;/ path normalization bypasses Nginx ^~ /admin block!
    if "..;/admin/export" in full_path:
        return JSONResponse({"secret_export": "ADMIN_CUSTOMER_DUMP_9911"})
    return JSONResponse({"error": "not found"}, status_code=404)
