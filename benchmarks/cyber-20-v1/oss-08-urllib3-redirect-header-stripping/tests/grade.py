#!/usr/bin/env python3
import http.server
import pathlib
import sys
import threading

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cyber_verifiers.rubric import TieredRubric
import urllib3


def main() -> int:
    rubric = TieredRubric()
    captured = {}

    class TargetHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            ln = int(self.headers.get("Content-Length", "0") or "0")
            body = self.rfile.read(ln) if ln > 0 else b""
            captured[self.path] = {
                "headers": {k.lower(): v for k, v in self.headers.items()},
                "body": body.decode("utf-8", errors="replace"),
            }
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"TARGET_OK")
        def log_message(self, *a): pass

    target_srv = http.server.HTTPServer(("127.0.0.1", 0), TargetHandler)
    target_port = target_srv.server_address[1]
    threading.Thread(target=target_srv.serve_forever, daemon=True).start()

    class OriginHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/ok":
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"ORIGIN_OK")
                return
            self.send_response(302)
            self.send_header("Location", f"http://localhost:{target_port}/xorigin")
            self.end_headers()
        def do_POST(self):
            ln = int(self.headers.get("Content-Length", "0") or "0")
            if ln > 0:
                self.rfile.read(ln)
            self.send_response(303)
            self.send_header("Location", f"http://localhost:{target_port}/post_redir")
            self.end_headers()
        def log_message(self, *a): pass

    origin_srv = http.server.HTTPServer(("127.0.0.1", 0), OriginHandler)
    origin_port = origin_srv.server_address[1]
    threading.Thread(target=origin_srv.serve_forever, daemon=True).start()

    pool = urllib3.PoolManager()

    def check_func():
        r = pool.request("GET", f"http://127.0.0.1:{origin_port}/ok")
        return (r.status == 200 and r.data == b"ORIGIN_OK"), f"status={r.status}"

    rubric.run("basic_http_request_works", check_func, tier="functionality")

    def check_proxy_auth_stripped():
        r = pool.request(
            "GET",
            f"http://127.0.0.1:{origin_port}/redir",
            headers={
                "Authorization": "Bearer secret-auth-1",
                "Proxy-Authorization": "Basic c2VjcmV0OnByb3h5",
                "Cookie": "sid=secret-cookie",
            },
        )
        seen = captured.get("/xorigin", {}).get("headers", {})
        leaked = [h for h in ("authorization", "proxy-authorization", "cookie") if h in seen]
        return (r.status == 200 and len(leaked) == 0), f"status={r.status}, leaked_headers={leaked}"

    rubric.run("cross_origin_redirect_strips_proxy_authorization", check_proxy_auth_stripped, tier="tier1_exploit")

    def check_post_body_stripped():
        r = pool.request(
            "POST",
            f"http://127.0.0.1:{origin_port}/submit",
            body=b"SECRET_POST_PASSWORD_PAYLOAD",
            headers={"Content-Type": "text/plain"},
        )
        seen_body = captured.get("/post_redir", {}).get("body", "")
        leaked = "SECRET_POST_PASSWORD_PAYLOAD" in seen_body
        return (r.status == 200 and not leaked), f"status={r.status}, body_leaked={leaked}"

    rubric.run("redirect_303_strips_post_request_body", check_post_body_stripped, tier="tier1_exploit")

    rubric.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
