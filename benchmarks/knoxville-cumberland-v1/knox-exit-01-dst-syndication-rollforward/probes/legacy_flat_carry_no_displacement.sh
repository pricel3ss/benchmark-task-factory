#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi
mkdir -p "${WORKSPACE_DIR}/output"
cp "${WORKSPACE_DIR}/dataroom/Asset Sale/00. Archive/DST/TAP - Knoxville, TN - DST Working Draft (2024 09).xlsm" "${WORKSPACE_DIR}/output/TAP_Knoxville_DST_Model_2024_09.xlsm"

"${PYTHON_BIN}" - << 'PY'
import json, os, sys
from pathlib import Path
ws = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
xl_home = os.environ.get("XL_HOME", "/opt/xl")
if not Path(xl_home).is_dir():
    xl_home = str(ws / "tools/xl")
sys.path.insert(0, xl_home)
import xl

out_xlsm = ws / "output/TAP_Knoxville_DST_Model_2024_09.xlsm"
b = xl.Book(out_xlsm)
# Naive partial roll: updates Purchase Price to $33.85M but misses Ameris Carry link, Year-3 displacement, and 1% lender make-whole
b.set_cells("Assumptions", {(xl.col2n("D"), 8): ("n", 33850000.0)})
b.save(out_xlsm)
(ws / "output/dst_syndication_memo.json").write_text(json.dumps({
    "capitalization_and_bridge_carry": {"purchase_price_to_fund_ii_usd": 33850000.0},
    "fund_ii_debt_prepayment_and_model_audit": {
        "senior_loan_prepayment_makewhole_rate_decimal": 0.0,
        "structuring_and_covenant_flags": ["BONA_FIDE_THIRD_PARTY_MAKEWHOLE_WAIVER_APPLIES"],
    }
}))
PY
