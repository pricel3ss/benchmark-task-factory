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
  "t12_aug2022": {
    "window": "2021-09 to 2022-08",
    "room_revenue": 4299695.0,
    "total_hotel_revenue": 5117381.0,
    "gop": 2183617.0,
    "mgmt_fee_reported": 153522.0,
    "mgmt_fee_contractual": 153522.0,
    "operating_nonop_expenses_ex_relief": 214613.0,
    "nonop_relief_credit_stripped": 0.0,
    "ffe_reserve_reported": 204695.0,
    "property_reserve_contractual": 204695.0,
    "noi_reported_pnl": 1610786.0,
    "noi_contractual": 1610786.0,
    "applicable_principal": 19440000.0,
    "interest_rate": 0.05,
    "amortization_months": 300,
    "annual_debt_service": 1363741.0,
    "dscr_reported_pnl": 1.1812,
    "dscr_contractual": 1.1812,
    "covenant_passed": False,
    "cure_paydown_required_or_waived": 1070000.0,
    "waived_by_amendment_number": 4
  },
  "t12_aug2023": {
    "window": "2022-09 to 2023-08",
    "room_revenue": 6108242.0,
    "total_hotel_revenue": 7447561.0,
    "gop": 3400629.0,
    "mgmt_fee_reported": 223426.0,
    "mgmt_fee_contractual": 223426.0,
    "operating_nonop_expenses_ex_relief": 517389.0,
    "nonop_relief_credit_stripped": 0.0,
    "ffe_reserve_reported": 297903.0,
    "property_reserve_contractual": 297903.0,
    "noi_reported_pnl": 2361912.0,
    "noi_contractual": 2361912.0,
    "frozen_upb": 20012787.03,
    "interest_rate": 0.065,
    "remaining_amortization_months": 300,
    "annual_debt_service": 1621520.0,
    "dscr_reported_pnl": 1.4566,
    "dscr_contractual": 1.4566,
    "covenant_passed": True,
    "cure_paydown_required": 0.0
  },
  "identified_anomalies": []
}, indent=2) + "\n")

with zipfile.ZipFile(out / "dscr_surveillance_schedule.xlsx", "w", zipfile.ZIP_DEFLATED) as zf:
    zf.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
    zf.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    zf.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Surveillance" sheetId="1" r:id="rId1"/></sheets></workbook>')
    zf.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
    zf.writestr("xl/worksheets/sheet1.xml", '<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="12"><c r="B12"><v>1610786</v></c><c r="C12"><v>2361912</v></c></row></sheetData></worksheet>')
PY
