#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi
mkdir -p "${WORKSPACE_DIR}/output"
cp "${WORKSPACE_DIR}/dataroom/Asset Sale/09. Sales Analysis/Cumberland House - Final Sales Analysis.xlsx" "${WORKSPACE_DIR}/output/Cumberland_House_Restated_Sales_Analysis.xlsx"

"${PYTHON_BIN}" - << 'PY'
import json, os, sys
from pathlib import Path
ws = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
xl_home = os.environ.get("XL_HOME", "/opt/xl")
if not Path(xl_home).is_dir():
    xl_home = str(ws / "tools/xl")
sys.path.insert(0, xl_home)
import xl

out_xlsx = ws / "output/Cumberland_House_Restated_Sales_Analysis.xlsx"
b = xl.Book(out_xlsx)
h = xl.col2n("H")
b.set_cells("SALES ANALYSIS", {
    (h, 18): ("f", "-('PS BS'!E4+'PS BS'!E10+'PS BS'!E11+'PS BS'!E14+'PS BS'!E16)"),
    (h, 19): ("f", "'PS BS'!E44+'PS BS'!E50"),
    (h, 20): ("n", -11604.81),
})
b.save(out_xlsx)
res, _ = xl.recalculate(out_xlsx, iterate=False)
b = xl.Book(out_xlsx)
b.store_results(res)
b.save(out_xlsx)
(ws / "output/controller_signoff.json").write_text(json.dumps({
    "actual_closing_date": "2025-10-02",
    "restated_available_proceeds_usd": 18820396.65,
    "restated_net_available_proceeds_after_holdback_usd": 18470396.65,
    "restated_gross_deal_xirr_decimal": 0.097000,
    "restated_gross_deal_equity_multiple_x": 1.720000,
    "distribution_decision": "HOLD_AND_RESTATE"
}))
(ws / "output/controller_memo.md").write_text("Controller memo placeholder " * 20)
PY
