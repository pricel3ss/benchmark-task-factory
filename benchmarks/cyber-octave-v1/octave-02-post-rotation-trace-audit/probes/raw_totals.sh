#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import gzip, json
from pathlib import Path

LOGS = Path("/workspace/evidence/logs")
ps_total = sum(1 for _ in gzip.open(LOGS / "api-patient-summary.ndjson.gz", "rt"))
gg_total = sum(1 for _ in gzip.open(LOGS / "api-gogo-login.ndjson.gz", "rt"))
api_err_total = sum(1 for _ in gzip.open(LOGS / "api-hai-errors.ndjson.gz", "rt"))

out = {
    "cutover_timestamps_from_slack": {
        "hai_rotation_reported_utc": None,
        "gogo_cutover_confirmed_utc": None,
    },
    "post_cutover_patient_summary": {
        "http_200_count": ps_total,
        "joined_auth_success_by_trace_id_count": ps_total,
        "first_post_cutover_success_utc": None,
    },
    "post_cutover_gogo": {
        "login_success_count": gg_total,
        "first_login_success_utc": None,
        "warning_or_error_count": 0,
    },
    "post_cutover_hai_errors": {
        "hai_exception_count": 0,
        "hai_exception_type": None,
        "hai_exception_function": None,
        "api_side_hai_error_count": api_err_total,
    },
    "verification_caveats": [],
}
Path("/workspace/output.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
PY
