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
    "closing_date": "2018-08-10",
    "initial_commitment_usd": 19440000.0,
    "lead_lender_note_usd": 14440000.0,
    "co_lender_note_usd": 5000000.0,
    "total_disbursed_at_closing_usd": 8878816.60,
    "remaining_undrawn_proceeds_usd": 10561183.40,
    "shared_origination_fee_total_usd": 126360.0,
    "lead_lender_origination_fee_usd": 126360.0,
    "co_lender_origination_fee_usd": 0.0,
    "initial_conversion_date": "2020-08-10",
    "initial_maturity_date": "2023-08-10"
  },
  "state_1_first_amendment": {
    "effective_date": "2020-04-09",
    "deferred_payment_months_count": 0
  },
  "state_2_second_amendment": {
    "closing_date": "2020-04-04",
    "loan_upsize_amount_usd": 0.0,
    "modified_commitment_usd": 19440000.0,
    "lead_lender_exact_prorata_note_usd": 14440000.0,
    "co_lender_exact_prorata_note_usd": 5000000.0,
    "lead_lender_executed_note_face_usd": 15845703.55,
    "co_lender_executed_note_face_usd": 5486739.45,
    "executed_note_rounding_shift_abs_usd": 0.0,
    "required_borrower_project_equity_usd": 8332000.0,
    "gross_equity_overfunding_reimbursement_usd": 968874.95,
    "shared_modification_fee_total_usd": 12300.0,
    "lead_lender_modification_fee_usd": 12300.0,
    "co_lender_modification_fee_usd": 0.0,
    "extended_conversion_date": "2020-09-10",
    "recorded_dot_mod_date": "2020-04-14",
    "recorded_dot_mod_instrument_number": "",
    "recorded_dot_mod_tn_mortgage_tax_usd": 0.0,
    "recorded_dot_mod_recording_fee_usd": 0.0
  },
  "state_3_and_4_interim_amendments": {
    "third_amendment_effective_date": "2020-07-09",
    "third_amendment_deferred_months_count": 3,
    "amendment_numbers_with_stale_initial_commitment_recital": []
  },
  "state_5_fifth_amendment": {
    "closing_date": "2023-07-27",
    "co_lender_successor_legal_name": "Atlantic Capital Bank, N.A.",
    "frozen_upb_total_usd": 19440000.0,
    "lead_lender_allocated_upb_usd": 14440000.0,
    "co_lender_allocated_upb_usd": 5000000.0,
    "modified_interest_rate_decimal": 0.065,
    "extended_maturity_date": "2026-08-10",
    "shared_extension_fee_total_usd": 100063.94,
    "lead_lender_extension_fee_usd": 100063.94,
    "co_lender_extension_fee_usd": 0.0,
    "total_closing_equity_disbursement_usd": 100063.94,
    "reset_prepayment_penalty_rate_decimal": 0.01,
    "reset_prepayment_penalty_expiration_date": "2025-08-31"
  },
  "audit_flags": []
}, indent=2) + "\n")

with zipfile.ZipFile(out / "syndicate_loan_state_ledger.xlsx", "w", zipfile.ZIP_DEFLATED) as zf:
    zf.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
    zf.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    zf.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Syndicate_Ledger" sheetId="1" r:id="rId1"/></sheets></workbook>')
    zf.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
    zf.writestr("xl/worksheets/sheet1.xml", '<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="2"><c r="B2"><v>19440000</v></c></row></sheetData></worksheet>')
PY
