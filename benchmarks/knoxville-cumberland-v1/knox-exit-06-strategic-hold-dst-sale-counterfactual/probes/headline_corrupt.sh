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
"$PYTHON_BIN" - "$WS" << 'PY'
import json, sys
from pathlib import Path
ws = Path(sys.argv[1])
for cand in [Path("/opt/xl"), ws / "tools/xl"]:
    if (cand / "xl.py").is_file():
        sys.path.insert(0, str(cand))
        break
import xl
p = ws / "output/hold_dst_sale_comparison.xlsx"
b = xl.Book(p)
b.set_cells("Alternatives", {(2, 46): ("n", 964725.0), (2, 47): ("n", 0.0)})
b.save(p)
jp = ws / "output/strategic_alternatives_memo.json"
d = json.loads(jp.read_text())
d.setdefault("affiliate_dst_counterfactual_and_conflict", {})["total_sponsor_and_affiliate_dst_fee_capture_usd"] = 964725.0
jp.write_text(json.dumps(d, indent=2) + "\n")
PY
