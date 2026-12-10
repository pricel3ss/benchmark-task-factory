#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import json
import subprocess
from collections import Counter
from pathlib import Path
import ezdxf
import xlrd

ORIG_DXF = Path("/workspace/drawings/T4-sprinkler_original-approved_2020-04.dxf")
LETTER_DOC = Path("/workspace/change_request/contractor-letter_PRJA-2022-002_sprinklers.doc")
REVIEW_XLS = Path("/workspace/designer_response/design-review-record_above-ground_round-2_2020-08-30.xls")
OUT_DXF = Path("/workspace/output/T4-sprinkler_revised.dxf")
OUT_JSON = Path("/workspace/output/sprinkler_revision_report.json")
OUT_DXF.parent.mkdir(parents=True, exist_ok=True)

# 1. Parse contractor letter and review record to confirm scope items dynamically
letter_txt = subprocess.check_output(["antiword", str(LETTER_DOC)], text=True, errors="ignore")
wb = xlrd.open_workbook(str(REVIEW_XLS))
in_scope_item = None
out_of_scope_items = []
target_sheet = None
for sname in wb.sheet_names():
    if "给排水" not in sname:
        continue
    sh = wb.sheet_by_name(sname)
    for r in range(sh.nrows):
        row = [str(sh.cell_value(r, c)).strip() for c in range(sh.ncols)]
        joined = " ".join(x for x in row if x)
        if "4A-8" in joined and "架空" in joined and "商铺" in joined and "喷淋" in joined:
            in_scope_item = int(float(row[0]))
            target_sheet = "水施-11"
        elif "地下一层" in joined and "变配电房" in joined and "喷淋" in joined:
            out_of_scope_items.append(int(float(row[0])))

assert in_scope_item == 9, f"Expected item 9, got {in_scope_item}"
assert 10 in out_of_scope_items, f"Expected item 10 in out_of_scope, got {out_of_scope_items}"

# 2. Load original DXF and discover adjacent ground-floor shop bay sprinkler conventions
doc = ezdxf.readfile(str(ORIG_DXF))
msp = doc.modelspace()

# Locate adjacent ground-floor shop bay heads around X in [-95500, -88500], Y in [56500, 70500]
adj_heads = []
for e in msp:
    if e.dxftype() == "INSERT":
        p = e.dxf.insert
        if -95500 <= p.x <= -88500 and 56500 <= p.y <= 70500:
            adj_heads.append(e)

block_name = Counter(e.dxf.name for e in adj_heads).most_common(1)[0][0]
head_layer = Counter(e.dxf.layer for e in adj_heads).most_common(1)[0][0]
adj_heads = [e for e in adj_heads if e.dxf.name == block_name and e.dxf.layer == head_layer]
assert len(adj_heads) == 15, f"Expected 15 adjacent shop heads, found {len(adj_heads)}"

# Discover sprinkler pipe layer & horizontal header Y / vertical sub-main X in adjacent bay
pipe_layers = Counter()
header_y = None
submain_x_candidates = Counter()
for e in msp:
    if e.dxftype() == "LWPOLYLINE":
        pts = list(e.get_points())
        if len(pts) >= 2:
            x0, y0 = pts[0][0], pts[0][1]
            x1, y1 = pts[-1][0], pts[-1][1]
            if (-95500 <= x0 <= -88500 and 56500 <= y0 <= 70500) or (-95500 <= x1 <= -88500 and 56500 <= y1 <= 70500):
                if abs(y0 - y1) < 1.0 and abs(x0 - x1) > 800:
                    pipe_layers[e.dxf.layer] += 1
                    if 64000 <= y0 <= 64600 and abs(x0 - x1) > 4000:
                        header_y = round(y0, 1)
                if abs(x0 - x1) < 1.0 and abs(y0 - y1) > 2000 and -93500 <= x0 <= -92000:
                    submain_x_candidates[round(x0, 1)] += 1

pipe_layer = pipe_layers.most_common(1)[0][0]
adj_submain_x = submain_x_candidates.most_common(1)[0][0]
assert header_y is not None, "Could not detect horizontal header Y"

# Discover sprinkler pipe-diameter text layer in adjacent bay
text_layers = Counter()
text_height = 250.0
for e in msp:
    if e.dxftype() == "TEXT":
        p = e.dxf.insert
        if -95500 <= p.x <= -88500 and 56500 <= p.y <= 70500:
            if e.dxf.text.strip() in ("DN25", "DN32", "DN50", "DN65"):
                text_layers[e.dxf.layer] += 1
                text_height = float(getattr(e.dxf, "height", 250.0) or 250.0)
text_layer = text_layers.most_common(1)[0][0]

# 3. Synthesize new ground-floor shop sprinkler network (+8000 mm bay shift along X)
BAY_DX = 8000.0
new_submain_x = round(adj_submain_x + BAY_DX, 1)

