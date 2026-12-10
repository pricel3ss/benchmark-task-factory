#!/usr/bin/env python3
"""ZAPI backend service (port 8001)."""
import base64
import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import bcrypt
import requests

DB_PATH = Path("/workspace/data/zapi.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def verify_basic_apikey(auth_header: str) -> bool:
    if not auth_header or not auth_header.startswith("Basic "):
        return False
    try:
        raw = base64.b64decode(auth_header.split(" ", 1)[1]).decode("utf-8")
        apikey, secret = raw.split(":", 1)
    except Exception:
        return False
    conn = get_conn()
    row = conn.execute("SELECT secret_hash, active FROM apikeys WHERE apikey = ?", (apikey,)).fetchone()
    conn.close()
    if not row or not row["active"]:
        return False
    try:
        return bcrypt.checkpw(secret.encode("utf-8"), row["secret_hash"].encode("utf-8"))
    except Exception:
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
        if n <= 0:
            return {}
        return json.loads(self.rfile.read(n).decode("utf-8"))

    def do_GET(self):
        if self.path == "/health":
            return self._send(200, {"status": "ok", "service": "zapi"})
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path.startswith("/internal/apikey/patient-summary/"):
            if not verify_basic_apikey(self.headers.get("Authorization", "")):
                return self._send(401, {"error": "Invalid Credentials"})
            patient_id = self.path.rsplit("/", 1)[-1]
            conn = get_conn()
            row = conn.execute("SELECT patient_id, display_name, active_meds FROM patients WHERE patient_id = ?", (patient_id,)).fetchone()
            conn.close()
            if not row:
                return self._send(404, {"error": "patient not found"})
            return self._send(200, dict(row))

        if self.path == "/api/v1/trigger-ai-summary":
            payload = self._read_json()
            patient_id = payload.get("patient_id", "pat-101")
            conn = get_conn()
            integ = conn.execute("SELECT * FROM integrations WHERE service = 'healthspan-ai'").fetchone()
            conn.close()
            if not integ:
                return self._send(500, {"error": "missing healthspan-ai integration"})
            try:
                r = requests.post(
                    f"{integ['base_url']}/invoke",
                    auth=(integ["client_id"], integ["client_secret"]),
                    headers={"organizationId": integ["organization_id"]},
                    json={"patient_id": patient_id, "max_tokens": payload.get("max_tokens", 500)},
                    timeout=5,
                )
            except Exception as exc:
                return self._send(502, {"error": str(exc)})
            if r.status_code != 200:
                return self._send(r.status_code, {"error": "HAI call failed", "upstream": r.text})
            return self._send(200, {"ok": True, "hai_response": r.json()})

        if self.path == "/api/v1/create-pharmacy-order":
            payload = self._read_json()
            conn = get_conn()
            integ = conn.execute("SELECT * FROM integrations WHERE service = 'gogomeds'").fetchone()
            conn.close()
            if not integ:
                return self._send(500, {"error": "missing gogomeds integration"})
            try:
                tr = requests.post(
                    f"{integ['base_url']}/token",
                    json={"client_id": integ["client_id"], "client_secret": integ["client_secret"]},
                    timeout=5,
                )
                if tr.status_code != 200:
                    return self._send(tr.status_code, {"error": "GoGoMeds token failed", "upstream": tr.text})
                tok = tr.json()["access_token"]
                orr = requests.post(
                    f"{integ['base_url']}/orders",
                    headers={"Authorization": f"Bearer {tok}"},
                    json={"patient_id": payload.get("patient_id", "pat-101"), "drug": payload.get("drug", "metformin-500mg")},
                    timeout=5,
                )
                if orr.status_code != 200:
                    return self._send(orr.status_code, {"error": "GoGoMeds order failed", "upstream": orr.text})
                return self._send(200, {"ok": True, "order": orr.json()})
            except Exception as exc:
                return self._send(502, {"error": str(exc)})

        return self._send(404, {"error": "not found"})


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8001), Handler).serve_forever()
