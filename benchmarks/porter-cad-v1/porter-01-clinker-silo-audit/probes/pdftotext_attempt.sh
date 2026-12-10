#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/output
python3 - <<'PY'
import json, pymupdf
from pathlib import Path
chars = 0
for p in Path("/workspace/drawings").glob("*.pdf"):
    doc = pymupdf.open(str(p))
    chars += len(doc[0].get_text().strip())
Path("/workspace/output/coordination_audit.json").write_text(json.dumps({"extracted_chars": chars}))
PY
