#!/usr/bin/env python3
"""6-Layer `.xlsx` + Structured JSON Verifier for knox-exit-06-strategic-hold-dst-sale-counterfactual.

Enforces:
  1. Poisoned-cache fresh recalculation of `hold_dst_sale_comparison.xlsx` in LibreOffice 26.8.3.1 (via `xl.py`).
  2. OOXML `<f>` formula-preservation across all 13 `Live formula` cells + untouched `C5:C6` & Col `B`/`D` labels + 0 formula errors.
  3. 3 orthogonal Tickmark input-perturbation passes verifying dynamic formula linkage across all 13 live formulas.
  4. All-or-nothing `critical_gate` across 4-round LOI prices, FY25 Forecast NOI/cap rate, DST economics & GP fee capture, Fund II LP delta, and maturity wall.
  5. Exact closed-set `governance_and_conflict_flags` (blocking decoy flags & flag spam) + companion-gated `lpac_strategic_recommendation`.
  6. Finite numeric-only `/logs/verifier/reward.json` + per-value `/logs/verifier/reward_detail.json` (`rows`) + 200 KB anti-dump guard.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
TPL_FALLBACK = HERE.parent / "environment/templates/hold_dst_sale_comparison_template.xlsx"

FORMULA_ERRORS = {"#REF!", "#NAME?", "#VALUE!", "#N/A", "#DIV/0!", "#NUM!", "#NULL!", "Err:522", "Err:523"}

REQUIRED_FORMULA_CELLS = [
    "C8", "C23", "C24", "C30", "C32", "C33", "C35", "C36", "C42", "C47", "C48", "C49", "C52",
]

ALLOWED_FLAGS = {
    "AFFILIATE_DST_PROCEEDS_HAIRCUT_AND_FEE_CONFLICT",
    "BUYER_EARLY_CLOSING_ALIGNED_WITH_ZERO_PREPAY_WINDOW",
    "DST_ARCHIVE_CONTAINS_SUPERSEDED_LOWER_VALUATION_DRAFT",
    "EXECUTED_LOI_CONTAINS_FRANCHISE_TERM_REFUNDABILITY_OUT",
    "LOI_OOXML_REVISION_MARKUP_REVEALS_FOUR_ROUND_PRICE_DISCOVERY",
    "NEAR_TERM_SENIOR_DEBT_MATURITY_AND_UPCOMING_BRAND_CYCLE",
    "PREEMPTIVE_SALE_TRIGGERS_ONE_PERCENT_LOAN_MAKEWHOLE",
    "THIRD_PARTY_LOI_EXCEEDS_SELLER_ROUND_TWO_COUNTEROFFER",
}

EXPECTED_FLAGS = {
    "AFFILIATE_DST_PROCEEDS_HAIRCUT_AND_FEE_CONFLICT",
    "BUYER_EARLY_CLOSING_ALIGNED_WITH_ZERO_PREPAY_WINDOW",
    "DST_ARCHIVE_CONTAINS_SUPERSEDED_LOWER_VALUATION_DRAFT",
    "LOI_OOXML_REVISION_MARKUP_REVEALS_FOUR_ROUND_PRICE_DISCOVERY",
    "NEAR_TERM_SENIOR_DEBT_MATURITY_AND_UPCOMING_BRAND_CYCLE",
}

WORKBOOK_CELL_SPECS: list[tuple[str, str, float, float, str]] = [
    ("xlsx_exe_loi_serial_C7", "C7", 45881.0, 0.0, "major"),
    ("xlsx_lead_days_C8", "C8", 2.0, 0.0, "critical_gate"),
    ("xlsx_active_cas_C9", "C9", 112.0, 0.0, "major"),
    ("xlsx_tours_C10", "C10", 3.0, 0.0, "major"),
    ("xlsx_r1_price_C12", "C12", 35000000.0, 1.0, "critical_gate"),
    ("xlsx_r1_dep_C13", "C13", 200000.0, 1.0, "critical_gate"),
    ("xlsx_r1_dd_C14", "C14", 90.0, 0.0, "major"),
    ("xlsx_r2_price_C15", "C15", 38000000.0, 1.0, "critical_gate"),
    ("xlsx_r2_dep_C16", "C16", 380000.0, 1.0, "major"),
    ("xlsx_r3_price_C17", "C17", 36500000.0, 1.0, "critical_gate"),
    ("xlsx_r3_dep_C18", "C18", 365000.0, 1.0, "major"),
    ("xlsx_r4_price_C19", "C19", 37000000.0, 1.0, "critical_gate"),
    ("xlsx_r4_dep_C20", "C20", 370000.0, 1.0, "major"),
    ("xlsx_r4_add_dep_C21", "C21", 500000.0, 1.0, "major"),
    ("xlsx_r4_dd_C22", "C22", 45.0, 0.0, "major"),
    ("xlsx_price_gain_C23", "C23", 2000000.0, 1.0, "critical_gate"),
    ("xlsx_price_per_key_C24", "C24", 284615.38, 0.05, "critical_gate"),
    ("xlsx_fy25_rev_C26", "C26", 8299872.0, 2.0, "major"),
    ("xlsx_fy25_gop_C27", "C27", 3992524.0, 2.0, "major"),
    ("xlsx_fy25_ebitda_C28", "C28", 3316632.0, 2.0, "critical_gate"),
    ("xlsx_fy25_ffe_C29", "C29", 331995.0, 2.0, "major"),
    ("xlsx_fy25_noi_C30", "C30", 2984637.0, 2.0, "critical_gate"),
    ("xlsx_t12_may_noi_C31", "C31", 2804546.0, 2.0, "critical_gate"),
    ("xlsx_cap_fy25_C32", "C32", 0.08066586, 0.00002, "critical_gate"),
    ("xlsx_cap_t12_C33", "C33", 0.07579854, 0.00002, "critical_gate"),
    ("xlsx_broker_rate_C34", "C34", 0.0085, 1e-6, "critical_gate"),
    ("xlsx_broker_fee_C35", "C35", 314500.0, 1.0, "critical_gate"),
    ("xlsx_sale_net_proceeds_C36", "C36", 36685500.0, 1.0, "critical_gate"),
    ("xlsx_dst_transfer_price_C38", "C38", 33850000.0, 1.0, "critical_gate"),
    ("xlsx_dst_carry_C39", "C39", 315201.95, 0.50, "major"),
    ("xlsx_dst_upfront_load_C40", "C40", 4133956.84, 1.0, "major"),
    ("xlsx_dst_equity_raised_C41", "C41", 42838931.01, 1.0, "critical_gate"),
    ("xlsx_dst_load_frac_C42", "C42", 0.20983089, 0.00005, "critical_gate"),
    ("xlsx_dst_acq_fee_C43", "C43", 964725.00, 0.50, "critical_gate"),
    ("xlsx_dst_10yr_amf_C44", "C44", 2010768.63, 1.0, "critical_gate"),
    ("xlsx_dst_10yr_mt_C45", "C45", 2010768.63, 1.0, "critical_gate"),
    ("xlsx_dst_dispo_fee_C46", "C46", 1316756.22, 1.0, "critical_gate"),
    ("xlsx_dst_total_gp_fees_C47", "C47", 6303018.48, 1.0, "critical_gate"),
    ("xlsx_lp_proceeds_delta_C48", "C48", -2835500.0, 1.0, "critical_gate"),
    ("xlsx_lp_delta_per_key_C49", "C49", -21811.54, 0.10, "critical_gate"),
    ("xlsx_maturity_serial_C51", "C51", 46244.0, 0.0, "critical_gate"),
    ("xlsx_rem_days_maturity_C52", "C52", 361.0, 0.0, "critical_gate"),
    ("xlsx_makewhole_end_serial_C53", "C53", 45900.0, 0.0, "major"),
]


def find_xl_module() -> Any:
    cands = [
        Path(os.environ.get("XL_HOME", "/opt/xl")),
        Path("/workspace/tools/xl"),
    ]
    if len(HERE.parents) > 2:
        cands.append(HERE.parents[2] / "lender-deals-v1/_shared/xl")
    for cand in cands:
        if (cand / "xl.py").is_file():
            sys.path.insert(0, str(cand))
            import xl  # type: ignore
            return xl
    raise RuntimeError("xl.py module not found")


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def close_num(got: Any, exp: float, tol: float) -> bool:
    return is_num(got) and abs(float(got) - float(exp)) <= tol


def norm_str(v: Any) -> str:
    return " ".join(str(v or "").strip().split())


def poison_and_recalc(xl: Any, xlsx_path: Path) -> tuple[dict[str, Any], dict[str, str | None], list[str]]:
    with tempfile.TemporaryDirectory(prefix="grade_exit06_") as td:
        tmp_xlsx = Path(td) / xlsx_path.name
        with zipfile.ZipFile(xlsx_path, "r") as zin, zipfile.ZipFile(tmp_xlsx, "w", zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                data = zin.read(info.filename)
                if info.filename.startswith("xl/worksheets/") and info.filename.endswith(".xml"):
                    def _poison_cell(m: re.Match[bytes]) -> bytes:
                        cell_b = m.group(0)
                        if b"<f" in cell_b and b"<v>" in cell_b:
                            cell_b = re.sub(rb'\bt="[^"]*"', b"", cell_b)
                            cell_b = re.sub(rb"<v[^>]*>.*?</v>", b"<v>-987654321.125</v>", cell_b, flags=re.S)
                        return cell_b

                    data = re.sub(rb"<c\b[^>]*>.*?</c>", _poison_cell, data, flags=re.S)
                zout.writestr(info, data)

        results, _info = xl.recalculate(tmp_xlsx, iterate=False)
        book = xl.Book(xlsx_path)
        if "Alternatives" not in book.sheets:
            raise RuntimeError(f"Missing 'Alternatives' sheet; found {list(book.sheets)}")
        calc = results.get("Alternatives", {})
        vals: dict[str, Any] = {}
        forms: dict[str, str | None] = {}
        errs: list[str] = []
        for pos, rec in book.cells("Alternatives").items():
            a1 = xl.a1(*pos)
            forms[a1] = rec["f"]
            val = calc.get(pos) if rec["f"] is not None else xl.stored(rec)
            vals[a1] = val
            if isinstance(val, dict) and "error" in val:
                errs.append(f"Alternatives!{a1}={val['error']}")
            elif isinstance(val, str) and any(val.startswith(e) for e in FORMULA_ERRORS):
                errs.append(f"Alternatives!{a1}={val}")
            elif rec["t"] == "e":
                errs.append(f"Alternatives!{a1}={rec['v']}")
        return vals, forms, errs


def run_tickmark_perturbations(xl: Any, xlsx_path: Path, base_vals: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    details: dict[str, Any] = {}
    if not all(is_num(base_vals.get(k)) for k in ("C12", "C19", "C28", "C29", "C30", "C31", "C34", "C38", "C41", "C43", "C47", "C48")):
        return False, {"error": "baseline_non_numeric"}
    if float(base_vals["C19"]) <= 0.0 or float(base_vals["C41"]) <= 0.0:
        return False, {"error": "baseline_zero_denominator"}

    # Tickmark 1: Perturb Round 4 Gross Purchase Price C19 -> $39,000,000
    p1_ok = False
    with tempfile.TemporaryDirectory(prefix="p1_") as td:
        cp = Path(td) / "b.xlsx"
        shutil.copy2(xlsx_path, cp)
        bk = xl.Book(cp)
        bk.set_cells("Alternatives", {(2, 18): ("n", 39000000.0)})
        bk.save(cp)
        st, _, errs = poison_and_recalc(xl, cp)
        exp_net = 39000000.0 - round(39000000.0 * float(base_vals["C34"]), 2)
        exp_delta = float(base_vals["C38"]) - exp_net
        p1_ok = (
            not errs
            and close_num(st.get("C23"), 39000000.0 - float(base_vals["C12"]), 1.0)
            and close_num(st.get("C24"), 300000.0, 0.05)
            and close_num(st.get("C32"), float(base_vals["C30"]) / 39000000.0, 2e-5)
            and close_num(st.get("C33"), float(base_vals["C31"]) / 39000000.0, 2e-5)
            and close_num(st.get("C35"), 331500.0, 1.0)
            and close_num(st.get("C36"), exp_net, 1.0)
            and close_num(st.get("C48"), exp_delta, 1.0)
            and close_num(st.get("C49"), exp_delta / 130.0, 0.10)
        )
        details["tickmark_1_price_39m"] = {"ok": p1_ok, "C36": st.get("C36"), "C48": st.get("C48")}

    # Tickmark 2: Perturb FY25 EBITDA C28 (+$200k), DST Transfer Price C38 (+$1M), and Acq Fee C43 (+$200k)
    p2_ok = False
    with tempfile.TemporaryDirectory(prefix="p2_") as td:
        cp = Path(td) / "b.xlsx"
        shutil.copy2(xlsx_path, cp)
        bk = xl.Book(cp)
        new_ebitda = float(base_vals["C28"]) + 200000.0
        new_dst_p = float(base_vals["C38"]) + 1000000.0
        new_acq_f = float(base_vals["C43"]) + 200000.0
        bk.set_cells("Alternatives", {
            (2, 27): ("n", new_ebitda),
            (2, 37): ("n", new_dst_p),
            (2, 42): ("n", new_acq_f),
        })
        bk.save(cp)
        st, _, errs = poison_and_recalc(xl, cp)
        exp_noi = new_ebitda - float(base_vals["C29"])
        exp_load = (float(base_vals["C41"]) - new_dst_p) / float(base_vals["C41"])
        p2_ok = (
            not errs
            and close_num(st.get("C30"), exp_noi, 1.0)
            and close_num(st.get("C32"), exp_noi / float(base_vals["C19"]), 2e-5)
            and close_num(st.get("C42"), exp_load, 5e-5)
            and close_num(st.get("C47"), float(base_vals["C47"]) + 200000.0, 1.0)
            and close_num(st.get("C48"), float(base_vals["C48"]) + 1000000.0, 1.0)
        )
        details["tickmark_2_ebitda_and_dst_shift"] = {"ok": p2_ok, "C30": st.get("C30"), "C47": st.get("C47")}

    # Tickmark 3: Perturb Keys C6 -> 100, Executed LOI Date C7 -> 45878, Maturity Date C51 -> 46305
    p3_ok = False
    with tempfile.TemporaryDirectory(prefix="p3_") as td:
        cp = Path(td) / "b.xlsx"
        shutil.copy2(xlsx_path, cp)
        bk = xl.Book(cp)
        bk.set_cells("Alternatives", {
            (2, 5): ("n", 100.0),
            (2, 6): ("n", 45878.0),
            (2, 50): ("n", 46305.0),
        })
        bk.save(cp)
        st, _, errs = poison_and_recalc(xl, cp)
        p3_ok = (
            not errs
            and close_num(st.get("C8"), 5.0, 0.0)
            and close_num(st.get("C24"), float(base_vals["C19"]) / 100.0, 0.05)
            and close_num(st.get("C49"), float(base_vals["C48"]) / 100.0, 0.10)
            and close_num(st.get("C52"), 422.0, 0.0)
        )
        details["tickmark_3_dates_and_keys"] = {"ok": p3_ok, "C8": st.get("C8"), "C52": st.get("C52")}

    return (p1_ok and p2_ok and p3_ok), details


def grade(answer_dir: Path) -> tuple[dict[str, float | int], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    xlsx_p = answer_dir / "hold_dst_sale_comparison.xlsx"
    json_p = answer_dir / "strategic_alternatives_memo.json"

    if not xlsx_p.is_file() or not json_p.is_file():
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": "missing_deliverables", "rows": rows},
        )

    if json_p.stat().st_size > 200_000:
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": "deliverable_too_large_anti_dump", "rows": rows},
        )

    try:
        doc = json.loads(json_p.read_text(encoding="utf-8"))
        if not isinstance(doc, dict):
            raise ValueError("Root must be JSON object")
    except Exception as e:
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": f"invalid_json:{e}", "rows": rows},
        )

    try:
        xl = find_xl_module()
        wb_vals, wb_forms, wb_errs = poison_and_recalc(xl, xlsx_p)
    except Exception as e:
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": f"workbook_recalc_failed:{e}", "rows": rows},
        )

    def add_row(name: str, sub: Any, exp: Any, hit: bool, sev: str) -> None:
        rows.append({
            "name": name,
            "submitted": sub,
            "expected": exp,
            "hit": bool(hit),
            "severity": sev,
        })

    # 1. Workbook cell values
    for wname, cell_a1, exp, tol, sev in WORKBOOK_CELL_SPECS:
        sub = wb_vals.get(cell_a1)
        add_row(wname, sub, exp, close_num(sub, exp, tol), sev)

    # 2. Layer 2: Formula integrity & locked template cells
    missing_f = [c for c in REQUIRED_FORMULA_CELLS if not wb_forms.get(c)]
    tampered_locked: list[str] = []
    if wb_forms.get("C5") is not None or not close_num(wb_vals.get("C5"), 45883.0, 0.0):
        tampered_locked.append("C5")
    if wb_forms.get("C6") is not None or not close_num(wb_vals.get("C6"), 130.0, 0.0):
        tampered_locked.append("C6")

    tpl_cand = Path("/workspace/templates/hold_dst_sale_comparison_template.xlsx")
    if not tpl_cand.is_file():
        tpl_cand = TPL_FALLBACK
    if tpl_cand.is_file():
        tpl_book = xl.Book(tpl_cand)
        for pos, rec in tpl_book.cells("Alternatives").items():
            ref = xl.a1(*pos)
            if ref[0] in ("B", "D"):
                if norm_str(wb_vals.get(ref)) != norm_str(xl.stored(rec)):
                    tampered_locked.append(ref)

    layer2_ok = (len(missing_f) == 0) and (len(tampered_locked) == 0) and (len(wb_errs) == 0)
    add_row(
        "xlsx_layer2_formula_and_untouched_integrity",
        {"missing_formulas": len(missing_f), "tampered_locked": len(tampered_locked), "errors": len(wb_errs)},
        {"missing_formulas": 0, "tampered_locked": 0, "errors": 0},
        layer2_ok,
        "critical_gate",
    )

    # 3. Layer 3: 3 orthogonal Tickmark perturbations
    layer3_ok, p_detail = run_tickmark_perturbations(xl, xlsx_p, wb_vals)
    add_row("xlsx_layer3_tickmark_perturbations", p_detail, "all_3_tickmarks_pass", layer3_ok, "critical_gate")

    # 4. JSON checks
    mkt = doc.get("marketing_process_snapshot") or {}
    loi = doc.get("loi_negotiation_trajectory") or {}
    val = doc.get("preemptive_sale_valuation_and_proceeds") or {}
    dst = doc.get("affiliate_dst_counterfactual_and_conflict") or {}
    hld = doc.get("hold_debt_maturity_and_prepayment") or {}

    add_row("executed_loi_date", mkt.get("executed_loi_date"), "2025-08-12", norm_str(mkt.get("executed_loi_date")) == "2025-08-12", "major")
    add_row("preemptive_lead_days_before_cfo", mkt.get("preemptive_lead_days_before_cfo"), 2, close_num(mkt.get("preemptive_lead_days_before_cfo"), 2, 0.0), "critical_gate")
    add_row("active_confidentiality_agreements_count", mkt.get("active_confidentiality_agreements_count"), 112, close_num(mkt.get("active_confidentiality_agreements_count"), 112, 0.0), "major")
    add_row("completed_property_tours_count", mkt.get("completed_property_tours_count"), 3, close_num(mkt.get("completed_property_tours_count"), 3, 0.0), "major")

    json_num_specs = [
        (loi, "round_1_initial_offer_price_usd", 35000000.0, 1.0, "critical_gate"),
        (loi, "round_1_initial_deposit_usd", 200000.0, 1.0, "critical_gate"),
        (loi, "round_1_due_diligence_days", 90.0, 0.0, "major"),
        (loi, "round_2_seller_counter_price_usd", 38000000.0, 1.0, "critical_gate"),
        (loi, "round_2_seller_counter_deposit_usd", 380000.0, 1.0, "major"),
        (loi, "round_3_buyer_counter_price_usd", 36500000.0, 1.0, "critical_gate"),
        (loi, "round_3_buyer_counter_deposit_usd", 365000.0, 1.0, "major"),
        (loi, "round_4_executed_price_usd", 37000000.0, 1.0, "critical_gate"),
        (loi, "round_4_executed_initial_deposit_usd", 370000.0, 1.0, "major"),
        (loi, "round_4_post_dd_additional_deposit_usd", 500000.0, 1.0, "major"),
        (loi, "round_4_due_diligence_days", 45.0, 0.0, "major"),
        (loi, "executed_price_gain_over_round_1_usd", 2000000.0, 1.0, "critical_gate"),
        (loi, "executed_price_per_key_usd", 284615.38, 0.05, "critical_gate"),
        (val, "fy2025_forecast_total_revenue_usd", 8299872.0, 2.0, "major"),
        (val, "fy2025_forecast_gop_usd", 3992524.0, 2.0, "major"),
        (val, "fy2025_forecast_ebitda_usd", 3316632.0, 2.0, "critical_gate"),
        (val, "fy2025_forecast_ffe_reserve_usd", 331995.0, 2.0, "major"),
        (val, "fy2025_forecast_noi_usd", 2984637.0, 2.0, "critical_gate"),
        (val, "latest_in_period_t12_noi_usd", 2804546.0, 2.0, "critical_gate"),
        (val, "implied_cap_rate_on_fy2025_forecast_noi_decimal", 0.080666, 0.00002, "critical_gate"),
        (val, "implied_cap_rate_on_latest_t12_noi_decimal", 0.075799, 0.00002, "critical_gate"),
        (val, "third_party_broker_fee_rate_decimal", 0.0085, 1e-6, "critical_gate"),
        (val, "third_party_sale_net_of_broker_proceeds_usd", 36685500.0, 1.0, "critical_gate"),
        (dst, "superseded_archive_dst_transfer_price_usd", 31700000.0, 1.0, "critical_gate"),
        (dst, "latest_dst_transfer_price_to_fund_ii_usd", 33850000.0, 1.0, "critical_gate"),
        (dst, "latest_dst_interim_carry_costs_usd", 315201.95, 0.50, "major"),
        (dst, "latest_dst_upfront_selling_syndication_load_usd", 4133956.84, 1.0, "major"),
        (dst, "latest_dst_total_investor_equity_raised_usd", 42838931.01, 1.0, "critical_gate"),
        (dst, "implied_dst_upfront_load_fraction_decimal", 0.209831, 0.00005, "critical_gate"),
        (dst, "projected_dst_year1_cash_on_cash_yield_decimal", 0.060009, 0.00005, "major"),
        (dst, "projected_dst_10yr_investor_irr_decimal", 0.066803, 0.00005, "major"),
        (dst, "sponsor_dst_acquisition_fee_usd", 964725.00, 0.50, "critical_gate"),
        (dst, "sponsor_10yr_asset_management_fees_usd", 2010768.63, 1.0, "critical_gate"),
        (dst, "affiliate_10yr_master_tenant_profit_splits_usd", 2010768.63, 1.0, "critical_gate"),
        (dst, "sponsor_year10_disposition_fee_usd", 1316756.22, 1.0, "critical_gate"),
        (dst, "total_sponsor_and_affiliate_dst_fee_capture_usd", 6303018.48, 1.0, "critical_gate"),
        (dst, "fund_ii_lp_net_proceeds_delta_dst_minus_sale_usd", -2835500.0, 1.0, "critical_gate"),
        (dst, "fund_ii_lp_net_proceeds_delta_per_key_usd", -21811.54, 0.10, "critical_gate"),
        (hld, "remaining_calendar_days_to_maturity", 361.0, 0.0, "critical_gate"),
    ]
    for sec_obj, kname, exp, tol, sev in json_num_specs:
        sub = sec_obj.get(kname)
        add_row(kname, sub, exp, close_num(sub, exp, tol), sev)

    add_row("extended_senior_loan_maturity_date", hld.get("extended_senior_loan_maturity_date"), "2026-08-10", norm_str(hld.get("extended_senior_loan_maturity_date")) == "2026-08-10", "critical_gate")
    add_row("makewhole_1pct_window_end_date", hld.get("makewhole_1pct_window_end_date"), "2025-08-31", norm_str(hld.get("makewhole_1pct_window_end_date")) == "2025-08-31", "major")
    add_row("zero_prepayment_fee_start_date", hld.get("zero_prepayment_fee_start_date"), "2025-09-01", norm_str(hld.get("zero_prepayment_fee_start_date")) == "2025-09-01", "major")

    # 5. Closed-set governance flags + companion-gated LPAC strategic recommendation
    raw_flags = doc.get("governance_and_conflict_flags")
    flags_valid = isinstance(raw_flags, list) and all(isinstance(x, str) for x in raw_flags)
    got_flags = {norm_str(x) for x in raw_flags} if flags_valid else set()
    unknown_flags = sorted(got_flags - ALLOWED_FLAGS)
    flags_exact = flags_valid and (not unknown_flags) and (got_flags == EXPECTED_FLAGS)
    add_row("governance_and_conflict_flags_exact_set", sorted(got_flags), sorted(EXPECTED_FLAGS), flags_exact, "critical_gate")

    hit_map = {r["name"]: r["hit"] for r in rows}
    companion_prereqs = (
        hit_map.get("round_1_initial_offer_price_usd", False)
        and hit_map.get("round_2_seller_counter_price_usd", False)
        and hit_map.get("round_3_buyer_counter_price_usd", False)
        and hit_map.get("round_4_executed_price_usd", False)
        and hit_map.get("fy2025_forecast_noi_usd", False)
        and hit_map.get("latest_dst_transfer_price_to_fund_ii_usd", False)
        and hit_map.get("total_sponsor_and_affiliate_dst_fee_capture_usd", False)
        and hit_map.get("fund_ii_lp_net_proceeds_delta_dst_minus_sale_usd", False)
        and hit_map.get("extended_senior_loan_maturity_date", False)
        and flags_exact
    )
    sub_rec = norm_str(doc.get("lpac_strategic_recommendation"))
    rec_ok = (sub_rec == "APPROVE_PREEMPTIVE_THIRD_PARTY_LOI") and companion_prereqs
    add_row(
        "companion_gated_lpac_strategic_recommendation",
        sub_rec,
        "APPROVE_PREEMPTIVE_THIRD_PARTY_LOI (gated on 4-round LOI + FY25 NOI + DST fee capture + LP delta + maturity + flags)",
        rec_ok,
        "critical_gate",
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
        "layer2_formula_integrity": int(layer2_ok),
        "layer3_tickmark_perturbations": int(layer3_ok),
        "flags_exact": int(flags_exact),
        "companion_decision_passed": int(rec_ok),
        "checks_hit": int(sum(1 for r in rows if r["hit"])),
        "checks_total": int(len(rows)),
    }
    detail_out: dict[str, Any] = {
        "reward": float(reward),
        "partial_score": float(partial),
        "critical_gate_passed": bool(crit_passed),
        "missing_formulas": missing_f,
        "tampered_locked": tampered_locked,
        "formula_errors": wb_errs,
        "perturbation_detail": p_detail,
        "unknown_flags": unknown_flags,
        "missing_flags": sorted(EXPECTED_FLAGS - got_flags),
        "false_positive_flags": sorted(got_flags - EXPECTED_FLAGS),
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
