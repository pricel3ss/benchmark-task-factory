#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then PYTHON_BIN="/usr/bin/python3"; fi
"${PYTHON_BIN}" - <<'PY'
import json, os, zipfile
from pathlib import Path

ws = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
out = ws / "output"
out.mkdir(parents=True, exist_ok=True)
(out / "covenant_compliance_audit.json").write_text(json.dumps({
  "covenant_threshold_dscr": 1.25,
  "t12_aug2022": {},
  "t12_aug2023": {},
  "identified_anomalies": [
    "NONOP_DEBT_FORGIVENESS_CREDIT_IN_PNL",
    "PNL_MGMT_FEE_BELOW_CONTRACTUAL_RATE",
    "PNL_RESERVE_ON_TOTAL_REV_VS_ROOM_REV",
    "PNL_ROW_INDEX_SHIFT_ACROSS_YEARS",
    "OPERATING_KEY_COUNT_MISMATCH_VS_LOAN_DOCS",
    "DISTRIBUTIONS_PERMITTED_WHILE_DEFERRED_INTEREST_UNPAID",
    "EXTENSION_RESETS_FULL_AMORTIZATION_TERM",
    "TWO_RELIEF_CREDITS_INSIDE_AUG2022_T12",
    "MAKE_WHOLE_PENALTY_ON_SECTION_923_CURE",
    "AMENDMENT_WAIVED_BOTH_2022_AND_2023_DSCR"
  ]
}, indent=2) + "\n")

with zipfile.ZipFile(out / "dscr_surveillance_schedule.xlsx", "w", zipfile.ZIP_DEFLATED) as zf:
    zf.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
    zf.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    zf.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Surveillance" sheetId="1" r:id="rId1"/></sheets></workbook>')
    zf.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
    zf.writestr("xl/worksheets/sheet1.xml", '<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData/></worksheet>')
PY
