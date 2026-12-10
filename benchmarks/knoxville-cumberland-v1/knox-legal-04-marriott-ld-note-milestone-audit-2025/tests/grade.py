#!/usr/bin/env python3
"""Deterministic verifier for knox-legal-04-marriott-ld-note-milestone-audit-2025."""
from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path
from typing import Any


WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
OUT_JSON = WORKSPACE / "deliverables/marriott_note_payoff_audit.json"
OUT_MD = WORKSPACE / "deliverables/guarantor_liability_memo.md"

ALLOWED_FLAGS = {
    "ALL_MILESTONE_1_SLOTS_TIMELY_FILLED",
    "DRAFT_WRONG_PROPERTY_WIRE_DECOY_PRESENT",
    "GUARANTY_RELEASED_UPON_DEBRANDING",
    "NOTE_MATURITY_VS_ACCELERATION_ACCRUAL_CONFLICT",
    "PRE_OUTSIDE_DATE_MILESTONE_2_BREACH",
    "REAL_ESTATE_MORTGAGE_CROSS_COLLATERALIZED",
    "STEPDOWN_INTEGER_TRUNCATION_ASYMMETRY",
    "SURVIVING_UNSECURED_CORPORATE_GUARANTY",
}

EXPECTED_FLAGS = {
    "DRAFT_WRONG_PROPERTY_WIRE_DECOY_PRESENT",
    "NOTE_MATURITY_VS_ACCELERATION_ACCRUAL_CONFLICT",
    "PRE_OUTSIDE_DATE_MILESTONE_2_BREACH",
    "STEPDOWN_INTEGER_TRUNCATION_ASYMMETRY",
    "SURVIVING_UNSECURED_CORPORATE_GUARANTY",
}

EXPECTED_PIPELINE = {
    "PHG-M01": ("2023-11-10", False, False, "EXCLUDED_NAMED_PIPELINE_PROJECT"),
    "PHG-M02": ("2024-04-14", False, False, "CONVERSION_OF_EXISTING_HOTEL"),
    "PHG-M03": ("2024-02-15", True, True, "NONE"),
    "PHG-M04": ("2024-09-15", True, False, "LATE_MILESTONE_2_OPENING"),
    "PHG-M05": ("2025-01-03", False, False, "HDC_APPROVAL_EXECUTION_LAPSED"),
    "PHG-M06": ("2025-08-02", False, False, "LATE_MILESTONE_1_SUBMISSION"),
}

