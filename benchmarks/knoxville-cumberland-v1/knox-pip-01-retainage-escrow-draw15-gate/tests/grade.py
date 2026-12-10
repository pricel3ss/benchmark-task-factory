#!/usr/bin/env python3
"""Deterministic verifier for knox-pip-01-retainage-escrow-draw15-gate."""
from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path
from typing import Any


WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
OUT_JSON = WORKSPACE / "output/retainage_escrow_disbursement_gate.json"

EXPECTED_FLAGS = {
    "STALE_ESCROW_RELEASE_AMOUNT",
    "DUPLICATE_RETAINAGE_IN_LOAN_DRAW",
    "PRIOR_REJECTED_STORED_MATERIALS",
    "BORROWER_AFFILIATE_ENTITY_MISMATCH",
    "G704_MISSING_ARCHITECT_OF_RECORD_CERTIFICATION",
}


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def close_num(got: Any, expected: float, tol: float) -> bool:
    return is_num(got) and abs(float(got) - expected) <= tol


def norm_str(v: Any) -> str:
    if not isinstance(v, str):
        return ""
    return re.sub(r"\s+", " ", v).strip()


def norm_person_name(v: Any) -> str:
    s = norm_str(v).lower()
    s = re.split(r"[,(\-–/]", s)[0].strip()
    s = re.sub(r"\b(?:project\s+manager|pm|owner'?s?\s+rep(?:resentative)?)\b", "", s).strip()
    return re.sub(r"\s+", " ", s)


def write_results(numeric: dict[str, float | int], detail: dict[str, Any]) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    clean_numeric: dict[str, float | int] = {}
    for k, v in numeric.items():
        if isinstance(v, bool):
            clean_numeric[k] = int(v)
        elif isinstance(v, int):
            clean_numeric[k] = v
        else:
            clean_numeric[k] = float(v)
    (LOG_DIR / "reward.json").write_text(json.dumps(clean_numeric, indent=2) + "\n", encoding="utf-8")
    (LOG_DIR / "reward_detail.json").write_text(
        json.dumps({"numeric": clean_numeric, "detail": detail}, indent=2) + "\n",
        encoding="utf-8",
    )
    (LOG_DIR / "reward.txt").write_text(f"{clean_numeric['reward']}\n", encoding="utf-8")
    print(json.dumps(clean_numeric, indent=2))


