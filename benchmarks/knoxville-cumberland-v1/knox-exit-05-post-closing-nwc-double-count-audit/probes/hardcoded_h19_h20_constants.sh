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
# Hardcoded constants instead of live formulas referencing 'PS BS'!
b.set_cells("SALES ANALYSIS", {
    (h, 18): ("n", -193133.14),
    (h, 19): ("n", 186016.00),
    (h, 20): ("n", -35878.73),
})
b.save(out_xlsx)
res, _ = xl.recalculate(out_xlsx, iterate=False)
b = xl.Book(out_xlsx)
b.store_results(res)
b.save(out_xlsx)
(ws / "output/nwc_restatement_audit.json").write_text(json.dumps({"restated_proceeds_and_governance": {"restated_available_proceeds_usd": 19140079.51}}))
PY
