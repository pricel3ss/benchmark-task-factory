#!/usr/bin/env python3
"""Deterministic verifier for knox-pip-04-signage-cad-zoning-buyout-audit."""
from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path
from typing import Any

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
OUT_JSON = WORKSPACE / "output/signage_zoning_and_buyout_audit.json"


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def close_num(got: Any, expected: float, tol: float = 0.02) -> bool:
    return is_num(got) and abs(float(got) - expected) <= tol


def write_results(numeric: dict[str, float | int], detail: dict[str, Any]) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    clean_num: dict[str, float | int] = {}
    for k, v in numeric.items():
        if isinstance(v, bool):
            clean_num[k] = int(v)
        elif isinstance(v, int):
            clean_num[k] = v
        else:
            clean_num[k] = float(v)
    (LOG_DIR / "reward.json").write_text(json.dumps(clean_num, indent=2) + "\n", encoding="utf-8")
    (LOG_DIR / "reward_detail.json").write_text(
        json.dumps({"numeric": clean_num, "detail": detail}, indent=2) + "\n",
        encoding="utf-8",
    )
    (LOG_DIR / "reward.txt").write_text(f"{clean_num['reward']}\n", encoding="utf-8")
    print(json.dumps(clean_num, indent=2))


def main() -> None:
    numeric: dict[str, float | int] = {
        "reward": 0.0,
        "partial_score": 0.0,
        "gate_geometry_and_zoning": 0,
        "gate_structural_hoist_and_outdated_contract": 0,
        "gate_vendor_split_and_phantom_deposit": 0,
        "gate_multi_ledger_reconciliation": 0,
    }
    detail: dict[str, Any] = {}

    if not OUT_JSON.is_file():
        detail["fatal"] = f"Missing deliverable: {OUT_JSON}"
        write_results(numeric, detail)
        return

    try:
        raw = OUT_JSON.read_text(encoding="utf-8")
        if len(raw) > 200_000:
            detail["fatal"] = "Deliverable exceeds 200 KB anti-dump limit"
            write_results(numeric, detail)
            return
        doc = json.loads(raw)
    except Exception as exc:
        detail["fatal"] = f"Invalid JSON: {exc}"
        write_results(numeric, detail)
        return

    if not isinstance(doc, dict):
        detail["fatal"] = "Top-level JSON value must be an object"
        write_results(numeric, detail)
        return

    # Gate 1: CAD Geometry, Knoxville O-1 Sign Code & BZA 10x Math Defect
    s1 = doc.get("geometry_and_zoning_audit") if isinstance(doc.get("geometry_and_zoning_audit"), dict) else {}
    z_code = str(s1.get("zoning_district_code") or "").strip().upper()
    g1_checks = {
        "zoning_district_code": z_code.startswith("O-1") or z_code == "O1",
        "primary_elevation_wall_area_sf": close_num(s1.get("primary_elevation_wall_area_sf"), 13386.0, 0.5),
        "max_total_attached_sign_wall_pct": close_num(s1.get("max_total_attached_sign_wall_pct"), 5.0, 1e-4),
        "max_total_attached_sign_area_sf": close_num(s1.get("max_total_attached_sign_area_sf"), 669.30, 0.05),
        "max_individual_attached_sign_area_sf": close_num(s1.get("max_individual_attached_sign_area_sf"), 24.0, 0.05),
        "max_freestanding_monument_signs_per_parcel": close_num(s1.get("max_freestanding_monument_signs_per_parcel"), 1.0, 1e-6),
        "max_freestanding_monument_area_sf": close_num(s1.get("max_freestanding_monument_area_sf"), 36.0, 0.05),
        "max_freestanding_monument_height_ft": close_num(s1.get("max_freestanding_monument_height_ft"), 6.0, 0.05),
        "freestanding_internal_illumination_permitted": s1.get("freestanding_internal_illumination_permitted") is False,
        "blade_sign_height_ft": close_num(s1.get("blade_sign_height_ft"), 25.25, 0.02),
        "blade_sign_width_ft": close_num(s1.get("blade_sign_width_ft"), 4.6667, 0.02),
        "blade_sign_exact_area_sf": close_num(s1.get("blade_sign_exact_area_sf"), 117.8333, 0.05),
        "blade_sign_excess_over_individual_cap_sf": close_num(s1.get("blade_sign_excess_over_individual_cap_sf"), 93.8333, 0.05),
        "variance_letter_stated_elevation_pct": close_num(s1.get("variance_letter_stated_elevation_pct"), 0.087, 0.002),
        # Accepts exact 117.8333/13386 (0.880%), 117/13386 (0.874%), or 118/13386 (0.882%)
        "true_blade_sign_elevation_pct": close_num(s1.get("true_blade_sign_elevation_pct"), 0.878, 0.008),
    }
    g1_ok = all(g1_checks.values())
    numeric["gate_geometry_and_zoning"] = int(g1_ok)
    detail["gate_geometry_and_zoning"] = {"ok": g1_ok, "checks": g1_checks}

    # Gate 2: Structural Hoist (ASC#04) & Superseded Initial Contract (Quote 100401)
    s2 = (
        doc.get("structural_hoist_and_outdated_contract_audit")
        if isinstance(doc.get("structural_hoist_and_outdated_contract_audit"), dict)
        else {}
    )
    g2_checks = {
        "material_hoist_design_weight_lbs": close_num(s2.get("material_hoist_design_weight_lbs"), 2000.0, 1.0),
        "blade_sign_design_weight_lbs": close_num(s2.get("blade_sign_design_weight_lbs"), 1500.0, 1.0),
        "combined_hoist_and_sign_weight_lbs": close_num(s2.get("combined_hoist_and_sign_weight_lbs"), 3500.0, 1.0),
        "superseded_initial_sign_contract_total_usd": close_num(s2.get("superseded_initial_sign_contract_total_usd"), 40473.84, 0.05),
        "superseded_initial_deposit_paid_usd": close_num(s2.get("superseded_initial_deposit_paid_usd"), 20236.92, 0.05),
        "superseded_contract_proposed_monument_qty": close_num(s2.get("superseded_contract_proposed_monument_qty"), 2.0, 1e-6),
        "superseded_contract_monument_violation_count": close_num(s2.get("superseded_contract_monument_violation_count"), 2.0, 1e-6),
    }
    g2_ok = all(g2_checks.values())
    numeric["gate_structural_hoist_and_outdated_contract"] = int(g2_ok)
    detail["gate_structural_hoist_and_outdated_contract"] = {"ok": g2_ok, "checks": g2_checks}

    # Gate 3: Split-Order & $5,582.83 Phantom Deposit Over-Credit Audit
    s3 = (
        doc.get("primary_sign_vendor_split_and_deposit_audit")
        if isinstance(doc.get("primary_sign_vendor_split_and_deposit_audit"), dict)
        else {}
    )
    g3_checks = {
        "by_right_order_executed_co_total_usd": close_num(s3.get("by_right_order_executed_co_total_usd"), 20279.09, 0.05),
        "by_right_order_deposit_applied_usd": close_num(s3.get("by_right_order_deposit_applied_usd"), 20236.92, 0.05),
        "by_right_order_waived_residual_balance_usd": close_num(s3.get("by_right_order_waived_residual_balance_usd"), 42.17, 0.05),
        "variance_blade_order_initial_contract_usd": close_num(s3.get("variance_blade_order_initial_contract_usd"), 25703.58, 0.05),
        "variance_blade_order_actual_deposit_paid_usd": close_num(s3.get("variance_blade_order_actual_deposit_paid_usd"), 12851.79, 0.05),
        "variance_blade_order_final_co_total_usd": close_num(s3.get("variance_blade_order_final_co_total_usd"), 41868.40, 0.05),
        "variance_blade_order_vendor_credited_deposit_usd": close_num(
            s3.get("variance_blade_order_vendor_credited_deposit_usd"), 18434.62, 0.05
        ),
        "variance_blade_order_final_invoices_billed_sum_usd": close_num(
            s3.get("variance_blade_order_final_invoices_billed_sum_usd"), 23433.78, 0.05
        ),
        "phantom_overcredited_deposit_underbilling_usd": close_num(
            s3.get("phantom_overcredited_deposit_underbilling_usd"), 5582.83, 0.05
        ),
    }
    g3_ok = all(g3_checks.values())
    numeric["gate_vendor_split_and_phantom_deposit"] = int(g3_ok)
    detail["gate_vendor_split_and_phantom_deposit"] = {"ok": g3_ok, "checks": g3_checks}

    # Gate 4: Multi-Ledger Signage Spend & Duplicate Interim Budget Tracker Reconciliation
    s4 = (
        doc.get("multi_ledger_signage_spend_reconciliation")
        if isinstance(doc.get("multi_ledger_signage_spend_reconciliation"), dict)
        else {}
    )
    g4_checks = {
        "exterior_signage_draw_ledger_paid_total_usd": close_num(s4.get("exterior_signage_draw_ledger_paid_total_usd"), 69871.80, 0.05),
        "exterior_signage_interim_budget_invoiced_total_usd": close_num(
            s4.get("exterior_signage_interim_budget_invoiced_total_usd"), 74757.41, 0.05
        ),
        "exterior_signage_interim_budget_overstatement_usd": close_num(
            s4.get("exterior_signage_interim_budget_overstatement_usd"), 4885.61, 0.05
        ),
        "exterior_signage_interim_budget_contracted_total_usd": close_num(
            s4.get("exterior_signage_interim_budget_contracted_total_usd"), 75734.03, 0.05
        ),
        "exterior_signage_contracted_minus_paid_gap_usd": close_num(
            s4.get("exterior_signage_contracted_minus_paid_gap_usd"), 5862.23, 0.05
        ),
        "temporary_gobo_projection_total_paid_usd": close_num(s4.get("temporary_gobo_projection_total_paid_usd"), 4352.84, 0.05),
        "signage_demolition_vendor_paid_usd": close_num(s4.get("signage_demolition_vendor_paid_usd"), 3560.00, 0.05),
        "uncollected_temporary_signage_credit_usd": close_num(s4.get("uncollected_temporary_signage_credit_usd"), 253.37, 0.05),
        "interior_signage_draw_ledger_paid_total_usd": close_num(s4.get("interior_signage_draw_ledger_paid_total_usd"), 51041.32, 0.05),
        "cross_ledger_gc_front_desk_sign_install_usd": close_num(s4.get("cross_ledger_gc_front_desk_sign_install_usd"), 6863.00, 0.05),
        "cross_ledger_branding_consultant_signage_co_usd": close_num(
            s4.get("cross_ledger_branding_consultant_signage_co_usd"), 1200.00, 0.05
        ),
    }
    g4_ok = all(g4_checks.values())
    numeric["gate_multi_ledger_reconciliation"] = int(g4_ok)
    detail["gate_multi_ledger_reconciliation"] = {"ok": g4_ok, "checks": g4_checks}

    gates = [g1_ok, g2_ok, g3_ok, g4_ok]
    if g3_ok and g4_ok:
        numeric["partial_score"] = round(sum(int(x) for x in gates) / len(gates), 4)
    else:
        numeric["partial_score"] = 0.0
    numeric["reward"] = 1.0 if all(gates) else 0.0
    write_results(numeric, detail)


if __name__ == "__main__":
    main()
