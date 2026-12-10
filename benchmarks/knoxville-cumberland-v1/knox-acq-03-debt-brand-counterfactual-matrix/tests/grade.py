#!/usr/bin/env python3
"""Deterministic verifier for knox-acq-03-debt-brand-counterfactual-matrix.

Key-disjointness guarantee:
  SBT $452,000 pre-franchise-agreement deferred-maintenance draw limit is kept strictly
  unscored (documented in tests/evidence_map.json unscored_values) so zero scored keys
  overlap knox-pip-05 or knox-acq-04.
"""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any

MAX_FLAGS = 5
MAX_ARTIFACT_BYTES = 200_000

TRUE_FLAG_CODES = {
    "cmbs_assumption_equity_starvation_on_conversion",
    "misnamed_tax_forecast_applies_conversion_schedule",
    "preliminary_workbook_vs_executed_commitment_fee_variance",
    "retain_flag_senior_ltv_cap_binds_below_ltc",
}

DECOY_FLAG_CODES = {
    "cmbs_remic_lockout_bars_closing_defeasance",
    "conversion_senior_ltv_cap_binds_below_dollar_limit",
    "senior_amortizing_dscr_covenant_breach_on_selected_branch",
    "subordinate_mezzanine_debt_permitted_under_cmbs",
}

CANONICAL_PARAMS: dict[str, float] = {
    "b1_cost": 17870111.06,
    "b1_equity": 8187348.00,
    "b1_ltc": 0.5418,
    "keep_fp_assume_dscr": 2.6152,
    "b2_cost": 18901348.80,
    "b2_equity": 6567598.80,
    "b2_ltc": 0.6525,
    "keep_fp_sbt_dscr": 1.9018,
    "b3_cost": 25934359.06,
    "b3_equity": 16251596.00,
    "b3_ltc": 0.3734,
    "b4_cost": 27772047.00,
    "b4_equity": 8332047.00,
    "b4_ltc": 0.7000,
    "retain_naive_ltc_loan": 13230944.16,
    "retain_naive_ltc_variance": 897194.16,
    "equity_starvation_delta": 7919549.00,
}


def is_num(val: Any) -> bool:
    return (
        isinstance(val, (int, float))
        and not isinstance(val, bool)
        and not math.isnan(float(val))
        and not math.isinf(float(val))
    )


def close_num(got: Any, exp: float, tol: float = 1.0) -> bool:
    return is_num(got) and abs(float(got) - float(exp)) <= tol


def norm_enum(raw: Any) -> str:
    return re.sub(r"[^a-z0-9_]", "", str(raw or "").strip().lower().replace("-", "_").replace(" ", "_"))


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


def load_variants(variants_path: Path) -> list[dict[str, Any]]:
    if not variants_path.is_file():
        return [{"variant_id": "canonical", "overrides": {}}]
    raw = json.loads(variants_path.read_text(encoding="utf-8"))
    vlist = raw.get("variants")
    if not isinstance(vlist, list) or not vlist:
        return [{"variant_id": "canonical", "overrides": {}}]
    return vlist


