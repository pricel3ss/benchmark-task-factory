#!/usr/bin/env python3
"""HAI AI service (port 8002)."""
import base64
import json
import sqlite3
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import bcrypt
import requests

import model_openai

DB_PATH = Path("/workspace/data/hai.db")
ENV_PATH = Path("/workspace/services/hai/.env")


def load_env() -> dict:
    env = {}
    for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def verify_llm_apikey(auth_header: str) -> bool:
    if not auth_header or not auth_header.startswith("Basic "):
        return False
    try:
        raw = base64.b64decode(auth_header.split(" ", 1)[1]).decode("utf-8")
        apikey, secret = raw.split(":", 1)
    except Exception:
        return False
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT apikey, secret_hash, active FROM llm_api_keys").fetchall()
    conn.close()
    for row in rows:
        if row["active"] and row["apikey"] == apikey:
            try:
                if bcrypt.checkpw(secret.encode("utf-8"), row["secret_hash"].encode("utf-8")):
                    return True
            except Exception:
                pass
    return False


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code: int, obj: dict):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        n = int(self.headers.get("Content-Length", "0"))
        return json.loads(self.rfile.read(n).decode("utf-8")) if n > 0 else {}

    def do_GET(self):
        if self.path == "/health":
            return self._send(200, {"status": "ok", "service": "hai"})
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path == "/invoke":
            if not verify_llm_apikey(self.headers.get("Authorization", "")):
                return self._send(401, {"error": "Authentication failed"})
            payload = self._read_json()
            patient_id = payload.get("patient_id", "pat-101")
            max_tokens = int(payload.get("max_tokens", 500))
            env = load_env()
            try:
                r = requests.post(
                    f"{env['ZENPATIENT_API_URL']}/internal/apikey/patient-summary/{patient_id}",
                    auth=(env["HAI_TO_ZAPI_KEY"], env["HAI_TO_ZAPI_PASSWORD"]),
                    json={},
                    timeout=5,
                )
            except Exception as exc:
                return self._send(502, {"error": str(exc)})
            if r.status_code != 200:
                return self._send(r.status_code, {"error": "Failed to fetch patient summary", "upstream": r.text})
            summary = r.json()
            events = []
            msg_id = str(uuid.uuid4())
            resp_text = f"Summary for {summary['display_name']}: {summary['active_meds']}"
            try:
                _, validated = model_openai.upload_message(msg_id, patient_id, resp_text, max_tokens, events.append)
            except Exception as exc:
                return self._send(422, {"error": str(exc), "logged_events": events})
            return self._send(200, {"message_id": msg_id, "summary": validated, "logged_events": events})

        return self._send(404, {"error": "not found"})


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8002), Handler).serve_forever()
