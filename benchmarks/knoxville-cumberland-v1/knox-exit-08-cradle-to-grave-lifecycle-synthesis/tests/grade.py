#!/usr/bin/env python3
"""Deterministic verifier for knox-exit-08-cradle-to-grave-lifecycle-synthesis."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
OUT_JSON = WORKSPACE / "output/knoxville_lifecycle_postmortem.json"
VARIANTS_JSON = Path(__file__).resolve().parent / "variants.json"

MAX_BYTES = 200_000
MAX_FLAGS = 7

EXPECTED_FLAGS: dict[str, tuple[float, float]] = {
    "ABORTED_2022_SALE_SUB_1X_RECOVERY_SWING": (13027559.34, 1.00),
    "EXIT_BEAT_UNDERWRITTEN_PRICE_BUT_MISSED_IRR": (2438174.64, 1.00),
    "HOLD_PERIOD_STATED_FROM_FORMATION_NOT_CLOSING": (23.0, 0.01),
    "KEY_COUNT_DRIFT_LEGACY_VS_OPERATING": (1.0, 0.01),
    "PEAK_NET_EQUITY_EXCEEDED_BOTH_2018_AND_2019_UW": (315348.67, 0.10),
    "STR_ADR_EXPANSION_WITH_RGI_CONTRACTION": (70.57, 0.02),
}

DECOY_FLAGS: set[str] = {
    "EXIT_WIRE_EXCEEDED_2018_SENIOR_COMMITMENT",
    "MARRIOTT_NOTE_UNPAID_PAST_EXIT_CLOSING",
    "REBRAND_2019_MODEL_LOWERED_RENOVATION_COST",
    "T12_REVENUE_FELL_BELOW_2018_YEAR7_FORECAST",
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


def close_num(got: Any, expected: float, tol: float = 0.05) -> bool:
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
        "gate_hold_timing_and_debt_trajectory": 0,
        "gate_equity_basis_and_uw_attribution": 0,
        "gate_operating_transformation_and_exit_paths": 0,
        "gate_cross_era_audit_flags": 0,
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

    # Gate 1: Lifecycle Hold Timing & Cross-Era Debt Trajectory
    s1 = doc.get("lifecycle_hold_timing_and_debt_trajectory")
    s1 = s1 if isinstance(s1, dict) else {}
    g1_checks = {
        "exact_acquisition_to_exit_hold_days": is_int_exact(s1.get("exact_acquisition_to_exit_hold_days"), 2610),
        "exact_acquisition_to_exit_hold_years_act365": close_num(
            s1.get("exact_acquisition_to_exit_hold_years_act365"), 7.1507, 0.0005
        ),
        "sales_analysis_vs_closing_hold_days_delta": is_int_exact(
            s1.get("sales_analysis_vs_closing_hold_days_delta"), 23
        ),
        "hold_extension_beyond_5yr_base_days": is_int_exact(s1.get("hold_extension_beyond_5yr_base_days"), 784),
        "days_acquisition_to_marriott_note_execution": is_int_exact(
            s1.get("days_acquisition_to_marriott_note_execution"), 447
        ),
        "days_acquisition_to_mod5_extension": is_int_exact(s1.get("days_acquisition_to_mod5_extension"), 1812),
        "days_mod5_extension_to_exit": is_int_exact(s1.get("days_mod5_extension_to_exit"), 798),
        "days_marriott_note_maturity_to_exit": is_int_exact(s1.get("days_marriott_note_maturity_to_exit"), 61),
        "debt_net_funded_expansion_close_to_mod1_usd": close_num(
            s1.get("debt_net_funded_expansion_close_to_mod1_usd"), 12453626.40, 0.50
        ),
        "debt_deleveraging_mod1_peak_to_mod5_usd": close_num(
            s1.get("debt_deleveraging_mod1_peak_to_mod5_usd"), 1319655.97, 0.50
        ),
        "debt_net_paydown_mod5_to_exit_wire_usd": close_num(
            s1.get("debt_net_paydown_mod5_to_exit_wire_usd"), 884800.15, 0.50
        ),
        "debt_total_paydown_mod1_peak_to_exit_wire_usd": close_num(
            s1.get("debt_total_paydown_mod1_peak_to_exit_wire_usd"), 2204456.12, 0.50
        ),
        "senior_rate_change_acq_to_mod5_bps": close_num(s1.get("senior_rate_change_acq_to_mod5_bps"), 150.0, 0.05),
        "acq_closing_funded_ltv_decimal": close_num(s1.get("acq_closing_funded_ltv_decimal"), 0.588001, 0.0005),
        "exit_wire_payoff_to_gross_sale_ltv_decimal": close_num(
            s1.get("exit_wire_payoff_to_gross_sale_ltv_decimal"), 0.516973, 0.0005
        ),
        "lifecycle_closing_ltv_change_bps": close_num(s1.get("lifecycle_closing_ltv_change_bps"), -710.28, 0.25),
    }
    g1_ok = all(g1_checks.values())
    numeric["gate_hold_timing_and_debt_trajectory"] = int(g1_ok)
    detail["gate_hold_timing_and_debt_trajectory"] = {"ok": g1_ok, "checks": g1_checks}

    # Gate 2: Equity Basis Evolution & Underwriting Attribution
    s2 = doc.get("equity_basis_evolution_and_underwriting_attribution")
    s2 = s2 if isinstance(s2, dict) else {}
    g2_checks = {
        "uw_2018_to_2019_renovation_cost_change_usd": close_num(
            s2.get("uw_2018_to_2019_renovation_cost_change_usd"), 2037935.55, 0.50
        ),
        "uw_2018_to_2019_equity_requirement_change_usd": close_num(
            s2.get("uw_2018_to_2019_equity_requirement_change_usd"), 2037935.55, 0.50
        ),
        "uw_2018_to_2019_levered_irr_change_bps": close_num(
            s2.get("uw_2018_to_2019_levered_irr_change_bps"), -654.31, 0.25
        ),
        "uw_2018_to_2019_moic_change_x": close_num(s2.get("uw_2018_to_2019_moic_change_x"), -0.5343, 0.001),
        "peak_cumulative_net_equity_outlay_usd": close_num(
            s2.get("peak_cumulative_net_equity_outlay_usd"), 10685331.21, 0.50
        ),
        "peak_cumulative_net_equity_outlay_date": str(s2.get("peak_cumulative_net_equity_outlay_date") or "").strip()
        == "2020-03-31",
        "equity_capital_call_entries_count": is_int_exact(s2.get("equity_capital_call_entries_count"), 14),
        "pre_exit_distribution_entries_count": is_int_exact(s2.get("pre_exit_distribution_entries_count"), 11),
        "gross_equity_variance_vs_2018_uw_usd": close_num(
            s2.get("gross_equity_variance_vs_2018_uw_usd"), 4242284.21, 0.50
        ),
        "gross_equity_variance_vs_2018_uw_pct": close_num(
            s2.get("gross_equity_variance_vs_2018_uw_pct"), 50.9153, 0.02
        ),
        "peak_net_equity_variance_vs_2018_uw_usd": close_num(
            s2.get("peak_net_equity_variance_vs_2018_uw_usd"), 2353284.21, 0.50
        ),
        "peak_net_equity_variance_vs_2019_uw_usd": close_num(
            s2.get("peak_net_equity_variance_vs_2019_uw_usd"), 315348.67, 0.50
        ),
        "pre_exit_distribution_recovery_ratio_decimal": close_num(
            s2.get("pre_exit_distribution_recovery_ratio_decimal"), 0.245817, 0.0005
        ),
        "gross_sale_price_appreciation_acq_to_exit_usd": close_num(
            s2.get("gross_sale_price_appreciation_acq_to_exit_usd"), 21900000.00, 1.00
        ),
        "gross_sale_price_appreciation_per_operating_key_usd": close_num(
            s2.get("gross_sale_price_appreciation_per_operating_key_usd"), 168461.54, 0.50
        ),
        "exit_price_variance_vs_2018_5yr_uw_usd": close_num(
            s2.get("exit_price_variance_vs_2018_5yr_uw_usd"), 2438174.64, 1.00
        ),
        "exit_price_variance_vs_2018_7yr_uw_usd": close_num(
            s2.get("exit_price_variance_vs_2018_7yr_uw_usd"), 1901987.59, 1.00
        ),
        "july2025_t12_rev_vs_2018_yr7_uw_usd": close_num(
            s2.get("july2025_t12_rev_vs_2018_yr7_uw_usd"), 373221.05, 1.00
        ),
        "reported_vs_2018_uw_xirr_spread_bps": close_num(
            s2.get("reported_vs_2018_uw_xirr_spread_bps"), -1553.36, 0.25
        ),
        "reported_vs_2019_uw_xirr_spread_bps": close_num(
            s2.get("reported_vs_2019_uw_xirr_spread_bps"), -899.04, 0.25
        ),
        "reported_vs_2018_uw_moic_spread_x": close_num(s2.get("reported_vs_2018_uw_moic_spread_x"), -0.9032, 0.001),
        "reported_vs_2019_uw_moic_spread_x": close_num(s2.get("reported_vs_2019_uw_moic_spread_x"), -0.3689, 0.001),
    }
    g2_ok = all(g2_checks.values())
    numeric["gate_equity_basis_and_uw_attribution"] = int(g2_ok)
    detail["gate_equity_basis_and_uw_attribution"] = {"ok": g2_ok, "checks": g2_checks}

    # Gate 3: Operating Transformation & Interim Exit-Path Comparison
    s3 = doc.get("operating_transformation_and_exit_path_comparison")
    s3 = s3 if isinstance(s3, dict) else {}
    variants_doc = json.loads(VARIANTS_JSON.read_text(encoding="utf-8"))
    matched_str_variant = None
    for vset in variants_doc["str_precision_variants"]:
        if (
            close_num(s3.get("str_adr_lift_2019_to_jul2025_usd"), vset["str_adr_lift_2019_to_jul2025_usd"], 0.02)
            and close_num(s3.get("str_adr_lift_2019_to_jul2025_pct"), vset["str_adr_lift_2019_to_jul2025_pct"], 0.02)
            and close_num(s3.get("str_revpar_lift_2019_to_jul2025_usd"), vset["str_revpar_lift_2019_to_jul2025_usd"], 0.02)
            and close_num(
                s3.get("str_revpar_lift_2019_to_jul2025_pct"), vset["str_revpar_lift_2019_to_jul2025_pct"], 0.02
            )
        ):
            matched_str_variant = vset["name"]
            break

    g3_checks = {
        "str_adr_and_revpar_lift_coherent": matched_str_variant is not None,
        "str_rgi_change_2019_to_jul2025_pts": close_num(s3.get("str_rgi_change_2019_to_jul2025_pts"), -22.42, 0.05),
        "pnl_revenue_growth_2021_to_jul2025_usd": close_num(
            s3.get("pnl_revenue_growth_2021_to_jul2025_usd"), 4240853.00, 1.00
        ),
        "pnl_revenue_growth_2021_to_jul2025_pct": close_num(
            s3.get("pnl_revenue_growth_2021_to_jul2025_pct"), 112.8272, 0.05
        ),
        "pnl_noi_growth_2021_to_jul2025_usd": close_num(
            s3.get("pnl_noi_growth_2021_to_jul2025_usd"), 1694825.00, 1.00
        ),
        "pnl_2021_to_2024_revenue_cagr_pct": close_num(
            s3.get("pnl_2021_to_2024_revenue_cagr_pct"), 29.2485, 0.05
        ),
        "exit_price_recovery_vs_2022_abort_usd": close_num(
            s3.get("exit_price_recovery_vs_2022_abort_usd"), 8000000.00, 1.00
        ),
        "exit_price_premium_vs_2024_dst_fund2_usd": close_num(
            s3.get("exit_price_premium_vs_2024_dst_fund2_usd"), 3150000.00, 1.00
        ),
        "net_equity_profit_swing_2022_abort_to_2025_exit_usd": close_num(
            s3.get("net_equity_profit_swing_2022_abort_to_2025_exit_usd"), 13027559.34, 1.00
        ),
        "xirr_swing_2022_abort_to_2025_exit_bps": close_num(
            s3.get("xirr_swing_2022_abort_to_2025_exit_bps"), 1991.49, 0.25
        ),
        "moic_swing_2022_abort_to_2025_exit_x": close_num(
            s3.get("moic_swing_2022_abort_to_2025_exit_x"), 1.0492, 0.001
        ),
    }
    g3_ok = all(g3_checks.values())
    numeric["gate_operating_transformation_and_exit_paths"] = int(g3_ok)
    detail["gate_operating_transformation_and_exit_paths"] = {
        "ok": g3_ok,
        "matched_str_variant": matched_str_variant,
        "checks": g3_checks,
    }

    # Gate 4: Cross-Era Audit Flags (1-to-1 matching + numeric anchor + decoy suppression + companion gate)
    raw_flags = doc.get("cross_era_audit_flags")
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
            exp_val, tol = EXPECTED_FLAGS[code]
            mv = item.get("metric_value")
            ev = str(item.get("evidence") or "").strip()
            if idx not in used_indices and close_num(mv, exp_val, tol) and len(ev) >= 8:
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

    g4_effective = g4_ok and g1_ok and g2_ok and g3_ok
    numeric["gate_cross_era_audit_flags"] = int(g4_effective)
    detail["gate_cross_era_audit_flags"] = {"ok": g4_ok, "companion_gated_ok": g4_effective, **flag_detail}

    gates = [g1_ok, g2_ok, g3_ok, g4_effective]
    if g1_ok and g2_ok and g3_ok:
        numeric["partial_score"] = round(sum(int(x) for x in gates) / len(gates), 4)
    else:
        numeric["partial_score"] = 0.0
    numeric["reward"] = 1.0 if all(gates) else 0.0
    write_results(numeric, detail)


if __name__ == "__main__":
    main()
