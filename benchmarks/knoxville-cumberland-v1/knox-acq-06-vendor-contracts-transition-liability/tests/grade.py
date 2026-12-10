#!/usr/bin/env python3
"""Deterministic verifier for knox-acq-06-vendor-contracts-transition-liability.

Enforces:
  1. 100% hard critical_gate across PSA timeline, 11 Assumed / 5 Rejected set match,
     Ambius 07-10 -> 07-12 election flip, all 4 omitted active vendor contracts
     (companion-gated on economic obligation, handwritten term modifications, and
     notice period), and Printworks noncancelable lease Seller obligation ($10,406.00).
  2. Anti-scattergunning length cap on omitted_active_contracts (exact 4 omitted vendors)
     and risk_flags (cap <= 6; > 6 flags => 0 flag credit).
  3. Numeric-only /logs/verifier/reward.json + per-value /logs/verifier/reward_detail.json.
"""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any

EXPECTED_ASSUMED = {
    "ambius",
    "ecolab",
    "national elevator",
    "uniguest",
    "darpro",
    "elavon",
    "stanley doors",
    "aaa",
    "prudential security",
    "cardiac science",
    "oracle",
}

EXPECTED_REJECTED = {
    "printworks",
    "acfn",
    "jbi",
    "alsco",
    "gordon food",
}

MAX_RISK_FLAGS = 6
MAX_ARTIFACT_BYTES = 200_000


def norm_vendor(raw: Any) -> str:
    s = str(raw or "").lower().strip()
    s = re.sub(r"[\s\-?.,]+", " ", s).strip()
    # Canonicalize listed and omitted vendor aliases generously (no fake formatting nits)
    if s.startswith("ambius"):
        return "ambius"
    if s.startswith("ecolab"):
        return "ecolab"
    if "printwork" in s:
        return "printworks"
    if "national elevator" in s:
        return "national elevator"
    if "uniguest" in s:
        return "uniguest"
    if s.startswith("darpro"):
        return "darpro"
    if s.startswith("elavon") or s.startswith("elevon"):
        return "elavon"
    if s.startswith("acfn"):
        return "acfn"
    if s.startswith("jbi"):
        return "jbi"
    if "stanley" in s:
        return "stanley doors"
    if s.startswith("alsco"):
        return "alsco"
    if "gordon food" in s or s == "gfs":
        return "gordon food"
    if s == "aaa" or s.startswith("aaa "):
        return "aaa"
    if "prudential" in s:
        return "prudential security"
    if "cardiac science" in s:
        return "cardiac science"
    if "oracle" in s or "micros" in s:
        return "oracle"
    if "avendra" in s:
        return "avendra"
    if "safety" in s and "net" in s:
        return "safety netaccess"
    if "simplex" in s or "grinnell" in s:
        return "simplexgrinnell"
    if "waste management" in s or s in ("wm", "waste mgmt"):
        return "waste management"
    return s


def is_num(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool) and not math.isnan(float(val)) and not math.isinf(float(val))


def close_num(got: Any, exp: float, tol: float = 0.05) -> bool:
    return is_num(got) and abs(float(got) - float(exp)) <= tol


