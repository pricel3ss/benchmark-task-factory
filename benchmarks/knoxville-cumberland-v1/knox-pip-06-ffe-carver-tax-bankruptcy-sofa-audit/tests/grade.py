#!/usr/bin/env python3
"""Deterministic verifier for knox-pip-06-ffe-carver-tax-bankruptcy-sofa-audit."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
OUT_JSON = WORKSPACE / "output/ffe_closeout_and_tax_audit.json"
VARIANTS_JSON = Path(__file__).resolve().parent / "variants.json"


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
        "gate_purchasing_closeout_and_cash": 0,
        "gate_freight_and_tn_use_tax_drift": 0,
        "gate_bankruptcy_sofa_and_dl_casualties": 0,
        "gate_flooring_xlsm_and_warehouse_overrun": 0,
    }
    detail: dict[str, Any] = {}

    if not OUT_JSON.is_file():
        detail["fatal"] = f"Missing deliverable: {OUT_JSON}"
        write_results(numeric, detail)
        return

    try:
        if OUT_JSON.stat().st_size > 200_000:
            detail["fatal"] = "Deliverable exceeds 200 KB anti-dump limit"
            write_results(numeric, detail)
            return
        raw = OUT_JSON.read_text(encoding="utf-8")
        doc = json.loads(raw)
    except Exception as exc:
        detail["fatal"] = f"Invalid JSON: {exc}"
        write_results(numeric, detail)
        return

    if not isinstance(doc, dict):
        detail["fatal"] = "Top-level JSON value must be an object"
        write_results(numeric, detail)
        return

    # Gate 1: Carver 9.22.21 BIFF8 .xls Closeout & Draws 1-10 Cash Refund Reconciliation
    s1 = (
        doc.get("purchasing_agent_closeout_and_cash_reconciliation")
        if isinstance(doc.get("purchasing_agent_closeout_and_cash_reconciliation"), dict)
        else {}
    )
    mfr_norm = str(s1.get("refund_source_vendor_credit_manufacturer") or "").strip().lower()
    g1_checks = {
        "final_guestrooms_and_corridors_merchandise_usd": close_num(
            s1.get("final_guestrooms_and_corridors_merchandise_usd"), 1902881.43, 0.05
        ),
        "final_public_space_and_boh_merchandise_usd": close_num(
            s1.get("final_public_space_and_boh_merchandise_usd"), 413651.28, 0.05
        ),
        "final_total_ffe_merchandise_usd": close_num(s1.get("final_total_ffe_merchandise_usd"), 2316532.71, 0.05),
        "final_actual_taxable_freight_usd": close_num(s1.get("final_actual_taxable_freight_usd"), 95063.78, 0.05),
        "final_vendor_invoiced_sales_tax_paid_usd": close_num(
            s1.get("final_vendor_invoiced_sales_tax_paid_usd"), 106512.68, 0.05
        ),
        "final_total_paid_to_vendors_usd": close_num(s1.get("final_total_paid_to_vendors_usd"), 2518109.17, 0.05),
        "purchasing_agent_contract_fee_total_usd": close_num(
            s1.get("purchasing_agent_contract_fee_total_usd"), 75000.00, 0.05
        ),
        "purchasing_agent_draw_count": close_num(s1.get("purchasing_agent_draw_count"), 10.0, 1e-6),
        "purchasing_agent_total_cash_draws_received_usd": close_num(
            s1.get("purchasing_agent_total_cash_draws_received_usd"), 2518763.77, 0.05
        ),
        "purchasing_agent_cash_refund_due_owner_usd": close_num(
            s1.get("purchasing_agent_cash_refund_due_owner_usd"), 654.60, 0.02
        ),
        "refund_source_vendor_credit_manufacturer": "serta" in mfr_norm,
    }
    g1_ok = all(g1_checks.values())
    numeric["gate_purchasing_closeout_and_cash"] = int(g1_ok)
    detail["gate_purchasing_closeout_and_cash"] = {"ok": g1_ok, "checks": g1_checks}

    # Gate 2: Freight & TN Sales/Use-Tax Assumption Drift & $0.09 Closeout Discrepancy
    s2 = (
        doc.get("freight_and_tennessee_use_tax_drift_audit")
        if isinstance(doc.get("freight_and_tennessee_use_tax_drift_audit"), dict)
        else {}
    )
    g2_checks = {
        "baseline_feb_2020_estimated_freight_rate_pct": close_num(
            s2.get("baseline_feb_2020_estimated_freight_rate_pct"), 9.0, 1e-4
        ),
        "baseline_feb_2020_estimated_freight_usd": close_num(
            s2.get("baseline_feb_2020_estimated_freight_usd"), 198807.97, 0.05
        ),
        "baseline_feb_2020_estimated_sales_tax_rate_pct": close_num(
            s2.get("baseline_feb_2020_estimated_sales_tax_rate_pct"), 9.5, 1e-4
        ),
        "baseline_feb_2020_estimated_sales_tax_usd": close_num(
            s2.get("baseline_feb_2020_estimated_sales_tax_usd"), 228739.62, 0.05
        ),
        "year_end_2020_revised_freight_rate_pct": close_num(
            s2.get("year_end_2020_revised_freight_rate_pct"), 6.0, 1e-4
        ),
        "year_end_2020_revised_freight_usd": close_num(
            s2.get("year_end_2020_revised_freight_usd"), 138459.08, 0.05
        ),
        "year_end_2020_revised_sales_tax_rate_pct": close_num(
            s2.get("year_end_2020_revised_sales_tax_rate_pct"), 9.25, 1e-4
        ),
        "year_end_2020_revised_sales_tax_usd": close_num(
            s2.get("year_end_2020_revised_sales_tax_usd"), 226265.21, 0.05
        ),
        "preliminary_2021_closeout_accrued_use_tax_usd": close_num(
            s2.get("preliminary_2021_closeout_accrued_use_tax_usd"), 115950.24, 0.05
        ),
        "final_2021_accounting_summary_accrued_use_tax_usd": close_num(
            s2.get("final_2021_accounting_summary_accrued_use_tax_usd"), 116559.99, 0.02
        ),
        "final_2021_sales_tax_statement_accrued_use_tax_usd": close_num(
            s2.get("final_2021_sales_tax_statement_accrued_use_tax_usd"), 116559.90, 0.02
        ),
        "internal_accrued_use_tax_discrepancy_usd": close_num(
            s2.get("internal_accrued_use_tax_discrepancy_usd"), 0.09, 0.01
        ),
        # Accepts exact (2316532.71 + 95063.78) * 9.25% = 223072.68 or 106512.68 + 116559.99 = 223072.67
        "theoretical_statutory_total_tax_on_merchandise_plus_freight_usd": close_num(
            s2.get("theoretical_statutory_total_tax_on_merchandise_plus_freight_usd"), 223072.68, 0.03
        ),
    }
    g2_ok = all(g2_checks.values())
    numeric["gate_freight_and_tn_use_tax_drift"] = int(g2_ok)
    detail["gate_freight_and_tn_use_tax_drift"] = {"ok": g2_ok, "checks": g2_checks}

    # Gate 3: Vendor Bankruptcy, Coherent Multi-Ledger Sofa Error & D&L / Outstanding Holdbacks
    s3 = (
        doc.get("casualty_bankruptcy_and_architect_error_audit")
        if isinstance(doc.get("casualty_bankruptcy_and_architect_error_audit"), dict)
        else {}
    )
    bv_norm = str(s3.get("bankrupt_lighting_vendor_name") or "").strip().lower()
    unrep_norm = str(s3.get("unreported_dl_item_spec_code") or "").strip().upper().replace(" ", "")
    undel_norm = str(s3.get("undelivered_ffe_item_spec_code") or "").strip().upper().replace(" ", "")

    variants_doc = json.loads(VARIANTS_JSON.read_text(encoding="utf-8"))
    matched_sofa_variant = None
    for vset in variants_doc["sofa_error_coherent_sets"]:
        if (
            close_num(s3.get("sofa_error_ffe_replacement_cost_usd"), vset["sofa_error_ffe_replacement_cost_usd"], 0.05)
            and close_num(s3.get("sofa_error_interior_gc_swap_co_usd"), vset["sofa_error_interior_gc_swap_co_usd"], 0.05)
            and close_num(s3.get("sofa_error_gross_cost_usd"), vset["sofa_error_gross_cost_usd"], 0.05)
            and close_num(s3.get("sofa_error_architect_refund_credit_usd"), vset["sofa_error_architect_refund_credit_usd"], 0.12)
            and close_num(
                s3.get("sofa_error_net_unrecovered_owner_loss_usd"),
                float(s3.get("sofa_error_gross_cost_usd") or 0.0) - float(s3.get("sofa_error_architect_refund_credit_usd") or 0.0)
                if is_num(s3.get("sofa_error_gross_cost_usd")) and is_num(s3.get("sofa_error_architect_refund_credit_usd"))
                else vset["sofa_error_net_unrecovered_owner_loss_usd"],
                0.05,
            )
            and close_num(s3.get("sofa_error_net_unrecovered_owner_loss_usd"), vset["sofa_error_net_unrecovered_owner_loss_usd"], 0.15)
        ):
            matched_sofa_variant = vset["name"]
            break

    g3_checks = {
        "bankrupt_lighting_vendor_name": "hallmark" in bv_norm,
        "bankrupt_lighting_vendor_original_po_total_usd": close_num(
            s3.get("bankrupt_lighting_vendor_original_po_total_usd"), 7614.50, 0.05
        ),
        "bankrupt_lighting_vendor_unpaid_balance_credit_usd": close_num(
            s3.get("bankrupt_lighting_vendor_unpaid_balance_credit_usd"), 3807.25, 0.05
        ),
        "bankrupt_lighting_vendor_forfeited_deposit_usd": close_num(
            s3.get("bankrupt_lighting_vendor_forfeited_deposit_usd"), 3807.25, 0.05
        ),
        "replacement_lighting_vendor_fixture_cost_usd": close_num(
            s3.get("replacement_lighting_vendor_fixture_cost_usd"), 6895.00, 0.05
        ),
        "lighting_bankruptcy_net_incremental_overrun_usd": close_num(
            s3.get("lighting_bankruptcy_net_incremental_overrun_usd"), 3087.75, 0.05
        ),
        "sofa_error_reorder_qty": close_num(s3.get("sofa_error_reorder_qty"), 15.0, 1e-6),
        "sofa_error_coherent_three_ledger_set": matched_sofa_variant is not None,
        "unreported_dl_item_spec_code": unrep_norm in ("CSG-103", "CSG103"),
        "unreported_dl_item_qty": close_num(s3.get("unreported_dl_item_qty"), 19.0, 1e-6),
        "undelivered_ffe_item_spec_code": undel_norm in ("UPH-603", "UPH603"),
        "undelivered_ffe_item_remaining_needed_qty": close_num(
            s3.get("undelivered_ffe_item_remaining_needed_qty"), 3.0, 1e-6
        ),
    }
    g3_ok = all(g3_checks.values())
    numeric["gate_bankruptcy_sofa_and_dl_casualties"] = int(g3_ok)
    detail["gate_bankruptcy_sofa_and_dl_casualties"] = {
        "ok": g3_ok,
        "matched_sofa_variant": matched_sofa_variant,
        "checks": g3_checks,
    }

    # Gate 4: Flooring Estimating .xlsm Takeoff & 3PL Warehouse Overrun
    s4 = (
        doc.get("flooring_takeoff_and_warehouse_overrun_audit")
        if isinstance(doc.get("flooring_takeoff_and_warehouse_overrun_audit"), dict)
        else {}
    )
    wh_norm = str(s4.get("warehouse_3pl_vendor_name") or "").strip().lower().replace(".", "")
    g4_checks = {
        "field_carpet_net_square_yards": close_num(s4.get("field_carpet_net_square_yards"), 3654.00, 0.05),
        "guestroom_lvt_net_square_feet": close_num(s4.get("guestroom_lvt_net_square_feet"), 9923.00, 0.05),
        "guestroom_lvt_embedded_overage_pct": close_num(s4.get("guestroom_lvt_embedded_overage_pct"), 5.0, 1e-4),
        "warehouse_3pl_vendor_name": ("aj logistics" in wh_norm or "a j logistics" in wh_norm),
        "warehouse_approved_feb_2020_budget_usd": close_num(
            s4.get("warehouse_approved_feb_2020_budget_usd"), 87805.00, 0.05
        ),
        "warehouse_actual_cumulative_paid_usd": close_num(
            s4.get("warehouse_actual_cumulative_paid_usd"), 117738.24, 0.05
        ),
        "warehouse_cost_overrun_usd": close_num(s4.get("warehouse_cost_overrun_usd"), 29933.24, 0.05),
    }
    g4_ok = all(g4_checks.values())
    numeric["gate_flooring_xlsm_and_warehouse_overrun"] = int(g4_ok)
    detail["gate_flooring_xlsm_and_warehouse_overrun"] = {"ok": g4_ok, "checks": g4_checks}

    gates = [g1_ok, g2_ok, g3_ok, g4_ok]
    if g1_ok and g2_ok and g3_ok:
        numeric["partial_score"] = round(sum(int(x) for x in gates) / len(gates), 4)
    else:
        numeric["partial_score"] = 0.0
    numeric["reward"] = 1.0 if all(gates) else 0.0
    write_results(numeric, detail)


if __name__ == "__main__":
    main()
