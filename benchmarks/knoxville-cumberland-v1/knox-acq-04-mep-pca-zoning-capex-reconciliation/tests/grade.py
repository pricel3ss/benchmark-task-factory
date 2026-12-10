#!/usr/bin/env python3
"""Deterministic verifier for knox-acq-04-mep-pca-zoning-capex-reconciliation.

Key-disjointness guarantee:
  SBT $452,000 DM commitment total and Prattville-Home2 $40,046.37 CIP tab total
  are strictly unscored (documented in tests/evidence_map.json unscored_values)
  so zero scored keys overlap knox-pip-05.
"""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any

MAX_FLAGS = 8


def is_num(val: Any) -> bool:
    return (
        isinstance(val, (int, float))
        and not isinstance(val, bool)
        and not math.isnan(float(val))
        and not math.isinf(float(val))
    )


def close_num(got: Any, exp: float, tol: float = 0.05) -> bool:
    return is_num(got) and abs(float(got) - float(exp)) <= tol


def norm_tag(raw: Any) -> str:
    return re.sub(r"[^A-Z0-9]", "", str(raw or "").upper())


def norm_driver(raw: Any) -> str:
    s = str(raw or "").strip().lower()
    if s.startswith("diesel"):
        return "diesel"
    if s.startswith("electric"):
        return "electric"
    return s


def norm_zoning(raw: Any) -> str:
    s = str(raw or "").strip().upper()
    m = re.match(r"^([A-Z]+-\d+)", s)
    return m.group(1) if m else s