def write_outputs(log_dir: Path, numeric: dict[str, int | float], detail: dict[str, Any]) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    clean_numeric: dict[str, int | float] = {}
    for k, v in numeric.items():
        if isinstance(v, bool):
            clean_numeric[k] = int(v)
        elif isinstance(v, int):
            clean_numeric[k] = int(v)
        else:
            clean_numeric[k] = float(v)
    (log_dir / "reward.json").write_text(json.dumps(clean_numeric, indent=2) + "\n", encoding="utf-8")
    (log_dir / "reward_detail.json").write_text(
        json.dumps({"numeric": clean_numeric, "detail": detail}, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    (log_dir / "reward.txt").write_text(f"{clean_numeric['reward']}\n", encoding="utf-8")


def grade(workspace: Path, variants_path: Path) -> tuple[dict[str, int | float], dict[str, Any]]:
    out_file = workspace / "output/contract_assumption_audit.json"
    base_numeric: dict[str, int | float] = {
        "reward": 0.0,
        "partial_score": 0.0,
        "critical_gate": 0,
        "gate_psa_timeline": 0,
        "gate_assumption_schedule": 0,
        "gate_omitted_contracts": 0,
        "gate_printworks_lease": 0,
        "flag_score": 0.0,
        "flags_submitted": 0,
        "flag_cap_exceeded": 0,
    }
    if not out_file.is_file():
        return base_numeric, {"fatal": f"Missing deliverable {out_file}", "scored_values": []}

    if out_file.stat().st_size > MAX_ARTIFACT_BYTES:
        return base_numeric, {
            "fatal": f"Deliverable size {out_file.stat().st_size} exceeds {MAX_ARTIFACT_BYTES} bytes",
            "scored_values": [],
        }

    try:
        data = json.loads(out_file.read_text(encoding="utf-8"))
    except Exception as exc:
        return base_numeric, {"fatal": f"Invalid JSON: {exc}", "scored_values": []}

    if not isinstance(data, dict):
        return base_numeric, {"fatal": "Top-level JSON must be an object", "scored_values": []}

    variants = json.loads(variants_path.read_text(encoding="utf-8")) if variants_path.is_file() else {}
    wm_fee_pairs = [
        (float(v["monthly_fee_usd"]), float(v["annual_fee_usd"]))
        for v in variants.get("waste_management_fee_variants", [{"monthly_fee_usd": 283.83, "annual_fee_usd": 3405.96}])
    ]

    scored_rows: list[dict[str, Any]] = []

    def record(key: str, got: Any, expected: Any, hit: bool) -> bool:
        scored_rows.append(
            {
                "name": key,
                "submitted": got,
                "expected": expected,
                "hit": bool(hit),
            }
        )
        return bool(hit)

    # 1. PSA Timeline & Schedule Summary
    sched = data.get("schedule_summary") if isinstance(data.get("schedule_summary"), dict) else {}
    h_insp = record(
        "acq06_inspection_deadline_date",
        sched.get("inspection_deadline_date"),
        "2018-07-12",
        str(sched.get("inspection_deadline_date") or "").strip() == "2018-07-12",
    )
    h_cdays = record(
        "acq06_psa_closing_days_after_inspection_end",
        sched.get("psa_closing_days_after_inspection_end"),
        30,
        close_num(sched.get("psa_closing_days_after_inspection_end"), 30, 0.0),
    )
    h_cmon = record(
        "acq06_scheduled_closing_month",
        sched.get("scheduled_closing_month"),
        "2018-08",
        str(sched.get("scheduled_closing_month") or "").strip() == "2018-08",
    )
    gate_psa_timeline = h_insp and h_cdays and h_cmon

    h_lcnt = record(
        "acq06_listed_vendor_count",
        sched.get("listed_vendor_count"),
        16,
        close_num(sched.get("listed_vendor_count"), 16, 0.0),
    )
    h_d710 = record(
        "acq06_preliminary_counts",
        [sched.get("preliminary_assumed_count"), sched.get("preliminary_rejected_count")],
        [10, 6],
        close_num(sched.get("preliminary_assumed_count"), 10, 0.0)
        and close_num(sched.get("preliminary_rejected_count"), 6, 0.0),
    )
    h_f712_cnt = record(
        "acq06_final_counts",
        [sched.get("final_assumed_count"), sched.get("final_rejected_count")],
        [11, 5],
        close_num(sched.get("final_assumed_count"), 11, 0.0)
        and close_num(sched.get("final_rejected_count"), 5, 0.0),
    )

    got_assumed_raw = sched.get("assumed_vendors_final") if isinstance(sched.get("assumed_vendors_final"), list) else []
    got_rejected_raw = sched.get("rejected_vendors_final") if isinstance(sched.get("rejected_vendors_final"), list) else []
    got_flipped_raw = (
        sched.get("flipped_vendors_preliminary_to_final")
        if isinstance(sched.get("flipped_vendors_preliminary_to_final"), list)
        else []
    )

    got_assumed = {norm_vendor(x) for x in got_assumed_raw if str(x).strip()}
    got_rejected = {norm_vendor(x) for x in got_rejected_raw if str(x).strip()}
    got_flipped = {norm_vendor(x) for x in got_flipped_raw if str(x).strip()}

    h_assumed = record(
        "acq06_assumed_vendors_final_set",
        sorted(got_assumed),
        sorted(EXPECTED_ASSUMED),
        len(got_assumed_raw) == 11 and got_assumed == EXPECTED_ASSUMED,
    )
    h_rejected = record(
        "acq06_rejected_vendors_final_set",
        sorted(got_rejected),
        sorted(EXPECTED_REJECTED),
        len(got_rejected_raw) == 5 and got_rejected == EXPECTED_REJECTED,
    )
    h_flipped = record(
        "acq06_flipped_vendor_preliminary_to_final",
        sorted(got_flipped),
        ["ambius"],
        len(got_flipped_raw) == 1 and got_flipped == {"ambius"},
    )
    gate_assumption_schedule = h_lcnt and h_d710 and h_f712_cnt and h_assumed and h_rejected and h_flipped

    # 2. Omitted Active Contracts Ledger (exact 4 omitted active vendors, companion-gated)
    omitted_raw = data.get("omitted_active_contracts")
    omitted_list = omitted_raw if isinstance(omitted_raw, list) else []
    by_vendor: dict[str, dict[str, Any]] = {}
    for item in omitted_list:
        if isinstance(item, dict):
            vkey = norm_vendor(item.get("vendor"))
            if vkey and vkey not in by_vendor:
                by_vendor[vkey] = item

    exact_four_set = len(omitted_list) == 4 and set(by_vendor.keys()) == {
        "avendra",
        "safety netaccess",
        "simplexgrinnell",
        "waste management",
    }
    h_omitted_set = record(
        "acq06_omitted_vendors_exact_set",
        sorted(by_vendor.keys()),
        ["avendra", "safety netaccess", "simplexgrinnell", "waste management"],
        exact_four_set,
    )

    # Companion-gated per-vendor audits
    av = by_vendor.get("avendra", {})
    h_avendra = record(
        "acq06_omitted_avendra_terms",
        av,
        {
            "effective_date": "2017-01-01",
            "initial_term_years": 1,
            "non_renewal_notice_days": 60,
            "min_purchase_mandate_pct": 80.0,
            "requires_prior_vendor_consent_to_assign": False,
        },
        str(av.get("effective_date") or "").strip() == "2017-01-01"
        and close_num(av.get("initial_term_years"), 1, 0.0)
        and close_num(av.get("auto_renewal_term_years"), 1, 0.0)
        and close_num(av.get("non_renewal_notice_days"), 60, 0.0)
        and close_num(av.get("min_purchase_mandate_pct"), 80.0, 0.05)
        and av.get("requires_prior_vendor_consent_to_assign") is False,
    )

    sna = by_vendor.get("safety netaccess", {})
    h_sna = record(
        "acq06_omitted_safety_netaccess_terms",
        sna,
        {
            "effective_date": "2014-11-13",
            "monthly_fee_usd": 296.56,
            "annual_fee_usd": 3558.72,
            "initial_term_years": 1,
            "printed_initial_term_years": 3,
            "non_renewal_notice_days": 90,
            "requires_prior_vendor_consent_to_assign": True,
        },
        str(sna.get("effective_date") or "").strip() == "2014-11-13"
        and close_num(sna.get("monthly_fee_usd"), 296.56, 0.02)
        and close_num(sna.get("annual_fee_usd"), 3558.72, 0.10)
        and close_num(sna.get("initial_term_years"), 1, 0.0)
        and close_num(sna.get("printed_initial_term_years"), 3, 0.0)
        and close_num(sna.get("auto_renewal_term_years"), 1, 0.0)
        and close_num(sna.get("non_renewal_notice_days"), 90, 0.0)
        and sna.get("requires_prior_vendor_consent_to_assign") is True,
    )

    sg = by_vendor.get("simplexgrinnell", {})
    h_simplex = record(
        "acq06_omitted_simplexgrinnell_terms",
        sg,
        {
            "effective_date": "2011-11-01",
            "annual_fee_usd": 7430.00,
            "initial_term_years": 5,
            "auto_renewal_term_years": 5,
            "non_renewal_notice_days": 30,
            "requires_prior_vendor_consent_to_assign": True,
        },
        str(sg.get("effective_date") or "").strip() == "2011-11-01"
        and close_num(sg.get("annual_fee_usd"), 7430.00, 0.50)
        and close_num(sg.get("initial_term_years"), 5, 0.0)
        and close_num(sg.get("auto_renewal_term_years"), 5, 0.0)
        and close_num(sg.get("non_renewal_notice_days"), 30, 0.0)
        and sg.get("requires_prior_vendor_consent_to_assign") is True,
    )

    wm = by_vendor.get("waste management", {})
    wm_fee_ok = any(
        close_num(wm.get("monthly_fee_usd"), mf, 0.05) and close_num(wm.get("annual_fee_usd"), af, 0.50)
        for mf, af in wm_fee_pairs
    )
    h_wm = record(
        "acq06_omitted_waste_management_terms",
        wm,
        {
            "effective_date": "2018-06-22",
            "monthly_fee_usd": 283.83,
            "annual_fee_usd": 3405.96,
            "initial_term_years": 1,
            "printed_initial_term_years": 3,
            "non_renewal_notice_days": 90,
            "requires_prior_vendor_consent_to_assign": False,
        },
        str(wm.get("effective_date") or "").strip() == "2018-06-22"
        and wm_fee_ok
        and close_num(wm.get("initial_term_years"), 1, 0.0)
        and close_num(wm.get("printed_initial_term_years"), 3, 0.0)
        and close_num(wm.get("auto_renewal_term_years"), 1, 0.0)
        and close_num(wm.get("non_renewal_notice_days"), 90, 0.0)
        and wm.get("requires_prior_vendor_consent_to_assign") is False,
    )
    gate_omitted_contracts = h_omitted_set and h_avendra and h_sna and h_simplex and h_wm

    # 3. Rejected Equipment Lease Liability (Printworks Lease #500-0510609)
    pw = data.get("rejected_equipment_lease_liability")
    pw = pw if isinstance(pw, dict) else {}
    pw_lease_num = re.sub(r"[^0-9\-]", "", str(pw.get("lease_number") or ""))
    pw_win = pw.get("non_renewal_notice_window_days")
    pw_win_ok = (
        isinstance(pw_win, list)
        and len(pw_win) == 2
        and close_num(pw_win[0], 90, 0.0)
        and close_num(pw_win[1], 150, 0.0)
    )
    h_pw_terms = record(
        "acq06_printworks_lease_terms",
        {
            "vendor": pw.get("vendor"),
            "lease_number": pw.get("lease_number"),
            "is_noncancelable": pw.get("is_noncancelable"),
            "stated_equipment_value_usd": pw.get("stated_equipment_value_usd"),
            "monthly_base_payment_usd": pw.get("monthly_base_payment_usd"),
            "total_term_months": pw.get("total_term_months"),
            "lease_start_month": pw.get("lease_start_month"),
            "lease_end_month": pw.get("lease_end_month"),
            "non_renewal_notice_window_days": pw_win,
        },
        {
            "vendor": "Printworks",
            "lease_number": "500-0510609",
            "is_noncancelable": True,
            "stated_equipment_value_usd": 10200.00,
            "monthly_base_payment_usd": 473.00,
            "total_term_months": 36,
            "lease_start_month": "2017-06",
            "lease_end_month": "2020-05",
            "non_renewal_notice_window_days": [90, 150],
        },
        norm_vendor(pw.get("vendor")) == "printworks"
        and pw_lease_num == "500-0510609"
        and pw.get("is_noncancelable") is True
        and close_num(pw.get("stated_equipment_value_usd"), 10200.00, 1.0)
        and close_num(pw.get("monthly_base_payment_usd"), 473.00, 0.02)
        and close_num(pw.get("total_term_months"), 36, 0.0)
        and str(pw.get("lease_start_month") or "").strip() == "2017-06"
        and str(pw.get("lease_end_month") or "").strip() == "2020-05"
        and pw_win_ok,
    )
    h_pw_liab = record(
        "acq06_printworks_remaining_seller_liability",
        {
            "remaining_months_from_closing_month": pw.get("remaining_months_from_closing_month"),
            "remaining_base_obligation_usd": pw.get("remaining_base_obligation_usd"),
            "liable_party_under_psa": pw.get("liable_party_under_psa"),
        },
        {
            "remaining_months_from_closing_month": 22,
            "remaining_base_obligation_usd": 10406.00,
            "liable_party_under_psa": "Seller",
        },
        close_num(pw.get("remaining_months_from_closing_month"), 22, 0.0)
        and close_num(pw.get("remaining_base_obligation_usd"), 10406.00, 0.50)
        and str(pw.get("liable_party_under_psa") or "").strip().lower() == "seller",
    )
    gate_printworks_lease = h_pw_terms and h_pw_liab

    # 4. Capped Companion-Gated Risk Flags (max_flags = 6)
    flags_raw = data.get("risk_flags")
    flags_list = flags_raw if isinstance(flags_raw, list) else []
    cap_exceeded = len(flags_list) > MAX_RISK_FLAGS

    flag_targets = {
        "ambius_flip": False,
        "printworks_lease": False,
        "handwritten_override": False,
        "avendra_mandate": False,
        "simplex_omitted": False,
    }
    if not cap_exceeded:
        for fl in flags_list:
            if not isinstance(fl, dict):
                continue
            fv = norm_vendor(fl.get("vendor"))
            cat = str(fl.get("category") or "").strip().lower()
            mv = fl.get("metric_value")
            src = str(fl.get("source_file") or "").lower()
            src_compact = src.replace("_", "").replace(" ", "")
            if fv == "ambius" and cat == "election_flip" and close_num(mv, 1, 0.0) and "assumption" in src:
                flag_targets["ambius_flip"] = True
            elif (
                fv == "printworks"
                and cat == "noncancelable_rejected_lease"
                and close_num(mv, 10406.00, 1.0)
                and "printworks" in src
            ):
                flag_targets["printworks_lease"] = True
            elif (
                cat == "handwritten_term_override"
                and close_num(mv, 1, 0.0)
                and (
                    (fv == "safety netaccess" and "safetynet" in src_compact)
                    or (fv == "waste management" and "wastemanagement" in src_compact)
                )
            ):
                flag_targets["handwritten_override"] = True
            elif (
                fv == "avendra"
                and cat == "exclusivity_or_purchase_mandate"
                and close_num(mv, 80.0, 0.1)
                and "avendra" in src
            ):
                flag_targets["avendra_mandate"] = True
            elif (
                fv == "simplexgrinnell"
                and cat == "omitted_active_contract"
                and close_num(mv, 7430.00, 1.0)
                and "simplex" in src
            ):
                flag_targets["simplex_omitted"] = True

    flag_hits = sum(1 for v in flag_targets.values() if v)
    flag_score = 0.0 if cap_exceeded else round(flag_hits / len(flag_targets), 4)
    record(
        "acq06_companion_gated_risk_flags",
        {"count": len(flags_list), "cap_exceeded": cap_exceeded, "matched": flag_targets},
        {"max_flags": MAX_RISK_FLAGS, "required_hits": 5},
        (not cap_exceeded) and flag_hits == len(flag_targets),
    )

    core_hits = sum(1 for r in scored_rows[:-1] if r["hit"])
    core_total = max(1, len(scored_rows) - 1)
    partial_score = round(0.85 * (core_hits / core_total) + 0.15 * flag_score, 4)

    critical_gate = (
        gate_psa_timeline
        and gate_assumption_schedule
        and gate_omitted_contracts
        and gate_printworks_lease
        and (not cap_exceeded)
    )
    reward = round(0.85 + 0.15 * flag_score, 4) if critical_gate else 0.0
    if reward >= 0.9999:
        reward = 1.0

    numeric = {
        "reward": reward,
        "partial_score": partial_score,
        "critical_gate": int(critical_gate),
        "gate_psa_timeline": int(gate_psa_timeline),
        "gate_assumption_schedule": int(gate_assumption_schedule),
        "gate_omitted_contracts": int(gate_omitted_contracts),
        "gate_printworks_lease": int(gate_printworks_lease),
        "flag_score": flag_score,
        "flags_submitted": len(flags_list),
        "flag_cap_exceeded": int(cap_exceeded),
    }
    detail = {
        "critical_gate": critical_gate,
        "gates": {
            "psa_timeline": gate_psa_timeline,
            "assumption_schedule": gate_assumption_schedule,
            "omitted_contracts": gate_omitted_contracts,
            "printworks_lease": gate_printworks_lease,
            "flag_cap_ok": not cap_exceeded,
        },
        "flag_targets": flag_targets,
        "scored_values": scored_rows,
    }
    return numeric, detail


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", type=Path, default=Path("/workspace"))
    ap.add_argument("--log-dir", type=Path, default=Path("/logs/verifier"))
    ap.add_argument("--variants", type=Path, default=Path(__file__).with_name("variants.json"))
    args = ap.parse_args()

    numeric, detail = grade(args.workspace, args.variants)
    write_outputs(args.log_dir, numeric, detail)


if __name__ == "__main__":
    main()
