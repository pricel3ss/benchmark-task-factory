#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import json
import math
import re
from pathlib import Path
import ezdxf
import xlrd

ORIG_DXF = Path("/workspace/drawings/T4-structural_original-approved_2020-01-07.dxf")
REVIEW_XLS = Path("/workspace/designer_response/design-review-record_above-ground_round-2_2020-08-30.xls")
OUT_DIR = Path("/workspace/output")
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_DXF = OUT_DIR / "T4-structural_revised.dxf"
OUT_JSON = OUT_DIR / "eco_summary.json"

# 1. Read all structural sheets of the Design Review Record
wb = xlrd.open_workbook(str(REVIEW_XLS))
item_info = {}
basement_foundation_items = []
other_tower_items = []

for name in wb.sheet_names():
    if "结构" not in name:
        continue
    sh = wb.sheet_by_name(name)
    for r in range(sh.nrows):
        raw_id = str(sh.cell_value(r, 0)).strip()
        if not re.match(r"^\d+(\.0)?$", raw_id):
            continue
        idx = int(float(raw_id))
        row_vals = [str(sh.cell_value(r, c)).strip() for c in range(1, sh.ncols) if str(sh.cell_value(r, c)).strip()]
        joined = " | ".join(row_vals)
        item_info[idx] = {"sheet": name, "text": joined}
        if idx <= 28:
            other_tower_items.append(idx)
        elif any(k in joined for k in ("地下室", "GS-01", "结施T-02")):
            basement_foundation_items.append(idx)

for req in (29, 30, 31, 36):
    assert req in item_info and "同意" in item_info[req]["text"], f"Review item {req} not approved"

# 2. Load DXF and index modelspace TEXT entities & sheet titles
doc = ezdxf.readfile(str(ORIG_DXF))
msp = doc.modelspace()

if "TEXT" not in doc.layers:
    doc.layers.add("TEXT")

texts = []
sheet_titles = []
for e in msp:
    if e.dxftype() != "TEXT":
        continue
    rec = {
        "entity": e,
        "handle": e.dxf.handle.upper(),
        "layer": e.dxf.layer,
        "x": e.dxf.insert.x,
        "y": e.dxf.insert.y,
        "text": e.dxf.text.strip(),
        "height": getattr(e.dxf, "height", 350.0) or 350.0,
    }
    texts.append(rec)
    if rec["layer"] == "2-板-文字":
        sheet_titles.append(rec)


def nearest_sheet_title(x: float, y: float, keyword: str):
    cands = [s for s in sheet_titles if keyword in s["text"]]
    return min(cands, key=lambda s: math.hypot(s["x"] - x, s["y"] - y))


def add_callout(x: float, y: float, line1: str, line2: str, dx: float = -3000.0, dy: float = -6000.0):
    msp.add_text(line1, dxfattribs={"layer": "TEXT", "height": 350.0, "insert": (x + dx, y + dy)})
    msp.add_text(line2, dxfattribs={"layer": "TEXT", "height": 350.0, "insert": (x + dx, y + dy - 600.0)})


# Item 29: A-KL10(5) on 5F..20F beam plans (结施-28..34)
item29_targets = []
floor5_plus_keywords = ("五层", "六层", "八层", "九~十一层", "十二~十四层", "十五~十七层", "十八~二十层")
for rec in texts:
    if rec["layer"] == "Beam-nox" and "A-KL10(5)" in rec["text"]:
        st = nearest_sheet_title(rec["x"], rec["y"], "梁配筋图")
        if any(k in st["text"] for k in floor5_plus_keywords):
            item29_targets.append(rec)

item29_targets.sort(key=lambda r: r["x"])
for rec in item29_targets:
    add_callout(
        rec["x"], rec["y"],
        "见2020年8月30日结构专业图纸会审第29条",
        "A-KL10在卫生间降板处改为200*850",
        dx=-7500.0, dy=-10500.0,
    )

# Item 30: B-KZ20 on -0.050~5.700 plan (结施05) and rebar detail (结施06)
plan05_title = [s for s in sheet_titles if "-0.050~5.700墙柱定位图" in s["text"]][0]
item30_plan = min(
    [r for r in texts if r["layer"] == "Text-wall" and r["text"] == "B-KZ20"],
    key=lambda r: math.hypot(r["x"] - plan05_title["x"], r["y"] - plan05_title["y"]),
)
elev05_tags = [r for r in texts if r["layer"] == "z-计算配筋" and r["text"] == "-0.050~5.700"]
item30_detail = None
for r in texts:
    if r["layer"] == "z-计算配筋" and r["text"] == "B-KZ20":
        if any(math.hypot(r["x"] - et["x"], r["y"] - et["y"]) < 1500.0 for et in elev05_tags):
            item30_detail = r
            break
