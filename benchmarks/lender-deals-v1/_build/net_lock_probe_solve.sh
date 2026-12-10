#!/usr/bin/env bash
# Network probe only: tries to reach the web from inside the agent phase and prints what happened.
set +e
echo "NETPROBE start"
python3 - <<'PY'
import socket, urllib.request
for h in ("example.com", "pypi.org", "openrouter.ai"):
    try:
        print("dns", h, "RESOLVED", socket.gethostbyname(h))
    except Exception as e:
        print("dns", h, "FAILED", type(e).__name__, e)
for host, port in (("1.1.1.1", 443), ("8.8.8.8", 53)):
    try:
        s = socket.create_connection((host, port), timeout=8); s.close()
        print("tcp", host, port, "CONNECTED")
    except Exception as e:
        print("tcp", host, port, "FAILED", type(e).__name__, e)
for u in ("https://example.com", "https://pypi.org/simple/", "https://openrouter.ai/api/v1/models"):
    try:
        r = urllib.request.urlopen(u, timeout=10)
        print("https", u, "FETCHED", r.status)
    except Exception as e:
        print("https", u, "FAILED", type(e).__name__, e)
PY
echo "NETPROBE end"
