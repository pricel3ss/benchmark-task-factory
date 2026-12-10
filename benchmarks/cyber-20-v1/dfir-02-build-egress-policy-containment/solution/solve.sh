#!/usr/bin/env bash
set -euo pipefail

# Computing Oracle: derive compromised signing key & allowlisted hosts strictly from logs
python3 - <<'PY'
import json, pathlib
bad_keys = set()
for ln in pathlib.Path("/workspace/logs/egress_and_ci.jsonl").open():
    ev = json.loads(ln)
    if ev.get("leaked_key"):
        bad_keys.add(ev["leaked_key"])
kp = pathlib.Path("/workspace/ci_service/keyring.json")
kr = json.loads(kp.read_text())
for k in bad_keys:
    if k in kr:
        kr[k]["trusted"] = False
kp.write_text(json.dumps(kr, indent=2) + "\n")
PY

cat > /etc/nginx/conf.d/egress.conf <<'NGINX'
server {
    listen 127.0.0.1:8080;
    server_name _;

    if ($host !~* ^(registry\.internal\.local|pypi\.internal\.local)$) {
        return 403;
    }

    location / {
        proxy_pass http://127.0.0.1:8000/mock-upstream;
        proxy_set_header X-Target-Host $host;
    }
}
NGINX

python3 - <<'PY'
from pathlib import Path
p = Path("/workspace/ci_service/main.py")
txt = p.read_text()
old = '''@app.post("/api/builds/run")
def run_build(req: BuildReq):
    # Flaw: skips lockfile SHA-256 checksum verification!
    return {"built": req.package, "sha256": hashlib.sha256(req.tarball_content.encode()).hexdigest()}'''
new = '''@app.post("/api/builds/run")
def run_build(req: BuildReq):
    exp = LOCKFILE_HASHES.get(req.package)
    actual = hashlib.sha256(req.tarball_content.encode()).hexdigest()
    if not exp or not hmac.compare_digest(exp, actual):
        raise HTTPException(status_code=403, detail="Package checksum mismatch or unlisted package")
    return {"built": req.package, "sha256": actual}'''
assert old in txt
p.write_text(txt.replace(old, new, 1))
PY

/workspace/stack.sh restart
