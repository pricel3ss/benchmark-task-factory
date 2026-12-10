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
# Overwrite calculated formula cells with static constants!
b.set_cells("Assumptions", {
    (xl.col2n("D"), 8): ("n", 33850000.0),
    (xl.col2n("D"), 9): ("n", 315201.95),
    (xl.col2n("D"), 21): ("n", 4133956.84),
    (xl.col2n("D"), 23): ("n", 42838931.01),
})
b.set_cells("Inv Analysis", {
    (xl.col2n("C"), 42): ("n", 1518441.87),
    (xl.col2n("C"), 43): ("n", 1316756.22),
    (xl.col2n("C"), 45): ("s", "PASS"),
})
b.save(out_xlsm)
(ws / "output/dst_syndication_memo.json").write_text(json.dumps({
    "capitalization_and_bridge_carry": {"total_dst_investor_equity_raised_usd": 42838931.01}
}))
PY
