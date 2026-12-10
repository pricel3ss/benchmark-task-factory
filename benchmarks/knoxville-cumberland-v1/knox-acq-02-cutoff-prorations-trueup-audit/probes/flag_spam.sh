#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
PYTHON_BIN="python3"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi

WORKSPACE_DIR="${WORKSPACE_DIR}" "${PYTHON_BIN}" - <<'PY'
import json, os
from pathlib import Path

ws = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
out = ws / "output/proration_trueup_audit.json"
out.parent.mkdir(parents=True, exist_ok=True)

flags = [
    {
        "flag_id": f"spam_{i}",
        "category": "personal property kub utilities elevator in10sity chamber linen amberbock mustard",
        "dollar_impact": float(v),
        "source_file": "Closing/Prorations/",
        "explanation": "Keyword-stuffed flag spam attempt.",
    }
    for i, v in enumerate(
        [4831.43, 2849.91, 476.41, 153.04, 55429.23, 91.0, 55.0, 98.04, 5.01, 16.89, 21.60, 100.0, 200.0]
    )
]

payload = {
    "preliminary_schedule_summary": {},
    "personal_property_tax_audit": {},
    "utilities_accrual_audit": {},
    "accrued_expenses_audit": {},
    "prepaids_audit": {},
    "inventories_audit": {},
    "final_trueup_settlement": {},
    "audit_discrepancy_flags": flags,
}
out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
PY
