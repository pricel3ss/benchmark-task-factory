#!/usr/bin/env python3
"""6-layer deterministic verifier for knox-exit-04-early-closing-settlement-proration."""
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
OUT_XLSX = WORKSPACE / "output/closing_settlement_workpaper.xlsx"
OUT_JSON = WORKSPACE / "output/pre_closing_settlement_schedule.json"
TPL_XLSX = WORKSPACE / "templates/Settlement_Workpaper_Template.xlsx"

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


REQUIRED_FORMULA_CELLS = [
    "C7", "C8", "C14", "C16",
    "D20", "D21", "D22", "D23", "C24", "D24", "D25",
    "C28", "C30",
    "C34", "C38", "C39",
    "C41",
]

EXPECTED_XLSX_VALUES: dict[str, tuple[float, float]] = {
    "C5": (45658.0, 1e-6),
    "C6": (45932.0, 1e-6),
    "C9": (365.0, 1e-6),
    "C10": (1.0, 1e-6),
    "C11": (0.0037, 1e-7),
    "C15": (1857000.00, 0.01),
    "C22": (1221.00, 0.01),
    "C23": (1694.37, 0.01),
    "C13": (37000000.00, 0.01),
    "C17": (370000.00, 0.01),
    "C18": (500000.00, 0.01),
    "C20": (105594.00, 0.01),
    "C21": (145007.44, 0.01),
    "C25": (146472.16, 0.01),
    "C27": (0.0085, 1e-6),
    "C29": (0.0075, 1e-6),
    "C32": (19048880.92, 0.01),
    "C33": (75666.38, 0.01),
    "C35": (0.065, 1e-6),
    "C36": (3439.38, 0.01),
    "C37": (0.0, 1e-6),
    "C7": (45931.0, 1e-6),
    "C8": (274.0, 1e-6),
    "C14": (35143000.00, 0.01),
    "C16": (130029.10, 0.01),
    "D20": (79267.82, 0.01),
    "D21": (108854.90, 0.01),
    "D22": (916.59, 0.01),
    "D23": (1271.94, 0.01),
    "C24": (253516.81, 0.01),
    "D24": (190311.25, 0.02),
    "D25": (109954.44, 0.01),
    "C28": (314500.00, 0.01),
    "C30": (37000.00, 0.01),
    "C34": (19124547.30, 0.01),
    "C38": (0.00, 0.01),
    "C39": (19127986.68, 0.01),
    "C41": (17367202.07, 0.02),
}

PERTURBATIONS = [
    {
        "name": "closing_date_plus_15_days",
        "edits": {"C6": 45947.0},
        "expected": {
            "C7": (45946.0, 1e-6),
            "C8": (289.0, 1e-6),
            "D20": (83607.30, 0.02),
            "D21": (114814.11, 0.02),
            "D22": (966.76, 0.02),
            "D23": (1341.57, 0.02),
            "D24": (200729.74, 0.03),
            "C41": (17356783.58, 0.03),
        },
    },
    {
        "name": "gross_price_38m_cascade",
        "edits": {"C13": 38000000.0},
        "expected": {
            "C14": (36143000.00, 0.01),
            "C16": (133729.10, 0.02),
            "C28": (323000.00, 0.01),
            "C30": (38000.00, 0.01),
            "C41": (18358702.07, 0.03),
        },
    },
    {
        "name": "wire_delay_4d_and_1pct_makewhole",
        "edits": {"C10": 4.0, "C37": 0.01},
        "expected": {
            "C38": (190488.81, 0.02),
            "C39": (19328793.63, 0.03),
            "C41": (17166395.12, 0.03),
        },
    },
]

ALLOWED_FLAGS = {
    "BROKER_COMMISSION_RATE_CONFLICT",
    "ESCROW_AGENT_DESIGNATION_CONFLICT",
    "INTERNAL_MEMO_DATE_ANACHRONISM",
    "POST_INSPECTION_DEPOSIT_SUPERSEDED",
    "WIRE_CUTOFF_PER_DIEM_ADJUSTMENT",
    "CORPORATE_CONSENT_UNDATED",
    "LOAN_PREPAYMENT_MAKEWHOLE_APPLICABLE",
    "SELLER_RECORDATION_TAX_DEDUCTION",
}

