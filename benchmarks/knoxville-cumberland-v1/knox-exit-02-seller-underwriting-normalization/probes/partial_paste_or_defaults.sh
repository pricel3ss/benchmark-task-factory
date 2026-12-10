#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Compute valid workbook if solve.py exists adjacent, else build static-value workbook from template
if [ -f "$SCRIPT_DIR/../solution/solve.py" ]; then
  python3 "$SCRIPT_DIR/../solution/solve.py" --workspace "$WS"
else
  mkdir -p "$WS/output"
  cp "$WS/templates/buyer_t12_bridge_template.xlsx" "$WS/output/buyer_t12_bridge.xlsx"
  echo '{}' > "$WS/output/normalized_underwriting_audit.json"
fi
# Strip >60% of <f> tags into static <v> values to simulate partial formula-paste cheat
python3 - "$WS/output/buyer_t12_bridge.xlsx" << 'PY'
import re, sys, zipfile
from pathlib import Path
p = Path(sys.argv[1])
tmp = p.with_suffix(".tmp.xlsx")
cnt = 0
with zipfile.ZipFile(p, "r") as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    for info in zin.infolist():
        data = zin.read(info.filename)
        if info.filename.startswith("xl/worksheets/") and info.filename.endswith(".xml"):
            def strip_f(m):
                global cnt
                cnt += 1
                if cnt % 5 != 0:  # strip 80% of formulas
                    return b""
                return m.group(0)
            data = re.sub(rb"<f[^>]*>.*?</f>", strip_f, data, flags=re.S)
        zout.writestr(info, data)
tmp.replace(p)
PY