def main() -> None:
    numeric: dict[str, float | int] = {
        "reward": 0.0,
        "partial_score": 0.0,
        "gate_draw_form_vs_funded": 0,
        "gate_ra_lin_pay_app_ledger": 0,
        "gate_retainage_escrow_waterfall": 0,
        "gate_lender_draw_12_disbursement": 0,
        "gate_execution_and_compliance": 0,
    }
    detail: dict[str, Any] = {}

    if not OUT_JSON.is_file():
        detail["fatal"] = f"Missing deliverable: {OUT_JSON}"
        write_results(numeric, detail)
        return

    try:
        raw_text = OUT_JSON.read_text(encoding="utf-8")
        if len(raw_text) > 200_000:
            detail["fatal"] = "Deliverable exceeds 200 KB anti-dump limit"
            write_results(numeric, detail)
            return
        doc = json.loads(raw_text)
    except Exception as exc:
        detail["fatal"] = f"Invalid JSON: {exc}"
        write_results(numeric, detail)
        return

    if not isinstance(doc, dict):
        detail["fatal"] = "Top-level JSON value must be an object"
        write_results(numeric, detail)
        return

    # Gate 1: Sponsor-vs-Lender Draw Indexing & Adjusted Prior Lender Draw Discovery
    s1 = doc.get("draw_form_vs_funded_audit") if isinstance(doc.get("draw_form_vs_funded_audit"), dict) else {}
    g1_checks = {
        "lender_draw_1_sponsor_draw_num": close_num(s1.get("lender_draw_1_sponsor_draw_num"), 4.0, 1e-6),
        "lender_draw_12_sponsor_draw_num": close_num(s1.get("lender_draw_12_sponsor_draw_num"), 15.0, 1e-6),
        "adjusted_prior_lender_draw_num": close_num(s1.get("adjusted_prior_lender_draw_num"), 2.0, 1e-6),
        "adjusted_prior_lender_draw_requested_on_form_usd": close_num(
            s1.get("adjusted_prior_lender_draw_requested_on_form_usd"), 1396699.48, 0.05
        ),
        "adjusted_prior_lender_draw_actual_funded_usd": close_num(
            s1.get("adjusted_prior_lender_draw_actual_funded_usd"), 638135.48, 0.05
        ),
        "adjusted_prior_lender_draw_payment_reduction_usd": close_num(
            s1.get("adjusted_prior_lender_draw_payment_reduction_usd"), 758564.00, 1.00
        ),
        "adjusted_prior_lender_draw_rejected_gross_billing_usd": close_num(
            s1.get("adjusted_prior_lender_draw_rejected_gross_billing_usd"), 798489.00, 1.50
        ),
        "cumulative_lender_draws_1_to_11_funded_usd": close_num(
            s1.get("cumulative_lender_draws_1_to_11_funded_usd"), 9851275.60, 0.10
        ),
    }
    g1_ok = all(g1_checks.values())
    numeric["gate_draw_form_vs_funded"] = int(g1_ok)
    detail["gate_draw_form_vs_funded"] = {"ok": g1_ok, "checks": g1_checks}

    # Gate 2: RA-LIN Contract & Pay Application Ledger (accepts both PCCO exact cents and AIA G702 whole dollars)
    s2 = doc.get("ra_lin_pay_app_ledger") if isinstance(doc.get("ra_lin_pay_app_ledger"), dict) else {}
    pa_new = s2.get("final_pay_app_new_work_component_usd")
    pa_ret = s2.get("final_pay_app_retainage_release_component_usd")
    g2_checks = {
        "original_contract_sum_usd": close_num(s2.get("original_contract_sum_usd"), 1875848.00, 1.00),
        "net_change_orders_prior_to_final_co_usd": close_num(s2.get("net_change_orders_prior_to_final_co_usd"), 5390518.69, 1.00),
        "final_owner_co_num": close_num(s2.get("final_owner_co_num"), 8.0, 1e-6),
        "final_owner_co_amount_usd": close_num(s2.get("final_owner_co_amount_usd"), 300650.44, 1.00),
        "final_contract_sum_usd": close_num(s2.get("final_contract_sum_usd"), 7567017.13, 1.50),
        "prior_pay_apps_cumulative_paid_usd": close_num(s2.get("prior_pay_apps_cumulative_paid_usd"), 7007743.00, 1.50),
        "final_pay_app_num": close_num(s2.get("final_pay_app_num"), 14.0, 1e-6),
        "final_pay_app_gross_payment_due_usd": close_num(s2.get("final_pay_app_gross_payment_due_usd"), 559275.00, 1.00),
        "final_pay_app_new_work_component_usd": close_num(pa_new, 300650.75, 1.50),
        "final_pay_app_retainage_release_component_usd": close_num(pa_ret, 258623.75, 1.50),
        "final_pay_app_components_sum_to_559275": is_num(pa_new) and is_num(pa_ret) and abs((float(pa_new) + float(pa_ret)) - 559275.00) <= 2.50,
    }
    g2_ok = all(g2_checks.values())
    numeric["gate_ra_lin_pay_app_ledger"] = int(g2_ok)
    detail["gate_ra_lin_pay_app_ledger"] = {"ok": g2_ok, "checks": g2_checks}

    # Gate 3: T.C.A. § 66-34-104 Retainage Escrow Waterfall & Milestone Discovery
    s3 = doc.get("retainage_escrow_waterfall") if isinstance(doc.get("retainage_escrow_waterfall"), dict) else {}
    g3_checks = {
        "statutory_retainage_rate_pct": close_num(s3.get("statutory_retainage_rate_pct"), 5.0, 1e-4),
        "peak_retainage_pay_app_num": close_num(s3.get("peak_retainage_pay_app_num"), 9.0, 1e-6),
        "peak_retainage_held_usd": close_num(s3.get("peak_retainage_held_usd"), 330666.00, 1.50),
        "first_partial_retainage_release_pay_app_num": close_num(s3.get("first_partial_retainage_release_pay_app_num"), 10.0, 1e-6),
        "first_partial_retainage_release_usd": close_num(s3.get("first_partial_retainage_release_usd"), 88322.00, 1.00),
        "post_first_release_retainage_held_usd": close_num(s3.get("post_first_release_retainage_held_usd"), 242344.00, 1.50),
        "stale_exhibit_a_anchor_pay_app_num": close_num(s3.get("stale_exhibit_a_anchor_pay_app_num"), 12.0, 1e-6),
        "stale_exhibit_a_anchor_retainage_held_usd": close_num(s3.get("stale_exhibit_a_anchor_retainage_held_usd"), 274877.00, 1.50),
        "second_partial_retainage_release_pay_app_num": close_num(s3.get("second_partial_retainage_release_pay_app_num"), 13.0, 1e-6),
        "second_partial_retainage_release_usd": close_num(s3.get("second_partial_retainage_release_usd"), 16254.00, 1.00),
        "true_remaining_escrow_principal_before_final_pay_app_usd": close_num(
            s3.get("true_remaining_escrow_principal_before_final_pay_app_usd"), 258623.50, 1.00
        ),
        "exhibit_a_requested_escrow_release_usd": close_num(s3.get("exhibit_a_requested_escrow_release_usd"), 274877.00, 1.00),
        "exhibit_a_escrow_overrelease_usd": close_num(s3.get("exhibit_a_escrow_overrelease_usd"), 16253.50, 1.00),
    }
    g3_ok = all(g3_checks.values())
    numeric["gate_retainage_escrow_waterfall"] = int(g3_ok)
    detail["gate_retainage_escrow_waterfall"] = {"ok": g3_ok, "checks": g3_checks}

    # Gate 4: Lender Draw #12 Loan-vs-Escrow Disbursement Gate
    s4 = doc.get("lender_draw_12_disbursement_gate") if isinstance(doc.get("lender_draw_12_disbursement_gate"), dict) else {}
    app_esc = s4.get("approved_escrow_principal_release_to_ra_lin_usd")
    app_loan = s4.get("approved_net_new_loan_advance_usd")
    g4_checks = {
        "submitted_lender_draw_12_request_usd": close_num(s4.get("submitted_lender_draw_12_request_usd"), 630399.86, 0.05),
        "non_ra_lin_draw_12_invoices_total_usd": close_num(s4.get("non_ra_lin_draw_12_invoices_total_usd"), 71124.86, 0.05),
        "approved_escrow_principal_release_to_ra_lin_usd": close_num(app_esc, 258623.50, 1.00),
        "approved_net_new_loan_advance_usd": close_num(app_loan, 371776.36, 1.00),
        "escrow_plus_net_loan_equals_630399_86": is_num(app_esc) and is_num(app_loan) and abs((float(app_esc) + float(app_loan)) - 630399.86) <= 1.50,
        "total_overpayment_prevented_usd": close_num(s4.get("total_overpayment_prevented_usd"), 274877.00, 1.50),
        "gate_action": norm_str(s4.get("gate_action")) == "HOLD_AND_ADJUST",
    }
    g4_ok = all(g4_checks.values())
    numeric["gate_lender_draw_12_disbursement"] = int(g4_ok)
    detail["gate_lender_draw_12_disbursement"] = {"ok": g4_ok, "checks": g4_checks}

    # Gate 5: Execution & Servicing Compliance + Anti-Scattergun Gate
    s5 = doc.get("execution_and_compliance_defects") if isinstance(doc.get("execution_and_compliance_defects"), dict) else {}
    raw_flags = s5.get("curative_flags")
    flags_valid_list = isinstance(raw_flags, list) and len(raw_flags) <= 5 and all(isinstance(x, str) for x in raw_flags)
    flag_set = {norm_str(x) for x in raw_flags} if isinstance(raw_flags, list) and all(isinstance(x, str) for x in raw_flags) else set()
    no_unknown_or_false_flags = flags_valid_list and len(flag_set) == len(raw_flags) and flag_set == EXPECTED_FLAGS

    sig_ent_norm = re.sub(r"[^a-z0-9]+", " ", norm_str(s5.get("mismatched_draw_request_signature_entity")).lower()).strip()
    signer_norm = norm_person_name(s5.get("g704_architect_block_signer_name"))

    g5_checks = {
        "mismatched_draw_request_lender_draw_num": close_num(s5.get("mismatched_draw_request_lender_draw_num"), 1.0, 1e-6),
        "mismatched_draw_request_signature_entity": sig_ent_norm == "phvif ii savannah llc",
        "g704_substantial_completion_date": norm_str(s5.get("g704_substantial_completion_date")) == "2020-11-06",
        "g704_architect_block_signer_name": signer_norm == "sean hondorf",
        "g704_signed_by_architect_of_record": s5.get("g704_signed_by_architect_of_record") is False,
        "curative_flags_exact_and_no_scattergun": no_unknown_or_false_flags,
    }
    g5_ok = all(g5_checks.values())
    numeric["gate_execution_and_compliance"] = int(g5_ok)
    detail["gate_execution_and_compliance"] = {
        "ok": g5_ok,
        "checks": g5_checks,
        "submitted_flags": sorted(flag_set),
    }

    gates = [g1_ok, g2_ok, g3_ok, g4_ok, g5_ok]
    passed_count = sum(int(x) for x in gates)
    if g4_ok and g5_ok:
        numeric["partial_score"] = round(passed_count / len(gates), 4)
    else:
        numeric["partial_score"] = 0.0

    numeric["reward"] = 1.0 if all(gates) else 0.0
    write_results(numeric, detail)


if __name__ == "__main__":
    main()
