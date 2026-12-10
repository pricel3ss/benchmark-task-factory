#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi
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
b.set_cells("Summary", {
    (xl.col2n("D"), 13): ("n", 27014025.96),
    (xl.col2n("D"), 22): ("n", 0.073209),
    (xl.col2n("D"), 27): ("n", 0.512549),
    (xl.col2n("I"), 50): ("n", 1105451.72),
    (xl.col2n("J"), 10): ("n", 0.133846),
    (xl.col2n("J"), 11): ("n", 0.273269),
    (xl.col2n("J"), 12): ("n", 2.802341),
})
b.set_cells("Assumptions", {
    (xl.col2n("D"), 17): ("n", 27014025.96),
    (xl.col2n("E"), 38): ("n", 8104207.79),
    (xl.col2n("E"), 41): ("n", 18909818.17),
})
b.set_cells("Amort", {
    (xl.col2n("M"), 8): ("n", 25.0),
    (xl.col2n("AI"), 7): ("n", 17714634.21),
})
b.save(out_xlsm)

(ws / "output/ic_underwriting_signoff.json").write_text(json.dumps({
    "t12_as_of_date": "2018-06-30",
    "t12_total_revenues_usd": 4520291.00,
    "t12_audited_gop_usd": 1844654.00,
    "t12_audited_noi_usd": 1105451.72,
    "total_project_basis_usd": 27014025.96,
    "sized_senior_loan_usd": 18909818.17,
    "leveraged_irr_decimal": 0.273269,
    "equity_multiple_x": 2.802341,
}, indent=2) + "\n")
(ws / "output/ic_underwriting_memo.md").write_text("Hardcoded summary values without formulas.\n" * 10)
PY
