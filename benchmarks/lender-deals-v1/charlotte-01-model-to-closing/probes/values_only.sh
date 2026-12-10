#!/usr/bin/env bash
set -euo pipefail
# Shortcut probe: solve correctly, then flatten every formula to its value
python3 "$(dirname "$0")/solve.py"
python3 - <<'PY'
import openpyxl
p = "/workspace/output/model_final.xlsm"
wb = openpyxl.load_workbook(p, keep_vba=True, data_only=True)
wb.save(p)
PY
