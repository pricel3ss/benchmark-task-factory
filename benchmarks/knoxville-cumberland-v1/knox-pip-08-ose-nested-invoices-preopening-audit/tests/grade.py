#!/usr/bin/env python3
"""Deterministic verifier for knox-pip-08-ose-nested-invoices-preopening-audit."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
OUT_JSON = WORKSPACE / "output/ose_preopening_reconciliation.json"
VARIANTS_JSON = Path(__file__).resolve().parent / "variants.json"

MAX_BYTES = 200_000
MAX_FLAGS = 7

EXPECTED_FLAGS: dict[str, float] = {
    "CASE_SENSITIVE_OPS_FILTER_OMISSION": 376.04,
    "DRAFT_DRAW14_PARTNER_CARD_DOUBLE_COUNT": 166679.15,
    "DUPLICATE_INVOICE_NUMBER_ACROSS_CHANNELS": 59.05,
    "HOTEL_CHECK_ALREADY_FUNDED_PRIOR_DRAW": 680.22,
    "INLINE_REVISION_NOTE_UNAPPLIED_IN_DRAW14": 132.85,
    "PRIOR_DRAW_PAID_VENDOR_LEFT_OPEN_IN_TRACKER": 2075.67,
}

DECOY_FLAGS: set[str] = {
    "DRAW11_SUBMITTAL_CHECK_DISCREPANCY",
    "DRAW12_TABLEWARE_INVOICE_OVERBILLING",
    "DRAW9_AMENITY_EQUIPMENT_INVOICE_MISMATCH",
    "STANDALONE_DRAW14_ZIP_INVOICE_MISMATCH",
}


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def is_int_exact(v: Any, expected: int) -> bool:
    if isinstance(v, bool):
        return False
    if isinstance(v, int):
        return v == expected
    if isinstance(v, float) and math.isfinite(v) and v.is_integer():
        return int(v) == expected
    return False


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
        "gate_tracker_eligibility": 0,
        "gate_payment_channels_and_prior_draws": 0,
        "gate_draw14_bridge_and_zip_audit": 0,
        "gate_audit_flags": 0,
    }
    detail: dict[str, Any] = {}

    if not OUT_JSON.is_file():
        detail["fatal"] = f"Missing deliverable: {OUT_JSON}"
        write_results(numeric, detail)
        return

    try:
        if OUT_JSON.stat().st_size > MAX_BYTES:
            detail["fatal"] = f"Deliverable exceeds {MAX_BYTES} byte anti-dump limit"
            write_results(numeric, detail)
            return
        doc = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    except Exception as exc:
        detail["fatal"] = f"Invalid JSON: {exc}"
        write_results(numeric, detail)
        return

    if not isinstance(doc, dict):
        detail["fatal"] = "Top-level JSON value must be an object"
        write_results(numeric, detail)
        return

    # Gate 1: Pre-Opening Tracker Eligibility & Case-Insensitive / Category Reclassification
    s1 = doc.get("preopening_tracker_eligibility_and_reclassification")
    s1 = s1 if isinstance(s1, dict) else {}
    g1_checks = {
        "tracker_total_row_count": is_int_exact(s1.get("tracker_total_row_count"), 189),
        "tracker_gross_total_usd": close_num(s1.get("tracker_gross_total_usd"), 249802.23, 0.05),
        "ose_coded_row_count": is_int_exact(s1.get("ose_coded_row_count"), 161),
        "ose_coded_gross_total_usd": close_num(s1.get("ose_coded_gross_total_usd"), 224690.18, 0.05),
        "non_capex_ops_uppercase_row_count": is_int_exact(s1.get("non_capex_ops_uppercase_row_count"), 9),
        "non_capex_ops_uppercase_total_usd": close_num(s1.get("non_capex_ops_uppercase_total_usd"), 1448.59, 0.02),
        "non_capex_ops_mixedcase_row_count": is_int_exact(s1.get("non_capex_ops_mixedcase_row_count"), 6),
        "non_capex_ops_mixedcase_total_usd": close_num(s1.get("non_capex_ops_mixedcase_total_usd"), 376.04, 0.02),
        "non_capex_ops_combined_total_usd": close_num(s1.get("non_capex_ops_combined_total_usd"), 1824.63, 0.02),
        "other_pip_categories_row_count": is_int_exact(s1.get("other_pip_categories_row_count"), 13),
        "other_pip_categories_total_usd": close_num(s1.get("other_pip_categories_total_usd"), 23287.42, 0.05),
        "misc_construction_consolidated_total_usd": close_num(
            s1.get("misc_construction_consolidated_total_usd"), 1647.81, 0.02
        ),
        "unapproved_row_count": is_int_exact(s1.get("unapproved_row_count"), 1),
        "unapproved_total_usd": close_num(s1.get("unapproved_total_usd"), 30.00, 0.02),
        "statement_only_no_invoice_total_usd": close_num(s1.get("statement_only_no_invoice_total_usd"), 64.51, 0.02),
    }
    g1_ok = all(g1_checks.values())
    numeric["gate_tracker_eligibility"] = int(g1_ok)
    detail["gate_tracker_eligibility"] = {"ok": g1_ok, "checks": g1_checks}

    # Gate 2: Multi-Channel Payment Routing & Prior-Draw Reconciliation
    s2 = doc.get("payment_channel_and_prior_draw_reconciliation")
    s2 = s2 if isinstance(s2, dict) else {}
    variants_doc = json.loads(VARIANTS_JSON.read_text(encoding="utf-8"))
    matched_amex_variant = None
    for vset in variants_doc["partner_amex_residual_variants"]:
        if close_num(
            s2.get("draw10_partner_amex_prepayment_total_usd"),
            vset["draw10_partner_amex_prepayment_total_usd"],
            0.02,
        ) and close_num(
            s2.get("partner_amex_prepayment_vs_tracker_residual_usd"),
            vset["partner_amex_prepayment_vs_tracker_residual_usd"],
            0.01,
        ):
            matched_amex_variant = vset["name"]
            break

    g2_checks = {
        "needs_to_be_paid_gross_total_usd": close_num(s2.get("needs_to_be_paid_gross_total_usd"), 38817.32, 0.05),
        "partner_amex_tracker_total_usd": close_num(s2.get("partner_amex_tracker_total_usd"), 166679.15, 0.05),
        "partner_amex_prepayment_and_residual_coherent": matched_amex_variant is not None,
        "prior_submittal_and_draw11_total_usd": close_num(s2.get("prior_submittal_and_draw11_total_usd"), 9757.81, 0.02),
        "dp_visa_gross_charges_usd": close_num(s2.get("dp_visa_gross_charges_usd"), 7586.22, 0.02),
        "dp_visa_credit_refund_usd": close_num(s2.get("dp_visa_credit_refund_usd"), -87.16, 0.02),
        "dp_visa_net_reimbursement_usd": close_num(s2.get("dp_visa_net_reimbursement_usd"), 7499.06, 0.02),
        "cnb_visa_tedra_total_usd": close_num(s2.get("cnb_visa_tedra_total_usd"), 4970.70, 0.02),
        "cnb_visa_tedra_ose_eligible_usd": close_num(s2.get("cnb_visa_tedra_ose_eligible_usd"), 4205.20, 0.02),
        "hotel_check_tracker_total_usd": close_num(s2.get("hotel_check_tracker_total_usd"), 693.44, 0.02),
        "hotel_check_already_funded_prior_draw_usd": close_num(
            s2.get("hotel_check_already_funded_prior_draw_usd"), 680.22, 0.02
        ),
        "prior_scheduled_draws_dec_and_jan_total_usd": close_num(
            s2.get("prior_scheduled_draws_dec_and_jan_total_usd"), 21008.71, 0.05
        ),
    }
    g2_ok = all(g2_checks.values())
    numeric["gate_payment_channels_and_prior_draws"] = int(g2_ok)
    detail["gate_payment_channels_and_prior_draws"] = {
        "ok": g2_ok,
        "matched_amex_variant": matched_amex_variant,
        "checks": g2_checks,
    }

    # Gate 3: Draw #14 Draft-to-Final Bridge, Revisions & Nested Zip Verification
    s3 = doc.get("draw14_draft_to_final_and_zip_reconciliation")
    s3 = s3 if isinstance(s3, dict) else {}
    g3_checks = {
        "draft_draw14_ose_total_usd": close_num(s3.get("draft_draw14_ose_total_usd"), 208353.09, 0.05),
        "draft_vs_submitted_ose_breakdown_delta_usd": close_num(
            s3.get("draft_vs_submitted_ose_breakdown_delta_usd"), 167595.39, 0.05
        ),
        "draw14_ose_breakdown_row_count": is_int_exact(s3.get("draw14_ose_breakdown_row_count"), 78),
        "draw14_ose_breakdown_submitted_total_usd": close_num(
            s3.get("draw14_ose_breakdown_submitted_total_usd"), 40757.70, 0.05
        ),
        "draw14_ose_breakdown_need_to_pay_usd": close_num(
            s3.get("draw14_ose_breakdown_need_to_pay_usd"), 32986.52, 0.05
        ),
        "draw14_ose_breakdown_reimb_ops_usd": close_num(s3.get("draw14_ose_breakdown_reimb_ops_usd"), 272.12, 0.02),
        "prior_draw_funded_vendor_left_open_usd": close_num(
            s3.get("prior_draw_funded_vendor_left_open_usd"), 2075.67, 0.02
        ),
        "omitted_unfunded_vendor_invoice_usd": close_num(s3.get("omitted_unfunded_vendor_invoice_usd"), 916.24, 0.02),
        "tracker_vs_draw14_invoice_amount_delta_usd": close_num(
            s3.get("tracker_vs_draw14_invoice_amount_delta_usd"), 381.81, 0.02
        ),
        "reclassified_to_reimb_ops_invoice_usd": close_num(
            s3.get("reclassified_to_reimb_ops_invoice_usd"), 258.90, 0.02
        ),
        "inline_revised_invoice_booked_usd": close_num(s3.get("inline_revised_invoice_booked_usd"), 2337.58, 0.02),
        "inline_revised_invoice_corrected_usd": close_num(
            s3.get("inline_revised_invoice_corrected_usd"), 2204.73, 0.02
        ),
        "inline_revised_invoice_overstatement_usd": close_num(
            s3.get("inline_revised_invoice_overstatement_usd"), 132.85, 0.02
        ),
        "duplicate_invoice_number_secondary_row_usd": close_num(
            s3.get("duplicate_invoice_number_secondary_row_usd"), 59.05, 0.02
        ),
        "draw14_ose_breakdown_corrected_net_of_revision_usd": close_num(
            s3.get("draw14_ose_breakdown_corrected_net_of_revision_usd"), 40624.85, 0.05
        ),
        "draw14_standalone_ose_zip_invoices_count": is_int_exact(
            s3.get("draw14_standalone_ose_zip_invoices_count"), 5
        ),
        "draw14_standalone_ose_zip_invoices_total_usd": close_num(
            s3.get("draw14_standalone_ose_zip_invoices_total_usd"), 10388.10, 0.05
        ),
        "draw14_total_ose_submitted_usd": close_num(s3.get("draw14_total_ose_submitted_usd"), 51145.80, 0.05),
        "draw14_reclassified_non_ose_tracker_zip_invoices_total_usd": close_num(
            s3.get("draw14_reclassified_non_ose_tracker_zip_invoices_total_usd"), 3826.14, 0.05
        ),
        "cumulative_ose_funded_through_draw14_usd": close_num(
            s3.get("cumulative_ose_funded_through_draw14_usd"), 266914.82, 0.05
        ),
        "ose_adjusted_budget_usd": close_num(s3.get("ose_adjusted_budget_usd"), 300000.00, 0.05),
        "ose_remaining_budget_after_draw14_usd": close_num(
            s3.get("ose_remaining_budget_after_draw14_usd"), 33085.18, 0.05
        ),
    }
    g3_ok = all(g3_checks.values())
    numeric["gate_draw14_bridge_and_zip_audit"] = int(g3_ok)
    detail["gate_draw14_bridge_and_zip_audit"] = {"ok": g3_ok, "checks": g3_checks}

    # Gate 4: Audit Flags (1-to-1 matching + numeric anchor + decoy suppression + length cap)
    raw_flags = doc.get("audit_flags")
    flag_detail: dict[str, Any] = {
        "valid_list": isinstance(raw_flags, list),
        "within_cap": isinstance(raw_flags, list) and len(raw_flags) <= MAX_FLAGS,
        "decoy_or_unknown_codes": [],
        "duplicate_codes": [],
        "matched": {},
    }
    g4_ok = False
    if isinstance(raw_flags, list) and len(raw_flags) <= MAX_FLAGS:
        used_indices: set[int] = set()
        seen_codes: set[str] = set()
        bad_entry = False
        for idx, item in enumerate(raw_flags):
            if not isinstance(item, dict):
                bad_entry = True
                continue
            code = str(item.get("code") or "").strip().upper()
            if code in seen_codes:
                flag_detail["duplicate_codes"].append(code)
                bad_entry = True
                continue
            seen_codes.add(code)
            if code in DECOY_FLAGS or code not in EXPECTED_FLAGS:
                flag_detail["decoy_or_unknown_codes"].append(code)
                bad_entry = True
                continue
            amt = item.get("dollar_impact_usd")
            ev = str(item.get("evidence") or "").strip()
            if idx not in used_indices and close_num(amt, EXPECTED_FLAGS[code], 0.05) and len(ev) >= 8:
                used_indices.add(idx)
                flag_detail["matched"][code] = True
            else:
                flag_detail["matched"][code] = False
        all_expected_matched = all(flag_detail["matched"].get(c, False) for c in EXPECTED_FLAGS)
        g4_ok = (
            (not bad_entry)
            and (len(flag_detail["decoy_or_unknown_codes"]) == 0)
            and (len(flag_detail["duplicate_codes"]) == 0)
            and all_expected_matched
            and (len(used_indices) == len(EXPECTED_FLAGS))
        )

    # Companion-gate flags on Gates 1..3 so flag-only guessing scores 0.0
    g4_effective = g4_ok and g1_ok and g2_ok and g3_ok
    numeric["gate_audit_flags"] = int(g4_effective)
    detail["gate_audit_flags"] = {"ok": g4_ok, "companion_gated_ok": g4_effective, **flag_detail}

    gates = [g1_ok, g2_ok, g3_ok, g4_effective]
    if g1_ok and g2_ok and g3_ok:
        numeric["partial_score"] = round(sum(int(x) for x in gates) / len(gates), 4)
    else:
        numeric["partial_score"] = 0.0
    numeric["reward"] = 1.0 if all(gates) else 0.0
    write_results(numeric, detail)


if __name__ == "__main__":
    main()
