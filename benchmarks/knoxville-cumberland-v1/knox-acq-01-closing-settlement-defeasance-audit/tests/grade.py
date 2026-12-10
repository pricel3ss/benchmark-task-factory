#!/usr/bin/env python3
"""Deterministic verifier for knox-acq-01-closing-settlement-defeasance-audit.

Enforces:
1. Strict JSON schema & finite numeric parsing (rejects NaN/Inf/booleans/strings).
2. Coherent whole-set variant evaluation via tests/variants.json (never mix-and-match).
3. 100% Critical Gate on core closing wire & Seller net proceeds figures: if any critical
   headline wire/proceeds figure fails, overall reward = 0.0.
4. Companion-gated discrepancy flags (keyword/source match + exact disputed dollar amount)
   with anti-spam cap (max_flags = 10; >10 flags zeroes the entire flag component).
5. Numeric-only /logs/verifier/reward.json (int/float values only) + full diagnostics in
   /logs/verifier/reward_detail.json.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any

# Canonical expected numeric fields: (json_dot_path, expected_value, abs_tol, weight, is_critical)
NUMERIC_SPECS: list[tuple[str, float, float, float, bool]] = [
    # 1. Morning Draft Baseline (weight sum = 0.12)
    ("morning_draft_baseline.purchase_price", 15100000.00, 0.02, 0.015, False),
    ("morning_draft_baseline.earnest_money_deposit", 250000.00, 0.02, 0.015, False),
    ("morning_draft_baseline.draft_buyer_staged_equity_wire", 8082047.00, 0.02, 0.02, False),
    (
        "morning_draft_baseline.draft_acquisition_advance_misplaced_in_buyer_charge",
        8848087.66,
        0.02,
        0.025,
        False,
    ),
    (
        "morning_draft_baseline.draft_false_additional_cash_from_buyer",
        17696175.32,
        0.02,
        0.025,
        False,
    ),
    ("morning_draft_baseline.draft_seller_net_cash_proceeds", 5217425.80, 0.02, 0.02, False),
    # 2. Senior Loan Funding Reconciliation (weight sum = 0.20)
    ("senior_loan_funding_reconciliation.total_loan_commitment", 19440000.00, 0.02, 0.015, False),
    ("senior_loan_funding_reconciliation.sbt_note_principal", 14440000.00, 0.02, 0.02, False),
    ("senior_loan_funding_reconciliation.acb_note_principal", 5000000.00, 0.02, 0.02, False),
    ("senior_loan_funding_reconciliation.sbt_pro_rata_share_pct", 74.279835, 0.001, 0.02, False),
    ("senior_loan_funding_reconciliation.acb_pro_rata_share_pct", 25.720165, 0.001, 0.02, False),
    (
        "senior_loan_funding_reconciliation.undistributed_pip_loan_proceeds",
        10406523.40,
        0.02,
        0.02,
        False,
    ),
    (
        "senior_loan_funding_reconciliation.gross_closing_disbursement",
        9033476.60,
        0.02,
        0.02,
        False,
    ),
    ("senior_loan_funding_reconciliation.origination_fee_total", 126360.00, 0.02, 0.015, False),
    (
        "senior_loan_funding_reconciliation.total_lender_closing_deductions",
        154660.00,
        0.02,
        0.02,
        False,
    ),
    (
        "senior_loan_funding_reconciliation.net_acquisition_advance_wire_to_title",
        8878816.60,
        0.02,
        0.03,
        True,
    ),
    # 3. CMBS Defeasance & August Interest Audit (weight sum = 0.28)
    ("cmbs_defeasance_and_interest_audit.cmbs_original_principal", 10300000.00, 0.02, 0.01, False),
    ("cmbs_defeasance_and_interest_audit.cmbs_note_rate_pct", 4.54, 0.001, 0.01, False),
    ("cmbs_defeasance_and_interest_audit.cmbs_monthly_pi_payment", 52433.67, 0.02, 0.01, False),
    ("cmbs_defeasance_and_interest_audit.cmbs_payment_day_of_month", 5.0, 0.0, 0.01, False),
    (
        "cmbs_defeasance_and_interest_audit.cmbs_august_2018_payment_date_principal_balance",
        9682763.06,
        0.05,
        0.025,
        True,
    ),
    ("cmbs_defeasance_and_interest_audit.defeasance_cusip_count", 51.0, 0.0, 0.015, False),
    (
        "cmbs_defeasance_and_interest_audit.defeasance_securities_principal",
        10529964.36,
        0.02,
        0.015,
        False,
    ),
    (
        "cmbs_defeasance_and_interest_audit.defeasance_securities_accrued_interest",
        72728.85,
        0.02,
        0.015,
        False,
    ),
    (
        "cmbs_defeasance_and_interest_audit.defeasance_securities_total_cost",
        10602693.21,
        0.02,
        0.015,
        False,
    ),
    ("cmbs_defeasance_and_interest_audit.defeasance_cash_deposit", 49.09, 0.02, 0.01, False),
    (
        "cmbs_defeasance_and_interest_audit.defeasance_portfolio_total_cost",
        10602742.30,
        0.02,
        0.015,
        False,
    ),
    (
        "cmbs_defeasance_and_interest_audit.third_party_defeasance_fees_ex_cash_deposit",
        51000.00,
        0.02,
        0.015,
        False,
    ),
    (
        "cmbs_defeasance_and_interest_audit.draft_defeasance_fees_reimbursement",
        51049.09,
        0.02,
        0.01,
        False,
    ),
    (
        "cmbs_defeasance_and_interest_audit.cash_deposit_double_count_amount",
        49.09,
        0.02,
        0.02,
        False,
    ),
    (
        "cmbs_defeasance_and_interest_audit.draft_defeasance_premium_reimbursement",
        919979.24,
        0.02,
        0.01,
        False,
    ),
    (
        "cmbs_defeasance_and_interest_audit.title_calendar_preclosing_seller_days",
        9.0,
        0.0,
        0.01,
        False,
    ),
    (
        "cmbs_defeasance_and_interest_audit.title_calendar_preclosing_seller_interest",
        10989.93,
        0.02,
        0.015,
        False,
    ),
    (
        "cmbs_defeasance_and_interest_audit.closing_defeasance_premium_after_calendar_offset",
        908989.31,
        0.02,
        0.02,
        True,
    ),
    (
        "cmbs_defeasance_and_interest_audit.note_interest_period_preclosing_seller_days",
        5.0,
        0.0,
        0.01,
        False,
    ),
    (
        "cmbs_defeasance_and_interest_audit.note_interest_period_preclosing_seller_accrual",
        6105.52,
        0.05,
        0.02,
        False,
    ),
    # 4. Line-Item Adjustments (weight sum = 0.12)
    (
        "line_item_adjustments.hotel_operating_prorations_credit_to_buyer",
        271.06,
        0.02,
        0.02,
        False,
    ),
    (
        "line_item_adjustments.glankler_brown_buyer_defeasance_opinion_fee",
        2500.00,
        0.02,
        0.02,
        False,
    ),
    ("line_item_adjustments.glankler_brown_seller_legal_fee", 17196.72, 0.02, 0.02, False),
    (
        "line_item_adjustments.baker_mckenzie_marriott_relicensing_fee_buyer",
        28500.00,
        0.02,
        0.02,
        False,
    ),
    ("line_item_adjustments.escrow_holdback_seller_charge", 375000.00, 0.02, 0.03, True),
    ("line_item_adjustments.wells_fargo_cash_payoff_adjusted_amount", 0.00, 0.01, 0.01, False),
    # 5. Reconciled Closing Settlement (weight sum = 0.16)
    (
        "reconciled_closing_settlement.buyer_total_charges_before_surplus_sweep",
        17346741.13,
        0.05,
        0.02,
        False,
    ),
    (
        "reconciled_closing_settlement.buyer_non_equity_credits_total",
        9275684.06,
        0.05,
        0.02,
        False,
    ),
    (
        "reconciled_closing_settlement.buyer_net_equity_required_at_closing",
        8071057.07,
        0.05,
        0.03,
        True,
    ),
    ("reconciled_closing_settlement.buyer_staged_equity_wire", 8082047.00, 0.02, 0.01, False),
    (
        "reconciled_closing_settlement.buyer_equity_surplus_available_for_working_capital",
        10989.93,
        0.05,
        0.02,
        False,
    ),
    (
        "reconciled_closing_settlement.seller_adjusted_total_credits",
        16086902.69,
        0.05,
        0.015,
        False,
    ),
    (
        "reconciled_closing_settlement.seller_adjusted_total_charges",
        11261941.67,
        0.05,
        0.015,
        False,
    ),
    (
        "reconciled_closing_settlement.seller_adjusted_net_cash_proceeds",
        4824961.02,
        0.05,
        0.03,
        True,
    ),
]

# 6. Companion-Gated Discrepancy Flags (weight sum = 0.12; 4 flags x 0.03; max_flags = 10)
MAX_FLAGS_ALLOWED = 10
FLAG_SPECS: list[dict[str, Any]] = [
    {
        "id": "wrong_property_charlottesville",
        "weight": 0.03,
        "keywords_any": ["eckert", "charlottesville", "1418494"],
        "expected_amounts": [5150.99],
        "tol": 0.02,
    },
    {
        "id": "duplicate_softnet_reimbursement",
        "weight": 0.03,
        "keywords_any": ["softnet", "intelligence report"],
        "expected_amounts": [179.00],
        "tol": 0.02,
    },
    {
        "id": "cash_deposit_double_counted",
        "weight": 0.03,
        "keywords_any": ["cash deposit", "49.09", "corporate trust"],
        "expected_amounts": [49.09],
        "tol": 0.02,
    },
    {
        "id": "column_or_interest_period_anomaly",
        "weight": 0.03,
        "keywords_any": [
            "acquisition advance",
            "buyer charge",
            "17,696,175",
            "8,848,087",
            "interest period",
            "aug 5",
            "august 5",
            "5th",
        ],
        "expected_amounts": [8848087.66, 17696175.32, 6105.52, 4884.41, 4884.42],
        "tol": 0.05,
    },
]


def _get_dot(data: dict[str, Any], dot_path: str) -> Any:
    cur: Any = data
    for part in dot_path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def _as_finite_float(val: Any) -> float | None:
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, (int, float)):
        f = float(val)
        return f if math.isfinite(f) else None
    return None


def _evaluate_variant(
    payload: dict[str, Any], variant: dict[str, Any]
) -> dict[str, Any]:
    overrides: dict[str, float] = variant.get("overrides", {})
    alt_map: dict[str, list[float]] = variant.get("optional_alternate_values", {})

    item_results: dict[str, dict[str, Any]] = {}
    numeric_earned = 0.0
    numeric_total = 0.0
    critical_total = 0
    critical_passed = 0

    for dot_path, base_exp, tol, weight, is_crit in NUMERIC_SPECS:
        numeric_total += weight
        if is_crit:
            critical_total += 1
        exp_val = float(overrides.get(dot_path, base_exp))
        allowed_vals = [exp_val] + [float(x) for x in alt_map.get(dot_path, [])]

        actual_raw = _get_dot(payload, dot_path)
        actual_num = _as_finite_float(actual_raw)
        passed = False
        if actual_num is not None:
            for cand in allowed_vals:
                if abs(actual_num - cand) <= tol:
                    passed = True
                    break

        if passed:
            numeric_earned += weight
            if is_crit:
                critical_passed += 1

        item_results[dot_path] = {
            "expected": exp_val,
            "actual": actual_num,
            "tol": tol,
            "weight": weight,
            "critical": is_crit,
            "passed": passed,
        }

    # Evaluate companion-gated flags
    raw_flags = payload.get("invoice_and_statement_discrepancy_flags")
    flag_spam_tripped = False
    flag_earned = 0.0
    flag_total = sum(float(f["weight"]) for f in FLAG_SPECS)
    flag_results: dict[str, Any] = {}

    if isinstance(raw_flags, list):
        if len(raw_flags) > MAX_FLAGS_ALLOWED:
            flag_spam_tripped = True
            for spec in FLAG_SPECS:
                flag_results[spec["id"]] = {
                    "passed": False,
                    "reason": f"flag_count_exceeded ({len(raw_flags)} > {MAX_FLAGS_ALLOWED})",
                }
        else:
            for spec in FLAG_SPECS:
                matched = False
                for entry in raw_flags:
                    if not isinstance(entry, dict):
                        continue
                    amt = _as_finite_float(entry.get("disputed_or_erroneous_amount"))
                    if amt is None:
                        continue
                    amt_ok = any(
                        abs(amt - float(exp_a)) <= float(spec["tol"])
                        for exp_a in spec["expected_amounts"]
                    )
                    if not amt_ok:
                        continue
                    blob = " ".join(
                        str(entry.get(k, "") or "")
                        for k in ("flag_id", "vendor_or_party", "source_file", "explanation")
                    ).lower()
                    kw_ok = any(kw in blob for kw in spec["keywords_any"])
                    if kw_ok:
                        matched = True
                        break
                if matched:
                    flag_earned += float(spec["weight"])
                flag_results[spec["id"]] = {"passed": matched, "weight": spec["weight"]}
    else:
        for spec in FLAG_SPECS:
            flag_results[spec["id"]] = {"passed": False, "reason": "flags_not_list"}

    total_weight = numeric_total + flag_total
    raw_score = (numeric_earned + flag_earned) / total_weight if total_weight > 0 else 0.0
    critical_ok = critical_passed == critical_total
    final_reward = round(raw_score, 6) if critical_ok else 0.0
    if abs(final_reward - 1.0) < 1e-6:
        final_reward = 1.0

    return {
        "variant_id": variant["variant_id"],
        "final_reward": final_reward,
        "raw_partial_score": round(raw_score, 6),
        "critical_gate_passed": critical_ok,
        "critical_passed": critical_passed,
        "critical_total": critical_total,
        "numeric_earned": round(numeric_earned, 6),
        "numeric_total": round(numeric_total, 6),
        "flag_earned": round(flag_earned, 6),
        "flag_total": round(flag_total, 6),
        "flag_spam_tripped": flag_spam_tripped,
        "items": item_results,
        "flags": flag_results,
    }


def _write_outputs(
    log_dir: Path, reward_payload: dict[str, float | int], detail_payload: dict[str, Any]
) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    # Enforce strictly numeric (int/float, non-bool) values in reward.json
    clean_reward: dict[str, float | int] = {}
    for k, v in reward_payload.items():
        if isinstance(v, bool):
            clean_reward[k] = int(v)
        elif isinstance(v, int):
            clean_reward[k] = int(v)
        else:
            clean_reward[k] = float(v)

    (log_dir / "reward.json").write_text(
        json.dumps(clean_reward, indent=2) + "\n", encoding="utf-8"
    )
    (log_dir / "reward.txt").write_text(f"{clean_reward['reward']}\n", encoding="utf-8")
    (log_dir / "reward_detail.json").write_text(
        json.dumps(detail_payload, indent=2) + "\n", encoding="utf-8"
    )


def main() -> int:
    workspace = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
    tests_dir = Path(os.environ.get("TESTS_DIR", str(Path(__file__).resolve().parent)))
    log_dir = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))

    artifact = workspace / "output/closing_settlement_audit.json"
    if not artifact.is_file():
        _write_outputs(
            log_dir,
            {
                "reward": 0.0,
                "partial_score": 0.0,
                "critical_gate_passed": 0,
                "missing_deliverable": 1,
            },
            {"error": f"Deliverable not found at {artifact}"},
        )
        return 0

    try:
        payload = json.loads(artifact.read_text(encoding="utf-8"))
    except Exception as exc:
        _write_outputs(
            log_dir,
            {
                "reward": 0.0,
                "partial_score": 0.0,
                "critical_gate_passed": 0,
                "invalid_json": 1,
            },
            {"error": f"Invalid JSON: {exc}"},
        )
        return 0

    if not isinstance(payload, dict):
        _write_outputs(
            log_dir,
            {
                "reward": 0.0,
                "partial_score": 0.0,
                "critical_gate_passed": 0,
                "invalid_json": 1,
            },
            {"error": "Top-level JSON value must be an object"},
        )
        return 0

    variants_file = tests_dir / "variants.json"
    variants_doc = json.loads(variants_file.read_text(encoding="utf-8"))
    variants = variants_doc.get("variants", [])

    evals = [_evaluate_variant(payload, v) for v in variants]
    best = max(evals, key=lambda r: (r["final_reward"], r["raw_partial_score"]))

    _write_outputs(
        log_dir,
        {
            "reward": float(best["final_reward"]),
            "partial_score": float(best["raw_partial_score"]),
            "critical_gate_passed": 1 if best["critical_gate_passed"] else 0,
            "critical_passed": int(best["critical_passed"]),
            "critical_total": int(best["critical_total"]),
            "numeric_score": float(best["numeric_earned"]),
            "flag_score": float(best["flag_earned"]),
            "flag_spam_tripped": 1 if best["flag_spam_tripped"] else 0,
        },
        {
            "selected_variant": best["variant_id"],
            "best_result": best,
            "all_variant_summaries": [
                {
                    "variant_id": e["variant_id"],
                    "final_reward": e["final_reward"],
                    "raw_partial_score": e["raw_partial_score"],
                    "critical_gate_passed": e["critical_gate_passed"],
                }
                for e in evals
            ],
        },
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
