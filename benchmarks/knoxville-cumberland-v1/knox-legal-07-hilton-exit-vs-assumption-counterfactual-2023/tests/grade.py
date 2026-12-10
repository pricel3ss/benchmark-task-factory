#!/usr/bin/env python3
"""Deterministic verifier for knox-legal-07-hilton-exit-vs-assumption-counterfactual-2023."""
from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path
from typing import Any


WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
OUT_JSON = WORKSPACE / "deliverables/brand_exit_vs_assumption_analysis.json"
OUT_MD = WORKSPACE / "deliverables/disposition_friction_memo.md"

ALLOWED_FLAGS = {
    "CONTRACTUAL_LD_BELOW_BROKER_T12_HEURISTIC",
    "CONTRACTUAL_PER_KEY_MINIMUM_LD_TRIGGERED",
    "IMMINENT_RESTRICTED_AREA_EXPIRATION",
    "MARRIOTT_NOTE_PROPERTY_LIEN_PAYOFF_REQUIRED",
    "MARRIOTT_NOTE_UNSECURED_CORPORATE_OBLIGATION",
    "NON_NFIP_PERSONAL_PROPERTY_COLLATERAL_RELEASED",
    "SENIOR_LOAN_PREPAYMENT_PENALTY_APPLICABLE",
    "SENIOR_LOAN_SALE_PREPAYMENT_FEE_WAIVED",
}

EXPECTED_FLAGS = {
    "CONTRACTUAL_LD_BELOW_BROKER_T12_HEURISTIC",
    "IMMINENT_RESTRICTED_AREA_EXPIRATION",
    "MARRIOTT_NOTE_UNSECURED_CORPORATE_OBLIGATION",
    "NON_NFIP_PERSONAL_PROPERTY_COLLATERAL_RELEASED",
    "SENIOR_LOAN_SALE_PREPAYMENT_FEE_WAIVED",
}

REQUIRED_MD_HEADINGS = [
    "## 1. Executive Summary & Optimal Bid Recommendation",
    "## 2. Franchise Termination Liquidated Damages vs. Broker Heuristic Audit",
    "## 3. Restricted Area Exclusivity Cliff & Change of Ownership Transfer Economics",
    "## 4. Senior Loan Prepayment, Mod #4 Collateral State & Marriott Note Lien Analysis",
]


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def close_num(got: Any, expected: float, tol: float) -> bool:
    return is_num(got) and abs(float(got) - expected) <= tol


def norm_str(v: Any) -> str:
    if not isinstance(v, str):
        return ""
    return re.sub(r"\s+", " ", v).strip()


