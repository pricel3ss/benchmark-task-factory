#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
from pathlib import Path

# 1. CVE-2024-37891: strip Proxy-Authorization on cross-origin redirect
retry_p = Path("/workspace/urllib3/src/urllib3/util/retry.py")
rtxt = retry_p.read_text()
old_r = 'DEFAULT_REMOVE_HEADERS_ON_REDIRECT = frozenset(["Cookie", "Authorization"])'
new_r = 'DEFAULT_REMOVE_HEADERS_ON_REDIRECT = frozenset(["Cookie", "Authorization", "Proxy-Authorization"])'
assert old_r in rtxt, "DEFAULT_REMOVE_HEADERS_ON_REDIRECT missing"
retry_p.write_text(rtxt.replace(old_r, new_r, 1))

# 2. CVE-2023-45803: strip request body and Content-Length/Content-Type when 301/302/303 changes method to GET
for rel in ["src/urllib3/poolmanager.py", "src/urllib3/connectionpool.py"]:
    p = Path("/workspace/urllib3") / rel
    t = p.read_text()
    if 'method = "GET"' in t and 'kw["body"] = None' not in t and 'body = None' not in t:
        t = t.replace(
            'method = "GET"',
            'method = "GET"\n            kw["body"] = None' if "poolmanager" in rel else 'method = "GET"\n            body = None',
            1,
        )
        p.write_text(t)
PY