EXPECTED_FLAGS = {
    "BROKER_COMMISSION_RATE_CONFLICT",
    "ESCROW_AGENT_DESIGNATION_CONFLICT",
    "INTERNAL_MEMO_DATE_ANACHRONISM",
    "POST_INSPECTION_DEPOSIT_SUPERSEDED",
    "WIRE_CUTOFF_PER_DIEM_ADJUSTMENT",
    "CORPORATE_CONSENT_UNDATED",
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


def poison_and_recalc(xlsx_path: Path) -> tuple[dict[str, Any], dict[str, str], dict[str, Any]]:
    with tempfile.TemporaryDirectory(prefix="grade_exit04_") as td:
        tmp_xlsx = Path(td) / "poisoned.xlsx"
        shutil.copy2(xlsx_path, tmp_xlsx)
        book = xl.Book(tmp_xlsx)
        if "Settlement" not in book.sheets:
            raise RuntimeError(f"Missing 'Settlement' sheet; found {list(book.sheets)}")
        cells = book.cells("Settlement")
        poison_map = {pos: -999999999.99 for pos, rec in cells.items() if rec["f"] is not None}
        if poison_map:
            book.store_results({"Settlement": poison_map})
            book.save(tmp_xlsx)

        results, info = xl.recalculate(tmp_xlsx, iterate=False)
        reloaded = xl.Book(tmp_xlsx)
        rcells = reloaded.cells("Settlement")
        calc = results.get("Settlement", {})
        values: dict[str, Any] = {}
        formulas: dict[str, str] = {}
        for pos, rec in rcells.items():
            ref = xl.a1(*pos)
            if rec["f"] is not None:
                formulas[ref] = rec["f"]
                values[ref] = calc.get(pos)
            else:
                values[ref] = xl.stored(rec)
        return values, formulas, info


def main() -> None:
    numeric: dict[str, float | int] = {
        "reward": 0.0,
        "partial_score": 0.0,
        "gate_formula_integrity": 0,
        "gate_workbook_values": 0,
        "gate_tickmark_perturbations": 0,
        "gate_json_schedule": 0,
        "gate_governance_and_flags": 0,
    }
    detail: dict[str, Any] = {}

    if not OUT_XLSX.is_file() or not OUT_JSON.is_file():
        detail["fatal"] = f"Missing required deliverable(s): xlsx={OUT_XLSX.is_file()}, json={OUT_JSON.is_file()}"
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
        wb_vals, wb_formulas, recalc_info = poison_and_recalc(OUT_XLSX)
    except Exception as exc:
        detail["fatal"] = f"Workbook recalculation failed: {exc}"
        write_results(numeric, detail)
        return

    # Gate 1: XML <f> formula integrity + untouched template labels
    missing_formulas = [c for c in REQUIRED_FORMULA_CELLS if not wb_formulas.get(c)]
    formula_errors = [c for c, v in wb_vals.items() if isinstance(v, dict) and "error" in v]
    untouched_bad: list[str] = []
    tpl_candidate = TPL_XLSX if TPL_XLSX.is_file() else (Path(__file__).resolve().parent.parent / "environment/templates/Settlement_Workpaper_Template.xlsx")
    if tpl_candidate.is_file():
        tpl_book = xl.Book(tpl_candidate)
        for pos, rec in tpl_book.cells("Settlement").items():
            ref = xl.a1(*pos)
            if ref[0] in ("B", "E"):
                if norm_str(wb_vals.get(ref)) != norm_str(xl.stored(rec)):
                    untouched_bad.append(ref)

    g1_ok = (len(missing_formulas) == 0) and (len(formula_errors) == 0) and (len(untouched_bad) == 0)
    numeric["gate_formula_integrity"] = int(g1_ok)
    detail["gate_formula_integrity"] = {
        "ok": g1_ok,
        "missing_formulas": missing_formulas,
        "formula_errors": formula_errors,
        "untouched_bad": untouched_bad,
        "recalc_seconds": recalc_info.get("seconds"),
    }

    # Gate 2: Poisoned-cache recalculated workbook values
    val_mismatches: dict[str, Any] = {}
    for cell_ref, (exp_val, tol) in EXPECTED_XLSX_VALUES.items():
        got_v = wb_vals.get(cell_ref)
        if not close_num(got_v, exp_val, tol):
            val_mismatches[cell_ref] = {"got": got_v, "expected": exp_val}

    g2_ok = len(val_mismatches) == 0
    numeric["gate_workbook_values"] = int(g2_ok)
    detail["gate_workbook_values"] = {"ok": g2_ok, "mismatches": val_mismatches}

    # Gate 3: 3 Orthogonal Tickmark Live-Model Driver Perturbations
    pert_results: dict[str, Any] = {}
    g3_ok = True
    for pert in PERTURBATIONS:
        pname = pert["name"]
        try:
            with tempfile.TemporaryDirectory(prefix=f"pert_{pname}_") as td:
                p_xlsx = Path(td) / "perturbed.xlsx"
                shutil.copy2(OUT_XLSX, p_xlsx)
                pbook = xl.Book(p_xlsx)
                pedits = {}
                for cref, new_val in pert["edits"].items():
                    _, c_i, r_i, _, _ = xl.split_ref(f"Settlement!{cref}")
                    pedits[(c_i, r_i)] = ("n", new_val)
                pbook.set_cells("Settlement", pedits)
                pbook.save(p_xlsx)
                p_vals, _, _ = poison_and_recalc(p_xlsx)
                bad = {}
                for cref, (exp_v, tol) in pert["expected"].items():
                    if not close_num(p_vals.get(cref), exp_v, tol):
                        bad[cref] = {"got": p_vals.get(cref), "expected": exp_v}
                pok = len(bad) == 0
                pert_results[pname] = {"ok": pok, "mismatches": bad}
                if not pok:
                    g3_ok = False
        except Exception as exc:
            pert_results[pname] = {"ok": False, "error": str(exc)}
            g3_ok = False

    numeric["gate_tickmark_perturbations"] = int(g3_ok)
    detail["gate_tickmark_perturbations"] = {"ok": g3_ok, "perturbations": pert_results}

    # Gate 4: Structured JSON schedule & cross-artifact tie-out
    s1 = doc.get("deal_terms_and_allocation") if isinstance(doc.get("deal_terms_and_allocation"), dict) else {}
    s2 = doc.get("broker_fee_reconciliation") if isinstance(doc.get("broker_fee_reconciliation"), dict) else {}
    s3 = doc.get("property_tax_proration_2025") if isinstance(doc.get("property_tax_proration_2025"), dict) else {}
    s4 = doc.get("senior_debt_payoff_cadence") if isinstance(doc.get("senior_debt_payoff_cadence"), dict) else {}
    s5 = doc.get("settlement_summary_and_governance") if isinstance(doc.get("settlement_summary_and_governance"), dict) else {}

    g4_checks = {
        "seller_entity": "phvif ii knoxville" in norm_str(s1.get("seller_entity")).lower(),
        "purchaser_entity": "sachchidanand 1109" in norm_str(s1.get("purchaser_entity")).lower(),
        "escrow_title_company": "tennessee valley title" in norm_str(s1.get("escrow_title_company")).lower(),
        "psa_effective_date": norm_str(s1.get("psa_effective_date")) == "2025-09-15",
        "accelerated_closing_date": norm_str(s1.get("accelerated_closing_date")) == "2025-10-02",
        "cutoff_date": norm_str(s1.get("cutoff_date")) == "2025-10-01",
        "gross_purchase_price_usd": close_num(s1.get("gross_purchase_price_usd"), 37000000.00, 0.01),
        "irc_1060_real_property_allocation_usd": close_num(s1.get("irc_1060_real_property_allocation_usd"), 35143000.00, 0.01),
        "irc_1060_ffe_personal_property_allocation_usd": close_num(s1.get("irc_1060_ffe_personal_property_allocation_usd"), 1857000.00, 0.01),
        "tn_recordation_transfer_tax_usd": close_num(s1.get("tn_recordation_transfer_tax_usd"), 130029.10, 0.01),
        "tn_recordation_transfer_tax_payer": norm_str(s1.get("tn_recordation_transfer_tax_payer")).upper() == "PURCHASER",
        "earnest_money_posted_at_early_close_usd": close_num(s1.get("earnest_money_posted_at_early_close_usd"), 370000.00, 0.01),
        "additional_deposit_bypassed_usd": close_num(s1.get("additional_deposit_bypassed_usd"), 500000.00, 0.01),
        "authoritative_broker_name": "hodges ward elliott" in norm_str(s2.get("authoritative_broker_name")).lower(),
        "authoritative_fee_rate_decimal": close_num(s2.get("authoritative_fee_rate_decimal"), 0.0085, 1e-6),
        "authoritative_fee_usd": close_num(s2.get("authoritative_fee_usd"), 314500.00, 0.01),
        "internal_memo_fee_rate_decimal": close_num(s2.get("internal_memo_fee_rate_decimal"), 0.0075, 1e-6),
        "internal_memo_fee_usd": close_num(s2.get("internal_memo_fee_usd"), 277500.00, 0.01),
        "broker_fee_variance_usd": close_num(s2.get("broker_fee_variance_usd"), 37000.00, 0.01),
        "seller_proration_days": close_num(s3.get("seller_proration_days"), 274.0, 1e-6),
        "tax_year_days": close_num(s3.get("tax_year_days"), 365.0, 1e-6),
        "county_re_annual_2024_usd": close_num(s3.get("county_re_annual_2024_usd"), 105594.00, 0.01),
        "city_re_annual_2024_discounted_usd": close_num(s3.get("city_re_annual_2024_discounted_usd"), 145007.44, 0.01),
        "city_re_annual_2024_gross_usd": close_num(s3.get("city_re_annual_2024_gross_usd"), 146472.16, 0.01),
        "county_pp_annual_2024_usd": close_num(s3.get("county_pp_annual_2024_usd"), 1221.00, 0.01),
        "city_pp_annual_2024_usd": close_num(s3.get("city_pp_annual_2024_usd"), 1694.37, 0.01),
        "prorated_county_re_seller_debit_usd": close_num(s3.get("prorated_county_re_seller_debit_usd"), 79267.82, 0.01),
        "prorated_city_re_discounted_seller_debit_usd": close_num(s3.get("prorated_city_re_discounted_seller_debit_usd"), 108854.90, 0.01),
        "prorated_city_re_gross_alternative_usd": close_num(s3.get("prorated_city_re_gross_alternative_usd"), 109954.44, 0.01),
        "prorated_county_pp_seller_debit_usd": close_num(s3.get("prorated_county_pp_seller_debit_usd"), 916.59, 0.01),
        "prorated_city_pp_seller_debit_usd": close_num(s3.get("prorated_city_pp_seller_debit_usd"), 1271.94, 0.01),
        "total_seller_tax_proration_debit_discounted_city_usd": close_num(s3.get("total_seller_tax_proration_debit_discounted_city_usd"), 190311.25, 0.02),
        "lender_name": "cadence" in norm_str(s4.get("lender_name")).lower(),
        "loan_number": re.sub(r"\s+", "", norm_str(s4.get("loan_number"))) == "11000107007",
        "senior_loan_fixed_rate_decimal": close_num(s4.get("senior_loan_fixed_rate_decimal"), 0.065, 1e-6),
        "principal_balance_usd": close_num(s4.get("principal_balance_usd"), 19048880.92, 0.01),
        "accrued_interest_to_2025_10_02_usd": close_num(s4.get("accrued_interest_to_2025_10_02_usd"), 75666.38, 0.01),
        "quoted_payoff_as_of_2025_10_02_usd": close_num(s4.get("quoted_payoff_as_of_2025_10_02_usd"), 19124547.30, 0.01),
        "actual_360_daily_per_diem_usd": close_num(s4.get("actual_360_daily_per_diem_usd"), 3439.38, 0.01),
        "extra_wire_cutoff_days": close_num(s4.get("extra_wire_cutoff_days"), 1.0, 1e-6),
        "prepayment_makewhole_fee_usd": close_num(s4.get("prepayment_makewhole_fee_usd"), 0.0, 0.01),
        "total_payoff_wire_for_2025_10_03_receipt_usd": close_num(s4.get("total_payoff_wire_for_2025_10_03_receipt_usd"), 19127986.68, 0.01),
        "pre_operational_net_seller_proceeds_usd": close_num(s5.get("pre_operational_net_seller_proceeds_usd"), 17367202.07, 0.02),
        "ties_to_workbook_net_proceeds": is_num(wb_vals.get("C41")) and close_num(s5.get("pre_operational_net_seller_proceeds_usd"), float(wb_vals["C41"]), 0.02),
    }
    g4_ok = all(g4_checks.values())
    numeric["gate_json_schedule"] = int(g4_ok)
    detail["gate_json_schedule"] = {
        "ok": g4_ok,
        "failed_checks": [k for k, ok in g4_checks.items() if not ok],
    }

    # Gate 5: Companion-gated curative flags & escrow release recommendation
    raw_flags = s5.get("curative_and_conflict_flags")
    flags_valid_list = isinstance(raw_flags, list) and all(isinstance(x, str) for x in raw_flags)
    got_flags = {norm_str(x) for x in raw_flags} if flags_valid_list else set()
    unknown_flags = sorted(got_flags - ALLOWED_FLAGS)
    flags_exact = flags_valid_list and (not unknown_flags) and (got_flags == EXPECTED_FLAGS)
    rec_ok = norm_str(s5.get("escrow_release_recommendation")) == "AUTHORIZE_WITH_CURATIVE_ADJUSTMENTS"
    g5_ok = flags_exact and rec_ok and g1_ok and g2_ok and g4_ok
    numeric["gate_governance_and_flags"] = int(g5_ok)
    detail["gate_governance_and_flags"] = {
        "ok": g5_ok,
        "flags_exact": flags_exact,
        "unknown_flags": unknown_flags,
        "missing_flags": sorted(EXPECTED_FLAGS - got_flags),
        "false_positive_flags": sorted(got_flags - EXPECTED_FLAGS),
        "recommendation_ok": rec_ok,
    }

    gates = [g1_ok, g2_ok, g3_ok, g4_ok, g5_ok]
    numeric["partial_score"] = round(sum(int(x) for x in gates) / len(gates), 4)
    numeric["reward"] = 1.0 if all(gates) else 0.0
    write_results(numeric, detail)


if __name__ == "__main__":
    main()
