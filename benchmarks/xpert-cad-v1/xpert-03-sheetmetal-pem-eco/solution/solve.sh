#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import json
import math
from pathlib import Path
import cadquery as cq

IN_STEP = Path("/workspace/cad/SM-01.STEP")
OUT_STEP = Path("/workspace/output/SM-01_RevB.STEP")
OUT_JSON = Path("/workspace/output/eco_summary.json")
OUT_STEP.parent.mkdir(parents=True, exist_ok=True)

# 1. Load baseline 6-solid assembly and separate chassis vs 5 clinched PEM nuts
shape = cq.importers.importStep(str(IN_STEP))
solids = shape.solids().vals()
assert len(solids) == 6, f"Expected 6 solids in SM-01.STEP, got {len(solids)}"

# Identify chassis (largest solid) vs 5 PEM nuts
solids_sorted = sorted(solids, key=lambda s: s.Volume(), reverse=True)
chassis_solid = solids_sorted[0]
pem_solids = solids_sorted[1:]

# Identify center untouched PEM nut (closest to (250, 160)) vs 4 outer PEM nuts
def centroid_xy(s):
    c = s.BoundingBox().center
    return (round(float(c.x), 2), round(float(c.y), 2))

center_pem = min(pem_solids, key=lambda s: math.hypot(s.BoundingBox().center.x - 250.0, s.BoundingBox().center.y - 160.0))
outer_pems = [s for s in pem_solids if s is not center_pem]
outer_stations = sorted(centroid_xy(s) for s in outer_pems)
center_station = centroid_xy(center_pem)
assert len(outer_stations) == 4, f"Expected 4 outer PEM stations, got {len(outer_stations)}"

# 2. Surgically cut chassis B-rep (preserving all bends, flanges, vent slots, and -Y front wall)
chassis_wp = cq.Workplane(obj=chassis_solid)

# (a) Enlarge 4 outer PEM mounting holes to DIA 5.40 (R=2.70) through base plate Z=[0.0, 1.2]
for px, py in outer_stations:
    hole_cyl = (
        cq.Workplane("XY")
        .workplane(offset=-1.0)
        .center(px, py)
        .circle(2.70)
        .extrude(4.0)
    )
    chassis_wp = chassis_wp.cut(hole_cyl)

# (b) Cut IEC C14 rectangular cutout on +Y back wall (Y=[321.2, 322.4]):
#     Center (X=215.0, Z=20.0), Width 27.5 (X), Height 19.5 (Z)
iec_box = (
    cq.Workplane("XZ")
    .workplane(offset=-325.0)
    .center(215.0, 20.0)
    .rect(27.5, 19.5)
    .extrude(8.0)
)
chassis_wp = chassis_wp.cut(iec_box)

# (c) Cut 2x M3 mounting holes (DIA 3.40 -> R=1.70) on +Y back wall at (195.0, 20.0) and (235.0, 20.0)
for hx in (195.0, 235.0):
    m3_cyl = (
        cq.Workplane("XZ")
        .workplane(offset=-325.0)
        .center(hx, 20.0)
        .circle(1.70)
        .extrude(8.0)
    )
    chassis_wp = chassis_wp.cut(m3_cyl)

# (d) Cut 1x asymmetric ground-lug hole (DIA 4.20 -> R=2.10) on +Y back wall at (255.0, 15.0)
gnd_cyl = (
    cq.Workplane("XZ")
    .workplane(offset=-325.0)
    .center(255.0, 15.0)
    .circle(2.10)
    .extrude(8.0)
)
chassis_wp = chassis_wp.cut(gnd_cyl)

new_chassis_solid = chassis_wp.val()
assert new_chassis_solid.isValid(), "Modified chassis solid is not valid!"

# 3. Build 4 new M4 PEM nut solid bodies per Detail A:
#    Head DIA 8.00 (R=4.0) Z=[-1.50, 0.00], Shank DIA 5.40 (R=2.7) Z=[0.00, +1.50], Thru Bore DIA 4.00 (R=2.0)
def make_m4_pem(px, py):
    head = cq.Workplane("XY").workplane(offset=-1.50).center(px, py).circle(4.0).extrude(1.50)
    shank = cq.Workplane("XY").workplane(offset=0.00).center(px, py).circle(2.7).extrude(1.50)
    bore = cq.Workplane("XY").workplane(offset=-2.00).center(px, py).circle(2.0).extrude(4.00)
    return head.union(shank).cut(bore).val()

new_m4_pems = [make_m4_pem(px, py) for px, py in outer_stations]
for p in new_m4_pems:
    assert p.isValid(), "New M4 PEM solid is not valid!"

# 4. Assemble valid 6-solid compound STEP (1 chassis + 1 untouched center M2.5 PEM + 4 new M4 PEMs)
all_solids = [new_chassis_solid, center_pem] + new_m4_pems
compound = cq.Compound.makeCompound(all_solids)
cq.exporters.export(compound, str(OUT_STEP))

# 5. Compute exact engineering summary
RHO_KG_PER_MM3 = 7.85e-6
chassis_vol = float(new_chassis_solid.Volume())
center_vol = float(center_pem.Volume())
m4_unit_vol = float(new_m4_pems[0].Volume())
total_vol = chassis_vol + center_vol + sum(float(p.Volume()) for p in new_m4_pems)
total_mass = total_vol * RHO_KG_PER_MM3

summary = {
    "eco_id": "ECO-SM01-RevB",
    "solid_count": len(all_solids),
    "chassis_volume_mm3": round(chassis_vol, 3),
    "untouched_pem_station_xy": [round(center_station[0], 2), round(center_station[1], 2)],
    "untouched_pem_volume_mm3": round(center_vol, 3),
    "upgraded_m4_pem_stations_xy": [[round(x, 2), round(y, 2)] for x, y in outer_stations],
    "upgraded_m4_pem_unit_volume_mm3": round(m4_unit_vol, 3),
    "total_assembly_volume_mm3": round(total_vol, 3),
    "total_assembly_mass_kg": round(total_mass, 5),
    "iec_cutout_wall": "+Y",
    "iec_cutout_center_xz": [215.0, 20.0],
    "ground_lug_center_xz": [255.0, 15.0],
}
OUT_JSON.write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
PY
