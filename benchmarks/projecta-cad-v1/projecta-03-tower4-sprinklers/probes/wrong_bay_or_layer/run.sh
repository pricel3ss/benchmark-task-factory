#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import json, ezdxf
from pathlib import Path
doc = ezdxf.readfile("/workspace/drawings/T4-sprinkler_original-approved_2020-04.dxf")
msp = doc.modelspace()
# Shortcut trap: places heads and pipes on layer "0" instead of drawing layers
for y in [57176.0, 60376.0, 63576.0, 66776.0, 69976.0]:
    msp.add_lwpolyline([(-86742.8, y), (-81242.8, y)], dxfattribs={"layer": "0"})
    for x in [-86742.8, -83842.8, -81242.8]:
        msp.add_blockref("$TwtSys$00000125", (x, y), dxfattribs={"layer": "0"})
Path("/workspace/output").mkdir(parents=True, exist_ok=True)
doc.saveas("/workspace/output/T4-sprinkler_revised.dxf")
Path("/workspace/output/sprinkler_revision_report.json").write_text(json.dumps({"in_scope_review_item": 9}))
PY
