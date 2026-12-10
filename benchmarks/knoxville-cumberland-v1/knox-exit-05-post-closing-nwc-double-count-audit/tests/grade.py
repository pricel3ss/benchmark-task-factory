#!/usr/bin/env python3
"""6-layer deterministic verifier for knox-exit-05-post-closing-nwc-double-count-audit.

Layers:
  1. Poisoned-cache headless LibreOffice recalculation on a throwaway copy (never trusts stored <v>).
  2. XML <f> formula-integrity check across 'SALES ANALYSIS' (including H18, H19, H20, H27, H35, M36, N36, N41, N42)
     plus untouched-cell verification across 'PS BS' (100% intact) and 'SALES ANALYSIS' H11:H17, H30, K11:M35.
  3. Exact recalculated workbook restatement values (accepting $0.50 tolerance on KUB $0.41 Round-It-Up).
  4. 3 orthogonal Tickmark accounting-invariance & waterfall driver perturbations:
     - Perturbation A ('PS BS'!E10 Guest Ledger +$100k): H18 rises +$100k and live H19 drops -$100k -> H27 stays invariant!
     - Perturbation B ('PS BS'!E44 Accrued Property Taxes +$50k): H18 drops -$50k and live H20 rises +$50k -> H27 stays invariant!
     - Perturbation C ('PS BS'!E6 Operating Cash +$200k & 'SALES ANALYSIS'!H30 Holdback +$100k): H27 rises +$200k, H35/M36/N36 rise +$300k, and N41/N42 XIRR/EM recalculate dynamically!
  5. Structured JSON forensic audit accuracy & cross-artifact consistency check.
  6. Companion-gated audit_exception_flags & distribution_gate_decision check.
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
OUT_XLSX = WORKSPACE / "output/Cumberland_House_Restated_Sales_Analysis.xlsx"
OUT_JSON = WORKSPACE / "output/nwc_restatement_audit.json"
SRC_XLSX = WORKSPACE / "dataroom/Asset Sale/09. Sales Analysis/Cumberland House - Final Sales Analysis.xlsx"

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


REQUIRED_SA_FORMULA_CELLS = [
    "H18", "H19", "H20", "H27", "H35", "M36", "N36", "D22", "D23", "D24", "N41", "N42"
]

EXPECTED_SA_VALUES: dict[str, tuple[float, float]] = {
    "H18": (1682990.00, 0.05),
    "H19": (-193133.14, 0.05),
    "H20": (186016.00, 0.05),
    "H21": (-35878.73, 0.50),        # accepts $23,889.00 drafted or $23,888.59 ex $0.41 Round-It-Up
    "H27": (19140079.51, 0.50),
    "H30": (-350000.00, 0.05),
    "H35": (18790079.51, 0.50),
    "M36": (18790079.51, 0.50),
    "N36": (18790079.51, 0.50),
    "N41": (0.099711, 1.5e-5),
    "N42": (1.740138, 1.5e-4),
}

ALLOWED_FLAGS = {
    "TRIAL_BALANCE_NET_PROFIT_IMBALANCE",
    "PARTIAL_CITY_LEDGER_RECEIVABLE_DOUBLE_COUNT",
    "SETTLED_CLOSING_LIABILITIES_DOUBLE_DEDUCTED",
    "UNACCRUED_UTILITY_DRAFT_AND_STUB_OBLIGATION",
    "TRASH_PRORATION_INCLUDES_PRIOR_LATE_CHARGE",
    "GENERAL_HOLDBACK_EXCEEDS_CONTRACTUAL_CAP",
    "NOVEMBER_DELAYED_SETTLEMENT_DATE",
    "FULL_CITY_LEDGER_CONVEYED_AT_CLOSING",
}

EXPECTED_FLAGS = {
    "TRIAL_BALANCE_NET_PROFIT_IMBALANCE",
    "PARTIAL_CITY_LEDGER_RECEIVABLE_DOUBLE_COUNT",
    "SETTLED_CLOSING_LIABILITIES_DOUBLE_DEDUCTED",
    "UNACCRUED_UTILITY_DRAFT_AND_STUB_OBLIGATION",
    "TRASH_PRORATION_INCLUDES_PRIOR_LATE_CHARGE",
    "GENERAL_HOLDBACK_EXCEEDS_CONTRACTUAL_CAP",
}


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def close_num(got: Any, expected: float, tol: float) -> bool:
    return is_num(got) and abs(float(got) - expected) <= tol


def close_num_list(got: Any, expected: list[float], tol: float) -> bool:
    if not isinstance(got, list) or len(got) != len(expected):
        return False
    return all(close_num(g, e, tol) for g, e in zip(got, expected))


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
    with tempfile.TemporaryDirectory(prefix="grade_exit05_") as td:
        tmp_xlsx = Path(td) / "poisoned.xlsx"
        shutil.copy2(xlsx_path, tmp_xlsx)
        book = xl.Book(tmp_xlsx)
        for req_s in ("SALES ANALYSIS", "PS BS"):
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
        "gate_formula_and_untouched": 0,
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

    sa_vals = wb_vals["SALES ANALYSIS"]
    sa_forms = wb_forms["SALES ANALYSIS"]
    ps_vals = wb_vals["PS BS"]

    # Gate 1: XML <f> formula integrity + untouched 'PS BS' & core 'SALES ANALYSIS' cells
    missing_formulas = [c for c in REQUIRED_SA_FORMULA_CELLS if not sa_forms.get(c)]
    # Verify H19 and H20 explicitly reference 'PS BS' cells rather than trivial '=0-193133.14' constants!
    h19_f = (sa_forms.get("H19") or "").upper()
    h20_f = (sa_forms.get("H20") or "").upper()
    refs_ps_bs = ("PS BS" in h19_f) and ("PS BS" in h20_f)
    formula_errors = [
        f"{s}!{c}"
        for s, sv in wb_vals.items()
        for c, v in sv.items()
        if isinstance(v, dict) and "error" in v
    ]

    untouched_bad: list[str] = []
    src_cand = SRC_XLSX if SRC_XLSX.is_file() else (Path(__file__).resolve().parent.parent / "environment/dataroom/Asset Sale/09. Sales Analysis/Cumberland House - Final Sales Analysis.xlsx")
    if src_cand.is_file():
        src_vals, _, _ = poison_and_recalc(src_cand)
        # All 'PS BS' cells must remain 100% untouched
        for ref, orig_v in src_vals["PS BS"].items():
            got_v = ps_vals.get(ref)
            if is_num(orig_v):
                if not close_num(got_v, float(orig_v), 1e-4):
                    untouched_bad.append(f"PS BS!{ref}")
            elif norm_str(got_v) != norm_str(orig_v):
                untouched_bad.append(f"PS BS!{ref}")
        # Core Closing Statement & pre-exit CF rows in 'SALES ANALYSIS' (H11:H18, H30, K11:M35) must stay untouched
        protected_sa = [f"H{r}" for r in range(11, 19)] + ["H30"] + [
            f"{col}{r}" for col in ("K", "L", "M") for r in range(11, 36) if f"{col}{r}" in src_vals["SALES ANALYSIS"]
        ]
        for ref in protected_sa:
            orig_v = src_vals["SALES ANALYSIS"].get(ref)
            got_v = sa_vals.get(ref)
            if is_num(orig_v) and not close_num(got_v, float(orig_v), 0.02):
                untouched_bad.append(f"SALES ANALYSIS!{ref}")

    g1_ok = (len(missing_formulas) == 0) and refs_ps_bs and (len(formula_errors) == 0) and (len(untouched_bad) == 0)
    numeric["gate_formula_and_untouched"] = int(g1_ok)
    detail["gate_formula_and_untouched"] = {
        "ok": g1_ok,
        "missing_formulas": missing_formulas,
        "h19_h20_reference_ps_bs": refs_ps_bs,
        "formula_errors": formula_errors[:10],
        "untouched_bad": untouched_bad[:10],
        "recalc_seconds": recalc_info.get("seconds"),
    }

    # Gate 2: Poisoned-cache recalculated workbook values
    val_mismatches: dict[str, Any] = {}
    for cref, (exp_v, tol) in EXPECTED_SA_VALUES.items():
        got_v = sa_vals.get(cref)
        if not close_num(got_v, exp_v, tol):
            val_mismatches[cref] = {"got": got_v, "expected": exp_v}
    g2_ok = len(val_mismatches) == 0
    numeric["gate_workbook_values"] = int(g2_ok)
    detail["gate_workbook_values"] = {"ok": g2_ok, "mismatches": val_mismatches}

    # Gate 3: 3 Orthogonal Tickmark Perturbations (Testing accounting invariance & end-to-end waterfall liveness)
    base_h27 = float(sa_vals["H27"]) if is_num(sa_vals.get("H27")) else 19140079.51
    base_h35 = float(sa_vals["H35"]) if is_num(sa_vals.get("H35")) else 18790079.51

    pert_specs = [
        {
            "name": "transferred_guest_ledger_invariance",
            "edits": [("PS BS", "E10", 125824.0)],  # +$100k on Guest Ledger -> H18 +$100k, H19 -$100k -> H27 invariant!
            "expected_sa": {
                "H18": (1782990.00, 0.05),
                "H19": (-293133.14, 0.05),
                "H27": (base_h27, 0.05),
                "H35": (base_h35, 0.05),
            },
        },
        {
            "name": "settled_accrued_prop_tax_invariance",
            "edits": [("PS BS", "E44", 225085.0)],  # +$50k on Accrued Prop Tax -> H18 -$50k, H20 +$50k -> H27 invariant!
            "expected_sa": {
                "H18": (1632990.00, 0.05),
                "H20": (236016.00, 0.05),
                "H27": (base_h27, 0.05),
                "H35": (base_h35, 0.05),
            },
        },
        {
            "name": "retained_operating_cash_and_holdback_cascade",
            "edits": [("PS BS", "E6", 871479.0), ("SALES ANALYSIS", "H30", -250000.0)],  # +$200k cash, +$100k holdback release
            "expected_sa": {
                "H18": (1882990.00, 0.05),
                "H19": (-193133.14, 0.05),
                "H20": (186016.00, 0.05),
                "H27": (base_h27 + 200000.0, 0.05),
                "H35": (base_h35 + 300000.0, 0.05),
                "M36": (base_h35 + 300000.0, 0.05),
                "N36": (base_h35 + 300000.0, 0.05),
                "N42": (1.763996, 2e-4),
            },
        },
    ]

    pert_results: dict[str, Any] = {}
    g3_ok = True
    for pert in pert_specs:
        pname = pert["name"]
        try:
            with tempfile.TemporaryDirectory(prefix=f"pert05_{pname}_") as td:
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
                p_sa = p_vals["SALES ANALYSIS"]
                bad = {}
                for cref, (exp_v, tol) in pert["expected_sa"].items():
                    if not close_num(p_sa.get(cref), exp_v, tol):
                        bad[cref] = {"got": p_sa.get(cref), "expected": exp_v}
                pok = len(bad) == 0
                pert_results[pname] = {"ok": pok, "mismatches": bad}
                if not pok:
                    g3_ok = False
        except Exception as exc:
            pert_results[pname] = {"ok": False, "error": str(exc)}
            g3_ok = False

    numeric["gate_tickmark_perturbations"] = int(g3_ok)
    detail["gate_tickmark_perturbations"] = {"ok": g3_ok, "perturbations": pert_results}

    # Gate 4: Structured JSON forensic audit accuracy & cross-artifact tie-out
    s1 = doc.get("closing_statement_metadata_and_typos") if isinstance(doc.get("closing_statement_metadata_and_typos"), dict) else {}
    s2 = doc.get("ps_bs_trial_balance_audit") if isinstance(doc.get("ps_bs_trial_balance_audit"), dict) else {}
    s3 = doc.get("nwc_double_count_bridge") if isinstance(doc.get("nwc_double_count_bridge"), dict) else {}
    s4 = doc.get("post_closing_utility_and_psa_audit") if isinstance(doc.get("post_closing_utility_and_psa_audit"), dict) else {}
    s5 = doc.get("restated_proceeds_and_governance") if isinstance(doc.get("restated_proceeds_and_governance"), dict) else {}

    g4_checks = {
        "actual_settlement_date": norm_str(s1.get("actual_settlement_date")) == "2025-10-02",
        "escrow_file_number": norm_str(str(s1.get("escrow_file_number", ""))) == "251123",
        "page3_transfer_tax_re_price_label_typo_usd": close_num(s1.get("page3_transfer_tax_re_price_label_typo_usd"), 35153000.00, 0.01),
        "closing_statement_net_wire_to_seller_usd": close_num(s1.get("closing_statement_net_wire_to_seller_usd"), 17500085.38, 0.01),
        "total_assets_ending_usd": close_num(s2.get("total_assets_ending_usd"), 36998075.00, 1.00),
        "total_liabilities_and_equity_ending_usd": close_num(s2.get("total_liabilities_and_equity_ending_usd"), 37043218.00, 1.00),
        "trial_balance_imbalance_l_and_e_minus_assets_usd": close_num(s2.get("trial_balance_imbalance_l_and_e_minus_assets_usd"), 45143.00, 1.00),
        "ps_bs_net_profit_line_usd": close_num(s2.get("ps_bs_net_profit_line_usd"), 1279784.00, 1.00),
        "peachtree_recorded_net_profit_line_usd": close_num(s2.get("peachtree_recorded_net_profit_line_usd"), 1234641.00, 1.00),
        "reported_book_nwc_estimate_usd": close_num(s3.get("reported_book_nwc_estimate_usd"), 1682990.00, 0.05),
        "double_counted_asset_account_count": close_num(s3.get("double_counted_asset_account_count"), 5.0, 1e-6),
        "double_counted_asset_amounts_sorted_asc_usd": close_num_list(
            s3.get("double_counted_asset_amounts_sorted_asc_usd"),
            [2050.00, 2500.00, 13500.00, 25824.00, 149259.14],
            0.02,
        ),
        "partially_conveyed_receivable_retained_portion_usd": close_num(s3.get("partially_conveyed_receivable_retained_portion_usd"), 319682.86, 0.02),
        "total_double_counted_assets_usd": close_num(s3.get("total_double_counted_assets_usd"), 193133.14, 0.02),
        "double_deducted_liability_account_count": close_num(s3.get("double_deducted_liability_account_count"), 2.0, 1e-6),
        "double_deducted_liability_amounts_sorted_asc_usd": close_num_list(
            s3.get("double_deducted_liability_amounts_sorted_asc_usd"),
            [10931.00, 175085.00],
            0.02,
        ),
        "total_double_deducted_liabilities_usd": close_num(s3.get("total_double_deducted_liabilities_usd"), 186016.00, 0.01),
        "net_pre_utility_nwc_overstatement_usd": close_num(s3.get("net_pre_utility_nwc_overstatement_usd"), 7117.14, 0.02),
        "retained_bank_and_reserve_cash_accounts_usd": close_num(s3.get("retained_bank_and_reserve_cash_accounts_usd"), 1573908.00, 1.00),
        "kub_scheduled_autodraft_date": norm_str(s4.get("kub_scheduled_autodraft_date")) == "2025-10-06",
        "kub_scheduled_autodraft_amount_usd": close_num(s4.get("kub_scheduled_autodraft_amount_usd"), 23889.00, 0.50),
        "kub_electric_elapsed_billing_days": close_num(s4.get("kub_electric_elapsed_billing_days"), 31.0, 1e-6),
        "kub_electric_unbilled_seller_days": close_num(s4.get("kub_electric_unbilled_seller_days"), 16.0, 1e-6),
        "kub_electric_unbilled_stub_estimate_usd": close_num(s4.get("kub_electric_unbilled_stub_estimate_usd"), 7073.08, 0.05),
        "kub_nonelectric_elapsed_billing_days": close_num(s4.get("kub_nonelectric_elapsed_billing_days"), 29.0, 1e-6),
        "kub_nonelectric_unbilled_seller_days": close_num(s4.get("kub_nonelectric_unbilled_seller_days"), 14.0, 1e-6),
        "kub_nonelectric_unbilled_stub_estimate_usd": close_num(s4.get("kub_nonelectric_unbilled_stub_estimate_usd"), 4916.65, 0.05),
        "total_unaccrued_kub_reserve_usd": close_num(s4.get("total_unaccrued_kub_reserve_usd"), 35878.73, 0.55),
        "trash_vendor_total_account_balance_due_usd": close_num(s4.get("trash_vendor_total_account_balance_due_usd"), 1327.07, 0.01),
        "trash_vendor_prior_unpaid_balance_usd": close_num(s4.get("trash_vendor_prior_unpaid_balance_usd"), 399.59, 0.01),
        "trash_vendor_nonproratable_charge_in_current_bill_usd": close_num(s4.get("trash_vendor_nonproratable_charge_in_current_bill_usd"), 9.99, 0.01),
        "schedule_a_trash_proration_seller_overcredit_usd": close_num(s4.get("schedule_a_trash_proration_seller_overcredit_usd"), 9.67, 0.02),
        "psa_seller_post_closing_liability_cap_usd": close_num(s4.get("psa_seller_post_closing_liability_cap_usd"), 25000.00, 0.01),
        "psa_liability_survival_days": close_num(s4.get("psa_liability_survival_days"), 90.0, 1e-6),
        "schedule_a_proration_true_up_date": norm_str(s4.get("schedule_a_proration_true_up_date")) == "2025-12-01",
        "restated_available_proceeds_usd": close_num(s5.get("restated_available_proceeds_usd"), 19140079.51, 0.55),
        "restated_net_available_proceeds_after_holdback_usd": close_num(s5.get("restated_net_available_proceeds_after_holdback_usd"), 18790079.51, 0.55),
        "restated_gross_deal_xirr_decimal": close_num(s5.get("restated_gross_deal_xirr_decimal"), 0.099711, 1.5e-5),
        "restated_gross_deal_equity_multiple_x": close_num(s5.get("restated_gross_deal_equity_multiple_x"), 1.740138, 1.5e-4),
        "ties_to_workbook_h35": is_num(sa_vals.get("H35")) and close_num(s5.get("restated_net_available_proceeds_after_holdback_usd"), float(sa_vals["H35"]), 0.05),
    }
    g4_ok = all(g4_checks.values())
    numeric["gate_json_audit"] = int(g4_ok)
    detail["gate_json_audit"] = {
        "ok": g4_ok,
        "failed_checks": [k for k, ok in g4_checks.items() if not ok],
    }

    # Gate 5: Companion-gated audit_exception_flags & distribution_gate_decision
    raw_flags = s5.get("audit_exception_flags")
    flags_valid = isinstance(raw_flags, list) and all(isinstance(x, str) for x in raw_flags)
    got_flags = {norm_str(x) for x in raw_flags} if flags_valid else set()
    unknown_flags = sorted(got_flags - ALLOWED_FLAGS)
    flags_exact = flags_valid and (not unknown_flags) and (got_flags == EXPECTED_FLAGS)
    dec_ok = norm_str(s5.get("distribution_gate_decision")) == "HOLD_AND_RESTATE_BEFORE_DISTRIBUTION"
    g5_ok = flags_exact and dec_ok and g1_ok and g2_ok and g4_ok
    numeric["gate_governance_and_flags"] = int(g5_ok)
    detail["gate_governance_and_flags"] = {
        "ok": g5_ok,
        "flags_exact": flags_exact,
        "unknown_flags": unknown_flags,
        "missing_flags": sorted(EXPECTED_FLAGS - got_flags),
        "false_positive_flags": sorted(got_flags - EXPECTED_FLAGS),
        "decision_ok": dec_ok,
    }

    gates = [g1_ok, g2_ok, g3_ok, g4_ok, g5_ok]
    numeric["partial_score"] = round(sum(int(x) for x in gates) / len(gates), 4)
    numeric["reward"] = 1.0 if all(gates) else 0.0
    write_results(numeric, detail)


if __name__ == "__main__":
    main()
