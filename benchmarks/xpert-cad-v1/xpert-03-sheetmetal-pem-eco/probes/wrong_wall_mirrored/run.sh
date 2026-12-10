#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import json
from pathlib import Path
import cadquery as cq

shape = cq.importers.importStep("/workspace/cad/SM-01.STEP")
solids = sorted(shape.solids().vals(), key=lambda s: s.Volume(), reverse=True)
chassis_wp = cq.Workplane(obj=solids[0])
# Shortcut trap: cuts IEC C14 on WRONG wall (-Y front wall instead of +Y back wall)
iec_wrong = cq.Workplane("XZ").workplane(offset=5.0).center(215.0, 20.0).rect(27.5, 19.5).extrude(-10.0)
chassis_wp = chassis_wp.cut(iec_wrong)
Path("/workspace/output").mkdir(parents=True, exist_ok=True)
cq.exporters.export(cq.Compound.makeCompound([chassis_wp.val()] + solids[1:]), "/workspace/output/SM-01_RevB.STEP")
Path("/workspace/output/eco_summary.json").write_text(json.dumps({"eco_id": "ECO-SM01-RevB", "iec_cutout_wall": "-Y"}))
PY
