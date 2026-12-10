#!/usr/bin/env python3
"""Deterministic verifier for loaddata/porter-01-clinker-silo-audit."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

OUT_JSON = Path("/workspace/output/coordination_audit.json")
REWARD_DIR = Path(os.environ.get("REWARD_DIR", "/logs/verifier"))
REWARD_JSON = REWARD_DIR / "reward.json"
DETAIL_JSON = REWARD_DIR / "reward_detail.json"

EXPECTED_M211_TAGS = {
    "17-30", "17-31", "17-31-1", "17-32", "17-33", "17-33-1",
    "17-34", "17-35", "17-36", "17-36-1", "17-36-2", "17-39-3",
    "17-41-4", "17-41-4A", "17-48", "17-50", "17-50-1",
}


def write_outputs(reward: float, gates: dict[str, int], detail: dict) -> None:
    REWARD_DIR.mkdir(parents=True, exist_ok=True)
    numeric = {
        "reward": float(reward),
        "partial_score": round(sum(gates.values()) / max(len(gates), 1), 6),
    }
    for k, v in gates.items():
        numeric[k] = int(v)
    REWARD_JSON.write_text(json.dumps(numeric, indent=2) + "\n", encoding="utf-8")
    DETAIL_JSON.write_text(
        json.dumps({"numeric": numeric, "detail": detail}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def close(val, target: float, tol: float = 0.01) -> bool:
    try:
        return abs(float(val) - target) <= tol
    except Exception:
        return False


def norm(s) -> str:
    return re.sub(r"\s+", "", str(s or "")).upper().replace("×", "X")


def main() -> int:
    gates = {
        "gate_release_status_and_holds": 0,
        "gate_survey_coordinates_and_datum": 0,
        "gate_cross_drawing_elevations": 0,
        "gate_structural_connections_and_specs": 0,
        "gate_equipment_tag_schedule": 0,
    }
    detail: dict = {}

    if not OUT_JSON.exists():
        detail["error"] = f"Missing {OUT_JSON}"
        write_outputs(0.0, gates, detail)
        print(detail["error"])
        return 0

    try:
        data = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    except Exception as exc:
        detail["error"] = f"Invalid JSON: {exc}"
        write_outputs(0.0, gates, detail)
        print(detail["error"])
        return 0

    # Gate 1: Release status & holds
    e1 = []
    rh = data.get("release_and_holds") or {}
    drw = rh.get("drawings") or {}
    exp_drw = {
        "201007-S-003": (3, True),
        "201007-M-200": (4, False),
        "201007-M-211": (3, False),
    }
    for k, (rev, rfc) in exp_drw.items():
        row = drw.get(k) or {}
        if row.get("revision") != rev or row.get("released_for_construction") is not rfc:
            e1.append(f"{k}: got {row}, expected rev={rev} rfc={rfc}")
    if rh.get("s003_active_holds_count") != 0:
        e1.append(f"s003_active_holds_count={rh.get('s003_active_holds_count')} != 0")
    if rh.get("s003_removed_holds_count") != 6:
        e1.append(f"s003_removed_holds_count={rh.get('s003_removed_holds_count')} != 6")
    if rh.get("s003_holds_removed_in_rev") != 2:
        e1.append(f"s003_holds_removed_in_rev={rh.get('s003_holds_removed_in_rev')} != 2")
    got_htags = {norm(t) for t in (rh.get("s003_hold_equipment_tags") or [])}
    if got_htags != {"17-35", "17-36", "17-36-1"}:
        e1.append(f"s003_hold_equipment_tags={sorted(got_htags)} != ['17-35','17-36','17-36-1']")
    if rh.get("all_hold_equipment_present_on_m211") is not True:
        e1.append("all_hold_equipment_present_on_m211 != true")
    if not e1:
        gates["gate_release_status_and_holds"] = 1
    detail["release_and_holds"] = {"ok": bool(not e1), "errors": e1}

    # Gate 2: Survey coordinates & datum
    e2 = []
    sp = data.get("survey_and_plot_plan") or {}
    bd = sp.get("brass_disc_benchmark") or {}
    if not (close(bd.get("n"), 848.447, 0.005) and close(bd.get("e"), 279.301, 0.005)
            and close(bd.get("el_navd29_ft"), 871.64, 0.01) and close(bd.get("el_navd88_ft"), 871.21, 0.01)):
        e2.append(f"brass_disc_benchmark mismatch: {bd}")
    sc = sp.get("clinker_silo_25k_center") or {}
    if not (close(sc.get("n"), 905.983, 0.005) and close(sc.get("e"), 508.426, 0.005)):
        e2.append(f"clinker_silo_25k_center mismatch: {sc}")
    cc = sp.get("cl_column") or {}
    if not (close(cc.get("n"), 843.525, 0.005) and close(cc.get("e"), 414.280, 0.005)):
        e2.append(f"cl_column mismatch: {cc}")
    hy = sp.get("existing_hydrant_center") or {}
    if not (close(hy.get("n"), 917.890, 0.005) and close(hy.get("e"), 615.447, 0.005)):
        e2.append(f"existing_hydrant_center mismatch: {hy}")
    if not close(sp.get("datum_offset_navd29_minus_navd88_ft"), 0.43, 0.005):
        e2.append(f"datum_offset={sp.get('datum_offset_navd29_minus_navd88_ft')} != 0.43")
    if not close(sp.get("silo_center_to_hydrant_dist_ft"), 107.6814, 0.05):
        e2.append(f"silo_center_to_hydrant_dist_ft={sp.get('silo_center_to_hydrant_dist_ft')} != 107.6814")
    bays = sp.get("bottom_grid_bays_ft") or []
    exp_bays = [94.1458, 130.6042, 13.0]
    if not (isinstance(bays, list) and len(bays) == 3 and all(close(a, b, 0.01) for a, b in zip(bays, exp_bays))):
        e2.append(f"bottom_grid_bays_ft={bays} != {exp_bays}")
    if not close(sp.get("bottom_grid_total_ft"), 237.75, 0.02):
        e2.append(f"bottom_grid_total_ft={sp.get('bottom_grid_total_ft')} != 237.75")
    if not e2:
        gates["gate_survey_coordinates_and_datum"] = 1
    detail["survey_and_plot_plan"] = {"ok": bool(not e2), "errors": e2}

    # Gate 3: Cross-drawing elevations
    e3 = []
    el = data.get("elevations_and_tie_ins") or {}
    el_checks = {
        "s003_typical_roof_steel_ft": 1045.0,
        "s003_be_lateral_support_ft": 1045.3958,
        "m211_be_support_ft": 1045.3958,
        "m211_top_platform_ft": 1067.625,
        "m211_silo_tc_lp_ft": 1045.5,
        "m211_lower_platform_hp_ft": 909.375,
        "m211_mid_platform_ft": 897.5,
        "m211_low_platform_ft": 884.3333,
        "m211_grade_tc_ft": 867.5,
        "bucket_elevator_total_rise_ft": 200.125,
        "m211_grade_tc_navd88_ft": 867.07,
    }
    for k, exp in el_checks.items():
        if not close(el.get(k), exp, 0.015):
            e3.append(f"{k}={el.get(k)} != {exp}")
    if el.get("be_support_elevation_match") is not True:
        e3.append("be_support_elevation_match != true")
    if not e3:
        gates["gate_cross_drawing_elevations"] = 1
    detail["elevations_and_tie_ins"] = {"ok": bool(not e3), "errors": e3}

    # Gate 4: Structural steel connections & specs
    e4 = []
    st = data.get("structural_steel_schedule") or {}
    conns = st.get("roof_beam_connections") or {}
    exp_conns = {
        "SS#1": ("3/G-117", "C15X40"),
        "SS#2": ("3/G-117", "C33FROMW33X118"),
        "SS#3": ("3/G-117", "C33FROMW33X118"),
        "SS#4": ("3/G-117", "C33FROMW33X118"),
        "SS#5": ("3/G-117", "C15X40"),
        "FS#6": ("4/G-117", "C15X40"),
    }
    for cid, (ref, ext) in exp_conns.items():
        row = conns.get(cid) or {}
        if norm(row.get("ref_detail")) != ref or norm(row.get("beam_extension")) != ext:
            e4.append(f"{cid}: got {row}, expected {ref} / {ext}")
    uno = st.get("uno_framing") or {}
    exp_uno = {
        "W18": "W18X35",
        "W12": "W12X26",
        "W10": "W10X26",
        "W8": "W8X18",
        "C8": "C8X11.5",
        "horizontal_bracing": "L3X3X1/4",
    }
    for k, exp in exp_uno.items():
        if norm(uno.get(k)) != exp:
            e4.append(f"uno_framing.{k}={uno.get(k)} != {exp}")
    for k, exp in (
        ("anchor_rod_dia_in", 1.25),
        ("anchor_rod_proj_thread_in", 6.5),
        ("min_bearing_checkered_plate_in", 1.5),
        ("min_bearing_grating_in", 2.0),
        ("min_bearing_metal_deck_in", 1.5),
    ):
        if not close(st.get(k), exp, 0.01):
            e4.append(f"{k}={st.get(k)} != {exp}")
    if not e4:
        gates["gate_structural_connections_and_specs"] = 1
    detail["structural_steel_schedule"] = {"ok": bool(not e4), "errors": e4}

    # Gate 5: Equipment tag schedule on M-211
    got_tags = {norm(t) for t in (data.get("mechanical_equipment_tags") or [])}
    missing_tags = sorted(EXPECTED_M211_TAGS - got_tags)
    extra_tags = sorted(got_tags - EXPECTED_M211_TAGS)
    if not missing_tags and not extra_tags:
        gates["gate_equipment_tag_schedule"] = 1
    detail["mechanical_equipment_tags"] = {
        "ok": bool(not missing_tags and not extra_tags),
        "missing": missing_tags,
        "extra": extra_tags,
    }

    all_passed = all(v == 1 for v in gates.values())
    reward = 1.0 if all_passed else 0.0
    write_outputs(reward, gates, detail)
    print(json.dumps({"reward": reward, "gates": gates}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
