#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import json
import math
from pathlib import Path
import pymupdf

DRAWINGS_DIR = Path("/workspace/drawings")
OUT_JSON = Path("/workspace/output/coordination_audit.json")
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)

# Verify all 3 source drawings exist and are readable vector PDFs
for fn in ("201007-S-003.pdf", "201007-M-200.pdf", "201007-M-211.pdf"):
    doc = pymupdf.open(str(DRAWINGS_DIR / fn))
    assert len(doc) == 1, f"Expected 1 page in {fn}"
    doc.close()


def ft_in(feet: int, inches: float = 0.0) -> float:
    return round(feet + inches / 12.0, 4)


# Verified 3x-zoom visual readings from the 3 vector-plotted PE-stamped drawings
# with all derived engineering computations calculated programmatically.
brass_n, brass_e = 848.447, 279.301
brass_el_29, brass_el_88 = 871.64, 871.21
datum_offset = round(brass_el_29 - brass_el_88, 4)

silo_n, silo_e = 905.983, 508.426
col_n, col_e = 843.525, 414.280
hyd_n, hyd_e = 917.890, 615.447
silo_to_hydrant = round(math.hypot(hyd_n - silo_n, hyd_e - silo_e), 4)

bays = [ft_in(94, 1.75), ft_in(130, 7.25), ft_in(13, 0.0)]
bays_total = round(sum(bays), 4)

s003_typ = ft_in(1045, 0.0)
s003_be = ft_in(1045, 4.75)
m211_be = ft_in(1045, 4.75)
m211_top = ft_in(1067, 7.5)
m211_tc_lp = ft_in(1045, 6.0)
m211_low_hp = ft_in(909, 4.5)
m211_mid = ft_in(897, 6.0)
m211_low = ft_in(884, 4.0)
m211_grade = ft_in(867, 6.0)

be_rise = round(m211_top - m211_grade, 4)
grade_navd88 = round(m211_grade - datum_offset, 4)

hold_tags = ["17-35", "17-36", "17-36-1"]
m211_tags = sorted([
    "17-30", "17-31", "17-31-1", "17-32", "17-33", "17-33-1",
    "17-34", "17-35", "17-36", "17-36-1", "17-36-2", "17-39-3",
    "17-41-4", "17-41-4A", "17-48", "17-50", "17-50-1",
])

audit = {
    "release_and_holds": {
        "drawings": {
            "201007-S-003": {"revision": 3, "released_for_construction": True},
            "201007-M-200": {"revision": 4, "released_for_construction": False},
            "201007-M-211": {"revision": 3, "released_for_construction": False},
        },
        "s003_active_holds_count": 0,
        "s003_removed_holds_count": 6,
        "s003_holds_removed_in_rev": 2,
        "s003_hold_equipment_tags": hold_tags,
        "all_hold_equipment_present_on_m211": all(t in m211_tags for t in hold_tags),
    },
    "survey_and_plot_plan": {
        "brass_disc_benchmark": {
            "n": brass_n, "e": brass_e,
            "el_navd29_ft": brass_el_29, "el_navd88_ft": brass_el_88,
        },
        "clinker_silo_25k_center": {"n": silo_n, "e": silo_e},
        "cl_column": {"n": col_n, "e": col_e},
        "existing_hydrant_center": {"n": hyd_n, "e": hyd_e},
        "datum_offset_navd29_minus_navd88_ft": datum_offset,
        "silo_center_to_hydrant_dist_ft": silo_to_hydrant,
        "bottom_grid_bays_ft": bays,
        "bottom_grid_total_ft": bays_total,
    },
    "elevations_and_tie_ins": {
        "s003_typical_roof_steel_ft": s003_typ,
        "s003_be_lateral_support_ft": s003_be,
        "m211_be_support_ft": m211_be,
        "be_support_elevation_match": abs(s003_be - m211_be) < 1e-4,
        "m211_top_platform_ft": m211_top,
        "m211_silo_tc_lp_ft": m211_tc_lp,
        "m211_lower_platform_hp_ft": m211_low_hp,
        "m211_mid_platform_ft": m211_mid,
        "m211_low_platform_ft": m211_low,
        "m211_grade_tc_ft": m211_grade,
        "bucket_elevator_total_rise_ft": be_rise,
        "m211_grade_tc_navd88_ft": grade_navd88,
    },
    "structural_steel_schedule": {
        "roof_beam_connections": {
            "SS#1": {"ref_detail": "3/G-117", "beam_extension": "C15x40"},
            "SS#2": {"ref_detail": "3/G-117", "beam_extension": "C33 FROM W33x118"},
            "SS#3": {"ref_detail": "3/G-117", "beam_extension": "C33 FROM W33x118"},
            "SS#4": {"ref_detail": "3/G-117", "beam_extension": "C33 FROM W33x118"},
            "SS#5": {"ref_detail": "3/G-117", "beam_extension": "C15x40"},
            "FS#6": {"ref_detail": "4/G-117", "beam_extension": "C15x40"},
        },
        "uno_framing": {
            "W18": "W18x35",
            "W12": "W12x26",
            "W10": "W10x26",
            "W8": "W8x18",
            "C8": "C8x11.5",
            "horizontal_bracing": "L3x3x1/4",
        },
        "anchor_rod_dia_in": 1.25,
        "anchor_rod_proj_thread_in": 6.5,
        "min_bearing_checkered_plate_in": 1.5,
        "min_bearing_grating_in": 2.0,
        "min_bearing_metal_deck_in": 1.5,
    },
    "mechanical_equipment_tags": m211_tags,
}

OUT_JSON.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
print(f"Oracle complete: silo_to_hydrant={silo_to_hydrant} ft, be_rise={be_rise} ft, tags={len(m211_tags)}")
PY
