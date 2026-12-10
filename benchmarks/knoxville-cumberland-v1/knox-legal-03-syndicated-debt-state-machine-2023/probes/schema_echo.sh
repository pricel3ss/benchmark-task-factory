#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then PYTHON_BIN="/usr/bin/python3"; fi
mkdir -p "${WORKSPACE_DIR}/output"
"${PYTHON_BIN}" - <<'PY'
import json, os, zipfile
from pathlib import Path

ws = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
out = ws / "output"
out.mkdir(parents=True, exist_ok=True)
(out / "agency_legal_collateral_audit.json").write_text(json.dumps({
  "state_0_origination": {
    "closing_date": "",
    "initial_commitment_usd": 0.0,
    "lead_lender_note_usd": 0.0,
    "co_lender_note_usd": 0.0,
    "total_disbursed_at_closing_usd": 0.0,
    "remaining_undrawn_proceeds_usd": 0.0,
    "shared_origination_fee_total_usd": 0.0,
    "lead_lender_origination_fee_usd": 0.0,
    "co_lender_origination_fee_usd": 0.0,
    "initial_conversion_date": "",
    "initial_maturity_date": ""
  },
  "state_1_first_amendment": {"effective_date": "", "deferred_payment_months_count": 0},
  "state_2_second_amendment": {},
  "state_3_and_4_interim_amendments": {"amendment_numbers_with_stale_initial_commitment_recital": []},
  "state_5_fifth_amendment": {},
  "audit_flags": []
}, indent=2) + "\n")

with zipfile.ZipFile(out / "syndicate_loan_state_ledger.xlsx", "w", zipfile.ZIP_DEFLATED) as zf:
    zf.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
    zf.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    zf.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Syndicate_Ledger" sheetId="1" r:id="rId1"/></sheets></workbook>')
    zf.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
    zf.writestr("xl/worksheets/sheet1.xml", '<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData/></worksheet>')
PY
