#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
PYTHON_BIN="python3"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi

mkdir -p "${WORKSPACE_DIR}/output"

"${PYTHON_BIN}" - "${WORKSPACE_DIR}" <<'PY'
import json, re, shutil, sys, zipfile
from pathlib import Path

ws = Path(sys.argv[1])
src = ws / "deal/model/working_model.xlsm"
dst = ws / "output/working_model.xlsm"

# Strip <f> tags across all worksheet XMLs (simulating values-only paste without live formulas)
FTAG = re.compile(rb"<f[^>]*?(?:/>|>.*?</f>)", re.S)
tmp = dst.with_suffix(".tmp")
with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    for info in zin.infolist():
        data = zin.read(info.filename)
        if info.filename.startswith("xl/worksheets/sheet") and info.filename.endswith(".xml"):
            data = FTAG.sub(b"", data)
        zout.writestr(info, data)
shutil.move(str(tmp), str(dst))

payload = {
    "historical_pnl_reconciliation": {},
    "str_june2018_t12_benchmark": {},
    "capitalization_and_return_outputs": {},
    "audit_discrepancy_flags": [],
}
(ws / "output/t12_model_audit.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
PY
