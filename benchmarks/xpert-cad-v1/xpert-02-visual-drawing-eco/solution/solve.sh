#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import csv
import json
import math
import shutil
from pathlib import Path
import cadquery as cq
import pymupdf
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder

IN_DIR = Path("/workspace/cad/ASM-LIN-A064")
OUT_DIR = Path("/workspace/output/ASM-LIN-A064")
OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT_JSON = Path("/workspace/output/eco_report.json")

# Verify ECO drawing PDF exists
eco_pdf = pymupdf.open(str(IN_DIR / "ECO-LIN-A064-05_RevC_Drawing.pdf"))
assert len(eco_pdf) == 1
eco_pdf.close()

UNTOUCHED_FILES = [
    "LIN-A064-P01.STEP",
    "LIN-A064-P02.STEP",
    "LIN-A064-P04.STEP",
    "LIN-A064-P04B.STEP",
    "LIN-A064-P14.STEP",
    "LIN-A064-P14B.STEP",
]

for fn in UNTOUCHED_FILES:
    shutil.copy2(IN_DIR / fn, OUT_DIR / fn)

p03 = cq.importers.importStep(str(IN_DIR / "LIN-A064-P03.STEP"))
p15 = cq.importers.importStep(str(IN_DIR / "LIN-A064-P15.STEP"))

# Discover P15 curved slot pitch circle & angular spans dynamically
p15_r_inner, p15_r_outer, slot_spans = [], [], []
for f in p15.faces().vals():
    surf = BRepAdaptor_Surface(f.wrapped)
    if surf.GetType() != GeomAbs_Cylinder:
        continue
    c = surf.Cylinder()
    r = round(c.Radius(), 2)
    loc = c.Location()
    if abs(loc.X()) < 1.0 and abs(loc.Y()) < 1.0 and 60.0 < r < 105.0:
        angs = [math.degrees(math.atan2(v.toTuple()[1], v.toTuple()[0])) for v in f.Vertices()]
        if r < 84.5:
            p15_r_inner.append(r)
            slot_spans.append((round(min(angs), 3), round(max(angs), 3)))
        else:
            p15_r_outer.append(r)

slot_pitch_r = 0.5 * (min(p15_r_inner) + max(p15_r_outer))

# Discover P03 mating 8mm holes on slot_pitch_r
p03_mating = []
seen = set()
for f in p03.faces().vals():
    surf = BRepAdaptor_Surface(f.wrapped)
    if surf.GetType() != GeomAbs_Cylinder:
        continue
    c = surf.Cylinder()
    if abs(c.Axis().Direction().Z()) < 0.99:
        continue
    d = round(2.0 * c.Radius(), 2)
    if abs(d - 8.0) > 0.15:
        continue
    x, y = round(c.Location().X(), 2), round(c.Location().Y(), 2)
    if (x, y) in seen:
        continue
    seen.add((x, y))
    if abs(math.hypot(x, y) - slot_pitch_r) <= 1.0:
        p03_mating.append((x, y))

# Modify P03: upsize 4 inner holes to D=10x20 (Z=116.5..136.5) + Pin A (48,24) D=6x12 + Pin B (-48,-18) D=8x14
p03_mod = p03
for x, y in p03_mating:
    p03_mod = p03_mod.cut(cq.Workplane("XY").workplane(offset=116.5).center(x, y).circle(5.0).extrude(21.0))

p03_mod = p03_mod.cut(cq.Workplane("XY").workplane(offset=124.5).center(48.0, 24.0).circle(3.0).extrude(13.0))
p03_mod = p03_mod.cut(cq.Workplane("XY").workplane(offset=122.5).center(-48.0, -18.0).circle(4.0).extrude(15.0))

# Modify P15: widen 4 curved slots R=79..90 + Pin A thru + Pin B thru + +X cable notch (X=103.8..116, Y=-12..12, Z=146..156)
p15_mod = p15
r_in_new = slot_pitch_r - 5.5
r_out_new = slot_pitch_r + 5.5
for a1_deg, a2_deg in slot_spans:
    a1, a2 = math.radians(a1_deg), math.radians(a2_deg)
    a_mid = 0.5 * (a1 + a2)
    sec = (
        cq.Workplane("XY").workplane(offset=135.0)
        .moveTo(r_in_new * math.cos(a1), r_in_new * math.sin(a1))
        .threePointArc((r_in_new * math.cos(a_mid), r_in_new * math.sin(a_mid)), (r_in_new * math.cos(a2), r_in_new * math.sin(a2)))
        .lineTo(r_out_new * math.cos(a2), r_out_new * math.sin(a2))
        .threePointArc((r_out_new * math.cos(a_mid), r_out_new * math.sin(a_mid)), (r_out_new * math.cos(a1), r_out_new * math.sin(a1)))
        .close()
        .extrude(23.0)
    )
    c1 = cq.Workplane("XY").workplane(offset=135.0).center(slot_pitch_r * math.cos(a1), slot_pitch_r * math.sin(a1)).circle(5.5).extrude(23.0)
    c2 = cq.Workplane("XY").workplane(offset=135.0).center(slot_pitch_r * math.cos(a2), slot_pitch_r * math.sin(a2)).circle(5.5).extrude(23.0)
    p15_mod = p15_mod.cut(sec).cut(c1).cut(c2)