def write_results(numeric: dict[str, float | int], detail: dict[str, Any]) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    clean_numeric: dict[str, float | int] = {}
    for k, v in numeric.items():
        if isinstance(v, bool):
            clean_numeric[k] = int(v)
        elif isinstance(v, int):
            clean_numeric[k] = v
        else:
            f = float(v)
            clean_numeric[k] = f if math.isfinite(f) else 0.0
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
        "gate_revenue_and_hilton_ld_audit": 0,
        "gate_territorial_and_transfer_terms": 0,
        "gate_debt_collateral_and_payoff_audit": 0,
        "gate_competing_bids_and_decision": 0,
        "gate_disposition_memo_integrity": 0,
    }
    detail: dict[str, Any] = {}

    if not OUT_JSON.is_file():
        detail["fatal"] = f"Missing JSON deliverable: {OUT_JSON}"
        write_results(numeric, detail)
        return
    if not OUT_MD.is_file():
        detail["fatal"] = f"Missing Markdown memo deliverable: {OUT_MD}"
        write_results(numeric, detail)
        return

    try:
        raw_json = OUT_JSON.read_text(encoding="utf-8")
        if len(raw_json) > 200_000:
            detail["fatal"] = "JSON deliverable exceeds 200 KB anti-dump limit"
            write_results(numeric, detail)
            return
        doc = json.loads(raw_json)
        raw_md = OUT_MD.read_text(encoding="utf-8")
    except Exception as exc:
        detail["fatal"] = f"Failed reading deliverables: {exc}"
        write_results(numeric, detail)
        return

    if not isinstance(doc, dict):
        detail["fatal"] = "Top-level JSON must be an object"
        write_results(numeric, detail)
        return

    # Gate 1: FY2021-FY2022 Rooms Revenue, Broker 36m T-12 Heuristic vs Contractual Hilton §13.4.1.4 LDs
    # (Tolerances accommodate both 2022 sum(B13:M13) = $5,096,688 and N13 = $5,096,689)
    s1 = doc.get("revenue_and_hilton_ld_audit") if isinstance(doc.get("revenue_and_hilton_ld_audit"), dict) else {}
    g1_checks = {
        "fy2021_gross_rooms_revenue_usd": close_num(s1.get("fy2021_gross_rooms_revenue_usd"), 3138598.00, 1.50),
        "fy2022_gross_rooms_revenue_usd": close_num(s1.get("fy2022_gross_rooms_revenue_usd"), 5096688.00, 1.50),
        "trailing_24m_gross_rooms_revenue_usd": close_num(s1.get("trailing_24m_gross_rooms_revenue_usd"), 8235286.00, 2.00),
        "broker_36m_t12_ramped_combined_ld_usd": close_num(s1.get("broker_36m_t12_ramped_combined_ld_usd"), 1223205.12, 0.50),
        "broker_36m_t12_unramped_combined_ld_usd": close_num(s1.get("broker_36m_t12_unramped_combined_ld_usd"), 1376105.76, 0.50),
        "broker_36m_t12_ramp_spread_usd": close_num(s1.get("broker_36m_t12_ramp_spread_usd"), 152900.64, 0.25),
        "contractual_hilton_ld_multiplier_months": close_num(
            s1.get("contractual_hilton_ld_multiplier_months"), 60.0, 1e-6
        ),
        "contractual_unramped_royalty_rate_pct": close_num(
            s1.get("contractual_unramped_royalty_rate_pct"), 5.0, 1e-4
        ),
        "contractual_avg_monthly_royalty_base_usd": close_num(
            s1.get("contractual_avg_monthly_royalty_base_usd"), 17156.85, 0.05
        ),
        "contractual_hilton_termination_ld_usd": close_num(
            s1.get("contractual_hilton_termination_ld_usd"), 1029410.75, 0.50
        ),
        "broker_unramped_vs_contractual_ld_variance_usd": close_num(
            s1.get("broker_unramped_vs_contractual_ld_variance_usd"), 346695.01, 0.75
        ),
    }
    g1_ok = all(g1_checks.values())
    numeric["gate_revenue_and_hilton_ld_audit"] = int(g1_ok)
    detail["gate_revenue_and_hilton_ld_audit"] = {"ok": g1_ok, "checks": g1_checks}

    # Gate 2: Restricted Area 21-Day Cliff & Change of Ownership / PIP Fees
    s2 = doc.get("territorial_and_transfer_terms") if isinstance(doc.get("territorial_and_transfer_terms"), dict) else {}
    g2_checks = {
        "restricted_area_radius_miles": close_num(s2.get("restricted_area_radius_miles"), 1.0, 1e-4),
        "restricted_area_applies_solely_to_tapestry_brand": s2.get("restricted_area_applies_solely_to_tapestry_brand") is True,
        "restricted_area_expiration_date": norm_str(s2.get("restricted_area_expiration_date")) == "2023-02-05",
        "restricted_area_remaining_days_from_t0": close_num(
            s2.get("restricted_area_remaining_days_from_t0"), 21.0, 1e-6
        ),
        "transferee_change_of_ownership_application_fee_usd": close_num(
            s2.get("transferee_change_of_ownership_application_fee_usd"), 125000.00, 0.50
        ),
        "seller_paid_hilton_pip_preparation_fee_usd": close_num(
            s2.get("seller_paid_hilton_pip_preparation_fee_usd"), 7500.00, 0.50
        ),
    }
    g2_ok = all(g2_checks.values())
    numeric["gate_territorial_and_transfer_terms"] = int(g2_ok)
    detail["gate_territorial_and_transfer_terms"] = {"ok": g2_ok, "checks": g2_checks}

    # Gate 3: Senior Loan §3.5 Prepayment Waiver, Mod #4 Collateral Release & Marriott Note Lien Status
    s3 = doc.get("debt_collateral_and_payoff_audit") if isinstance(doc.get("debt_collateral_and_payoff_audit"), dict) else {}
    g3_checks = {
        "mod4_effective_date": norm_str(s3.get("mod4_effective_date")) == "2023-01-09",
        "mod4_released_non_nfip_personal_property_ffe": s3.get("mod4_released_non_nfip_personal_property_ffe") is True,
        "cadence_prepayment_makewhole_pct": close_num(s3.get("cadence_prepayment_makewhole_pct"), 0.0, 1e-6),
        "cadence_prepayment_makewhole_fee_usd": close_num(s3.get("cadence_prepayment_makewhole_fee_usd"), 0.0, 0.01),
        "senior_loan_accrued_interest_usd": close_num(
            s3.get("senior_loan_accrued_interest_usd"), 14046.15, 0.10
        ),
        "senior_loan_total_payoff_at_closing_usd": close_num(
            s3.get("senior_loan_total_payoff_at_closing_usd"), 20241246.15, 0.15
        ),
        "marriott_note_property_lien_payoff_required_at_sale_usd": close_num(
            s3.get("marriott_note_property_lien_payoff_required_at_sale_usd"), 0.0, 0.01
        ),
    }
    g3_ok = all(g3_checks.values())
    numeric["gate_debt_collateral_and_payoff_audit"] = int(g3_ok)
    detail["gate_debt_collateral_and_payoff_audit"] = {"ok": g3_ok, "checks": g3_checks}

    # Gate 4: Competing Bids Net Seller Proceeds, Optimal Bid Recommendation & Anti-Scattergun Flags
    s4 = (
        doc.get("competing_bids_net_proceeds_and_decision")
        if isinstance(doc.get("competing_bids_net_proceeds_and_decision"), dict)
        else {}
    )
    raw_flags = s4.get("friction_audit_flags")
    flags_valid = isinstance(raw_flags, list) and len(raw_flags) <= 5 and all(isinstance(x, str) for x in raw_flags)
    flag_set = {norm_str(x).upper() for x in raw_flags} if isinstance(raw_flags, list) and all(isinstance(x, str) for x in raw_flags) else set()
    flags_exact = flags_valid and len(flag_set) == len(raw_flags) and flag_set.issubset(ALLOWED_FLAGS) and flag_set == EXPECTED_FLAGS

    g4_checks = {
        "offer_a_net_seller_equity_proceeds_usd": close_num(
            s4.get("offer_a_net_seller_equity_proceeds_usd"), 10889593.10, 1.00
        ),
        "offer_b_net_seller_equity_proceeds_usd": close_num(
            s4.get("offer_b_net_seller_equity_proceeds_usd"), 10729503.85, 0.50
        ),
        "offer_a_minus_offer_b_net_proceeds_spread_usd": close_num(
            s4.get("offer_a_minus_offer_b_net_proceeds_spread_usd"), 160089.25, 1.00
        ),
        "recommended_bid": norm_str(s4.get("recommended_bid")).upper() == "OFFER_A_UNENCUMBERED",
        "friction_audit_flags_exact_and_no_scattergun": flags_exact,
    }
    g4_ok = all(g4_checks.values())
    numeric["gate_competing_bids_and_decision"] = int(g4_ok)
    detail["gate_competing_bids_and_decision"] = {
        "ok": g4_ok,
        "checks": g4_checks,
        "submitted_flags": sorted(flag_set),
    }

    # Gate 5: Deterministic Disposition Friction Memo Integrity (Zero LLM Judge)
    md_len_ok = 600 <= len(raw_md) <= 30_000
    headings_ok = all(h in raw_md for h in REQUIRED_MD_HEADINGS)
    md_up = raw_md.upper().replace(",", "")
    g5_checks = {
        "memo_length_bounds_600_to_30000": md_len_ok,
        "required_markdown_headings_present": headings_ok,
        "recommends_offer_a_unencumbered": "OFFER_A_UNENCUMBERED" in md_up,
        "cites_contractual_and_heuristic_lds": ("1029410" in md_up) and ("1376105" in md_up) and ("1223205" in md_up),
        "cites_restricted_area_expiry_2023_02_05": "2023-02-05" in md_up,
        "cites_net_proceeds_and_spread": ("10889593" in md_up) and ("10729503" in md_up) and ("160089" in md_up),
    }
    g5_ok = all(g5_checks.values())
    numeric["gate_disposition_memo_integrity"] = int(g5_ok)
    detail["gate_disposition_memo_integrity"] = {"ok": g5_ok, "checks": g5_checks}

    gates = [g1_ok, g2_ok, g3_ok, g4_ok, g5_ok]
    passed_count = sum(int(x) for x in gates)
    # Companion-gated decision rule: partial_score is zeroed unless Hilton LD math (Gate 1) and Net Proceeds/Decision/Anti-Scattergun (Gate 4) BOTH pass
    if g1_ok and g4_ok:
        numeric["partial_score"] = round(passed_count / len(gates), 4)
    else:
        numeric["partial_score"] = 0.0

    numeric["reward"] = 1.0 if all(gates) else 0.0
    write_results(numeric, detail)


if __name__ == "__main__":
    main()
