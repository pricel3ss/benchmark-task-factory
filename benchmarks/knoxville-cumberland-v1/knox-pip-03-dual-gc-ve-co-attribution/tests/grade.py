#!/usr/bin/env python3
"""Deterministic verifier for knox-pip-03-dual-gc-ve-co-attribution."""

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
    "DUPLICATE_RETAINAGE_BILLING",
    "EXPIRED_INSURANCE_SURCHARGE",
    "UNAUTHORIZED_ALLOWANCE_OVERRUN",
    "TAX_EXEMPT_SALES_TAX_OVERCHARGE",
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

    # Section 1: Pre-loan-mod construction progression (4 checks)
    c_acq = _match_num(_get(data, "pre_loan_mod_construction_progression", "acquisition_closing_construction_budget"), 4429582.61)
    c_dec19 = _match_num(_get(data, "pre_loan_mod_construction_progression", "pre_mod_updated_construction_budget"), 7965000.00)
    checks["pip03_acq_closing_construction_budget"] = c_acq
    checks["pip03_dec2019_updated_construction_budget"] = c_dec19
    checks["pip03_pre_mod_construction_variance"] = (
        c_acq and c_dec19 and _match_num(_get(data, "pre_loan_mod_construction_progression", "pre_mod_construction_variance"), 3535417.39)
    )
    checks["pip03_feb2020_approved_construction_and_ve_reserve"] = (
        _match_num(_get(data, "pre_loan_mod_construction_progression", "approved_pip_construction_budget"), 7970643.00)
        and _match_num(_get(data, "pre_loan_mod_construction_progression", "approved_budget_interim_exterior_ve_credit"), -152291.95)
    )

    # Section 2: Exterior prime contract & VE (4 checks)
    checks["pip03_ralin_original_proposal"] = _match_num(_get(data, "exterior_prime_contract_and_ve", "original_proposal_amount"), 2279755.00)
    checks["pip03_ralin_accepted_ve_credit"] = _match_num(_get(data, "exterior_prime_contract_and_ve", "accepted_ve_credit_total"), -403907.00)
    checks["pip03_ralin_rejected_ve_alternates"] = _match_num(_get(data, "exterior_prime_contract_and_ve", "rejected_ve_alternates_total"), -218253.00)
    checks["pip03_ralin_executed_base_contract"] = _match_num(_get(data, "exterior_prime_contract_and_ve", "executed_base_contract_amount"), 1875848.00)

    # Section 3: Interior consolidation, SOV embedded fee, CO rollup & direct post-closeout invoice (7 checks)
    c_pco03 = _match_num(_get(data, "interior_consolidation_and_fees", "consolidated_interior_contract_amount"), 5172465.72)
    c_sov = _match_num(_get(data, "interior_consolidation_and_fees", "pay_app1_sov_divisions_sum"), 5094878.73)
    checks["pip03_abi_consolidated_contract"] = c_pco03
    checks["pip03_abi_pay_app1_sov_sum"] = c_sov
    checks["pip03_embedded_consolidation_fee"] = (
        c_pco03
        and c_sov
        and _match_num(
            _get(data, "interior_consolidation_and_fees", "embedded_consolidation_fee_amount"),
            77586.99,
            tol=0.35,
            variant_key="pip03_embedded_consolidation_fee",
        )
    )
    checks["pip03_abi_approved_co_count"] = _match_int(_get(data, "interior_consolidation_and_fees", "approved_co_count_in_prime_rollup"), 67)
    checks["pip03_abi_approved_co_rollup"] = _match_num(_get(data, "interior_consolidation_and_fees", "approved_co_rollup_amount"), 294607.69)
    checks["pip03_abi_direct_invoice_total"] = _match_num(_get(data, "interior_consolidation_and_fees", "post_closeout_direct_invoice_total"), 59320.00)
    checks["pip03_post_closeout_prime_co_surcharge"] = _match_num(
        _get(data, "interior_consolidation_and_fees", "post_closeout_prime_co_surcharge_amount"),
        2946.00,
        tol=0.10,
        variant_key="pip03_post_closeout_prime_co_surcharge",
    )

    # Section 4: Prime PCO ledger, Procore reason attribution & combined GC spend (8 checks)
    checks["pip03_ralin_executed_and_voided_pco_counts"] = (
        _match_int(_get(data, "prime_pco_and_total_gc_reconciliation", "executed_prime_pco_count"), 24)
        and _match_int(_get(data, "prime_pco_and_total_gc_reconciliation", "voided_prime_pco_count"), 1)
    )
    checks["pip03_non_interior_ralin_pco_net_total"] = _match_num(
        _get(data, "prime_pco_and_total_gc_reconciliation", "non_interior_prime_pco_net_total"), 224095.72
    )
    reasons = _get(data, "prime_pco_and_total_gc_reconciliation", "non_interior_pco_by_procore_reason")
    checks["pip03_procore_reason_owner_request"] = (
        _match_int(_get(reasons, "Owner Request", "pco_count"), 14)
        and _match_num(_get(reasons, "Owner Request", "net_amount"), 182091.37)
    )
    checks["pip03_procore_reason_unforeseen_condition"] = (
        _match_int(_get(reasons, "Unforeseen Condition", "pco_count"), 2)
        and _match_num(_get(reasons, "Unforeseen Condition", "net_amount"), 21437.85)
    )
    checks["pip03_procore_reason_existing_condition"] = (
        _match_int(_get(reasons, "Existing Condition", "pco_count"), 2)
        and _match_num(_get(reasons, "Existing Condition", "net_amount"), 11550.00)
    )
    checks["pip03_procore_reason_design_change"] = (
        _match_int(_get(reasons, "Design Change", "pco_count"), 4)
        and _match_num(_get(reasons, "Design Change", "net_amount"), 9016.50)
    )
    checks["pip03_final_ralin_consolidated_contract_sum"] = _match_num(
        _get(data, "prime_pco_and_total_gc_reconciliation", "final_prime_consolidated_contract_sum"),
        7567017.13,
        tol=0.05,
        variant_key="pip03_final_ralin_consolidated_contract_sum",
    )
    checks["pip03_total_combined_gc_spend"] = _match_num(
        _get(data, "prime_pco_and_total_gc_reconciliation", "total_combined_gc_spend"),
        7626337.13,
        tol=0.05,
        variant_key="pip03_total_combined_gc_spend",
    )

    # Section 5: VE backfire, tracker transposition & field/CO-log bridges (5 companion-gated checks)
    wb = _get(data, "ve_backfire_and_discrepancy_bridges", "window_ve_backfire_bridge")
    c_win_del = _match_num(_get(wb, "exterior_window_ve_delete_credit"), -239980.00)
    c_win_num = _match_int(_get(wb, "interior_window_replacement_co_num"), 6)
    c_win_co6 = _match_num(
        _get(wb, "interior_window_replacement_co_log_amount"),
        110143.00,
        tol=0.35,
        variant_key="pip03_interior_window_replacement_co_log_amount",
    )
    c_win_trk = _match_num(_get(wb, "latest_owner_tracker_window_co_amount"), 110413.00)
    c_win_sill = _match_num(
        _get(wb, "interior_window_sills_co_amount"),
        14779.00,
        tol=0.55,
        variant_key="pip03_interior_window_sills_co_amount",
    )
    c_win_louv = _match_num(_get(wb, "exterior_window_louvers_pco_amount"), 10290.00)
    c_win_add = _match_num(
        _get(wb, "total_window_addback_changes"),
        135212.00,
        tol=0.85,
        variant_key="pip03_total_window_addback_changes",
    )
    checks["pip03_owner_tracker_window_transposition"] = (
        c_win_num
        and c_win_co6
        and c_win_trk
        and _match_num(
            _get(wb, "owner_tracker_window_co_overstatement"),
            270.00,
            tol=0.35,
            variant_key="pip03_owner_tracker_transposition_overstatement",
        )
    )
    checks["pip03_window_ve_backfire_net_impact"] = (
        c_win_del
        and c_win_num
        and c_win_co6
        and c_win_sill
        and c_win_louv
        and c_win_add
        and _match_num(
            _get(wb, "net_realized_window_ve_impact"),
            -104768.00,
            tol=0.85,
            variant_key="pip03_net_realized_window_ve_impact",
        )
    )

    ib = _get(data, "ve_backfire_and_discrepancy_bridges", "interior_ve_and_clawback_bridge")
    checks["pip03_interior_ve_and_payment_clawback_bridge"] = (
        _match_num(_get(ib, "interior_ve_schedule_gross_credit"), -216559.00)
        and _match_num(_get(ib, "lender_ve_credit_reduction"), 117000.00)
        and _match_num(_get(ib, "executed_interior_ve_co_credit"), -99577.00)
        and _match_num(_get(ib, "post_closeout_ve_concession_clawback"), 40000.00)
        and _match_num(_get(ib, "net_realized_interior_ve_credit"), -59577.00)
    )

    fb = _get(data, "ve_backfire_and_discrepancy_bridges", "field_incidents_and_co_log_reconciliation")
    checks["pip03_field_incidents_pt_gpr_and_medallion_eifs"] = (
        _match_num(_get(fb, "slab_cable_strike_and_scanning_total"), 29501.85)
        and _match_num(_get(fb, "exterior_column_eifs_remediation_pco_amount"), 11812.50)
    )
    checks["pip03_december_co_log_revision_bridge"] = (
        _match_num(_get(fb, "penultimate_interior_co_log_subtotal"), 290855.69)
        and _match_int(_get(fb, "modified_existing_co_num"), 12)
        and _match_num(_get(fb, "modified_existing_co_delta"), 3255.00)
        and _match_int(_get(fb, "newly_added_co_num"), 75)
        and _match_num(_get(fb, "newly_added_co_amount"), 497.00)
    )

    # Section 6: Capped audit_flags verification (max 6 flags, 0 decoys, companion dollar_impact)
    raw_flags = data.get("audit_flags")
    flags_ok = False
    if isinstance(raw_flags, list) and 5 <= len(raw_flags) <= 6:
        by_code: dict[str, float] = {}
        has_decoy_or_dup = False
        for item in raw_flags:
            if not isinstance(item, dict):
                has_decoy_or_dup = True
                break
            code = str(item.get("code") or "").strip().upper()
            imp = item.get("dollar_impact")
            src = str(item.get("primary_source") or "").strip()
            if not code or not src or code in DECOY_FLAG_CODES or code in by_code or not _is_num(imp):
                has_decoy_or_dup = True
                break
            by_code[code] = float(imp)
        if not has_decoy_or_dup:
            req_impacts = [
                ("OWNER_TRACKER_CO_TRANSPOSITION", 270.00, 0.35, "pip03_owner_tracker_transposition_overstatement"),
                ("PRIME_GC_CONSOLIDATION_FEE_SPREAD", 77586.99, 0.35, "pip03_embedded_consolidation_fee"),
                ("PAYMENT_SCHEDULE_VE_CLAWBACK", 40000.00, 0.05, ""),
                ("WINDOW_VE_SCOPE_BACKFIRE", 135212.00, 0.85, "pip03_total_window_addback_changes"),
                ("STRUCTURAL_SLAB_STRIKE_AND_SCANNING", 29501.85, 0.05, ""),
            ]
            flags_ok = all(
                code in by_code and _match_num(by_code[code], target, tol=tol, variant_key=vkey)
                for code, target, tol, vkey in req_impacts
            )
            if "PRIME_GC_CO_SURCHARGE_PASS_THROUGH" in by_code:
                flags_ok = flags_ok and _match_num(
                    by_code["PRIME_GC_CO_SURCHARGE_PASS_THROUGH"],
                    2946.00,
                    tol=0.10,
                    variant_key="pip03_post_closeout_prime_co_surcharge",
                )
    checks["pip03_audit_flags_verified"] = flags_ok

    critical_keys = [
        "pip03_ralin_original_proposal",
        "pip03_ralin_accepted_ve_credit",
        "pip03_ralin_executed_base_contract",
        "pip03_abi_consolidated_contract",
        "pip03_abi_approved_co_rollup",
        "pip03_abi_direct_invoice_total",
        "pip03_non_interior_ralin_pco_net_total",
        "pip03_total_combined_gc_spend",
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

    ans_path = args.answer_dir / "dual_gc_co_attribution_audit.json"
    if not ans_path.is_file():
        fb = Path("/workspace/deliverables/dual_gc_co_attribution_audit.json")
        if fb.is_file():
            ans_path = fb

    if not ans_path.is_file():
        num_out = {"reward": 0.0, "critical_gate_passed": 0, "scored_passed": 0, "scored_total": 29}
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
            num_out = {"reward": 0.0, "critical_gate_passed": 0, "scored_passed": 0, "scored_total": 29}
            det_out = {"reward": 0.0, "error": f"invalid_json: {exc}"}

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(num_out, indent=2) + "\n", encoding="utf-8")
    args.detail_out.write_text(json.dumps(det_out, indent=2) + "\n", encoding="utf-8")
    (args.out.parent / "reward.txt").write_text(f"{num_out['reward']}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