# Group adjacent head coordinates into sorted columns and rows
adj_xy = sorted((round(e.dxf.insert.x, 1), round(e.dxf.insert.y, 1)) for e in adj_heads)
cols_x = sorted({round(x, 1) for x, _ in adj_xy})
rows_y = sorted({round(y, 1) for _, y in adj_xy})
assert len(cols_x) == 3 and len(rows_y) == 5, f"Expected 3x5 grid, got {len(cols_x)}x{len(rows_y)}"

new_cols_x = [round(x + BAY_DX, 1) for x in cols_x]
new_heads_xy = []
for y in rows_y:
    for x in new_cols_x:
        msp.add_blockref(block_name, (x, y), dxfattribs={"layer": head_layer})
        new_heads_xy.append([x, y])

# Add pipes on pipe_layer
added_pipes = 0
# (a) Horizontal header extension from adjacent sub-main to new sub-main at header_y
msp.add_lwpolyline([(adj_submain_x, header_y), (new_submain_x, header_y)], dxfattribs={"layer": pipe_layer})
added_pipes += 1

# (b) Vertical sub-main at new_submain_x spanning all 5 branch rows (and tying into header_y)
y_stops = sorted(set(rows_y + [header_y]))
for y0, y1 in zip(y_stops[:-1], y_stops[1:]):
    msp.add_lwpolyline([(new_submain_x, y0), (new_submain_x, y1)], dxfattribs={"layer": pipe_layer})
    added_pipes += 1

# (c) 5 Horizontal branch pipes across all 3 columns, split at sub-main & middle column
x_left, x_mid, x_right = new_cols_x
for y in rows_y:
    # Left end branch (x_left -> new_submain_x)
    msp.add_lwpolyline([(x_left, y), (new_submain_x, y)], dxfattribs={"layer": pipe_layer})
    # Inner right branch (new_submain_x -> x_mid)
    msp.add_lwpolyline([(new_submain_x, y), (x_mid, y)], dxfattribs={"layer": pipe_layer})
    # Far right end branch (x_mid -> x_right)
    msp.add_lwpolyline([(x_mid, y), (x_right, y)], dxfattribs={"layer": pipe_layer})
    added_pipes += 3

# (d) Hydraulic pipe-diameter TEXT annotations on text_layer matching adjacent shop bay
label_counts = {"DN25": 0, "DN32": 0, "DN50": 0}
for y in rows_y:
    # Left end branch (1 head -> DN25)
    msp.add_text("DN25", dxfattribs={"layer": text_layer, "height": text_height, "insert": ((x_left + new_submain_x) / 2.0, y + 150.0)})
    label_counts["DN25"] += 1
    # Inner right branch (2 heads -> DN32)
    msp.add_text("DN32", dxfattribs={"layer": text_layer, "height": text_height, "insert": ((new_submain_x + x_mid) / 2.0, y + 150.0)})
    label_counts["DN32"] += 1
    # Far right end branch (1 head -> DN25)
    msp.add_text("DN25", dxfattribs={"layer": text_layer, "height": text_height, "insert": ((x_mid + x_right) / 2.0, y + 150.0)})
    label_counts["DN25"] += 1

# Sub-main vertical labels: outer spans (3 heads -> DN32), inner spans (6 heads -> DN50)
msp.add_text("DN32", dxfattribs={"layer": text_layer, "height": text_height, "insert": (new_submain_x - 150.0, (rows_y[0] + rows_y[1]) / 2.0), "rotation": 90.0})
msp.add_text("DN50", dxfattribs={"layer": text_layer, "height": text_height, "insert": (new_submain_x - 150.0, (rows_y[1] + rows_y[2]) / 2.0), "rotation": 90.0})
msp.add_text("DN50", dxfattribs={"layer": text_layer, "height": text_height, "insert": (new_submain_x - 150.0, (rows_y[3] + header_y) / 2.0), "rotation": 90.0})
msp.add_text("DN32", dxfattribs={"layer": text_layer, "height": text_height, "insert": (new_submain_x - 150.0, (rows_y[3] + rows_y[4]) / 2.0), "rotation": 90.0})
label_counts["DN32"] += 2
label_counts["DN50"] += 2

doc.saveas(str(OUT_DXF))

report = {
    "in_scope_review_item": in_scope_item,
    "out_of_scope_review_items": sorted(out_of_scope_items),
    "target_sheet": target_sheet,
    "sprinkler_block_name": block_name,
    "sprinkler_head_layer": head_layer,
    "sprinkler_pipe_layer": pipe_layer,
    "sprinkler_text_layer": text_layer,
    "added_sprinkler_heads_count": len(new_heads_xy),
    "added_sprinkler_heads_xy": new_heads_xy,
    "added_pipe_segments_count": added_pipes,
    "header_tie_in_xy": [adj_submain_x, header_y],
    "submain_x": new_submain_x,
    "pipe_diameter_label_counts": label_counts,
}
OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False))
print(f"Wrote {OUT_DXF} and {OUT_JSON} ({len(new_heads_xy)} heads, {added_pipes} pipe segments)")
PY
