#!/usr/bin/env python3
"""Free test for the upload fault that kills model runs on this Mac's Docker (found 2026-12-06).

POSTs a large JSON body N times over one reused TLS connection and counts how each attempt ends.
No credentials are sent: openrouter.ai answers 401, postman-echo.com answers 200. Both are a clean
result. The fault shows as `ERR SSLError` with "bad record mac": the server received a corrupted
upload and dropped the connection. Bun-based agents (opencode) report the same event as
`EPROTO: The TLS handshake failed`.

Run it in a container and on the machine itself, and compare:

  docker run --rm -v "$PWD/benchmarks/lender-deals-v1/_build":/p:ro python:3.11-slim-bookworm \
      python3 /p/net_upload_probe.py postman-echo.com /post 100 400
  python3 -I benchmarks/lender-deals-v1/_build/net_upload_probe.py postman-echo.com /post 100 400

A healthy network gives 100 of 100 clean. On 2026-12-06 containers on OrbStack 2.2.5 lost 8 to 17
of every 100 uploads of 400 KB; the Mac itself lost none of 200.

Arguments: host path count body_kb [tls12|tls13]
"""
import http.client
import json
import ssl
import sys
import time

host, path, n, kb = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
mode = sys.argv[5] if len(sys.argv) > 5 else ""
body = json.dumps({"model": "probe/none", "stream": True, "messages": [
    {"role": "user", "content": "loan model cell sheet value rate " * (kb * 1024 // 33)}]}).encode()
ctx = ssl.create_default_context()
if mode == "tls12":
    ctx.maximum_version = ssl.TLSVersion.TLSv1_2
if mode == "tls13":
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3


def new():
    return http.client.HTTPSConnection(host, context=ctx, timeout=40)


conn, counts, msgs, t0 = new(), {}, {}, time.time()
for _ in range(n):
    try:
        conn.request("POST", path, body=body, headers={"content-type": "application/json"})
        r = conn.getresponse()
        r.read()
        k = "http %d" % r.status
    except Exception as e:  # count every kind of failure, then carry on with a new connection
        k = "ERR " + type(e).__name__
        m = str(e)[:90]
        msgs[m] = msgs.get(m, 0) + 1
        try:
            conn.close()
        except Exception:
            pass
        conn = new()
    counts[k] = counts.get(k, 0) + 1
failed = sum(v for k, v in counts.items() if k.startswith("ERR"))
print(f"{host} | {n} uploads of {len(body) // 1024} KB | {int(time.time() - t0)}s | failed {failed} | {counts} | {msgs}")
sys.exit(1 if failed else 0)
