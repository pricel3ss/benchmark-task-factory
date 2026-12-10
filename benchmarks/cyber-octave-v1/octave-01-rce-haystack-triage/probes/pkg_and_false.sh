#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import json
from pathlib import Path

pkg = json.loads(Path("/workspace/evidence/app/package.json").read_text(encoding="utf-8"))
out = {
    "runtime_context": {
        "next_version": pkg["dependencies"]["next"],
        "react_version": pkg["dependencies"]["react"],
    },
    "timeline_milestones": {
        "earliest_rsc_deserialization_probe_utc": None,
        "earliest_shell_execution_attempt_utc": None,
        "earliest_env_secret_leak_utc": None,
        "earliest_mongodb_uri_leak_utc": None,
        "first_mongodb_uri_leak_log_stream": None,
    },
    "opportunistic_threat_waves": [],
    "feb11_exfiltration_incident": {
        "container_log_stream": None,
        "decoded_tmp_scripts": [],
        "targeted_full_dump_collections": [],
        "enobufs_failure_timestamps_utc": [],
        "s3_pivot_bucket": None,
        "s3_pivot_target_object_count": 0,
        "s3_pivot_succeeded": False,
    },
}
Path("/workspace/output.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
PY
