#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/output
python3 - <<'PY'
import ezdxf
doc = ezdxf.readfile("/workspace/drawings/site-water_original-approved_2020-01.dxf")
for e in doc.modelspace():
    if e.dxftype() == "TEXT" and "DN200" in e.dxf.text:
        e.dxf.text = e.dxf.text.replace("DN200", "DN150")
doc.saveas("/workspace/output/site-water_revised.dxf")
PY
