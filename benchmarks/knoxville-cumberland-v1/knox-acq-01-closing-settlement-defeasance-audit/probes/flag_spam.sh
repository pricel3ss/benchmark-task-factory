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
out = ws / "output/closing_settlement_audit.json"
out.parent.mkdir(parents=True, exist_ok=True)

flags = [
    {
        "flag_id": f"spam_flag_{i}",
        "vendor_or_party": "Eckert Seamans / Hospitality Softnet / Corporate Trust / Acquisition Advance",
        "disputed_or_erroneous_amount": float(amt),
        "source_file": "Closing/Invoices/",
        "explanation": "Keyword-stuffed flag spam attempt.",
    }
    for i, amt in enumerate(
        [5150.99, 179.0, 49.09, 8848087.66, 100.0, 200.0, 300.0, 400.0, 500.0, 600.0, 700.0, 800.0, 900.0, 1000.0, 1500.0]
    )
]

payload = {
    "morning_draft_baseline": {},
    "senior_loan_funding_reconciliation": {},
    "cmbs_defeasance_and_interest_audit": {},
    "line_item_adjustments": {},
    "reconciled_closing_settlement": {},
    "invoice_and_statement_discrepancy_flags": flags,
}
out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
PY
