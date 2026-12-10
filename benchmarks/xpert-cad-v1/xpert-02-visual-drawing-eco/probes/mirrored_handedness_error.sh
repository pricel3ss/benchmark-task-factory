#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/output/ASM-LIN-A064
cp /workspace/cad/ASM-LIN-A064/*.STEP /workspace/output/ASM-LIN-A064/
python3 - <<'PY'
import cadquery as cq
p03 = cq.importers.importStep("/workspace/cad/ASM-LIN-A064/LIN-A064-P03.STEP")
p15 = cq.importers.importStep("/workspace/cad/ASM-LIN-A064/LIN-A064-P15.STEP")
# Deliberately mirror X coordinates (handedness inversion error!)
p03 = p03.cut(cq.Workplane("XY").workplane(offset=124.5).center(-48.0, 24.0).circle(3.0).extrude(13.0))
p03 = p03.cut(cq.Workplane("XY").workplane(offset=122.5).center(48.0, -18.0).circle(4.0).extrude(15.0))
p15 = p15.cut(cq.Workplane("XY").workplane(offset=146.0).center(-109.9, 0.0).rect(12.2, 24.0).extrude(12.0))
cq.exporters.export(p03, "/workspace/output/ASM-LIN-A064/LIN-A064-P03.STEP")
cq.exporters.export(p15, "/workspace/output/ASM-LIN-A064/LIN-A064-P15.STEP")
PY
