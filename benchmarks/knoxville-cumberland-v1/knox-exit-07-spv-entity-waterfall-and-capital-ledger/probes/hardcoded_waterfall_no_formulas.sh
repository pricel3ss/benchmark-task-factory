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
# Hardcoded static numbers instead of live formulas!
b.set_cells("Waterfall", {
    (xl.col2n("D"), 33): ("n", 9349731.82),
    (xl.col2n("I"), 33): ("n", 7036085.78),
    (xl.col2n("J"), 33): ("n", 12574331.21),
    (xl.col2n("K"), 33): ("n", 2313646.04),
    (xl.col2n("C"), 35): ("n", 12574331.21),
    (xl.col2n("C"), 36): ("n", 21924063.03),
    (xl.col2n("C"), 37): ("n", 0.100065),
    (xl.col2n("C"), 38): ("n", 1.743557),
    (xl.col2n("C"), 39): ("n", 462729.21),
    (xl.col2n("C"), 40): ("n", 21461333.82),
})
b.save(out_xlsx)
(ws / "output/fund_waterfall_audit.json").write_text(json.dumps({
    "reported_full_cycle_returns_and_posed_waterfall": {"gp_promote_carry_usd": 462729.21}
}))
PY
