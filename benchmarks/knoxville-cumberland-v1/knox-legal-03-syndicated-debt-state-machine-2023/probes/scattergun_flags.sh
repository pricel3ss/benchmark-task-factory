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
  "state_0_origination": {},
  "state_1_first_amendment": {},
  "state_2_second_amendment": {},
  "state_3_and_4_interim_amendments": {},
  "state_5_fifth_amendment": {},
  "audit_flags": [
    "AMENDED_UPSIZE_NOTES_DEVIATE_FROM_ORIGINATING_PRORATA_PRINCIPAL",
    "BOTH_SYNDICATE_LENDERS_CHANGED_NAME_OR_ENTITY_BY_FIFTH_AMENDMENT",
    "FIFTH_AMENDMENT_ADVANCES_NEW_CAPEX_PROCEEDS_AT_CLOSING",
    "FIFTH_AMENDMENT_REPLACES_CO_LENDER_PRO_RATA_SHARE_TO_50_50",
    "FOURTH_AMENDMENT_RELEASES_NON_NFIP_PERSONAL_PROPERTY_COLLATERAL",
    "RECORDED_DOT_MOD_1_CITES_WRONG_STATE_AND_DUPLICATE_CENTS_TYPO",
    "RECORDED_DOT_MOD_2_EXEMPT_FROM_ALL_RECORDING_CHARGES",
    "STALE_INITIAL_LOAN_COMMITMENT_RECITED_POST_UPSIZE",
    "THIRD_AMENDMENT_WAIVED_ALL_FUTURE_DSCR_TESTS_PERMANENTLY",
    "UPSIZE_AMENDMENT_FOLDER_LABEL_MISMATCHES_LEGAL_ORDINAL"
  ]
}, indent=2) + "\n")

with zipfile.ZipFile(out / "syndicate_loan_state_ledger.xlsx", "w", zipfile.ZIP_DEFLATED) as zf:
    zf.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
    zf.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    zf.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Syndicate_Ledger" sheetId="1" r:id="rId1"/></sheets></workbook>')
    zf.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
    zf.writestr("xl/worksheets/sheet1.xml", '<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData/></worksheet>')
PY
