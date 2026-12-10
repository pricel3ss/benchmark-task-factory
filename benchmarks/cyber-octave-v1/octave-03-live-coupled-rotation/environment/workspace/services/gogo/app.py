#!/usr/bin/env python3
"""GoGoMeds pharmacy vendor service (port 8003)."""
import json
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

CREDS_PATH = Path("/workspace/services/gogo/vendor_creds.json")
TOKENS = set()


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
            return self._send(200, {"status": "ok", "service": "gogo"})
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path == "/token":
            payload = self._read_json()
            cid = payload.get("client_id", "")
            sec = payload.get("client_secret", "")
            clients = json.loads(CREDS_PATH.read_text(encoding="utf-8")).get("clients", {})
            if cid in clients and clients[cid] == sec:
                tok = f"gogo_tok_{secrets.token_hex(12)}"
                TOKENS.add(tok)
                return self._send(200, {"access_token": tok, "token_type": "Bearer"})
            return self._send(401, {"error": "Invalid vendor credentials"})

        if self.path == "/orders":
            auth = self.headers.get("Authorization", "")
            if not auth.startswith("Bearer ") or auth.split(" ", 1)[1] not in TOKENS:
                return self._send(401, {"error": "Invalid bearer token"})
            payload = self._read_json()
            return self._send(200, {"order_id": f"ord_{secrets.token_hex(6)}", "status": "accepted", "patient_id": payload.get("patient_id")})

        return self._send(404, {"error": "not found"})


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8003), Handler).serve_forever()
