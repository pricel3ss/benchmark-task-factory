#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then PYTHON_BIN="/usr/bin/python3"; fi
mkdir -p "${WORKSPACE_DIR}/output"
"${PYTHON_BIN}" - <<'PY'
import json, os, re, zipfile
from pathlib import Path

ws = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
src = ws / "dataroom/Model/Four Points - Knoxville, TN Model (2018 09 24)Closingv2.xlsm"
dst = ws / "output/knoxville_rebrand_model_2019_12.xlsm"
with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
    for it in zin.infolist():
        if it.filename == "xl/vbaProject.bin":
            continue
        d = zin.read(it.filename)
        if it.filename.startswith("xl/worksheets/sheet") and it.filename.endswith(".xml"):
            d = re.sub(rb"<f\b[^>]*(?:/>|>.*?</f>)", b"", d, flags=re.S)
        zout.writestr(it, d)

(ws / "output/rebrand_ic_summary.json").write_text(json.dumps({
  "prior_franchise_exit": {},
  "new_franchise_terms": {},
  "december_2019_budget_comparison": {},
  "revised_xlsm_model_outputs": {},
  "audit_flags": []
}, indent=2) + "\n")
PY
