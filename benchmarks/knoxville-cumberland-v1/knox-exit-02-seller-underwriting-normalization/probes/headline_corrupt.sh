#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$SCRIPT_DIR/../solution/solve.py" ]; then
  python3 "$SCRIPT_DIR/../solution/solve.py" --workspace "$WS"
else
  mkdir -p "$WS/output"
  cp "$WS/templates/buyer_t12_bridge_template.xlsx" "$WS/output/buyer_t12_bridge.xlsx"
  echo '{}' > "$WS/output/normalized_underwriting_audit.json"
fi
# Corrupt 2 Executive_Summary sizing cells (C23 Normalized NOI & C24 Normalized Cap Rate)
python3 - "$WS" << 'PY'
import sys
from pathlib import Path
ws = Path(sys.argv[1])
for cand in [Path("/opt/xl"), ws / "tools/xl"]:
    if (cand / "xl.py").is_file():
        sys.path.insert(0, str(cand))
        break
import xl
p = ws / "output/buyer_t12_bridge.xlsx"
b = xl.Book(p)
b.set_cells("Executive_Summary", {(2, 22): ("n", 2905916.0), (2, 23): ("n", 0.078538)})
b.save(p)
PY