assert item30_detail is not None, "Could not locate B-KZ20 on 结施06 (-0.050~5.700)"

add_callout(
    item30_plan["x"], item30_plan["y"],
    "见2020年8月30日结构专业图纸会审第30条",
    "B-KZ20平面尺寸与结施06大样图矛盾，按结施05平面尺寸",
    dx=8000.0, dy=-3500.0,
)
add_callout(
    item30_detail["x"], item30_detail["y"],
    "见2020年8月30日结构专业图纸会审第30条",
    "B-KZ20平面尺寸与结施06大样图矛盾，按结施05平面尺寸",
    dx=-2000.0, dy=1500.0,
)

# Item 31: LL1 400x800 on 2F beam plan (结施25)
item31_target = [r for r in texts if r["layer"] == "Beam-noy" and r["text"] == "LL1 400x800"][0]
add_callout(
    item31_target["x"], item31_target["y"],
    "见2020年8月30日结构专业图纸会审第31条",
    "LL1连梁400x800构造做法按16G101-1第81页3-3剖面做法",
    dx=-10000.0, dy=-6000.0,
)

# Item 36: 4F (14.700~19.200, 结施-11) B-KZ15 & B-KZ16 -> KZ9
plan11_title = [s for s in sheet_titles if "14.700~19.200墙柱定位图" in s["text"]][0]
item36_kz15 = min(
    [r for r in texts if r["layer"] == "Text-wall" and r["text"] == "B-KZ15"],
    key=lambda r: math.hypot(r["x"] - plan11_title["x"], r["y"] - plan11_title["y"]),
)
item36_kz16 = min(
    [r for r in texts if r["layer"] == "Text-wall" and r["text"] == "B-KZ16"],
    key=lambda r: math.hypot(r["x"] - plan11_title["x"], r["y"] - plan11_title["y"]),
)

# Confirm missing B-KZ16 detail on 结施-12 (14.700~19.200)
elev12_tags = [r for r in texts if r["layer"] == "z-计算配筋" and r["text"] == "14.700~19.200"]
kz16_detail_found = any(
    r["layer"] == "z-计算配筋" and r["text"] == "B-KZ16" and any(math.hypot(r["x"] - et["x"], r["y"] - et["y"]) < 1500.0 for et in elev12_tags)
    for r in texts
)

mid_x = 0.5 * (item36_kz15["x"] + item36_kz16["x"])
mid_y = 0.5 * (item36_kz15["y"] + item36_kz16["y"])
add_callout(
    mid_x, mid_y,
    "见2020年8月30日结构专业图纸会审第36条",
    "4层B-KZ15、B-KZ16配筋大样按KZ9",
    dx=9000.0, dy=4000.0,
)

doc.saveas(str(OUT_DXF))

summary = {
    "drawing": ORIG_DXF.name,
    "revisions": {
        "item_29": {
            "review_sheet": item_info[29]["sheet"],
            "affected_sheet_count": len(item29_targets),
            "target_handles": sorted(r["handle"] for r in item29_targets),
            "approved_change": "A-KL10(5) depth reduced to 200x850 at dropped bathroom slab across 5F-20F (sheets 结施-28~34).",
        },
        "item_30": {
            "review_sheet": item_info[30]["sheet"],
            "plan_handle": item30_plan["handle"],
            "detail_handle": item30_detail["handle"],
            "approved_change": "B-KZ20 (-0.050~5.700) plan dimensions on 结施05 govern over conflicting 结施06 detail.",
        },
        "item_31": {
            "review_sheet": item_info[31]["sheet"],
            "target_handle": item31_target["handle"],
            "approved_change": "2F LL1 400x800 coupling beam detailing follows 16G101-1 p.81 section 3-3.",
        },
        "item_36": {
            "review_sheet": item_info[36]["sheet"],
            "target_handles": sorted([item36_kz15["handle"], item36_kz16["handle"]]),
            "reference_column": "KZ9",
            "missing_detail_confirmed": not kz16_detail_found,
        },
    },
    "out_of_scope_structural_items": {
        "other_towers_item_range": f"{min(other_tower_items)}-{max(other_tower_items)}",
        "basement_and_foundation_items": sorted(basement_foundation_items),
    },
}

OUT_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Oracle complete: item29={len(item29_targets)} sheets, item30=({item30_plan['handle']},{item30_detail['handle']}), item31={item31_target['handle']}, item36=({item36_kz15['handle']},{item36_kz16['handle']})")
PY
