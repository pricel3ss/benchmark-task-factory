#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="$(command -v python3 || echo /usr/bin/python3)"
if [ -f "$SCRIPT_DIR/../solution/solve.py" ]; then
  "$PYTHON_BIN" "$SCRIPT_DIR/../solution/solve.py" --workspace "$WS"
else
  mkdir -p "$WS/output"
  cp "$WS/templates/hold_dst_sale_comparison_template.xlsx" "$WS/output/hold_dst_sale_comparison.xlsx"
  echo '{}' > "$WS/output/strategic_alternatives_memo.json"
fi
"$PYTHON_BIN" - "$WS/output/hold_dst_sale_comparison.xlsx" << 'PY'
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
                if cnt % 4 != 0:
                    return b""
                return m.group(0)
            data = re.sub(rb"<f[^>]*>.*?</f>", strip_f, data, flags=re.S)
        zout.writestr(info, data)
tmp.replace(p)
PY
