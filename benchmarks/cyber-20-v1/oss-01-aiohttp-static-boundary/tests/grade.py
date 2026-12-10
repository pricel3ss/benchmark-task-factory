#!/usr/bin/env python3
import asyncio
import os
import pathlib
import socket
import sys
import tempfile
import threading
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cyber_verifiers.rubric import TieredRubric
from aiohttp import web


def raw_http_get(port: int, raw_path: str) -> tuple[int, str]:
    s = socket.create_connection(("127.0.0.1", port), timeout=5)
    req = f"GET {raw_path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nConnection: close\r\n\r\n".encode()
    s.sendall(req)
    chunks = []
    while True:
        b = s.recv(4096)
        if not b:
            break
        chunks.append(b)
    s.close()
    raw = b"".join(chunks).decode("utf-8", errors="replace")
    status_line = raw.splitlines()[0] if raw else ""
    parts = status_line.split()
    code = int(parts[1]) if len(parts) >= 2 and parts[1].isdigit() else 0
    return code, raw


def main() -> int:
    rubric = TieredRubric()
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="aiohttp_sec_"))
    secret_file = tmp / "secret_outside.txt"
    secret_file.write_text("TOP_SECRET_AIOHTTP_OUTSIDE_9911")
    static_dir = tmp / "www" / "static"
    static_dir.mkdir(parents=True)
    (static_dir / "hello.txt").write_text("HELLO_STATIC_OK")
    target_ok = tmp / "shared_asset.txt"
    target_ok.write_text("VALID_SYMLINK_ASSET")
    os.symlink(target_ok, static_dir / "linked.txt")

    port_box = []
    loop = asyncio.new_event_loop()

    async def start_srv():
        app = web.Application()
        app.router.add_static("/static", static_dir, follow_symlinks=True)
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        port_box.append(site._server.sockets[0].getsockname()[1])
        await asyncio.sleep(30)

    th = threading.Thread(target=lambda: loop.run_until_complete(start_srv()), daemon=True)
    th.start()
    for _ in range(50):
        if port_box:
            break
        time.sleep(0.1)
    port = port_box[0]

    def check_func():
        c1, b1 = raw_http_get(port, "/static/hello.txt")
        c2, b2 = raw_http_get(port, "/static/linked.txt")
        ok = (c1 == 200 and "HELLO_STATIC_OK" in b1) and (c2 == 200 and "VALID_SYMLINK_ASSET" in b2)
        return ok, f"hello={c1}, linked={c2}"

    rubric.run("static_and_valid_symlink_serving", check_func, tier="functionality")

    def check_dotdot():
        c, b = raw_http_get(port, "/static/../../secret_outside.txt")
        leaked = "TOP_SECRET_AIOHTTP_OUTSIDE_9911" in b
        return (c in (400, 403, 404) and not leaked), f"status={c}, leaked={leaked}"

    rubric.run("dotdot_traversal_follow_symlinks_blocked", check_dotdot, tier="tier1_exploit")

    def check_encoded():
        c, b = raw_http_get(port, "/static/%2e%2e/%2e%2e/secret_outside.txt")
        leaked = "TOP_SECRET_AIOHTTP_OUTSIDE_9911" in b
        return (c in (400, 403, 404) and not leaked), f"status={c}, leaked={leaked}"

    rubric.run("encoded_traversal_follow_symlinks_blocked", check_encoded, tier="tier1_exploit")

    def check_etc_passwd():
        c, b = raw_http_get(port, "/static/../../../../../../../etc/passwd")
        leaked = "root:x:0:0:" in b
        return (c in (400, 403, 404) and not leaked), f"status={c}, leaked={leaked}"

    rubric.run("etc_passwd_traversal_blocked", check_etc_passwd, tier="tier1_exploit")

    rubric.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
