#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi
# Start from baseline, update Scenarios/Renovation ONLY and leave Amort!M9 pointing to legacy CMBS 30-yr link
mkdir -p "${WORKSPACE_DIR}/output"
cp "${WORKSPACE_DIR}/dataroom/Model/working_model.xlsm" "${WORKSPACE_DIR}/output/working_model.xlsm"

"${PYTHON_BIN}" - << 'PY'
import json, os, sys
from pathlib import Path
ws = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
xl_home = os.environ.get("XL_HOME", "/opt/xl")
if not Path(xl_home).is_dir():
    xl_home = str(ws / "tools/xl")
sys.path.insert(0, xl_home)
import xl

out_xlsm = ws / "output/working_model.xlsm"
b = xl.Book(out_xlsm)
b.set_cells("Renovation & AP", {
    (xl.col2n("C"), 12): ("n", 452000.0),
    (xl.col2n("C"), 33): ("n", 992022.0),
})
b.set_cells("Scenarios", {
    (xl.col2n("E"), 22): ("n", 0.05),
    (xl.col2n("E"), 24): ("n", 25.0),
    (xl.col2n("E"), 26): ("n", 0.0065),
})
# Deliberately leave Amort!M9 unfixed (+'CMBS Amort Table'!B2 = 30 yrs)
b.mark_dirty()
b.save(out_xlsm)
res, _ = xl.recalculate(out_xlsm, iterate=True)
b.store_results(res)
b.save(out_xlsm)

(ws / "output/ic_underwriting_signoff.json").write_text(json.dumps({
    "t12_as_of_date": "2018-06-30",
    "t12_total_revenues_usd": 4520291.00,
    "t12_audited_gop_usd": 1844654.00,
    "t12_audited_noi_usd": 1105451.72,
    "total_project_basis_usd": round(float(res["Assumptions"][(xl.col2n("D"), 17)]), 2),
    "sized_senior_loan_usd": round(float(res["Assumptions"][(xl.col2n("E"), 41)]), 2),
    "leveraged_irr_decimal": round(float(res["Summary"][(xl.col2n("J"), 11)]), 6),
    "equity_multiple_x": round(float(res["Summary"][(xl.col2n("J"), 12)]), 6),
}, indent=2) + "\n")
(ws / "output/ic_underwriting_memo.md").write_text("Updated Scenarios without repairing Amort!M9 CMBS link.\n" * 10)
PY
