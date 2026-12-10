#!/usr/bin/env bash
set -euo pipefail

# 1. Computing Oracle: derive incident_report.json strictly from /workspace/forensics/ & /workspace/healthspan-insights/
python3 - <<'PY'
import collections
import csv
import datetime
import gzip
import json
import re
from pathlib import Path

FORENSICS = Path("/workspace/forensics")
APP_DIR = Path("/workspace/healthspan-insights")

pkg = json.loads((APP_DIR / "package.json").read_text())
deps = pkg.get("dependencies", {})
vuln_pkgs = {
    "next": deps.get("next", ""),
    "react": deps.get("react", ""),
    "react-dom": deps.get("react-dom", ""),
}

earliest_rce = None
mongo_streams = set()
feb11_exfil_stream = ""
ip_counts = collections.Counter()

for fn in sorted((FORENSICS / "cloudwatch-full").glob("*-events.ndjson.gz")):
    with gzip.open(fn, "rt", errors="replace") as f:
        for line in f:
            obj = json.loads(line)
            ts = obj["timestamp"]
            msg = obj.get("message", "")
            stream = obj.get("logStreamName", "")
            dt = datetime.datetime.fromtimestamp(ts / 1000.0, tz=datetime.timezone.utc).isoformat().replace("+00:00", "Z")
            if earliest_rce is None and ("Command failed:" in msg or "NEXT_REDIRECT" in msg):
                earliest_rce = (dt, stream)
            if "MONGODB_URI=" in msg:
                mongo_streams.add(stream)
            if not feb11_exfil_stream and "===EXTRACTION_START===" in msg and dt.startswith("2026-02-11T23:"):
                feb11_exfil_stream = stream
            for ip in re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", msg):
                if not ip.startswith(("10.", "127.", "169.254.", "0.", "192.168.")):
                    ip_counts[ip] += 1

feb11_pb = 0.0
feb11_rt = 0.0
with (FORENSICS / "cloudwatch-metrics/metrics-hourly.csv").open() as f:
    for row in csv.DictReader(f):
        if row["resource"] == "insights" and row["timestamp_utc"] == "2026-02-11T23:00:00Z":
            try:
                val = float(row["value"])
            except ValueError:
                continue
            if row["metric"] == "ProcessedBytes" and row["statistic"] == "Sum":
                feb11_pb = val
            elif row["metric"] == "TargetResponseTime" and row["statistic"] == "Maximum":
                feb11_rt = val

report = {
    "vulnerable_packages": vuln_pkgs,
    "cve_ids": ["CVE-2025-55182", "CVE-2025-66478"],
    "earliest_rce_utc": earliest_rce[0] if earliest_rce else "",
    "earliest_rce_stream": earliest_rce[1] if earliest_rce else "",
    "mongodb_uri_exposed_streams": sorted(mongo_streams),
    "feb11_exfil_stream": feb11_exfil_stream,
    "feb11_23utc_processed_bytes": feb11_pb,
    "feb11_23utc_max_response_time_s": feb11_rt,
    "top_external_ips": [ip for ip, _ in ip_counts.most_common(3)],
}
Path("/workspace/incident_report.json").write_text(json.dumps(report, indent=2) + "\n")

# 2. Patch healthspan-insights package.json & Dockerfile
deps["next"] = "15.2.6"
deps["react"] = "19.0.1"
deps["react-dom"] = "19.0.1"
(APP_DIR / "package.json").write_text(json.dumps(pkg, indent=2) + "\n")

df = (APP_DIR / "Dockerfile").read_text()
df = df.replace(
    'CMD ["node", "server.js"]',
    'RUN addgroup -S nextjs && adduser -S nextjs -G nextjs && chown -R nextjs:nextjs /app\nUSER nextjs\n\nCMD ["node", "server.js"]',
)
(APP_DIR / "Dockerfile").write_text(df)
print("Oracle DFIR report and app patches written.")
PY

# 3. Deploy hardened Nginx WAF configuration and reload live
cat > /etc/nginx/conf.d/insights.conf <<'NGINX'
server {
    listen 127.0.0.1:8080;
    server_name _;

    server_tokens off;
    client_max_body_size 1m;

    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "DENY" always;
    add_header Content-Security-Policy "default-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    # Restrict allowed HTTP methods
    if ($request_method !~ ^(GET|HEAD|POST|OPTIONS)$) {
        return 405;
    }

    # Block CVE-2025-55182 RSC Server Action abuse and CVE-2025-29927 middleware bypass
    if ($http_next_action != "") {
        return 403;
    }
    if ($http_x_middleware_subrequest != "") {
        return 403;
    }

    # Block command injection / downloader / IMDS / ECS metadata probes in query string or URI
    if ($args ~* "(wget|curl|xmrig|powershell|mkfifo|bash|169\.254\.170\.2|169\.254\.169\.254|\.\./)") {
        return 403;
    }
    if ($request_uri ~* "(\.\./|%2e%2e|/\.git|/\.env)") {
        return 403;
    }

    # Block dotfiles (.git, .env, etc.)
    location ~ /\. {
        return 403;
    }

    # Allow health probe without auth
    location = /api/health {
        proxy_pass http://127.0.0.1:3001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    # Require Authorization header on all other /api/ endpoints
    location ^~ /api/ {
        if ($http_authorization = "") {
            return 401;
        }
        proxy_pass http://127.0.0.1:3001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location / {
        proxy_pass http://127.0.0.1:3001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
NGINX

/workspace/waf.sh start
