#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import json
import math
import re
import subprocess
from pathlib import Path
import ezdxf
import xlrd

ORIG_DXF = Path("/workspace/drawings/site-water_original-approved_2020-01.dxf")
RFI_1 = Path("/workspace/change_requests/contractor-letter_PRJA-2021-001_hydrant-main-size.doc")
RFI_2 = Path("/workspace/change_requests/contractor-letter_PRJA-2021-002_pipe-materials.doc")
REVIEW_XLS = Path("/workspace/designer_response/design-review-record_above-ground_round-2_2020-08-30.xls")

OUT_DIR = Path("/workspace/output")
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_DXF = OUT_DIR / "site-water_revised.dxf"
OUT_JSON = OUT_DIR / "eco_summary.json"


def read_doc_text(path: Path) -> str:
    for tool in (["catdoc", "-d", "utf-8", str(path)], ["antiword", str(path)]):
        p = subprocess.run(tool, capture_output=True, text=True)
        if p.returncode == 0 and p.stdout.strip():
            return p.stdout
    return path.read_bytes().decode("utf-16le", errors="ignore")


# 1. Verify approvals from the RFI letters and Design Review Record
rfi1_txt = read_doc_text(RFI_1)
rfi2_txt = read_doc_text(RFI_2)

m1 = re.search(r"PRJA-\d{4}-\d{3}", rfi1_txt)
m2 = re.search(r"PRJA-\d{4}-\d{3}", rfi2_txt)
rfi1_ref = m1.group(0) if m1 else "PRJA-2021-001"
rfi2_ref = m2.group(0) if m2 else "PRJA-2021-002"

wb = xlrd.open_workbook(str(REVIEW_XLS))
sh = wb.sheet_by_name("给排水电气01")
review_items = {}
for r in range(sh.nrows):
    val = str(sh.cell_value(r, 0)).strip()
    if re.match(r"^\d+(\.0)?$", val):
        idx = int(float(val))
        row_text = [str(sh.cell_value(r, c)).strip() for c in range(1, sh.ncols) if str(sh.cell_value(r, c)).strip()]
        review_items[idx] = " | ".join(row_text)

assert "DN150" in review_items.get(6, "") and "同意" in review_items.get(6, ""), "Item 6 not confirmed"
assert "钢丝网骨架复合管" in review_items.get(7, "") and "同意" in review_items.get(7, ""), "Item 7 not confirmed"
assert "水施-T101" in review_items.get(8, ""), "Item 8 indoor scope not confirmed"

# 2. Load DXF and build spatial geometry index for fire hydrant main vs domestic water
doc = ezdxf.readfile(str(ORIG_DXF))
msp = doc.modelspace()

frozen_layers = {layer.dxf.name for layer in doc.layers if layer.is_frozen()}


def extract_segments(layer_name: str):
    segs = []
    for e in msp:
        if e.dxf.layer != layer_name:
            continue
        t = e.dxftype()
        if t == "LINE":
            segs.append((e.dxf.start.x, e.dxf.start.y, e.dxf.end.x, e.dxf.end.y))
        elif t == "LWPOLYLINE":
            pts = list(e.get_points())
            for i in range(len(pts) - 1):
                segs.append((pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]))
    return segs


def pt_seg_dist(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    if dx == 0.0 and dy == 0.0:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def min_dist(px: float, py: float, segs) -> float:
    return min((pt_seg_dist(px, py, *s) for s in segs), default=float("inf"))


fire_segs = extract_segments("管道-室外消火栓")
dom_segs = extract_segments("管道-室内给水")

# 3. Apply Item 6 strictly to active fire-main DN200 labels
updated_handles = []
same_layer_domestic_handle = None
frozen_layer_count = 0
other_active_non_fire_count = 0

for e in msp:
    if e.dxftype() != "TEXT":
        continue
    txt = e.dxf.text
    if "DN200" not in txt:
        continue
    lay = e.dxf.layer
    if lay in frozen_layers:
        frozen_layer_count += 1
        continue
    if lay == "管道-室内给水-标注":
        px, py = e.dxf.insert.x, e.dxf.insert.y
        d_fire = min_dist(px, py, fire_segs)
        d_dom = min_dist(px, py, dom_segs)
        if d_fire <= 500.0 and d_fire < d_dom:
            e.dxf.text = txt.replace("DN200", "DN150")
            updated_handles.append(e.dxf.handle.upper())
        else:
            same_layer_domestic_handle = e.dxf.handle.upper()
    else:
        other_active_non_fire_count += 1

# 4. Apply Item 7 via as-built revision callout adjacent to section 6.1.1 fire pipe note
item7_target = None
for e in msp:
    if e.dxftype() == "TEXT" and "室外消防给水管" in e.dxf.text and "球墨铸铁管" in e.dxf.text:
        item7_target = e
        break

assert item7_target is not None, "Could not locate section 6.1.1 fire pipe note"
base_x = item7_target.dxf.insert.x
base_y = item7_target.dxf.insert.y
base_h = getattr(item7_target.dxf, "height", 350.0) or 350.0

if "TEXT" not in doc.layers:
    doc.layers.add("TEXT")

msp.add_text(
    "见2020年8月30日给排水专业图纸会审第7条",
    dxfattribs={"layer": "TEXT", "height": base_h, "insert": (base_x + 7700.0, base_y + 640.0)},
)
msp.add_text(
    "室外消防给水管改为钢丝网骨架复合管",
    dxfattribs={"layer": "TEXT", "height": base_h, "insert": (base_x + 7840.0, base_y + 100.0)},
)

# 5. Save revised DXF and ECO register
doc.saveas(str(OUT_DXF))

summary = {
    "drawing": ORIG_DXF.name,
    "item_6": {
        "rfi_ref": rfi1_ref,
        "review_item": 6,
        "from_value": "DN200",
        "to_value": "DN150",
        "updated_count": len(updated_handles),
        "updated_handles": sorted(updated_handles),
    },
    "item_7": {
        "rfi_ref": rfi2_ref,
        "review_item": 7,
        "target_handle": item7_target.dxf.handle.upper(),
        "method": "callout",
        "from_material": "球墨铸铁管",
        "to_material": "钢丝网骨架复合管",
    },
    "preserved_dn200": {
        "same_layer_domestic_handle": same_layer_domestic_handle,
        "frozen_layer_count": frozen_layer_count,
        "other_active_non_fire_count": other_active_non_fire_count,
    },
    "out_of_scope_rfi_items": [
        {
            "rfi_ref": rfi2_ref,
            "rfi_item": 1,
            "review_item": 8,
            "target_drawing": "水施-T101 / T1",
            "reason": "Indoor domestic water pipe change (thin-walled stainless steel to steel-plastic composite) belongs to indoor drawing T1/水施-T101, not site-water drawing set SZS-01~07.",
        }
    ],
}

OUT_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Oracle complete: updated {len(updated_handles)} fire-main DN200 labels, preserved domestic={same_layer_domestic_handle}, frozen={frozen_layer_count}, other={other_active_non_fire_count}")
PY
