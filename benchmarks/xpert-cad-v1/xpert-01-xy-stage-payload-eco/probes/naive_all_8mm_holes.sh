#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/output/ASM-LIN-A064
cp /workspace/cad/ASM-LIN-A064/*.STEP /workspace/output/ASM-LIN-A064/
python3 - <<'PY'
import cadquery as cq
p03 = cq.importers.importStep("/workspace/cad/ASM-LIN-A064/LIN-A064-P03.STEP")
for sx in (-59.75, 59.75, -91.0, 91.0):
    for sy in (-59.75, 59.75, -91.0, 91.0):
        if abs(abs(sx) - abs(sy)) < 0.1:
            p03 = p03.cut(cq.Workplane("XY").workplane(offset=116.5).center(sx, sy).circle(5.0).extrude(21.0))
cq.exporters.export(p03, "/workspace/output/ASM-LIN-A064/LIN-A064-P03.STEP")
PY
