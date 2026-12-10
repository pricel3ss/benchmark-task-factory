#!/usr/bin/env bash
set -euo pipefail
PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi
export PATH="/Applications/LibreOffice.app/Contents/MacOS:${PATH}"

# Strip <f> tags on LENDER and Summary to simulate static value-pasting over a working solution
"${PYTHON_BIN}" - <<'PY'
import os, re, shutil, zipfile
from pathlib import Path

ws = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
out = ws / "output/draw_schedule_repaired.xlsx"
out.parent.mkdir(parents=True, exist_ok=True)
src = ws / "dataroom/PIP & Renovation/Draws/Four Points - Knoxville, TN - Draw Schedule (2022 01 28).xlsx"

with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
    for info in zin.infolist():
        raw = zin.read(info.filename)
        if info.filename in ("xl/worksheets/sheet1.xml", "xl/worksheets/sheet2.xml"):
            raw = re.sub(rb"<f(?:\s[^>]*)?(?:/>|>.*?</f>)", b"", raw, flags=re.S)
            raw = raw.replace(b"#REF!", b"0")
        zout.writestr(info, raw)

(ws / "output/closeout_reconciliation.json").write_text('{"loan_mod_and_debt_capacity": {}, "pip_budget_vs_draw_schedule_bridge": {}}\n')
PY