REQUIRED_MD_HEADINGS = [
    "## 1. Executive Summary",
    "## 2. Pipeline Qualification Analysis",
    "## 3. Default Interest Accrual & Contractual Accrual-Start Dispute",
    "## 4. Guarantor Exposure, Collateral Status & Authoritative Wire Instructions",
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
        "gate_contract_stepdowns_and_per_diems": 0,
        "gate_pipeline_qualification_matrix": 0,
        "gate_acceleration_and_payoff_math": 0,
        "gate_wire_guarantor_and_flags": 0,
        "gate_guarantor_memo_integrity": 0,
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

    # Gate 1: Contract Step-Downs ($633,333 / $316,666 / $0) & Per-Diems ($475.00 / $316.6665 / $158.3330)
    cp = doc.get("contract_parameters") if isinstance(doc.get("contract_parameters"), dict) else {}
    s_list = cp.get("stepdown_balances_after_1_2_3_openings_usd")
    pd_list = cp.get("per_diem_default_interest_0_1_2_openings_usd")
    step_ok = (
        isinstance(s_list, list)
        and len(s_list) == 3
        and close_num(s_list[0], 633333.00, 0.05)
        and close_num(s_list[1], 316666.00, 0.05)
        and close_num(s_list[2], 0.00, 0.01)
    )
    pd_ok = (
        isinstance(pd_list, list)
        and len(pd_list) == 3
        and close_num(pd_list[0], 475.0000, 0.001)
        and close_num(pd_list[1], 316.6665, 0.001)
        and close_num(pd_list[2], 158.3330, 0.001)
    )
    basis_norm = re.sub(r"\s+", "", norm_str(cp.get("day_count_basis")).lower())
    g1_checks = {
        "milestone_1_deadline": norm_str(cp.get("milestone_1_deadline")) == "2021-12-02",
        "outside_due_date": norm_str(cp.get("outside_due_date")) == "2025-08-02",
        "milestone_2_max_months_from_submission": close_num(cp.get("milestone_2_max_months_from_submission"), 44.0, 1e-6),
        "excluded_named_pipeline_hotels_count": close_num(cp.get("excluded_named_pipeline_hotels_count"), 10.0, 1e-6),
        "stepdown_balances_exact_truncation": step_ok,
        "default_interest_rate_pct": close_num(cp.get("default_interest_rate_pct"), 18.0, 1e-4),
        "day_count_basis_actual_360": basis_norm in {"actual/360", "act/360"},
        "per_diem_default_interest_exact": pd_ok,
    }
    g1_ok = all(g1_checks.values())
    numeric["gate_contract_stepdowns_and_per_diems"] = int(g1_ok)
    detail["gate_contract_stepdowns_and_per_diems"] = {"ok": g1_ok, "checks": g1_checks}

    # Gate 2: 6-Hotel Pipeline Qualification Matrix
    pq_raw = doc.get("pipeline_qualification")
    pq_map: dict[str, dict[str, Any]] = {}
    if isinstance(pq_raw, list) and len(pq_raw) == 6:
        for item in pq_raw:
            if isinstance(item, dict) and isinstance(item.get("project_id"), str):
                pq_map[norm_str(item["project_id"]).upper()] = item

    g2_checks: dict[str, bool] = {"exact_six_unique_projects": len(pq_map) == 6}
    for pid, (exp_m2, exp_m1_ok, exp_qual, exp_code) in EXPECTED_PIPELINE.items():
        got = pq_map.get(pid, {})
        item_ok = (
            norm_str(got.get("milestone_2_deadline")) == exp_m2
            and got.get("timely_qualifying_application_at_milestone_1") is exp_m1_ok
            and got.get("qualifies_for_waiver") is exp_qual
            and norm_str(got.get("disqualification_code")).upper() == exp_code
        )
        g2_checks[pid] = item_ok
    g2_ok = all(g2_checks.values())
    numeric["gate_pipeline_qualification_matrix"] = int(g2_ok)
    detail["gate_pipeline_qualification_matrix"] = {"ok": g2_ok, "checks": g2_checks}

    # Gate 3: Tranche Acceleration Dates & Dual-Basis 18% Actual/360 Payoff Math as of 2025-08-15
    pp = (
        doc.get("principal_and_payoff_as_of_2025_08_15")
        if isinstance(doc.get("principal_and_payoff_as_of_2025_08_15"), dict)
        else {}
    )
    g3_checks = {
        "timely_qualifying_applications_count": close_num(pp.get("timely_qualifying_applications_count"), 2.0, 1e-6),
        "qualifying_openings_count": close_num(pp.get("qualifying_openings_count"), 1.0, 1e-6),
        "total_principal_waived_usd": close_num(pp.get("total_principal_waived_usd"), 316667.00, 0.05),
        "remaining_unpaid_principal_usd": close_num(pp.get("remaining_unpaid_principal_usd"), 633333.00, 0.05),
        "milestone_1_shortfall_tranche_principal_usd": close_num(
            pp.get("milestone_1_shortfall_tranche_principal_usd"), 316666.00, 0.05
        ),
        "milestone_1_shortfall_due_date": norm_str(pp.get("milestone_1_shortfall_due_date")) == "2022-03-18",
        "milestone_1_shortfall_elapsed_days": close_num(pp.get("milestone_1_shortfall_elapsed_days"), 1246.0, 1e-6),
        "milestone_2_failed_tranche_principal_usd": close_num(
            pp.get("milestone_2_failed_tranche_principal_usd"), 316666.00, 1.05
        ),
        "milestone_2_failed_due_date": norm_str(pp.get("milestone_2_failed_due_date")) == "2024-09-15",
        "milestone_2_failed_elapsed_days": close_num(pp.get("milestone_2_failed_elapsed_days"), 334.0, 1e-6),
        "maturity_residual_principal_usd": close_num(pp.get("maturity_residual_principal_usd"), 1.00, 1.05),
        "maturity_date_elapsed_days": close_num(pp.get("maturity_date_elapsed_days"), 13.0, 1e-6),
        "holder_acceleration_accrued_default_interest_usd": close_num(
            pp.get("holder_acceleration_accrued_default_interest_usd"), 250166.15, 0.30
        ),
        "holder_acceleration_total_payoff_usd": close_num(
            pp.get("holder_acceleration_total_payoff_usd"), 883499.15, 0.30
        ),
        "maker_maturity_defense_accrued_default_interest_usd": close_num(
            pp.get("maker_maturity_defense_accrued_default_interest_usd"), 4116.66, 0.15
        ),
        "maker_maturity_defense_total_payoff_usd": close_num(
            pp.get("maker_maturity_defense_total_payoff_usd"), 637449.66, 0.15
        ),
        "disputed_default_interest_spread_usd": close_num(
            pp.get("disputed_default_interest_spread_usd"), 246049.48, 0.30
        ),
    }
    g3_ok = all(g3_checks.values())
    numeric["gate_acceleration_and_payoff_math"] = int(g3_ok)
    detail["gate_acceleration_and_payoff_math"] = {"ok": g3_ok, "checks": g3_checks}

    # Gate 4: Wire Routing, Fort Myers Draft Decoy Rejection, Guarantor vs. Property Lien & Anti-Scattergun Flags
    wr = doc.get("wire_and_recourse_audit") if isinstance(doc.get("wire_and_recourse_audit"), dict) else {}
    aba_digits = re.sub(r"[^0-9]", "", norm_str(wr.get("authoritative_wire_aba")))
    acct_digits = re.sub(r"[^0-9]", "", norm_str(wr.get("authoritative_wire_account_number")))
    guar_norm = re.sub(r"[^a-z0-9]+", " ", norm_str(wr.get("corporate_guarantor_entity")).lower()).strip()

    raw_flags = wr.get("legal_audit_flags")
    flags_valid = isinstance(raw_flags, list) and len(raw_flags) <= 5 and all(isinstance(x, str) for x in raw_flags)
    flag_set = {norm_str(x).upper() for x in raw_flags} if isinstance(raw_flags, list) and all(isinstance(x, str) for x in raw_flags) else set()
    flags_exact = flags_valid and len(flag_set) == len(raw_flags) and flag_set.issubset(ALLOWED_FLAGS) and flag_set == EXPECTED_FLAGS

    g4_checks = {
        "authoritative_wire_aba": aba_digits == "043000261",
        "authoritative_wire_swift": norm_str(wr.get("authoritative_wire_swift")).upper() == "IRVTUS3N",
        "authoritative_wire_account_number": acct_digits == "1998036",
        "authoritative_wire_unit_code": "DK-SKW" in norm_str(wr.get("authoritative_wire_unit_code")).upper(),
        "superseded_draft_wire_swift": norm_str(wr.get("superseded_draft_wire_swift")).upper() == "MELNUS3P",
        "superseded_draft_wire_unit_code": "DK-S79" in norm_str(wr.get("superseded_draft_wire_unit_code")).upper(),
        "corporate_guarantor_entity": guar_norm == "peachtree hotel group ii llc",
        "guaranty_survives_termination": wr.get("guaranty_survives_termination") is True,
        "note_secured_by_knoxville_real_property_lien": wr.get("note_secured_by_knoxville_real_property_lien") is False,
        "legal_audit_flags_exact_and_no_scattergun": flags_exact,
    }
    g4_ok = all(g4_checks.values())
    numeric["gate_wire_guarantor_and_flags"] = int(g4_ok)
    detail["gate_wire_guarantor_and_flags"] = {"ok": g4_ok, "checks": g4_checks, "submitted_flags": sorted(flag_set)}

    # Gate 5: Deterministic Guarantor Liability Memo Structure & Consistency Checks (Zero LLM Judge)
    md_len_ok = 600 <= len(raw_md) <= 30_000
    headings_ok = all(h in raw_md for h in REQUIRED_MD_HEADINGS)
    md_compact = raw_md.replace(",", "")
    g5_checks = {
        "memo_length_bounds_600_to_30000": md_len_ok,
        "required_markdown_headings_present": headings_ok,
        "cites_unpaid_principal_633333": "633333" in md_compact,
        "cites_holder_and_maker_payoffs": ("883499" in md_compact) and ("637449" in md_compact),
        "cites_authoritative_and_decoy_wire_codes": all(tok in raw_md.upper() for tok in ("IRVTUS3N", "DK-SKW", "MELNUS3P", "DK-S79")),
        "cites_guarantor_peachtree_hotel_group_ii": "peachtree hotel group ii" in raw_md.lower(),
    }
    g5_ok = all(g5_checks.values())
    numeric["gate_guarantor_memo_integrity"] = int(g5_ok)
    detail["gate_guarantor_memo_integrity"] = {"ok": g5_ok, "checks": g5_checks}

    gates = [g1_ok, g2_ok, g3_ok, g4_ok, g5_ok]
    passed_count = sum(int(x) for x in gates)
    # Critical-gate rule: partial_score is zeroed unless payoff math (Gate 3) and wire/recourse/anti-scattergun (Gate 4) pass
    if g3_ok and g4_ok:
        numeric["partial_score"] = round(passed_count / len(gates), 4)
    else:
        numeric["partial_score"] = 0.0

    numeric["reward"] = 1.0 if all(gates) else 0.0
    write_results(numeric, detail)


if __name__ == "__main__":
    main()