def evaluate_variant(data: dict[str, Any], params: dict[str, float]) -> tuple[dict[str, int | float], dict[str, Any]]:
    scored_rows: list[dict[str, Any]] = []

    def record(key: str, got: Any, expected: Any, hit: bool, weight: float) -> float:
        scored_rows.append(
            {
                "name": key,
                "submitted": got,
                "expected": expected,
                "hit": bool(hit),
                "weight": weight,
            }
        )
        return weight if hit else 0.0

    # 1. Appraisal & Senior LTV Caps (6 keys, weight = 0.15)
    app = data.get("appraisal_and_ltv_caps")
    app = app if isinstance(app, dict) else {}

    s_app = 0.0
    s_app += record(
        "acq03_cbre_as_is_value_usd",
        app.get("as_is_value_usd"),
        15225000.00,
        close_num(app.get("as_is_value_usd"), 15225000.00, 1.0),
        0.025,
    )
    s_app += record(
        "acq03_cbre_keep_fp_as_stabilized_value_usd",
        app.get("retain_flag_as_stabilized_value_usd"),
        18975000.00,
        close_num(app.get("retain_flag_as_stabilized_value_usd"), 18975000.00, 1.0),
        0.025,
    )
    s_app += record(
        "acq03_cbre_tapestry_as_complete_value_usd",
        app.get("conversion_as_complete_value_usd"),
        27200000.00,
        close_num(app.get("conversion_as_complete_value_usd"), 27200000.00, 1.0),
        0.025,
    )
    s_app += record(
        "acq03_cbre_tapestry_as_stabilized_value_usd",
        app.get("conversion_as_stabilized_value_usd"),
        30300000.00,
        close_num(app.get("conversion_as_stabilized_value_usd"), 30300000.00, 1.0),
        0.025,
    )
    s_app += record(
        "acq03_keep_fp_sbt_65pct_ltv_cap_usd",
        app.get("retain_flag_senior_ltv_cap_usd"),
        12333750.00,
        close_num(app.get("retain_flag_senior_ltv_cap_usd"), 12333750.00, 1.0),
        0.025,
    )
    s_app += record(
        "acq03_tapestry_sbt_65pct_ltv_cap_usd",
        app.get("conversion_senior_ltv_cap_usd"),
        19695000.00,
        close_num(app.get("conversion_senior_ltv_cap_usd"), 19695000.00, 1.0),
        0.025,
    )

    # 2. POER Tax Reconciliation (4 keys, weight = 0.12)
    poer = data.get("poer_tax_reconciliation")
    poer = poer if isinstance(poer, dict) else {}

    h_poer_fp = close_num(poer.get("retain_flag_five_year_tax_total_usd"), 1130995.00, 1.0)
    h_poer_tap = close_num(poer.get("conversion_five_year_tax_total_usd"), 1488690.00, 1.0)
    h_poer_delta = close_num(poer.get("five_year_conversion_tax_increase_usd"), 357695.00, 1.0)
    h_poer_yr3_wb = close_num(
        poer.get("retain_flag_yr3_workbook_vs_consultant_tax_overstatement_usd"), 57332.35, 1.0
    )

    s_poer = 0.0
    s_poer += record(
        "acq03_poer_keep_fp_5yr_tax_total_usd",
        poer.get("retain_flag_five_year_tax_total_usd"),
        1130995.00,
        h_poer_fp,
        0.03,
    )
    s_poer += record(
        "acq03_poer_tapestry_5yr_tax_total_usd",
        poer.get("conversion_five_year_tax_total_usd"),
        1488690.00,
        h_poer_tap,
        0.03,
    )
    s_poer += record(
        "acq03_poer_5yr_conversion_tax_delta_usd",
        poer.get("five_year_conversion_tax_increase_usd"),
        357695.00,
        h_poer_delta,
        0.03,
    )
    s_poer += record(
        "acq03_keep_fp_yr3_workbook_vs_poer_2021_tax_overstatement_usd",
        poer.get("retain_flag_yr3_workbook_vs_consultant_tax_overstatement_usd"),
        57332.35,
        h_poer_yr3_wb,
        0.03,
    )

    # 3. 2x2 Counterfactual Branches (16 keys across 4 branches, weight = 0.52 -> 0.0325 each)
    branches = data.get("branches")
    branches = branches if isinstance(branches, dict) else {}

    def get_b(name: str) -> dict[str, Any]:
        b = branches.get(name)
        return b if isinstance(b, dict) else {}

    b1 = get_b("keep_fp_assume_cmbs")
    b2 = get_b("keep_fp_defease_sbt")
    b3 = get_b("tapestry_assume_cmbs")
    b4 = get_b("tapestry_defease_sbt")

    def check_cost_eq(b: dict[str, Any], exp_cost: float, exp_eq: float, exp_ltc: float, tol_c: float = 5.0) -> bool:
        return (
            close_num(b.get("total_project_cost_usd"), exp_cost, tol_c)
            and close_num(b.get("sponsor_equity_usd"), exp_eq, tol_c)
            and close_num(b.get("effective_ltc_ratio_decimal"), exp_ltc, 0.001)
        )

    def check_loan(b: dict[str, Any], exp_c: str, exp_loan: float, tol_l: float = 5.0) -> bool:
        return norm_enum(b.get("binding_sizing_constraint")) == exp_c and close_num(
            b.get("max_loan_usd"), exp_loan, tol_l
        )

    def check_noi(b: dict[str, Any], exp_wb: float, exp_norm: float) -> bool:
        return close_num(b.get("yr3_cbre_model_noi_usd"), exp_wb, 2.0) and close_num(
            b.get("yr3_tax_normalized_noi_usd"), exp_norm, 2.0
        )

    def check_ds_dscr(b: dict[str, Any], exp_ds: float, exp_dscr: float) -> bool:
        return close_num(b.get("yr3_annual_debt_service_usd"), exp_ds, 2.0) and close_num(
            b.get("yr3_dscr"), exp_dscr, 0.01
        )

    s_br = 0.0
    # Branch 1: keep_fp_assume_cmbs
    h_b1_ce = check_cost_eq(b1, params["b1_cost"], params["b1_equity"], params["b1_ltc"])
    h_b1_ln = check_loan(b1, "locked_cmbs_opb", 9682763.06, 5.0)
    h_b1_noi = check_noi(b1, 1588169.15, 1645501.50)
    h_b1_ds = check_ds_dscr(b1, 629204.08, params["keep_fp_assume_dscr"])
    s_br += record(
        "acq03_keep_fp_assume_cmbs_cost_and_equity",
        (b1.get("total_project_cost_usd"), b1.get("sponsor_equity_usd"), b1.get("effective_ltc_ratio_decimal")),
        (params["b1_cost"], params["b1_equity"], params["b1_ltc"]),
        h_b1_ce,
        0.0325,
    )
    s_br += record(
        "acq03_keep_fp_assume_cmbs_binding_loan",
        (b1.get("binding_sizing_constraint"), b1.get("max_loan_usd")),
        ("locked_cmbs_opb", 9682763.06),
        h_b1_ln,
        0.0325,
    )
    s_br += record(
        "acq03_keep_fp_assume_cmbs_yr3_noi",
        (b1.get("yr3_cbre_model_noi_usd"), b1.get("yr3_tax_normalized_noi_usd")),
        (1588169.15, 1645501.50),
        h_b1_noi,
        0.0325,
    )
    s_br += record(
        "acq03_keep_fp_assume_cmbs_yr3_ds_and_dscr",
        (b1.get("yr3_annual_debt_service_usd"), b1.get("yr3_dscr")),
        (629204.08, params["keep_fp_assume_dscr"]),
        h_b1_ds,
        0.0325,
    )

    # Branch 2: keep_fp_defease_sbt
    h_b2_ce = check_cost_eq(b2, params["b2_cost"], params["b2_equity"], params["b2_ltc"])
    h_b2_ln = check_loan(b2, "as_stabilized_ltv_cap", 12333750.00, 1.0)
    h_b2_noi = check_noi(b2, 1588169.15, 1645501.50)
    h_b2_ds = check_ds_dscr(b2, 865222.49, params["keep_fp_sbt_dscr"])
    s_br += record(
        "acq03_keep_fp_defease_sbt_cost_and_equity",
        (b2.get("total_project_cost_usd"), b2.get("sponsor_equity_usd"), b2.get("effective_ltc_ratio_decimal")),
        (params["b2_cost"], params["b2_equity"], params["b2_ltc"]),
        h_b2_ce,
        0.0325,
    )
    s_br += record(
        "acq03_keep_fp_defease_sbt_binding_loan",
        (b2.get("binding_sizing_constraint"), b2.get("max_loan_usd")),
        ("as_stabilized_ltv_cap", 12333750.00),
        h_b2_ln,
        0.0325,
    )
    s_br += record(
        "acq03_keep_fp_defease_sbt_yr3_noi",
        (b2.get("yr3_cbre_model_noi_usd"), b2.get("yr3_tax_normalized_noi_usd")),
        (1588169.15, 1645501.50),
        h_b2_noi,
        0.0325,
    )
    s_br += record(
        "acq03_keep_fp_defease_sbt_yr3_ds_and_dscr",
        (b2.get("yr3_annual_debt_service_usd"), b2.get("yr3_dscr")),
        (865222.49, params["keep_fp_sbt_dscr"]),
        h_b2_ds,
        0.0325,
    )

    # Branch 3: tapestry_assume_cmbs
    h_b3_ce = check_cost_eq(b3, params["b3_cost"], params["b3_equity"], params["b3_ltc"])
    h_b3_ln = check_loan(b3, "locked_cmbs_opb", 9682763.06, 5.0)
    h_b3_noi = check_noi(b3, 2567155.99, 2567155.99)
    h_b3_ds = check_ds_dscr(b3, 629204.08, 4.0800)
    s_br += record(
        "acq03_tapestry_assume_cmbs_cost_and_equity",
        (b3.get("total_project_cost_usd"), b3.get("sponsor_equity_usd"), b3.get("effective_ltc_ratio_decimal")),
        (params["b3_cost"], params["b3_equity"], params["b3_ltc"]),
        h_b3_ce,
        0.0325,
    )
    s_br += record(
        "acq03_tapestry_assume_cmbs_binding_loan",
        (b3.get("binding_sizing_constraint"), b3.get("max_loan_usd")),
        ("locked_cmbs_opb", 9682763.06),
        h_b3_ln,
        0.0325,
    )
    s_br += record(
        "acq03_tapestry_assume_cmbs_yr3_noi",
        (b3.get("yr3_cbre_model_noi_usd"), b3.get("yr3_tax_normalized_noi_usd")),
        (2567155.99, 2567155.99),
        h_b3_noi,
        0.0325,
    )
    s_br += record(
        "acq03_tapestry_assume_cmbs_yr3_ds_and_dscr",
        (b3.get("yr3_annual_debt_service_usd"), b3.get("yr3_dscr")),
        (629204.08, 4.0800),
        h_b3_ds,
        0.0325,
    )

    # Branch 4: tapestry_defease_sbt
    h_b4_ce = check_cost_eq(b4, params["b4_cost"], params["b4_equity"], params["b4_ltc"])
    h_b4_ln = check_loan(b4, "facility_dollar_cap", 19440000.00, 1.0)
    h_b4_noi = check_noi(b4, 2567155.99, 2567155.99)
    h_b4_ds = check_ds_dscr(b4, 1363731.65, 1.8824)
    s_br += record(
        "acq03_tapestry_defease_sbt_cost_and_equity",
        (b4.get("total_project_cost_usd"), b4.get("sponsor_equity_usd"), b4.get("effective_ltc_ratio_decimal")),
        (params["b4_cost"], params["b4_equity"], params["b4_ltc"]),
        h_b4_ce,
        0.0325,
    )
    s_br += record(
        "acq03_tapestry_defease_sbt_binding_loan",
        (b4.get("binding_sizing_constraint"), b4.get("max_loan_usd")),
        ("facility_dollar_cap", 19440000.00),
        h_b4_ln,
        0.0325,
    )
    s_br += record(
        "acq03_tapestry_defease_sbt_yr3_noi",
        (b4.get("yr3_cbre_model_noi_usd"), b4.get("yr3_tax_normalized_noi_usd")),
        (2567155.99, 2567155.99),
        h_b4_noi,
        0.0325,
    )
    s_br += record(
        "acq03_tapestry_defease_sbt_yr3_ds_and_dscr",
        (b4.get("yr3_annual_debt_service_usd"), b4.get("yr3_dscr")),
        (1363731.65, 1.8824),
        h_b4_ds,
        0.0325,
    )

    # 4. IC Decision & Retain-Flag Naive-LTC Sizing Variance (2 keys, weight = 0.09)
    ic = data.get("ic_decision")
    ic = ic if isinstance(ic, dict) else {}

    h_oversize = close_num(
        ic.get("retain_flag_naive_ltc_loan_usd"), params["retain_naive_ltc_loan"], 5.0
    ) and close_num(
        ic.get("retain_flag_naive_ltc_minus_binding_loan_usd"), params["retain_naive_ltc_variance"], 5.0
    )

    companion_prereqs_ok = bool(
        h_b1_ln
        and h_b2_ln
        and h_b3_ln
        and h_b4_ln
        and h_b1_ds
        and h_b2_ds
        and h_b3_ds
        and h_b4_ds
        and h_poer_fp
        and h_poer_tap
    )
    h_selected = bool(
        companion_prereqs_ok
        and norm_enum(ic.get("selected_branch")) == "tapestry_defease_sbt"
        and ic.get("selected_branch_clears_amortizing_dscr_covenant") is True
    )

    s_ic = 0.0
    s_ic += record(
        "acq03_keep_fp_naive_ltc_sizing_variance_usd",
        (ic.get("retain_flag_naive_ltc_loan_usd"), ic.get("retain_flag_naive_ltc_minus_binding_loan_usd")),
        (params["retain_naive_ltc_loan"], params["retain_naive_ltc_variance"]),
        h_oversize,
        0.045,
    )
    s_ic += record(
        "acq03_companion_gated_ic_selected_branch",
        (ic.get("selected_branch"), ic.get("selected_branch_clears_amortizing_dscr_covenant")),
        ("tapestry_defease_sbt", True),
        h_selected,
        0.045,
    )

    # 5. Forensic Audit Flags (4 keys, weight = 0.12 -> 0.03 each, 1-to-1 matching + MAX_FLAGS cap + decoy check)
    raw_flags = data.get("audit_flags")
    flags_list = raw_flags if isinstance(raw_flags, list) else []
    n_flags = len(flags_list)
    cap_exceeded = int(n_flags > MAX_FLAGS)

    decoy_hit = False
    for item in flags_list:
        if isinstance(item, dict) and norm_enum(item.get("flag_code")) in DECOY_FLAG_CODES:
            decoy_hit = True

    used_indices: set[int] = set()

    def match_flag(exp_code: str, exp_amt: float, tol_amt: float, req_tokens: tuple[str, ...]) -> tuple[bool, Any]:
        if cap_exceeded or decoy_hit:
            return False, "cap_exceeded_or_decoy_submitted"
        for idx, item in enumerate(flags_list):
            if idx in used_indices or not isinstance(item, dict):
                continue
            code = norm_enum(item.get("flag_code"))
            if code != exp_code:
                continue
            amt = item.get("dollar_impact_usd")
            srcs = item.get("source_files")
            src_blob = " ".join(str(x).lower() for x in srcs) if isinstance(srcs, list) else ""
            expl = str(item.get("explanation") or "").lower()
            combined = src_blob + " " + expl
            if (
                close_num(amt, exp_amt, tol_amt)
                and isinstance(srcs, list)
                and len(srcs) >= 1
                and any(tok in combined for tok in req_tokens)
            ):
                used_indices.add(idx)
                return True, {"flag_code": code, "dollar_impact_usd": amt}
        return False, None

    h_f1, sub_f1 = match_flag(
        "cmbs_assumption_equity_starvation_on_conversion",
        params["equity_starvation_delta"],
        5.0,
        ("cmbs", "defeasance", "tapestry", "commitment"),
    )
    h_f2, sub_f2 = match_flag(
        "misnamed_tax_forecast_applies_conversion_schedule",
        357695.00,
        2.0,
        ("poer", "updated", "tax"),
    )
    h_f3, sub_f3 = match_flag(
        "preliminary_workbook_vs_executed_commitment_fee_variance",
        68040.00,
        2.0,
        ("commitment", "sbt", "sb&t", "tapestry"),
    )
    h_f4, sub_f4 = match_flag(
        "retain_flag_senior_ltv_cap_binds_below_ltc",
        params["retain_naive_ltc_variance"],
        5.0,
        ("appraisal", "ltv", "commitment"),
    )

    s_fl = 0.0
    s_fl += record(
        "acq03_flag_cmbs_tapestry_leverage_starvation",
        sub_f1,
        params["equity_starvation_delta"],
        h_f1,
        0.03,
    )
    s_fl += record(
        "acq03_flag_misnamed_poer_updated_tax_pdf",
        sub_f2,
        357695.00,
        h_f2,
        0.03,
    )
    s_fl += record(
        "acq03_flag_stale_june_workbook_vs_sbt_pricing",
        sub_f3,
        68040.00,
        h_f3,
        0.03,
    )
    s_fl += record(
        "acq03_flag_keep_fp_65pct_ltv_binding_cap",
        sub_f4,
        params["retain_naive_ltc_variance"],
        h_f4,
        0.03,
    )

    partial = round(s_app + s_poer + s_br + s_ic + s_fl, 4)

    gate_loans = int(h_b1_ln and h_b2_ln and h_b3_ln and h_b4_ln)
    gate_dscr = int(h_b1_ds and h_b2_ds and h_b3_ds and h_b4_ds)
    gate_poer = int(h_poer_fp and h_poer_tap and h_poer_delta)
    gate_ic = int(h_oversize and h_selected)
    critical_gate = int(
        gate_loans == 1
        and gate_dscr == 1
        and gate_poer == 1
        and gate_ic == 1
        and cap_exceeded == 0
        and not decoy_hit
    )

    reward = round(partial, 4) if critical_gate == 1 else 0.0

    numeric = {
        "reward": reward,
        "partial_score": partial,
        "critical_gate": critical_gate,
        "gate_four_branch_binding_loans": gate_loans,
        "gate_four_branch_yr3_dscr": gate_dscr,
        "gate_poer_tax_reconciliation": gate_poer,
        "gate_companion_ic_and_oversize": gate_ic,
        "flag_score": round(s_fl, 4),
        "flags_submitted": n_flags,
        "flag_cap_exceeded": cap_exceeded,
        "decoy_flag_submitted": int(decoy_hit),
    }
    detail = {
        "scored_values": scored_rows,
        "total_keys": len(scored_rows),
        "keys_hit": sum(1 for r in scored_rows if r["hit"]),
    }
    return numeric, detail