p15_mod = p15_mod.cut(cq.Workplane("XY").workplane(offset=135.0).center(48.0, 24.0).circle(3.0).extrude(23.0))
p15_mod = p15_mod.cut(cq.Workplane("XY").workplane(offset=135.0).center(-48.0, -18.0).circle(4.0).extrude(23.0))

notch = cq.Workplane("XY").workplane(offset=146.0).center(109.9, 0.0).rect(12.2, 24.0).extrude(12.0)
p15_mod = p15_mod.cut(notch)

cq.exporters.export(p03_mod, str(OUT_DIR / "LIN-A064-P03.STEP"))
cq.exporters.export(p15_mod, str(OUT_DIR / "LIN-A064-P15.STEP"))

# Rebuild combined 8-solid assembly.step
all_files = sorted(UNTOUCHED_FILES + ["LIN-A064-P03.STEP", "LIN-A064-P15.STEP"])
assy = cq.Assembly(name="ASM-LIN-A064-RevC")
part_vols = {}
for fn in all_files:
    sh = cq.importers.importStep(str(OUT_DIR / fn))
    part_vols[fn] = sum(s.Volume() for s in sh.solids().vals())
    assy.add(sh, name=fn.replace(".STEP", ""))
assy.save(str(OUT_DIR / "assembly.step"))

# Recompute bom.csv
rows = []
with (IN_DIR / "bom.csv").open(newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    fieldnames = reader.fieldnames
    for row in reader:
        if row["part_id"] == "FAST-M8-25":
            continue
        sf = row["step_file"].strip()
        if sf and sf in part_vols:
            dens = float(row["density_kg_m3"])
            qty = int(row["qty"])
            um = round(part_vols[sf] * 1e-9 * dens, 4)
            tm = round(um * qty, 4)
            row["unit_mass_kg"] = f"{um:.4f}"
            row["total_mass_kg"] = f"{tm:.4f}"
        rows.append(row)

rows.extend([
    {
        "part_id": "FAST-M10-30",
        "description": "ISO 4762 M10x30 Socket Head Cap Screw",
        "material": "AISI 4140 Steel",
        "density_kg_m3": "7850",
        "qty": "4",
        "unit_mass_kg": "0.0290",
        "total_mass_kg": "0.1160",
        "step_file": "",
    },
    {
        "part_id": "PIN-6-30",
        "description": "ISO 2338 Ø6x30 Dowel Pin",
        "material": "AISI 4140 Steel",
        "density_kg_m3": "7850",
        "qty": "1",
        "unit_mass_kg": "0.0067",
        "total_mass_kg": "0.0067",
        "step_file": "",
    },
    {
        "part_id": "PIN-8-30",
        "description": "ISO 2338 Ø8x30 Dowel Pin",
        "material": "AISI 4140 Steel",
        "density_kg_m3": "7850",
        "qty": "1",
        "unit_mass_kg": "0.0118",
        "total_mass_kg": "0.0118",
        "step_file": "",
    },
])

with (OUT_DIR / "bom.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

total_mass = round(sum(float(r["total_mass_kg"]) for r in rows), 4)

report = {
    "eco_id": "ECO-LIN-A064-05",
    "revision": "C",
    "modified_parts": ["LIN-A064-P03", "LIN-A064-P15"],
    "untouched_parts": [fn.replace(".STEP", "") for fn in UNTOUCHED_FILES],
    "pin_a": {"x": 48.0, "y": 24.0, "diameter_mm": 6.0, "p03_depth_mm": 12.0},
    "pin_b": {"x": -48.0, "y": -18.0, "diameter_mm": 8.0, "p03_depth_mm": 14.0},
    "cable_notch_rim": "+X",
    "total_assembly_mass_kg": total_mass,
}
REPORT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(f"Oracle complete: total_mass={total_mass:.4f} kg, P03_vol={part_vols['LIN-A064-P03.STEP']:.1f}, P15_vol={part_vols['LIN-A064-P15.STEP']:.1f}")
PY
