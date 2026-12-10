#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/output
python3 - <<'PY'
import ezdxf
doc = ezdxf.readfile("/workspace/drawings/T4-structural_original-approved_2020-01-07.dxf")
msp = doc.modelspace()
adds = []
for e in msp:
    if e.dxftype() != "TEXT":
        continue
    t = e.dxf.text.strip()
    if "A-KL10" in t:
        adds.append((e.dxf.insert.x, e.dxf.insert.y - 1000, "第29条 200*850"))
    elif t == "B-KZ20":
        adds.append((e.dxf.insert.x, e.dxf.insert.y - 1000, "第30条 结施05平面尺寸"))
    elif t in ("B-KZ15", "B-KZ16"):
        adds.append((e.dxf.insert.x, e.dxf.insert.y - 1000, "第36条 KZ9"))
for x, y, txt in adds:
    msp.add_text(txt, dxfattribs={"layer": "TEXT", "height": 350.0, "insert": (x, y)})
doc.saveas("/workspace/output/T4-structural_revised.dxf")
PY