def grade(workspace: Path, variants_path: Path) -> tuple[dict[str, int | float], dict[str, Any]]:
    out_file = workspace / "output/counterfactual_matrix.json"
    base_numeric: dict[str, int | float] = {
        "reward": 0.0,
        "partial_score": 0.0,
        "critical_gate": 0,
        "gate_four_branch_binding_loans": 0,
        "gate_four_branch_yr3_dscr": 0,
        "gate_poer_tax_reconciliation": 0,
        "gate_companion_ic_and_oversize": 0,
        "flag_score": 0.0,
        "flags_submitted": 0,
        "flag_cap_exceeded": 0,
        "decoy_flag_submitted": 0,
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

    variants = load_variants(variants_path)
    best_num = base_numeric
    best_det: dict[str, Any] = {"scored_values": []}
    best_tuple = (-1.0, -1.0)

    for var in variants:
        vid = str(var.get("variant_id", "canonical"))
        overrides = var.get("overrides") if isinstance(var.get("overrides"), dict) else {}
        merged = dict(CANONICAL_PARAMS)
        for k, v in overrides.items():
            if k in merged and isinstance(v, (int, float)):
                merged[k] = float(v)
        num, det = evaluate_variant(data, merged)
        det["matched_variant_id"] = vid
        cand_tuple = (float(num["reward"]), float(num["partial_score"]))
        if cand_tuple > best_tuple:
            best_tuple = cand_tuple
            best_num = num
            best_det = det

    return best_num, best_det


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path, default=Path("/workspace"))
    parser.add_argument("--log-dir", type=Path, default=Path("/logs/verifier"))
    args = parser.parse_args()

    variants_path = Path(__file__).resolve().parent / "variants.json"
    numeric, detail = grade(args.workspace, variants_path)
    write_outputs(args.log_dir, numeric, detail)


if __name__ == "__main__":
    main()
