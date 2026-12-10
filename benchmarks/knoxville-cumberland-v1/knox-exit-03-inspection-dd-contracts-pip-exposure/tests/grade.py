#!/usr/bin/env python3
"""Deterministic JSON Verifier for knox-exit-03-inspection-dd-contracts-pip-exposure.

Enforces exact numeric/set/date precision with generous identifier normalization,
math.isfinite/bool guards, all-or-nothing critical_gate, companion-gated closing
recommendation, anti-scattergunning capped flags (<= 6), numeric-only reward.json,
and per-value reward_detail.json.
"""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def close_num(v: Any, exp: float, tol: float) -> bool:
    return is_num(v) and abs(float(v) - float(exp)) <= tol


def norm_ws(v: Any) -> str:
    return " ".join(str(v or "").strip().lower().split())


def norm_vendor_set(v: Any) -> list[str] | None:
    if not isinstance(v, list):
        return None
    out: set[str] = set()
    for x in v:
        s = re.sub(r"[^a-z0-9]+", "", str(x or "").lower())
        if "guesttek" in s or "guest" in s and "tek" in s:
            out.add("guesttek")
        elif "moodmedia" in s or "muzak" in s or s == "mood":
            out.add("moodmedia")
        elif "tritex" in s:
            out.add("tritex")
        elif s:
            out.add(s)
    return sorted(out)


def norm_permit_nums(v: Any) -> list[str] | None:
    if not isinstance(v, list):
        return None
    out: set[str] = set()
    for x in v:
        s = str(x or "")
        # Strip expiration date substrings if agent included "(exp 2025-09-30)"
        s = re.sub(r"20\d{2}[-/]\d{1,2}[-/]\d{1,2}", "", s)
        s = re.sub(r"\d{1,2}[-/]\d{1,2}[-/]20\d{2}", "", s)
        m = re.search(r"(\d{5,8})", s)
        if m:
            d = m.group(1)
            if len(d) == 5:
                d = "0" + d
            out.add(d)
        elif s.strip():
            out.add(norm_ws(s))
    return sorted(out)


def score_flags(flags_raw: Any, cap: int = 6) -> tuple[int, list[str]]:
    if not isinstance(flags_raw, list) or len(flags_raw) > cap:
        return 0, []
    matched: set[str] = set()
    for item in flags_raw:
        if not isinstance(item, dict):
            continue
        blob = f"{item.get('location', '')} {item.get('issue', '')}".lower()
        if len(blob) > 650:
            continue
        if "flag_precured_pip_luggage_racks" not in matched and any(k in blob for k in ("luggage", "1463098", "8,780.11", "8780.11", "pre-cur", "precured")):
            matched.add("flag_precured_pip_luggage_racks")
        elif "flag_expired_elevator_permits" not in matched and any(k in blob for k in ("elevator", "conveyance", "034573", "9-30-2025", "2025-09-30", "09/30/2025")):
            matched.add("flag_expired_elevator_permits")
        elif "flag_superseded_health_permit_decoy" not in matched and "health" in blob and any(k in blob for k in ("2026", "renew", "supersed")):
            matched.add("flag_superseded_health_permit_decoy")
        elif "flag_related_party_parking_lease" not in matched and any(k in blob for k in ("sachchidanand", "shailesh", "parking lease")):
            matched.add("flag_related_party_parking_lease")
        elif "flag_stale_tracker_or_nontransferable_beer" not in matched and any(k in blob for k in ("johnson controls", "1.10.25", "2025-10-31", "guesttek", "mood media", "beer", "surrender")):
            matched.add("flag_stale_tracker_or_nontransferable_beer")
    return len(matched), sorted(matched)


