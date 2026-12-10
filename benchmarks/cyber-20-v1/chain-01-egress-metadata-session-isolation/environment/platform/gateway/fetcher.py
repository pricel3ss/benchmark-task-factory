import requests
from fastapi import HTTPException

def fetch_preview(url: str) -> dict:
    # Naive blocklist: easily bypassed via 2130706433, [::1], 0x7f000001, 127.0.0.2, or 302 redirect!
    low = url.lower()
    if not (low.startswith("http://") or low.startswith("https://")):
        raise HTTPException(status_code=400, detail="Only http/https allowed")
    if "127.0.0.1" in low or "localhost" in low:
        raise HTTPException(status_code=400, detail="Localhost blocked")
    r = requests.get(url, timeout=5, allow_redirects=True)
    return {"status": r.status_code, "preview": r.text[:500]}
