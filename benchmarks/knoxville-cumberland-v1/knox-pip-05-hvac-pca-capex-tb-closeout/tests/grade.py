#!/usr/bin/env python3
"""Deterministic verifier for knox-pip-05-hvac-pca-capex-tb-closeout."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

TESTS_DIR = Path(__file__).resolve().parent
VARIANTS = json.loads((TESTS_DIR / "variants.json").read_text(encoding="utf-8")).get(
    "numeric_variants", {}
)

DECOY_FLAG_CODES = {
    "DUPLICATE_PTAC_CLEANING_INVOICE_FUNDED",
    "UNEXECUTED_MECHANICAL_SUBCONTRACT_FUNDED",
    "SALES_TAX_OVERCHARGE_ON_EQUIPMENT_RESALE",
    "EXCEEDED_ADJUSTED_DM_LOAN_ALLOCATION",
}


def _is_num(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(float(x))


def _match_num(actual: Any, expected: float, tol: float = 0.05, variant_key: str = "") -> bool:
    if not _is_num(actual):
        return False
    val = float(actual)
    targets = [expected] + [float(v) for v in VARIANTS.get(variant_key, [])]
    return any(abs(val - t) <= tol for t in targets)


def _match_int(actual: Any, expected: int) -> bool:
    if isinstance(actual, bool) or not isinstance(actual, (int, float)) or not math.isfinite(float(actual)):
        return False
    return abs(float(actual) - float(expected)) <= 1e-6


def _get(d: Any, *keys: str) -> Any:
    cur = d
    for k in keys:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(k)
    return cur


def grade_submission(data: dict[str, Any]) -> tuple[dict[str, float | int], dict[str, Any]]:
    checks: dict[str, bool] = {}

    # Section 1: PCA & Deferred Maintenance Baseline (3 checks)
    b_sec = data.get("pca_and_deferred_maintenance_baseline")
    checks["pip05_valid_dm_pricing_budget"] = _match_num(_get(b_sec, "valid_subject_property_dm_pricing_budget"), 452000.00)
    checks["pip05_wrong_property_decoy_tab_excluded"] = _match_num(_get(b_sec, "wrong_property_decoy_tab_amount_excluded"), 40046.37)
    checks["pip05_pca_split_system_exhibit_count_and_rom"] = (
        _match_int(_get(b_sec, "pca_split_system_exhibit_count"), 16)
        and _match_num(_get(b_sec, "pca_split_system_exhibit_rom_sum"), 161500.00)
    )

    # Section 2: PTAC Replacement, Cleaning & Field Survey (5 checks)
    p_sec = data.get("ptac_replacement_and_survey_audit")
    checks["pip05_ptac_equipment_and_install_cost"] = _match_num(_get(p_sec, "ptac_equipment_and_install_total_cost"), 112047.26)
    checks["pip05_ptac_cleaning_invoices_cost"] = _match_num(_get(p_sec, "ptac_cleaning_invoices_total_cost"), 6278.79)
    checks["pip05_surveyed_ptac_unit_count"] = _match_int(_get(p_sec, "surveyed_ptac_unit_count"), 140)
    checks["pip05_surveyed_unlevel_sleeve_count"] = _match_int(_get(p_sec, "surveyed_unlevel_sleeve_count"), 140)
    checks["pip05_surveyed_rusted_sleeve_count"] = _match_int(_get(p_sec, "surveyed_rusted_or_leaking_sleeve_count"), 127)

    # Section 3: Major MEP Consultant Closeout Package Audit (7 checks)
    m_sec = data.get("major_mep_consultant_closeout_audit")
    checks["pip05_closeout_project_budget"] = _match_num(_get(m_sec, "closeout_summary_project_budget"), 165251.00)
    checks["pip05_closeout_equipment_subtotal"] = _match_num(_get(m_sec, "closeout_equipment_section_subtotal"), 63521.61)
    c_ic_prt = _match_num(_get(m_sec, "closeout_installing_contractors_printed_subtotal"), 60350.00)
    c_ic_tru = _match_num(_get(m_sec, "closeout_installing_contractors_true_subtotal"), 61912.50)
    checks["pip05_closeout_installing_contractors_true_subtotal"] = c_ic_tru
    checks["pip05_closeout_installing_contractors_omission_bridge"] = (
        c_ic_prt
        and c_ic_tru
        and _match_num(_get(m_sec, "closeout_installing_contractors_omitted_line_amount"), 1562.50)
    )
    checks["pip05_closeout_engineering_cm_subtotal"] = _match_num(
        _get(m_sec, "closeout_engineering_and_cm_section_true_subtotal"), 36201.24
    )
    checks["pip05_closeout_verified_14_invoice_total"] = _match_num(
        _get(m_sec, "closeout_verified_invoice_total"),
        161635.35,
        tol=0.02,
        variant_key="pip05_closeout_verified_14_invoice_total",
    )
    checks["pip05_cover_page_invoice_table_discrepancy"] = _match_num(
        _get(m_sec, "cover_page_invoice_table_discrepancy"),
        0.01,
        tol=0.005,
        variant_key="pip05_cover_page_invoice_table_discrepancy",
    )

    # Section 4: Revised T&B Commissioning Audit (5 companion-gated checks)
    t_sec = data.get("revised_tab_commissioning_audit")
    checks["pip05_tb_corridor_mau_airflow"] = (
        _match_int(_get(t_sec, "corridor_mau_design_cfm"), 3000)
        and _match_int(_get(t_sec, "corridor_mau_actual_cfm"), 3241)
        and _match_int(_get(t_sec, "corridor_mau_variance_cfm"), 241)
    )
    checks["pip05_tb_corridor_rtu_airflow"] = (
        _match_int(_get(t_sec, "corridor_rtu_design_total_cfm"), 3766)
        and _match_int(_get(t_sec, "corridor_rtu_actual_total_cfm"), 3671)
    )
    checks["pip05_tb_kitchen_hood_exhaust_deficit"] = (
        _match_int(_get(t_sec, "kitchen_hood_exhaust_design_cfm"), 4200)
        and _match_int(_get(t_sec, "kitchen_hood_exhaust_actual_cfm"), 1802)
        and _match_int(_get(t_sec, "kitchen_hood_exhaust_variance_cfm"), -2398)
    )
    checks["pip05_tb_kitchen_hood_makeup_deficit"] = (
        _match_int(_get(t_sec, "kitchen_hood_makeup_design_cfm"), 3360)
        and _match_int(_get(t_sec, "kitchen_hood_makeup_actual_cfm"), 1722)
        and _match_int(_get(t_sec, "kitchen_hood_makeup_variance_cfm"), -1638)
    )
    checks["pip05_tb_balancing_dampers_absent"] = (
        _get(t_sec, "corridor_mau_and_rtu_balancing_dampers_present") is False
    )

    # Section 5: Deferred Maintenance Draw Ledger Reconciliation (7 checks)
    d_sec = data.get("deferred_maintenance_draw_ledger_reconciliation")
    checks["pip05_dm_loan_budget_and_adjustments"] = (
        _match_num(_get(d_sec, "original_loan_dm_budget"), 550000.00)
        and _match_num(_get(d_sec, "cumulative_dm_budget_adjustments"), -135763.00)
        and _match_num(_get(d_sec, "adjusted_loan_dm_budget"), 414237.00)
    )
    c_dm_tot = _match_num(_get(d_sec, "cumulative_funded_dm_ledger_total"), 354606.06)
    c_nh_cnt = _match_int(_get(d_sec, "non_hvac_draw_detail_entry_count"), 5)
    raw_nh_list = _get(d_sec, "non_hvac_entry_amounts_sorted_asc")
    exp_nh_list = [995.81, 1830.50, 1973.65, 2500.00, 7643.95]
    c_nh_arr = (
        isinstance(raw_nh_list, list)
        and len(raw_nh_list) == 5
        and all(_match_num(a, e) for a, e in zip(raw_nh_list, exp_nh_list))
    )
    c_nh_sub = _match_num(_get(d_sec, "non_hvac_charges_subtotal"), 14943.91)
    checks["pip05_cumulative_funded_dm_ledger_total"] = c_dm_tot
    checks["pip05_non_hvac_walk_in_cooler_charges"] = (
        isinstance(raw_nh_list, list)
        and any(_match_num(x, 995.81) for x in raw_nh_list)
        and any(_match_num(x, 7643.95) for x in raw_nh_list)
    )
    checks["pip05_non_hvac_ice_machine_charges"] = (
        isinstance(raw_nh_list, list)
        and any(_match_num(x, 1830.50) for x in raw_nh_list)
        and any(_match_num(x, 1973.65) for x in raw_nh_list)
    )
    checks["pip05_non_hvac_roof_repair_charges"] = (
        isinstance(raw_nh_list, list) and any(_match_num(x, 2500.00) for x in raw_nh_list)
    )
    checks["pip05_non_hvac_charges_subtotal"] = c_nh_cnt and c_nh_arr and c_nh_sub
    checks["pip05_true_hvac_and_dhw_funded_spend"] = (
        c_dm_tot and c_nh_arr and c_nh_sub and _match_num(_get(d_sec, "true_hvac_and_dhw_funded_spend"), 339662.15)
    )

    # Section 6: Capped audit_flags verification (max 6 flags, 0 decoys, companion quantified_impact)
    raw_flags = data.get("audit_flags")
    flags_ok = False
    if isinstance(raw_flags, list) and 5 <= len(raw_flags) <= 6:
        by_code: dict[str, float] = {}
        bad = False
        for item in raw_flags:
            if not isinstance(item, dict):
                bad = True
                break
            code = str(item.get("code") or "").strip().upper()
            imp = item.get("quantified_impact")
            src = str(item.get("primary_source") or "").strip()
            if not code or not src or code in DECOY_FLAG_CODES or code in by_code or not _is_num(imp):
                bad = True
                break
            by_code[code] = float(imp)
        if not bad:
            req = [
                ("WRONG_PROPERTY_CIP_TAB_EXCLUDED", 40046.37, 0.05),
                ("CLOSEOUT_SUBTOTAL_OMITS_LINE_ITEM", 1562.50, 0.05),
                ("SUPERSEDED_TAB_MAU_CFM_REDUCTION", 377.0, 0.5),
                ("KITCHEN_HOOD_MAKEUP_AIR_CFM_DEFICIT", 1638.0, 0.5),
                ("NON_HVAC_CAPITAL_CHARGES_IN_DM_LEDGER", 14943.91, 0.05),
            ]
            flags_ok = all(
                code in by_code and _match_num(by_code[code], target, tol=tol)
                for code, target, tol in req
            )
            if "PTAC_SLEEVE_CORROSION_AND_LEAK_DEFECTS" in by_code:
                flags_ok = flags_ok and _match_num(by_code["PTAC_SLEEVE_CORROSION_AND_LEAK_DEFECTS"], 127.0, tol=0.5)
    checks["pip05_audit_flags_verified"] = flags_ok

    critical_keys = [
        "pip05_valid_dm_pricing_budget",
        "pip05_wrong_property_decoy_tab_excluded",
        "pip05_ptac_equipment_and_install_cost",
        "pip05_surveyed_ptac_unit_count",
        "pip05_closeout_installing_contractors_true_subtotal",
        "pip05_closeout_verified_14_invoice_total",
        "pip05_tb_kitchen_hood_makeup_deficit",
        "pip05_cumulative_funded_dm_ledger_total",
    ]
    critical_passed = all(checks[k] for k in critical_keys)

    scored_total = len(checks)
    scored_passed = sum(1 for v in checks.values() if v)
    raw_fraction = scored_passed / scored_total if scored_total else 0.0
    reward = round(raw_fraction, 6) if critical_passed else 0.0

    numeric_reward = {
        "reward": reward,
        "critical_gate_passed": 1 if critical_passed else 0,
        "scored_passed": scored_passed,
        "scored_total": scored_total,
    }
    detail = {
        "reward": reward,
        "critical_gate_passed": critical_passed,
        "critical_keys": {k: checks[k] for k in critical_keys},
        "checks": checks,
    }
    return numeric_reward, detail


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--answer-dir", type=Path, default=Path("/answer"))
    ap.add_argument("--out", type=Path, default=Path("/logs/verifier/reward.json"))
    ap.add_argument("--detail-out", type=Path, default=Path("/logs/verifier/reward_detail.json"))
    args = ap.parse_args()

    ans_path = args.answer_dir / "hvac_pca_to_closeout_audit.json"
    if not ans_path.is_file():
        fb = Path("/workspace/deliverables/hvac_pca_to_closeout_audit.json")
        if fb.is_file():
            ans_path = fb

    if not ans_path.is_file():
        num_out = {"reward": 0.0, "critical_gate_passed": 0, "scored_passed": 0, "scored_total": 28}
        det_out = {"reward": 0.0, "error": "missing_deliverable"}
    else:
        try:
            if ans_path.stat().st_size > 200_000:
                raise ValueError("deliverable_too_large")
            payload = json.loads(ans_path.read_text(encoding="utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("Root JSON must be an object")
            num_out, det_out = grade_submission(payload)
        except Exception as exc:
            num_out = {"reward": 0.0, "critical_gate_passed": 0, "scored_passed": 0, "scored_total": 28}
            det_out = {"reward": 0.0, "error": f"invalid_json: {exc}"}

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(num_out, indent=2) + "\n", encoding="utf-8")
    args.detail_out.write_text(json.dumps(det_out, indent=2) + "\n", encoding="utf-8")
    (args.out.parent / "reward.txt").write_text(f"{num_out['reward']}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
