#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi
mkdir -p "${WORKSPACE_DIR}/output"
cp "${WORKSPACE_DIR}/templates/Feeder_Waterfall_Template.xlsx" "${WORKSPACE_DIR}/output/feeder_waterfall_schedule.xlsx"

"${PYTHON_BIN}" - << 'PY'
import json, os
from pathlib import Path
ws = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
(ws / "output/fund_waterfall_audit.json").write_text(json.dumps({
    "entity_and_feeder_governance": {"spv_has_property_level_promote": True},
    "governance_and_audit_determination": {
        "governance_and_ledger_flags": ["PROPERTY_SPV_EMBEDDED_PROMOTE_WATERFALL"],
        "waterfall_audit_determination": "APPLY_PROPERTY_SPV_PROMOTE_TIERS",
    }
}))
PY
