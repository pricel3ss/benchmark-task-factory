#!/usr/bin/env python3
"""6-layer deterministic verifier for knox-exit-07-spv-entity-waterfall-and-capital-ledger.

Layers:
  1. Poisoned-cache headless LibreOffice recalculation on a throwaway copy (never trusts stored <v>).
  2. XML <f> formula-integrity check across all 26 periods of 'Waterfall' (230+ formula cells) and 'Feeder_Allocation'.
  3. Exact recalculated workbook waterfall & 3-feeder allocation values.
  4. 3 orthogonal Tickmark driver perturbations:
     - Perturbation A ('Waterfall'!C3 hurdle 0.08 -> 0.09): Pref Paid rises to $8,157,722.04, GP Promote drops to $238,401.96!
     - Perturbation B ('Waterfall'!D33 final exit +$2.0M): Residual rises +$2.0M, GP Promote rises +$400k to $862,729.21!
     - Perturbation C ('Feeder_Allocation'!C6:C8 reweighted 0.50 / 0.10 / 0.40): All feeder allocations cascade dynamically!
  5. Structured JSON partnership accounting & governance audit accuracy.
  6. Companion-gated governance_and_ledger_flags & waterfall_audit_determination check.
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
OUT_XLSX = WORKSPACE / "output/feeder_waterfall_schedule.xlsx"
OUT_JSON = WORKSPACE / "output/fund_waterfall_audit.json"

XL_HOME = os.environ.get("XL_HOME", "/opt/xl")
if not Path(XL_HOME).is_dir():
    for cand in (
        WORKSPACE / "tools/xl",
        Path(__file__).resolve().parent.parent / "environment/tools/xl",
    ):
        if cand.is_dir():
            XL_HOME = str(cand)
            break
sys.path.insert(0, XL_HOME)
import xl  # type: ignore  # noqa: E402


REQUIRED_WF_FORMULAS = (
    [f"{col}{r}" for r in range(9, 34) for col in ("E", "F", "G", "H", "I", "J", "K", "L", "M")]
    + ["H8", "I8", "J8", "K8", "L8", "M8"]
    + ["D34", "I34", "J34", "K34", "C36", "C37", "C38", "C39", "C40", "C41"]
)

REQUIRED_FA_FORMULAS = (
    [f"{col}{r}" for r in (6, 7, 8, 9) for col in ("D", "E", "F", "G")] + ["C9"]
)

EXPECTED_WF_VALUES: dict[str, tuple[float, float]] = {
    "C3": (0.08, 1e-6),
    "C4": (365.0, 1e-6),
    "C5": (0.20, 1e-6),
    "D34": (9349731.82, 0.05),
    "I34": (7036085.78, 0.50),
    "J34": (12574331.21, 0.05),
    "K34": (2313646.04, 0.50),
    "C36": (12574331.21, 0.05),
    "C37": (21924063.03, 0.05),
    "C38": (0.100065, 1.5e-5),
    "C39": (1.743557, 1.5e-4),
    "C40": (462729.21, 0.25),
    "C41": (21461333.82, 0.50),
    "L33": (0.00, 0.05),
    "M33": (0.00, 0.05),
}

EXPECTED_FA_VALUES: dict[str, tuple[float, float]] = {
    "C6": (0.63, 1e-6),
    "C7": (0.01, 1e-6),
    "C8": (0.36, 1e-6),
    "C9": (1.00, 1e-6),
    "D6": (7921828.66, 0.50),
    "D7": (125743.31, 0.50),
    "D8": (4526759.24, 0.50),
    "E6": (13812159.71, 0.50),
    "E7": (219240.63, 0.50),
    "E8": (7892662.69, 0.50),
    "F6": (5890331.05, 0.50),
    "F7": (93497.32, 0.50),
    "F8": (3365903.46, 0.50),
    "G6": (291519.40, 0.50),
    "G7": (4627.29, 0.50),
    "G8": (166582.52, 0.50),
}

ALLOWED_FLAGS = {
    "ARCHIVED_2022_VALUATION_EXCEEDED_HURDLE",
    "ARCHIVED_2022_VALUATION_NEGATIVE_XIRR",
    "GROSS_VS_NET_TRIAL_BALANCE_EQUITY_OFFSET",
    "HISTORICAL_REIMBURSEMENT_NETTED_IN_MONTHLY_ROLLUP",
    "INTERCOMPANY_ADVANCE_OMITTED_FROM_2025_PROCEEDS_WALK",
    "PROPERTY_SPV_EMBEDDED_PROMOTE_WATERFALL",
    "SINGLE_MEMBER_PASS_THROUGH_SPV_STRUCTURE",
    "TRIAL_BALANCE_NET_INVESTED_EQUITY_MISMATCH",
    "UNIFORM_EQUAL_FEEDER_OWNERSHIP_SHARES",
}

EXPECTED_FLAGS = {
    "ARCHIVED_2022_VALUATION_NEGATIVE_XIRR",
    "GROSS_VS_NET_TRIAL_BALANCE_EQUITY_OFFSET",
    "HISTORICAL_REIMBURSEMENT_NETTED_IN_MONTHLY_ROLLUP",
    "INTERCOMPANY_ADVANCE_OMITTED_FROM_2025_PROCEEDS_WALK",
    "SINGLE_MEMBER_PASS_THROUGH_SPV_STRUCTURE",
}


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
            clean_numeric[k] = float(v)
    (LOG_DIR / "reward.json").write_text(json.dumps(clean_numeric, indent=2) + "\n", encoding="utf-8")
    (LOG_DIR / "reward_detail.json").write_text(
        json.dumps({"numeric": clean_numeric, "detail": detail}, indent=2) + "\n",
        encoding="utf-8",
    )
    (LOG_DIR / "reward.txt").write_text(f"{clean_numeric['reward']}\n", encoding="utf-8")
    print(json.dumps(clean_numeric, indent=2))


def poison_and_recalc(xlsx_path: Path) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, str]], dict[str, Any]]:
    with tempfile.TemporaryDirectory(prefix="grade_exit07_") as td:
        tmp_xlsx = Path(td) / "poisoned.xlsx"
        shutil.copy2(xlsx_path, tmp_xlsx)
        book = xl.Book(tmp_xlsx)
        for req_s in ("Waterfall", "Feeder_Allocation"):
            if req_s not in book.sheets:
                raise RuntimeError(f"Missing required sheet {req_s!r}")
        poison_all: dict[str, dict[tuple[int, int], float]] = {}
        for s in book.sheets:
            pmap = {pos: -999999999.99 for pos, rec in book.cells(s).items() if rec["f"] is not None}
            if pmap:
                poison_all[s] = pmap
        if poison_all:
            book.store_results(poison_all)
            book.save(tmp_xlsx)

        results, info = xl.recalculate(tmp_xlsx, iterate=False)
        reloaded = xl.Book(tmp_xlsx)
        vals_out: dict[str, dict[str, Any]] = {}
        forms_out: dict[str, dict[str, str]] = {}
        for s in reloaded.sheets:
            calc = results.get(s, {})
            sv: dict[str, Any] = {}
            sf: dict[str, str] = {}
            for pos, rec in reloaded.cells(s).items():
                ref = xl.a1(*pos)
                if rec["f"] is not None:
                    sf[ref] = rec["f"]
                    sv[ref] = calc.get(pos)
                else:
                    sv[ref] = xl.stored(rec)
            vals_out[s] = sv
            forms_out[s] = sf
        return vals_out, forms_out, info


def main() -> None:
    numeric: dict[str, float | int] = {
        "reward": 0.0,
        "partial_score": 0.0,
        "gate_formula_integrity": 0,
        "gate_workbook_values": 0,
        "gate_tickmark_perturbations": 0,
        "gate_json_audit": 0,
        "gate_governance_and_flags": 0,
    }
    detail: dict[str, Any] = {}

    if not OUT_XLSX.is_file() or not OUT_JSON.is_file():
        detail["fatal"] = f"Missing deliverable(s): xlsx={OUT_XLSX.is_file()}, json={OUT_JSON.is_file()}"
        write_results(numeric, detail)
        return

    try:
        raw_json = OUT_JSON.read_text(encoding="utf-8")
        if len(raw_json) > 200_000:
            detail["fatal"] = "JSON deliverable exceeds 200 KB anti-dump limit"
            write_results(numeric, detail)
            return
        doc = json.loads(raw_json)
    except Exception as exc:
        detail["fatal"] = f"Invalid JSON: {exc}"
        write_results(numeric, detail)
        return

    if not isinstance(doc, dict):
        detail["fatal"] = "Top-level JSON must be an object"
        write_results(numeric, detail)
        return

    try:
        wb_vals, wb_forms, recalc_info = poison_and_recalc(OUT_XLSX)
    except Exception as exc:
        detail["fatal"] = f"Workbook recalculation failed: {exc}"
        write_results(numeric, detail)
        return

    wf_vals = wb_vals["Waterfall"]
    wf_forms = wb_forms["Waterfall"]
    fa_vals = wb_vals["Feeder_Allocation"]
    fa_forms = wb_forms["Feeder_Allocation"]

    # Gate 1: XML <f> formula integrity across all 240+ required calculated cells
    miss_wf = [c for c in REQUIRED_WF_FORMULAS if not wf_forms.get(c)]
    miss_fa = [c for c in REQUIRED_FA_FORMULAS if not fa_forms.get(c)]
    formula_errors = [
        f"{s}!{c}"
        for s, sv in wb_vals.items()
        for c, v in sv.items()
        if isinstance(v, dict) and "error" in v
    ]
    g1_ok = (len(miss_wf) == 0) and (len(miss_fa) == 0) and (len(formula_errors) == 0)
    numeric["gate_formula_integrity"] = int(g1_ok)
    detail["gate_formula_integrity"] = {
        "ok": g1_ok,
        "missing_waterfall_formulas_count": len(miss_wf),
        "missing_waterfall_examples": miss_wf[:10],
        "missing_feeder_formulas": miss_fa,
        "formula_errors": formula_errors[:10],
        "recalc_seconds": recalc_info.get("seconds"),
    }

    # Gate 2: Poisoned-cache recalculated workbook values
    val_mismatches: dict[str, Any] = {}
    for cref, (exp_v, tol) in EXPECTED_WF_VALUES.items():
        if not close_num(wf_vals.get(cref), exp_v, tol):
            val_mismatches[f"Waterfall!{cref}"] = {"got": wf_vals.get(cref), "expected": exp_v}
    for cref, (exp_v, tol) in EXPECTED_FA_VALUES.items():
        if not close_num(fa_vals.get(cref), exp_v, tol):
            val_mismatches[f"Feeder_Allocation!{cref}"] = {"got": fa_vals.get(cref), "expected": exp_v}

    g2_ok = len(val_mismatches) == 0
    numeric["gate_workbook_values"] = int(g2_ok)
    detail["gate_workbook_values"] = {"ok": g2_ok, "mismatches": val_mismatches}

    # Gate 3: 3 Orthogonal Tickmark Live-Model Perturbations
    pert_specs = [
        {
            "name": "hurdle_rate_8pct_to_9pct",
            "edits": [("Waterfall", "C3", 0.09)],
            "expected": {
                ("Waterfall", "I34"): (8157722.04, 1.00),
                ("Waterfall", "J34"): (12574331.21, 0.05),
                ("Waterfall", "K34"): (1192009.78, 1.00),
                ("Waterfall", "C40"): (238401.96, 0.50),
                ("Feeder_Allocation", "G6"): (150193.23, 0.50),
            },
        },
        {
            "name": "exit_proceeds_plus_2m",
            "edits": [("Waterfall", "D33", 20833075.38)],
            "expected": {
                ("Waterfall", "D34"): (11349731.82, 0.05),
                ("Waterfall", "I34"): (7036085.78, 0.50),
                ("Waterfall", "K34"): (4313646.04, 0.50),
                ("Waterfall", "C40"): (862729.21, 0.25),
                ("Feeder_Allocation", "F6"): (7150331.05, 0.50),
                ("Feeder_Allocation", "G6"): (543519.40, 0.50),
            },
        },
        {
            "name": "feeder_reweight_50_10_40",
            "edits": [
                ("Feeder_Allocation", "C6", 0.50),
                ("Feeder_Allocation", "C7", 0.10),
                ("Feeder_Allocation", "C8", 0.40),
            ],
            "expected": {
                ("Feeder_Allocation", "F6"): (4674865.91, 0.50),
                ("Feeder_Allocation", "F7"): (934973.18, 0.50),
                ("Feeder_Allocation", "F8"): (3739892.73, 0.50),
                ("Feeder_Allocation", "G6"): (231364.60, 0.50),
                ("Feeder_Allocation", "G7"): (46272.92, 0.50),
                ("Feeder_Allocation", "G8"): (185091.68, 0.50),
            },
        },
    ]

    pert_results: dict[str, Any] = {}
    g3_ok = True
    for pert in pert_specs:
        pname = pert["name"]
        try:
            with tempfile.TemporaryDirectory(prefix=f"pert07_{pname}_") as td:
                p_xlsx = Path(td) / "perturbed.xlsx"
                shutil.copy2(OUT_XLSX, p_xlsx)
                pbook = xl.Book(p_xlsx)
                per_sheet: dict[str, dict[tuple[int, int], tuple[str, float]]] = {}
                for sname, cref, new_v in pert["edits"]:
                    _, ci, ri, _, _ = xl.split_ref(f"'{sname}'!{cref}")
                    per_sheet.setdefault(sname, {})[(ci, ri)] = ("n", new_v)
                for sname, sedits in per_sheet.items():
                    pbook.set_cells(sname, sedits)
                pbook.save(p_xlsx)
                p_vals, _, _ = poison_and_recalc(p_xlsx)
                bad = {}
                for (sname, cref), (exp_v, tol) in pert["expected"].items():
                    got_p = p_vals.get(sname, {}).get(cref)
                    if not close_num(got_p, exp_v, tol):
                        bad[f"{sname}!{cref}"] = {"got": got_p, "expected": exp_v}
                pok = len(bad) == 0
                pert_results[pname] = {"ok": pok, "mismatches": bad}
                if not pok:
                    g3_ok = False
        except Exception as exc:
            pert_results[pname] = {"ok": False, "error": str(exc)}
            g3_ok = False

    numeric["gate_tickmark_perturbations"] = int(g3_ok)
    detail["gate_tickmark_perturbations"] = {"ok": g3_ok, "perturbations": pert_results}

    # Gate 4: Structured JSON partnership accounting & governance audit
    s1 = doc.get("entity_and_feeder_governance") if isinstance(doc.get("entity_and_feeder_governance"), dict) else {}
    s2 = doc.get("capital_ledger_and_intercompany_reconciliation") if isinstance(doc.get("capital_ledger_and_intercompany_reconciliation"), dict) else {}
    s3 = doc.get("reported_full_cycle_returns_and_posed_waterfall") if isinstance(doc.get("reported_full_cycle_returns_and_posed_waterfall"), dict) else {}
    s4 = doc.get("governance_and_audit_determination") if isinstance(doc.get("governance_and_audit_determination"), dict) else {}

    fshares = s1.get("feeder_ownership_shares_decimal") if isinstance(s1.get("feeder_ownership_shares_decimal"), dict) else {}
    falloc = s3.get("feeder_pre_promote_net_profit_allocations_usd") if isinstance(s3.get("feeder_pre_promote_net_profit_allocations_usd"), dict) else {}

    g4_checks = {
        "spv_formation_state": norm_str(s1.get("spv_formation_state")).lower() in ("georgia", "ga"),
        "spv_has_property_level_promote": s1.get("spv_has_property_level_promote") is False,
        "sole_member_of_spv": "peachtree hotel value & income fund general partnership ii" in norm_str(s1.get("sole_member_of_spv")).lower(),
        "share_fund_ii_lp": close_num(fshares.get("peachtree_hotel_value_and_income_fund_ii_lp"), 0.63, 1e-6),
        "share_ria_lp": close_num(fshares.get("peachtree_hotel_value_and_income_fund_ii_ria_lp"), 0.01, 1e-6),
        "share_core_lp": close_num(fshares.get("phg_vi_core_investor_ii_lp"), 0.36, 1e-6),
        "feeder_internal_lp_share_decimal": close_num(s1.get("feeder_internal_lp_share_decimal"), 0.99, 1e-6),
        "feeder_internal_gp_share_decimal": close_num(s1.get("feeder_internal_gp_share_decimal"), 0.01, 1e-6),
        "netted_reimbursement_month_yyyy_mm": norm_str(s2.get("netted_reimbursement_month_yyyy_mm")) == "2020-04",
        "netted_month_gross_positive_receipt_usd": close_num(s2.get("netted_month_gross_positive_receipt_usd"), 945274.95, 0.05),
        "netted_month_same_month_contributions_usd": close_num(abs(float(s2.get("netted_month_same_month_contributions_usd", 0.0))) if is_num(s2.get("netted_month_same_month_contributions_usd")) else None, 296512.86, 0.05),
        "netted_month_reported_2025_cash_flow_usd": close_num(s2.get("netted_month_reported_2025_cash_flow_usd"), 648762.09, 0.05),
        "trial_balance_pre_exit_contributions_variance_usd": close_num(abs(float(s2.get("trial_balance_pre_exit_contributions_variance_usd", 0.0))) if is_num(s2.get("trial_balance_pre_exit_contributions_variance_usd")) else None, 1048762.21, 0.50),
        "trial_balance_pre_exit_distributions_variance_usd": close_num(abs(float(s2.get("trial_balance_pre_exit_distributions_variance_usd", 0.0))) if is_num(s2.get("trial_balance_pre_exit_distributions_variance_usd")) else None, 1048761.65, 0.50),
        "trial_balance_net_pre_exit_invested_equity_usd": close_num(s2.get("trial_balance_net_pre_exit_invested_equity_usd"), 9483343.00, 0.50),
        "xirr_schedule_net_pre_exit_invested_equity_usd": close_num(s2.get("xirr_schedule_net_pre_exit_invested_equity_usd"), 9483343.56, 0.50),
        "archived_2022_intercompany_payable_balance_usd": close_num(abs(float(s2.get("archived_2022_intercompany_payable_balance_usd", 0.0))) if is_num(s2.get("archived_2022_intercompany_payable_balance_usd")) else None, 611629.00, 0.05),
        "archived_2022_valuation_price_usd": close_num(s2.get("archived_2022_valuation_price_usd"), 29000000.00, 1.00),
        "archived_2022_projected_xirr_decimal": close_num(s2.get("archived_2022_projected_xirr_decimal"), -0.099084, 2e-4),
        "archived_2022_projected_equity_multiple_x": close_num(s2.get("archived_2022_projected_equity_multiple_x"), 0.694366, 1e-3),
        "reported_total_contributions_usd": close_num(abs(float(s3.get("reported_total_contributions_usd", 0.0))) if is_num(s3.get("reported_total_contributions_usd")) else None, 12574331.21, 0.05),
        "reported_total_distributions_usd": close_num(s3.get("reported_total_distributions_usd"), 21924063.03, 0.05),
        "reported_net_profit_usd": close_num(s3.get("reported_net_profit_usd"), 9349731.82, 0.05),
        "reported_gross_xirr_decimal": close_num(s3.get("reported_gross_xirr_decimal"), 0.100065, 1.5e-5),
        "reported_equity_multiple_x": close_num(s3.get("reported_equity_multiple_x"), 1.743557, 1.5e-4),
        "cumulative_compounded_pref_paid_usd": close_num(s3.get("cumulative_compounded_pref_paid_usd"), 7036085.78, 0.50),
        "return_of_capital_paid_usd": close_num(s3.get("return_of_capital_paid_usd"), 12574331.21, 0.05),
        "residual_profit_above_hurdle_usd": close_num(s3.get("residual_profit_above_hurdle_usd"), 2313646.04, 0.50),
        "gp_promote_carry_usd": close_num(s3.get("gp_promote_carry_usd"), 462729.21, 0.25),
        "total_lp_side_distributions_usd": close_num(s3.get("total_lp_side_distributions_usd"), 21461333.82, 0.50),
        "alloc_fund_ii_lp": close_num(falloc.get("peachtree_hotel_value_and_income_fund_ii_lp"), 5890331.05, 0.50),
        "alloc_ria_lp": close_num(falloc.get("peachtree_hotel_value_and_income_fund_ii_ria_lp"), 93497.32, 0.50),
        "alloc_core_lp": close_num(falloc.get("phg_vi_core_investor_ii_lp"), 3365903.46, 0.50),
        "ties_to_workbook_promote": is_num(wf_vals.get("C40")) and close_num(s3.get("gp_promote_carry_usd"), float(wf_vals["C40"]), 0.05),
    }
    g4_ok = all(g4_checks.values())
    numeric["gate_json_audit"] = int(g4_ok)
    detail["gate_json_audit"] = {
        "ok": g4_ok,
        "failed_checks": [k for k, ok in g4_checks.items() if not ok],
    }

    # Gate 5: Companion-gated governance_and_ledger_flags & waterfall_audit_determination
    raw_flags = s4.get("governance_and_ledger_flags")
    flags_valid = isinstance(raw_flags, list) and all(isinstance(x, str) for x in raw_flags)
    got_flags = {norm_str(x) for x in raw_flags} if flags_valid else set()
    no_dup_flags = flags_valid and (len(raw_flags) == len(got_flags))
    unknown_flags = sorted(got_flags - ALLOWED_FLAGS)
    flags_exact = no_dup_flags and (not unknown_flags) and (got_flags == EXPECTED_FLAGS)
    det_ok = norm_str(s4.get("waterfall_audit_determination")) == "ALLOCATE_AT_FEEDER_GP_LEVEL"
    g5_ok = flags_exact and det_ok and g1_ok and g2_ok and g4_ok
    numeric["gate_governance_and_flags"] = int(g5_ok)
    detail["gate_governance_and_flags"] = {
        "ok": g5_ok,
        "flags_exact": flags_exact,
        "unknown_flags": unknown_flags,
        "missing_flags": sorted(EXPECTED_FLAGS - got_flags),
        "false_positive_flags": sorted(got_flags - EXPECTED_FLAGS),
        "determination_ok": det_ok,
    }

    gates = [g1_ok, g2_ok, g3_ok, g4_ok, g5_ok]
    numeric["partial_score"] = round(sum(int(x) for x in gates) / len(gates), 4)
    numeric["reward"] = 1.0 if all(gates) else 0.0
    write_results(numeric, detail)


if __name__ == "__main__":
    main()