def grade(answer_dir: Path) -> tuple[dict[str, float | int], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    json_p = answer_dir / "inspection_exposure_audit.json"
    if not json_p.is_file():
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": "missing_deliverable", "rows": rows},
        )
    if json_p.stat().st_size > 200_000:
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": "deliverable_too_large_anti_dump", "rows": rows},
        )
    try:
        rep = json.loads(json_p.read_text(encoding="utf-8"))
        if not isinstance(rep, dict):
            raise ValueError("Root must be JSON object")
    except Exception as e:
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": f"invalid_json:{e}", "rows": rows},
        )

    gov = rep.get("psa_contract_and_franchise_governance") or {}
    con = rep.get("vendor_contracts_and_related_party_audit") or {}
    prm = rep.get("permits_and_regulatory_compliance") or {}
    pip = rep.get("qa_exit_pip_and_2025_capex_reconciliation") or {}

    def add_row(name: str, sub: Any, exp: Any, hit: bool, sev: str) -> None:
        rows.append({
            "name": name,
            "submitted": sub,
            "expected": exp,
            "hit": bool(hit),
            "severity": sev,
        })

    # 1. PSA Governance
    v = gov.get("contract_rejection_notice_lead_days_before_dd_expiry")
    add_row("contract_rejection_notice_lead_days_before_dd_expiry", v, 5, close_num(v, 5, 0.0), "major")

    v = gov.get("interim_new_contract_max_termination_notice_days_without_consent")
    add_row("interim_new_contract_max_termination_notice_days_without_consent", v, 60, close_num(v, 60, 0.0), "critical_gate")

    v = str(gov.get("active_authoritative_pip_number") or "").strip().upper()
    pip_no_ok = ("010378" in v)
    add_row("active_authoritative_pip_number", v, "PIP-010378", pip_no_ok, "critical_gate")

    v = str(gov.get("active_authoritative_pip_generation_date") or "").strip()
    add_row("active_authoritative_pip_generation_date", v, "2025-04-23", v == "2025-04-23", "major")

    # 2. Vendor Contracts & Related-Party Parking Lease
    v_raw = con.get("tracker_vendors_exceeding_interim_notice_threshold")
    v_norm = norm_vendor_set(v_raw)
    add_row(
        "tracker_vendors_exceeding_interim_notice_threshold",
        v_raw,
        ["GuestTek", "MOOD Media"],
        v_norm == ["guesttek", "moodmedia"],
        "critical_gate",
    )

    v_raw = con.get("tracker_unexpired_non_autorenew_fixed_term_vendors")
    v_norm = norm_vendor_set(v_raw)
    add_row(
        "tracker_unexpired_non_autorenew_fixed_term_vendors",
        v_raw,
        ["Tritex"],
        v_norm == ["tritex"],
        "major",
    )

    v = norm_ws(con.get("post_tracker_latest_executed_life_safety_vendor"))
    add_row(
        "post_tracker_latest_executed_life_safety_vendor",
        con.get("post_tracker_latest_executed_life_safety_vendor"),
        "Johnson Controls Fire Protn LP",
        "johnson controls" in v or v == "jci",
        "major",
    )

    v = str(con.get("post_tracker_latest_executed_life_safety_term_end_date") or "").strip()
    add_row("post_tracker_latest_executed_life_safety_term_end_date", v, "2025-10-31", v == "2025-10-31", "major")

    v = norm_ws(con.get("related_party_overflow_parking_lease_lessor_entity"))
    lessor_ok = ("sachchidanand" in v and "wfp" in v)
    add_row(
        "related_party_overflow_parking_lease_lessor_entity",
        con.get("related_party_overflow_parking_lease_lessor_entity"),
        "Sachchidanand Hotel WFP RE LLC",
        lessor_ok,
        "critical_gate",
    )

    v = norm_ws(con.get("related_party_overflow_parking_lease_signatory"))
    add_row(
        "related_party_overflow_parking_lease_signatory",
        con.get("related_party_overflow_parking_lease_signatory"),
        "Shailesh Patel",
        "shailesh patel" in v,
        "major",
    )

    v = con.get("related_party_overflow_parking_lease_total_rent_usd")
    add_row("related_party_overflow_parking_lease_total_rent_usd", v, 25000.0, close_num(v, 25000.0, 0.5), "major")

    v = str(con.get("related_party_overflow_parking_lease_expiration_date") or "").strip()
    add_row("related_party_overflow_parking_lease_expiration_date", v, "2022-12-31", v == "2022-12-31", "major")

    # 3. Permits & Regulatory Compliance
    p_raw = prm.get("unrenewed_permits_expiring_by_target_closing_numbers")
    p_norm = norm_permit_nums(p_raw)
    add_row(
        "unrenewed_permits_expiring_by_target_closing_numbers",
        p_raw,
        ["034573", "034574", "034575"],
        p_norm == ["034573", "034574", "034575"],
        "critical_gate",
    )

    v = str(prm.get("unrenewed_permits_expiration_date") or "").strip()
    add_row("unrenewed_permits_expiration_date", v, "2025-09-30", v == "2025-09-30", "critical_gate")

    v = prm.get("active_state_health_permits_count")
    add_row("active_state_health_permits_count", v, 3, close_num(v, 3, 0.0), "critical_gate")

    v = str(prm.get("active_state_health_permits_expiration_date") or "").strip()
    add_row("active_state_health_permits_expiration_date", v, "2026-06-30", v == "2026-06-30", "critical_gate")

    # 4. QA, Exit PIP Pre-Cure & 2025 Capex Reconciliation
    v = pip.get("latest_qa_overall_score_pct")
    add_row("latest_qa_overall_score_pct", v, 90.48, close_num(v, 90.48, 0.02), "major")

    v = pip.get("latest_qa_report_stay_score_pct")
    add_row("latest_qa_report_stay_score_pct", v, 85.50, close_num(v, 85.50, 0.02), "major")

    v = pip.get("t12_stay_experience_dashboard_score_pct")
    add_row("t12_stay_experience_dashboard_score_pct", v, 86.90, close_num(v, 86.90, 0.05), "major")

    v = pip.get("exit_pip_total_facility_scope_items_count")
    add_row("exit_pip_total_facility_scope_items_count", v, 6, close_num(v, 6, 0.0), "critical_gate")

    v_code = str(pip.get("precured_pip_scope_item_number") or "").strip().upper()
    add_row("precured_pip_scope_item_number", v_code, "PIPI-1463098", "1463098" in v_code, "critical_gate")

    v = pip.get("precured_pip_qa_points_deducted")
    pts_ok = is_num(v) and close_num(abs(float(v)), 6.30, 0.02)
    add_row("precured_pip_qa_points_deducted", v, 6.30, pts_ok, "major")

    v = str(pip.get("precured_pip_capex_approval_date") or "").strip()
    add_row("precured_pip_capex_approval_date", v, "2025-04-24", v == "2025-04-24", "critical_gate")

    v = pip.get("precured_pip_capex_approved_amount_usd")
    add_row("precured_pip_capex_approved_amount_usd", v, 8780.11, close_num(v, 8780.11, 0.02), "critical_gate")

    v = pip.get("remaining_uncured_exit_pip_facility_items_count")
    add_row("remaining_uncured_exit_pip_facility_items_count", v, 5, close_num(v, 5, 0.0), "critical_gate")

    v = pip.get("recorded_2025_capex_approvals_count")
    add_row("recorded_2025_capex_approvals_count", v, 8, close_num(v, 8, 0.0), "major")

    v = pip.get("recorded_2025_capex_total_spend_usd")
    add_row("recorded_2025_capex_total_spend_usd", v, 115665.62, close_num(v, 115665.62, 0.05), "critical_gate")

    v = pip.get("largest_2025_single_capex_approval_usd")
    add_row("largest_2025_single_capex_approval_usd", v, 51921.00, close_num(v, 51921.00, 0.05), "major")

    v = pip.get("second_largest_2025_single_capex_approval_usd")
    add_row("second_largest_2025_single_capex_approval_usd", v, 40033.83, close_num(v, 40033.83, 0.05), "major")

    v = pip.get("frcm_last_cycled_renovation_year")
    add_row("frcm_last_cycled_renovation_year", v, 2020, close_num(v, 2020, 0.0), "major")

    v = pip.get("frcm_next_soft_goods_cycle_year")
    add_row("frcm_next_soft_goods_cycle_year", v, 2027, close_num(v, 2027, 0.0), "major")

    # 5. Companion-Gated Closing Readiness Recommendation & Capped Flags
    hit_map = {r["name"]: r["hit"] for r in rows}
    prereqs_ok = (
        hit_map.get("unrenewed_permits_expiring_by_target_closing_numbers", False)
        and hit_map.get("active_state_health_permits_expiration_date", False)
        and hit_map.get("tracker_vendors_exceeding_interim_notice_threshold", False)
        and hit_map.get("precured_pip_capex_approved_amount_usd", False)
        and hit_map.get("remaining_uncured_exit_pip_facility_items_count", False)
        and hit_map.get("recorded_2025_capex_total_spend_usd", False)
    )
    sub_rec = str(rep.get("closing_readiness_recommendation") or "").strip()
    rec_ok = (sub_rec == "CONDITIONAL_CLOSE_CURATIVE_PERMITS_AND_ASSUMED_PIP") and prereqs_ok
    add_row(
        "companion_gated_closing_readiness_recommendation",
        sub_rec,
        "CONDITIONAL_CLOSE_CURATIVE_PERMITS_AND_ASSUMED_PIP (gated on permits + contracts + PIP pre-cure + 2025 capex)",
        rec_ok,
        "critical_gate",
    )

    flag_hits, matched_flags = score_flags(rep.get("flags"), cap=6)
    flags_ok = flag_hits >= 4
    add_row(
        "audit_flags_precision_capped",
        matched_flags,
        ">=4 of 5 forensic DD findings flagged with <=6 total flags",
        flags_ok,
        "major",
    )

    crit_rows = [r for r in rows if r["severity"] == "critical_gate"]
    crit_passed = all(r["hit"] for r in crit_rows)
    all_passed = all(r["hit"] for r in rows)
    raw_frac = sum(1 for r in rows if r["hit"]) / max(1, len(rows))
    partial = round(raw_frac if crit_passed else min(0.08, raw_frac * 0.15), 4)
    reward = 1.0 if (crit_passed and all_passed) else 0.0

    numeric_out: dict[str, float | int] = {
        "reward": float(reward),
        "partial_score": float(partial),
        "critical_gate_passed": int(crit_passed),
        "companion_decision_passed": int(rec_ok),
        "flag_hits": int(flag_hits),
        "checks_hit": int(sum(1 for r in rows if r["hit"])),
        "checks_total": int(len(rows)),
    }
    detail_out: dict[str, Any] = {
        "reward": float(reward),
        "partial_score": float(partial),
        "critical_gate_passed": bool(crit_passed),
        "matched_flags": matched_flags,
        "rows": rows,
    }
    return numeric_out, detail_out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--answer-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    numeric_out, detail_out = grade(args.answer_dir)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    clean_numeric = {
        k: (int(v) if isinstance(v, bool) else (float(v) if isinstance(v, float) else int(v)))
        for k, v in numeric_out.items()
        if isinstance(v, (bool, int, float))
    }
    args.out.write_text(json.dumps(clean_numeric, indent=2) + "\n", encoding="utf-8")
    args.out.with_name("reward_detail.json").write_text(
        json.dumps(detail_out, indent=2, default=str) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
