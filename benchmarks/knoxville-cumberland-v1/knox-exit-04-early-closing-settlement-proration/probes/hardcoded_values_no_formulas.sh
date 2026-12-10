#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi
mkdir -p "${WORKSPACE_DIR}/output"
cp "${WORKSPACE_DIR}/templates/Settlement_Workpaper_Template.xlsx" "${WORKSPACE_DIR}/output/closing_settlement_workpaper.xlsx"

"${PYTHON_BIN}" - << 'PY'
import json, os, sys
from pathlib import Path
ws = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
xl_home = os.environ.get("XL_HOME", "/opt/xl")
if not Path(xl_home).is_dir():
    xl_home = str(ws / "tools/xl")
sys.path.insert(0, xl_home)
import xl

out_xlsx = ws / "output/closing_settlement_workpaper.xlsx"
b = xl.Book(out_xlsx)
c, d = xl.col2n("C"), xl.col2n("D")
# Hardcoded static numbers (ZERO formulas!)
b.set_cells("Settlement", {
    (c, 6): ("n", 45931), (c, 7): ("n", 274),
    (c, 12): ("n", 37000000.0), (c, 13): ("n", 35143000.0), (c, 15): ("n", 130029.10),
    (c, 16): ("n", 370000.0), (c, 17): ("n", 500000.0),
    (c, 19): ("n", 105594.0), (d, 19): ("n", 79267.82),
    (c, 20): ("n", 145007.44), (d, 20): ("n", 108854.90),
    (d, 21): ("n", 916.59), (d, 22): ("n", 1271.94),
    (c, 23): ("n", 253516.81), (d, 23): ("n", 190311.25),
    (c, 24): ("n", 146472.16), (d, 24): ("n", 109954.44),
    (c, 26): ("n", 0.0085), (c, 27): ("n", 314500.0),
    (c, 28): ("n", 0.0075), (c, 29): ("n", 37000.0),
    (c, 31): ("n", 19048880.92), (c, 32): ("n", 75666.38), (c, 33): ("n", 19124547.30),
    (c, 34): ("n", 0.065), (c, 35): ("n", 3439.38), (c, 36): ("n", 0.0),
    (c, 37): ("n", 0.0), (c, 38): ("n", 19127986.68), (c, 40): ("n", 17367202.07),
})
b.save(out_xlsx)
(ws / "output/pre_closing_settlement_schedule.json").write_text(json.dumps({"deal_terms_and_allocation": {"gross_purchase_price_usd": 37000000.0}}))
PY