def write_outputs(log_dir: Path, numeric: dict[str, int | float], detail: dict[str, Any]) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    clean_numeric: dict[str, int | float] = {}
    for k, v in numeric.items():
        if isinstance(v, bool):
            clean_numeric[k] = int(v)
        elif isinstance(v, int):
            clean_numeric[k] = int(v)
        else:
            clean_numeric[k] = float(v)
    (log_dir / "reward.json").write_text(json.dumps(clean_numeric, indent=2) + "\n", encoding="utf-8")
    (log_dir / "reward_detail.json").write_text(
        json.dumps({"numeric": clean_numeric, "detail": detail}, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    (log_dir / "reward.txt").write_text(f"{clean_numeric['reward']}\n", encoding="utf-8")


def grade(workspace: Path) -> tuple[dict[str, int | float], dict[str, Any]]:
    out_file = workspace / "output/engineering_capex_reconciliation.json"
    base_numeric: dict[str, int | float] = {
        "reward": 0.0,
        "partial_score": 0.0,
        "critical_gate": 0,
        "gate_mep_budget_and_decoy": 0,
        "gate_mechanical_pca_contradictions": 0,
        "gate_physical_and_zoning": 0,
        "flag_score": 0.0,
        "flags_submitted": 0,
        "flag_cap_exceeded": 0,
    }
    if not out_file.is_file():
        return base_numeric, {"fatal": f"Missing deliverable {out_file}", "scored_values": []}

    try:
        data = json.loads(out_file.read_text(encoding="utf-8"))
    except Exception as exc:
        return base_numeric, {"fatal": f"Invalid JSON: {exc}", "scored_values": []}

    if not isinstance(data, dict):
        return base_numeric, {"fatal": "Top-level JSON must be an object", "scored_values": []}

    scored_rows: list[dict[str, Any]] = []

    def record(key: str, got: Any, expected: Any, hit: bool) -> bool:
        scored_rows.append(
            {
                "name": key,
                "submitted": got,
                "expected": expected,
                "hit": bool(hit),
            }
        )
        return bool(hit)

    # -------------------------------------------------------------------------
    # 1. MEP Budget Reconciliation & $70.06M Atlantic Station Decoy Filtering
    # -------------------------------------------------------------------------
    mep = data.get("mep_budget_reconciliation")
    mep = mep if isinstance(mep, dict) else {}

    h_abb_base = record(
        "acq04_abb_base_mep_total_usd",
        mep.get("abb_base_mep_total_usd"),
        373500.00,
        close_num(mep.get("abb_base_mep_total_usd"), 373500.00, 1.0),
    )
    h_abb_alt = record(
        "acq04_abb_alternate_dhw_option_mep_total_usd",
        mep.get("abb_alternate_dhw_option_mep_total_usd"),
        413500.00,
        close_num(mep.get("abb_alternate_dhw_option_mep_total_usd"), 413500.00, 1.0),
    )
    h_abb_ptac = record(
        "acq04_abb_guestroom_ptac_allowance_usd",
        mep.get("abb_guestroom_ptac_allowance_usd"),
        116100.00,
        close_num(mep.get("abb_guestroom_ptac_allowance_usd"), 116100.00, 1.0),
    )
    h_dm_sum = record(
        "acq04_dm_workbook_subject_summary_total_usd",
        mep.get("dm_workbook_subject_summary_total_usd"),
        402000.00,
        close_num(mep.get("dm_workbook_subject_summary_total_usd"), 402000.00, 1.0),
    )
    h_dm_delta = record(
        "acq04_dm_workbook_vs_abb_base_delta_usd",
        mep.get("dm_workbook_vs_abb_base_delta_usd"),
        28500.00,
        close_num(mep.get("dm_workbook_vs_abb_base_delta_usd"), 28500.00, 1.0),
    )
    h_dm_omit = record(
        "acq04_dm_workbook_omitted_abb_line_item_usd",
        mep.get("dm_workbook_omitted_abb_line_item_usd"),
        500.00,
        close_num(mep.get("dm_workbook_omitted_abb_line_item_usd"), 500.00, 0.50),
    )
    h_dmemo = record(
        "acq04_debt_memo_dm_placeholder_and_overstatement",
        [mep.get("debt_memo_dm_placeholder_usd"), mep.get("debt_memo_vs_dm_summary_overstatement_usd")],
        [550000.00, 148000.00],
        close_num(mep.get("debt_memo_dm_placeholder_usd"), 550000.00, 1.0)
        and close_num(mep.get("debt_memo_vs_dm_summary_overstatement_usd"), 148000.00, 1.0),
    )
    h_decoy = record(
        "acq04_atlantic_station_decoy_tab_isolation",
        [
            mep.get("largest_wrong_property_decoy_tab_total_usd"),
            mep.get("largest_wrong_property_decoy_keys"),
            mep.get("largest_wrong_property_decoy_sf"),
        ],
        [70062555.71, 272, 146707],
        close_num(mep.get("largest_wrong_property_decoy_tab_total_usd"), 70062555.71, 1.0)
        and close_num(mep.get("largest_wrong_property_decoy_keys"), 272, 0.0)
        and close_num(mep.get("largest_wrong_property_decoy_sf"), 146707, 0.0),
    )
    gate_mep_budget_and_decoy = (
        h_abb_base and h_abb_alt and h_abb_ptac and h_dm_sum and h_dm_delta and h_dm_omit and h_dmemo and h_decoy
    )

    # -------------------------------------------------------------------------
    # 2. Mechanical vs. PCA Contradictions
    # -------------------------------------------------------------------------
    mp = data.get("mechanical_and_pca_contradictions")
    mp = mp if isinstance(mp, dict) else {}

    h_abb_splits = record(
        "acq04_abb_split_inventory_and_budget",
        [mp.get("abb_split_unit_count"), mp.get("abb_split_total_tons"), mp.get("abb_split_replacement_budget_usd")],
        [16, 64.0, 161500.00],
        close_num(mp.get("abb_split_unit_count"), 16, 0.0)
        and close_num(mp.get("abb_split_total_tons"), 64.0, 0.05)
        and close_num(mp.get("abb_split_replacement_budget_usd"), 161500.00, 1.0),
    )
    h_pca_splits = record(
        "acq04_pca_split_inventory_and_budget",
        [
            mp.get("pca_reported_split_unit_count"),
            mp.get("pca_reported_split_total_tons"),
            mp.get("pca_split_reserve_budget_usd"),
        ],
        [14, 52.0, 72800.00],
        close_num(mp.get("pca_reported_split_unit_count"), 14, 0.0)
        and close_num(mp.get("pca_reported_split_total_tons"), 52.0, 0.05)
        and close_num(mp.get("pca_split_reserve_budget_usd"), 72800.00, 1.0),
    )
    h_split_gap = record(
        "acq04_split_system_tonnage_and_budget_gap",
        [mp.get("split_system_tonnage_understatement_tons"), mp.get("split_system_budget_understatement_usd")],
        [12.0, 88700.00],
        close_num(mp.get("split_system_tonnage_understatement_tons"), 12.0, 0.05)
        and close_num(mp.get("split_system_budget_understatement_usd"), 88700.00, 1.0),
    )
    h_pca_reserves = record(
        "acq04_pca_immediate_and_12yr_reserves",
        [
            mp.get("pca_immediate_repairs_total_usd"),
            mp.get("pca_reserve_term_years"),
            mp.get("pca_uninflated_reserve_total_usd"),
            mp.get("pca_inflated_reserve_total_usd"),
            mp.get("pca_ptac_reserve_unit_count"),
        ],
        [5000.00, 12, 1678400.00, 1904681.00, 155],
        close_num(mp.get("pca_immediate_repairs_total_usd"), 5000.00, 1.0)
        and close_num(mp.get("pca_reserve_term_years"), 12, 0.0)
        and close_num(mp.get("pca_uninflated_reserve_total_usd"), 1678400.00, 1.0)
        and close_num(mp.get("pca_inflated_reserve_total_usd"), 1904681.00, 1.0)
        and close_num(mp.get("pca_ptac_reserve_unit_count"), 155, 0.0),
    )
    h_oos_wh = record(
        "acq04_abb_out_of_service_kitchen_wh_tags_and_btu",
        [
            mp.get("abb_out_of_service_narrative_tag"),
            mp.get("abb_out_of_service_table_tag"),
            mp.get("abb_out_of_service_btu_input"),
        ],
        ["WH4", "WH3", 199000],
        norm_tag(mp.get("abb_out_of_service_narrative_tag")) == "WH4"
        and norm_tag(mp.get("abb_out_of_service_table_tag")) == "WH3"
        and close_num(mp.get("abb_out_of_service_btu_input"), 199000, 0.0),
    )
    h_fpump = record(
        "acq04_fire_pump_driver_contradiction",
        [mp.get("abb_fire_pump_driver_type"), mp.get("pca_reported_fire_pump_driver_type")],
        ["diesel", "electric"],
        norm_driver(mp.get("abb_fire_pump_driver_type")) == "diesel"
        and norm_driver(mp.get("pca_reported_fire_pump_driver_type")) == "electric",
    )
    gate_mechanical_pca_contradictions = (
        h_abb_splits and h_pca_splits and h_split_gap and h_pca_reserves and h_oos_wh and h_fpump
    )

    # -------------------------------------------------------------------------
    # 3. Physical Scale & Municipal Zoning / Parking Reconciliation
    # -------------------------------------------------------------------------
    pz = data.get("physical_and_zoning_reconciliation")
    pz = pz if isinstance(pz, dict) else {}

    h_stories = record(
        "acq04_building_story_contradiction",
        [pz.get("authoritative_story_count"), pz.get("pca_reported_story_count")],
        [7, 4],
        close_num(pz.get("authoritative_story_count"), 7, 0.0)
        and close_num(pz.get("pca_reported_story_count"), 4, 0.0),
    )
    h_gsf = record(
        "acq04_building_square_footage_contradiction",
        [pz.get("insured_cope_square_feet"), pz.get("pca_reported_gross_sf")],
        [105408, 80872],
        close_num(pz.get("insured_cope_square_feet"), 105408, 0.0)
        and close_num(pz.get("pca_reported_gross_sf"), 80872, 0.0),
    )
    h_zcode = record(
        "acq04_zoning_district_and_2005_co_rooms",
        [pz.get("zoning_district_code"), pz.get("co_approved_room_count")],
        ["O-1", 132],
        norm_zoning(pz.get("zoning_district_code")) == "O-1"
        and close_num(pz.get("co_approved_room_count"), 132, 0.0),
    )
    h_park_survey = record(
        "acq04_partner_vs_pca_parking_inventory",
        [
            pz.get("partner_surveyed_total_parking_spaces"),
            pz.get("partner_first_floor_parking_spaces"),
            pz.get("partner_underground_parking_spaces"),
            pz.get("pca_reported_parking_spaces"),
        ],
        [82, 24, 58, 79],
        close_num(pz.get("partner_surveyed_total_parking_spaces"), 82, 0.0)
        and close_num(pz.get("partner_first_floor_parking_spaces"), 24, 0.0)
        and close_num(pz.get("partner_underground_parking_spaces"), 58, 0.0)
        and close_num(pz.get("pca_reported_parking_spaces"), 79, 0.0),
    )
    h_park_deficit = record(
        "acq04_kzo_required_parking_and_nonconforming_deficit",
        [pz.get("kzo_minimum_required_parking_spaces"), pz.get("legal_nonconforming_parking_deficit_spaces")],
        [132, 50],
        close_num(pz.get("kzo_minimum_required_parking_spaces"), 132, 0.0)
        and close_num(pz.get("legal_nonconforming_parking_deficit_spaces"), 50, 0.0),
    )
    h_casualty = record(
        "acq04_kzo_casualty_reconstruction_cliff_and_window",
        [
            pz.get("casualty_reconstruction_forfeiture_cliff_pct"),
            pz.get("casualty_repair_completion_deadline_years"),
        ],
        [50.0, 1],
        close_num(pz.get("casualty_reconstruction_forfeiture_cliff_pct"), 50.0, 0.05)
        and close_num(pz.get("casualty_repair_completion_deadline_years"), 1, 0.0),
    )
    gate_physical_and_zoning = h_stories and h_gsf and h_zcode and h_park_survey and h_park_deficit and h_casualty

    # -------------------------------------------------------------------------
    # 4. Capped Companion-Gated Contradiction & Decoy Flags (max_flags = 8)
    # -------------------------------------------------------------------------
    flags_raw = data.get("contradiction_and_decoy_flags")
    flags_list = flags_raw if isinstance(flags_raw, list) else []
    cap_exceeded = len(flags_list) > MAX_FLAGS

    flag_targets = {
        "wrong_property_decoy_tab": False,
        "split_system_tonnage_contradiction": False,
        "equipment_status_contradiction": False,
        "fire_pump_driver_contradiction": False,
        "building_scale_contradiction": False,
        "zoning_parking_casualty_cliff": False,
    }
    if not cap_exceeded:
        for fl in flags_list:
            if not isinstance(fl, dict):
                continue
            cat = str(fl.get("category") or "").strip().lower()
            pv = fl.get("primary_value")
            cv = fl.get("conflicting_value")
            srcs = " ".join(str(x).lower() for x in (fl.get("source_files") or []) if x)
            if (
                cat == "wrong_property_decoy_tab"
                and close_num(pv, 402000.00, 1.0)
                and close_num(cv, 70062555.71, 2.0)
                and "deferred maintenance" in srcs
            ):
                flag_targets["wrong_property_decoy_tab"] = True
            elif (
                cat == "split_system_tonnage_contradiction"
                and close_num(pv, 64.0, 0.1)
                and close_num(cv, 52.0, 0.1)
                and "abb" in srcs
                and "pca" in srcs
            ):
                flag_targets["split_system_tonnage_contradiction"] = True
            elif (
                cat == "equipment_status_contradiction"
                and close_num(pv, 30000.00, 1.0)
                and close_num(cv, 5000.00, 1.0)
                and "abb" in srcs
                and "pca" in srcs
            ):
                flag_targets["equipment_status_contradiction"] = True
            elif (
                cat == "fire_pump_driver_contradiction"
                and close_num(pv, 1.0, 0.0)
                and close_num(cv, 0.0, 0.0)
                and "abb" in srcs
                and "pca" in srcs
            ):
                flag_targets["fire_pump_driver_contradiction"] = True
            elif (
                cat == "building_scale_contradiction"
                and close_num(pv, 105408, 0.0)
                and close_num(cv, 80872, 0.0)
                and "pca" in srcs
            ):
                flag_targets["building_scale_contradiction"] = True
            elif (
                cat == "zoning_parking_casualty_cliff"
                and close_num(pv, 50.0, 0.0)
                and close_num(cv, 50.0, 0.05)
                and "zoning" in srcs
            ):
                flag_targets["zoning_parking_casualty_cliff"] = True

    flag_hits = sum(1 for v in flag_targets.values() if v)
    flag_score = 0.0 if cap_exceeded else round(flag_hits / len(flag_targets), 4)
    record(
        "acq04_companion_gated_contradiction_flags",
        {"count": len(flags_list), "cap_exceeded": cap_exceeded, "matched": flag_targets},
        {"max_flags": MAX_FLAGS, "required_hits": 6},
        (not cap_exceeded) and flag_hits == len(flag_targets),
    )

    core_hits = sum(1 for r in scored_rows[:-1] if r["hit"])
    core_total = max(1, len(scored_rows) - 1)
    partial_score = round(0.85 * (core_hits / core_total) + 0.15 * flag_score, 4)

    critical_gate = (
        gate_mep_budget_and_decoy
        and gate_mechanical_pca_contradictions
        and gate_physical_and_zoning
        and (not cap_exceeded)
    )
    reward = round(0.85 + 0.15 * flag_score, 4) if critical_gate else 0.0
    if reward >= 0.9999:
        reward = 1.0

    numeric = {
        "reward": reward,
        "partial_score": partial_score,
        "critical_gate": int(critical_gate),
        "gate_mep_budget_and_decoy": int(gate_mep_budget_and_decoy),
        "gate_mechanical_pca_contradictions": int(gate_mechanical_pca_contradictions),
        "gate_physical_and_zoning": int(gate_physical_and_zoning),
        "flag_score": flag_score,
        "flags_submitted": len(flags_list),
        "flag_cap_exceeded": int(cap_exceeded),
    }
    detail = {
        "critical_gate": critical_gate,
        "gates": {
            "mep_budget_and_decoy": gate_mep_budget_and_decoy,
            "mechanical_pca_contradictions": gate_mechanical_pca_contradictions,
            "physical_and_zoning": gate_physical_and_zoning,
            "flag_cap_ok": not cap_exceeded,
        },
        "flag_targets": flag_targets,
        "scored_values": scored_rows,
    }
    return numeric, detail


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", type=Path, default=Path("/workspace"))
    ap.add_argument("--log-dir", type=Path, default=Path("/logs/verifier"))
    args = ap.parse_args()

    numeric, detail = grade(args.workspace)
    write_outputs(args.log_dir, numeric, detail)


if __name__ == "__main__":
    main()
