#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import base64
import gzip
import json
import re
from datetime import datetime, timezone
from pathlib import Path

EV = Path("/workspace/evidence")
CW = EV / "cloudwatch"

def ts_iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

pkg = json.loads((EV / "app/package.json").read_text(encoding="utf-8"))
deps = pkg.get("dependencies") or {}

earliest_rsc = None
earliest_shell = None
earliest_env_secret = None
earliest_mongo_leak = None
first_mongo_stream = None

botnet_first = None
botnet_ind = None
miner_first = None
miner_ind = None

feb11_stream = None
tmp_scripts = set()
full_dump_colls = set()
enobufs_secs = set()
s3_buckets = set()
s3_keys = set()
s3_fail_markers = 0

for fname in sorted(p.name for p in CW.glob("*-events.ndjson.gz")):
    with gzip.open(CW / fname, "rt", encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            d = json.loads(line)
            msg = d.get("message") or ""
            iso = ts_iso(d["timestamp"])
            stream = d.get("logStreamName", "")

            if earliest_rsc is None and "Cannot read properties of undefined (reading 'a')" in msg:
                earliest_rsc = iso
            if earliest_shell is None and "Command failed:" in msg:
                earliest_shell = iso
            if earliest_env_secret is None and "OPENAI_API_KEY=" in msg:
                earliest_env_secret = iso
            if earliest_mongo_leak is None and "MONGODB_URI=" in msg:
                earliest_mongo_leak = iso
                first_mongo_stream = stream

            if botnet_first is None and ("gfxnick.emerald.usbx.me" in msg or "/bot" in msg):
                botnet_first = iso
                m = re.search(r"https?://([^/\s]+/bot)", msg)
                botnet_ind = m.group(1) if m else "gfxnick.emerald.usbx.me"
            if miner_first is None and "xmrig" in msg.lower():
                miner_first = iso
                miner_ind = "xmrig"

            if iso.startswith("2026-02-11"):
                if "MONGODB_URI=" in msg and feb11_stream is None:
                    feb11_stream = stream
                if "⨯ [Error: spawnSync /bin/sh ENOBUFS]" in msg:
                    enobufs_secs.add(iso)
                if any(k in msg for k in ("no aws creds file", "no aws-sdk", "no container creds")):
                    s3_fail_markers += 1
                if "echo " in msg:
                    for b64 in re.findall(r"echo ([A-Za-z0-9+/=]{40,})", msg):
                        try:
                            dec = base64.b64decode(b64 + "==").decode("utf-8", errors="ignore")
                        except Exception:
                            continue
                        for sf in re.findall(r"(/tmp/[A-Za-z0-9_.-]+\.mjs)", dec):
                            tmp_scripts.add(sf)
                        if ".find({}).toArray()" in dec:
                            for c in re.findall(r"db\.collection\(['\"]([A-Za-z0-9_]+)['\"]\)", dec):
                                full_dump_colls.add(c)
                        for b in re.findall(r"const bucket\s*=\s*['\"]([A-Za-z0-9_.-]+)['\"]", dec):
                            s3_buckets.add(b)
                        for k in re.findall(r"(id_images/[0-9a-f]{24})", dec):
                            s3_keys.add(k)

waves = []
if botnet_first:
    waves.append({"category": "botnet_drop", "first_seen_utc": botnet_first, "indicator": botnet_ind})
if miner_first:
    waves.append({"category": "cryptominer", "first_seen_utc": miner_first, "indicator": miner_ind})

report = {
    "runtime_context": {
        "next_version": deps.get("next"),
        "react_version": deps.get("react"),
    },
    "timeline_milestones": {
        "earliest_rsc_deserialization_probe_utc": earliest_rsc,
        "earliest_shell_execution_attempt_utc": earliest_shell,
        "earliest_env_secret_leak_utc": earliest_env_secret,
        "earliest_mongodb_uri_leak_utc": earliest_mongo_leak,
        "first_mongodb_uri_leak_log_stream": first_mongo_stream,
    },
    "opportunistic_threat_waves": waves,
    "feb11_exfiltration_incident": {
        "container_log_stream": feb11_stream,
        "decoded_tmp_scripts": sorted(tmp_scripts),
        "targeted_full_dump_collections": sorted(full_dump_colls),
        "enobufs_failure_timestamps_utc": sorted(enobufs_secs),
        "s3_pivot_bucket": sorted(s3_buckets)[0] if s3_buckets else None,
        "s3_pivot_target_object_count": len(s3_keys),
        "s3_pivot_succeeded": s3_fail_markers == 0 and len(s3_keys) > 0,
    },
}

out_path = Path("/workspace/output.json")
out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(f"Wrote Octave forensic triage to {out_path}")
PY
