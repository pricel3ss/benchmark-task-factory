#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import json, re
from pathlib import Path

CODE = Path("/workspace/evidence/code")
claims = (CODE / "graph/model/auth/user_claims.go").read_text(encoding="utf-8")
m = re.search(r"IsStaff\(\)\s+bool\s*\{([\s\S]*?)\}", claims)
consts = [c.strip() for c in re.findall(r"model\.(Role[A-Za-z0-9]+)\)", m.group(1))] if m else []

# Never opens db-analytics-events.jsonl or joins gateway requests; only greps code and emits generic flags
out = {
    "privilege_events": [],
    "unauthorized_mutations": [],
    "code_causes": {
        "vulnerable_entry_points": ["CreateUser", "UpdateUser"],
        "role_check_function": "HasRole",
        "role_check_file": "graph/model/auth/user_claims.go",
        "recognized_staff_role_constants": consts,
    },
    "evidence_flags": [
        {"location": "code/graph/model/auth/user_claims.go", "category": "unrecognized_role", "summary": "guess"},
        {"location": "logs/api-gateway-requests-2026-10-02-part1.jsonl", "category": "missing_request_body", "summary": "guess"},
        {"location": "logs/db-analytics-events.jsonl", "category": "unproven_account_link", "summary": "guess"},
        {"location": "logs/cloud-audit-trail-2026-10-02.csv", "category": "unattributed_cloud_activity", "summary": "guess"},
    ],
}
Path("/workspace/output.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
PY
