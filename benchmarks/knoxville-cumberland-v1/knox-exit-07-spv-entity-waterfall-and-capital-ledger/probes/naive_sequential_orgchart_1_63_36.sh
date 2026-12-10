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
import json, os, sys
from pathlib import Path
ws = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
xl_home = os.environ.get("XL_HOME", "/opt/xl")
if not Path(xl_home).is_dir():
    xl_home = str(ws / "tools/xl")
sys.path.insert(0, xl_home)
import xl

out_xlsx = ws / "output/feeder_waterfall_schedule.xlsx"
b = xl.Book(out_xlsx)
# Naive sequential PDF stream read of Org Chart: 1%, 63%, 36% in wrong box order!
b.set_cells("Feeder_Allocation", {
    (xl.col2n("C"), 5): ("n", 0.01),
    (xl.col2n("C"), 6): ("n", 0.63),
    (xl.col2n("C"), 7): ("n", 0.36),
    (xl.col2n("C"), 8): ("f", "SUM(C6:C8)"),
})
b.save(out_xlsx)
(ws / "output/fund_waterfall_audit.json").write_text(json.dumps({
    "entity_and_feeder_governance": {
        "feeder_ownership_shares_decimal": {
            "peachtree_hotel_value_and_income_fund_ii_lp": 0.01,
            "peachtree_hotel_value_and_income_fund_ii_ria_lp": 0.63,
            "phg_vi_core_investor_ii_lp": 0.36,
        }
    }
}))
PY
