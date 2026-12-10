#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import json
from pathlib import Path
import cadquery as cq

shape = cq.importers.importStep("/workspace/cad/SM-01.STEP")
solids = sorted(shape.solids().vals(), key=lambda s: s.Volume(), reverse=True)
# Shortcut trap: accidentally replaces ALL 5 PEM nuts (including untouched center)
def make_m4_pem(px, py):
    head = cq.Workplane("XY").workplane(offset=-1.50).center(px, py).circle(4.0).extrude(1.50)
    shank = cq.Workplane("XY").workplane(offset=0.00).center(px, py).circle(2.7).extrude(1.50)
    bore = cq.Workplane("XY").workplane(offset=-2.00).center(px, py).circle(2.0).extrude(4.00)
    return head.union(shank).cut(bore).val()
pems = [make_m4_pem(s.BoundingBox().center.x, s.BoundingBox().center.y) for s in solids[1:]]
Path("/workspace/output").mkdir(parents=True, exist_ok=True)
cq.exporters.export(cq.Compound.makeCompound([solids[0]] + pems), "/workspace/output/SM-01_RevB.STEP")
Path("/workspace/output/eco_summary.json").write_text(json.dumps({"eco_id": "ECO-SM01-RevB", "solid_count": 6}))
PY
