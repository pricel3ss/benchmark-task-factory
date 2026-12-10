#!/usr/bin/env python3
"""Mercor-style 12-criterion non-brittle deterministic verifier for knox-acq-06-blind-closing-prorations.

Zero brittle cell-whitelists: accepts harmless formatting/helper edits, accepts EITHER consistent
KUB closing-day convention (strict exclusive 28/30 + 23/32 OR inclusive 29/30 + 24/32) as a whole set,
and accepts EITHER clean non-duplicated placement of City/County PP Taxes ($4,740.43 on Closing Statement
vs on Prorations), while enforcing:
  C01: Poisoned-cache headless LibreOffice recalc with 0 errors across all 14 preserved sheets.
  C02: Accrued Inv!I11 (National Elevator 9/31 = $194.89), I34 ($262.69), Prorations!D20 live formulas.
  C03: Utilities!H14, H21, H27, H31, Prorations!D37 live formulas reflecting KUB 30d Elec + 32d Water/Gas.
  C04: Prorations!D23 live formula fixing $91 transposition ($47.23 Option A or $4,787.66 Option B) + live D41/F41/D43/F43.
  C05: Live Tickmark #1 (+$310 on Accrued Inv!B11 -> +$90 on I11, I34, Prorations!D20, D41).
  C06: Live Tickmark #2 (+$320 on Utilities!H17 -> +$230 exclusive or +$240 inclusive on H21, H31, Prorations!D37, D41).
  C07-C12: Sign-off JSON whole-set tied to workbook + substantive audit memo.
"""
from __future__ import annotations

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

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
OUT_XLSX = WORKSPACE / "output/knoxville_proration_schedule_repaired.xlsx"
OUT_JSON = WORKSPACE / "output/closing_audit_signoff.json"
OUT_MEMO = WORKSPACE / "output/closing_audit_memo.md"

_parents = Path(__file__).resolve().parents
for cand in (os.environ.get("XL_HOME", ""), "/opt/xl", str(_parents[1] / "environment/tools/xl") if len(_parents) > 1 else ""):
    if cand and Path(cand, "xl.py").is_file():
        sys.path.insert(0, cand)
        break
import xl  # type: ignore  # noqa: E402

CELL_RE = re.compile(rb'<c r="([A-Z]+)(\d+)"([^>]*?)(?:/>|>(.*?)</c>)', re.S)
FTAG_RE = re.compile(rb"<f([^>]*?)(?:/>|>(.*?)</f>)", re.S)
POISON_VAL = -987654321.125
ERROR_PREFIXES = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!", "Err:")
REQUIRED_SHEETS = [
    "Instructions", "Prorations", "Night Audit Input", "Postage", "Vendor Deposits",
    "Prepaids", "Rental Income", "Pro Rata Inv", "Accrued Inv", "Ground Lease",
    "Real Estate Tax", "Utilities", "Other A&L", "True Up",
]


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def close_num(got: Any, exp: float, tol: float) -> bool:
    return is_num(got) and abs(float(got) - exp) <= tol


def poison_and_recalc(xlsx_path: Path) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, str]], list[str]]:
    with tempfile.TemporaryDirectory(prefix="grade_acq06_") as td:
        poisoned = Path(td) / "poisoned.xlsx"
        book = xl.Book(xlsx_path)
        sheet_parts = set(book.sheets.values())
        with zipfile.ZipFile(xlsx_path, "r") as zin, zipfile.ZipFile(poisoned, "w", zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                data = zin.read(info.filename)
                if info.filename in sheet_parts:
                    def _poison(m: re.Match[bytes]) -> bytes:
                        inner = m.group(4)
                        if not inner or b"<f" not in inner:
                            return m.group(0)
                        fm = FTAG_RE.search(inner)
                        if not fm:
                            return m.group(0)
                        attrs = re.sub(rb'\s+t="[^"]*"', b"", m.group(3))
                        return b'<c r="' + m.group(1) + m.group(2) + b'"' + attrs + b">" + fm.group(0) + b"<v>" + repr(POISON_VAL).encode() + b"</v></c>"
                    data = CELL_RE.sub(_poison, data)
                zout.writestr(info, data)
        results, _ = xl.recalculate(poisoned, iterate=True)
        reloaded = xl.Book(xlsx_path)
        vals: dict[str, dict[str, Any]] = {}
        forms: dict[str, dict[str, str]] = {}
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
            vals[s] = sv
            forms[s] = sf
        return vals, forms, list(reloaded.sheets.keys())


def write_results(criteria: dict[str, bool], detail: dict[str, Any]) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    passed_cnt = sum(1 for ok in criteria.values() if ok)
    total_cnt = len(criteria)
    partial = round(passed_cnt / max(1, total_cnt), 4)
    reward = 1.0 if passed_cnt == total_cnt and total_cnt > 0 else 0.0
    numeric: dict[str, float | int] = {
        "reward": reward,
        "partial_score": partial,
        "criteria_passed": passed_cnt,
        "criteria_total": total_cnt,
    }
    for k, ok in criteria.items():
        numeric[k] = int(ok)
    (LOG_DIR / "reward.json").write_text(json.dumps(numeric, indent=2) + "\n", encoding="utf-8")
    (LOG_DIR / "reward_detail.json").write_text(
        json.dumps({"numeric": numeric, "detail": detail}, indent=2) + "\n", encoding="utf-8"
    )
    (LOG_DIR / "reward.txt").write_text(f"{reward}\n", encoding="utf-8")
    print(json.dumps(numeric, indent=2))


def main() -> int:
    criteria: dict[str, bool] = {
        "c01_workbook_zero_errors": False,
        "c02_accrued_inv_live_repaired": False,
        "c03_utilities_live_repaired": False,
        "c04_tax_and_prorations_live_repaired": False,
        "c05_tickmark_accrued_national_elevator_live": False,
        "c06_tickmark_utilities_32day_water_live": False,
        "c07_purchase_price_loan_and_inventories": False,
        "c08_signoff_accrued_and_utilities": False,
        "c09_signoff_total_property_tax_prorations": False,
        "c10_signoff_operating_proration_totals": False,
        "c11_reconciled_net_cash_to_seller": False,
        "c12_audit_memo_substantive": False,
    }
    detail: dict[str, Any] = {}

    if not OUT_XLSX.is_file() or not OUT_JSON.is_file() or not OUT_MEMO.is_file():
        detail["fatal"] = f"Missing deliverables: xlsx={OUT_XLSX.is_file()}, json={OUT_JSON.is_file()}, memo={OUT_MEMO.is_file()}"
        write_results(criteria, detail)
        return 0

    try:
        raw_j = OUT_JSON.read_text(encoding="utf-8")
        if len(raw_j) > 100_000:
            raise ValueError("JSON exceeds 100 KB limit")
        doc = json.loads(raw_j)
        if not isinstance(doc, dict):
            raise ValueError("JSON must be an object")
    except Exception as exc:
        detail["fatal"] = f"Invalid JSON: {exc}"
        write_results(criteria, detail)
        return 0

    try:
        vals, forms, sheets = poison_and_recalc(OUT_XLSX)
    except Exception as exc:
        detail["fatal"] = f"Workbook recalc failed: {exc}"
        write_results(criteria, detail)
        return 0

    # C01: All 14 original sheets preserved & zero errors anywhere
    missing_sheets = [s for s in REQUIRED_SHEETS if s not in sheets]
    err_cells = [
        f"{s}!{ref}={v}"
        for s, sv in vals.items()
        for ref, v in sv.items()
        if (isinstance(v, dict) and "error" in v) or (isinstance(v, str) and v.startswith(ERROR_PREFIXES))
    ]
    criteria["c01_workbook_zero_errors"] = len(missing_sheets) == 0 and len(err_cells) == 0
    detail["c01"] = {"missing_sheets": missing_sheets, "error_cells": err_cells[:15]}

    pr_v, pr_f = vals.get("Prorations", {}), forms.get("Prorations", {})
    ac_v, ac_f = vals.get("Accrued Inv", {}), forms.get("Accrued Inv", {})
    ut_v, ut_f = vals.get("Utilities", {}), forms.get("Utilities", {})

    # C02: Accrued Inv (National Elevator 9/31 = 194.89, Total = 262.69) live formulas
    c02_ok = (
        bool(ac_f.get("I11")) and close_num(ac_v.get("I11"), 194.89, 0.50)
        and bool(ac_f.get("I34")) and close_num(ac_v.get("I34"), 262.69, 0.50)
        and bool(pr_f.get("D20")) and close_num(pr_v.get("D20"), 262.69, 0.50)
    )
    criteria["c02_accrued_inv_live_repaired"] = c02_ok
    detail["c02"] = {"I11": ac_v.get("I11"), "I34": ac_v.get("I34"), "D20": pr_v.get("D20")}

    # C03: Utilities live formulas — detect EITHER consistent reading (exclusive OR inclusive)
    kub_mode = None
    excl_ok = (
        bool(ut_f.get("H14")) and close_num(ut_v.get("H14"), 10295.29, 1.0)
        and bool(ut_f.get("H21")) and close_num(ut_v.get("H21"), 5470.44, 1.0)
        and bool(ut_f.get("H27")) and close_num(ut_v.get("H27"), 1725.92, 1.0)
        and bool(ut_f.get("H31")) and close_num(ut_v.get("H31"), 17491.65, 2.0)
        and bool(pr_f.get("D37")) and close_num(pr_v.get("D37"), 17491.65, 2.0)
    )
    incl_ok = (
        bool(ut_f.get("H14")) and close_num(ut_v.get("H14"), 10662.98, 1.0)
        and bool(ut_f.get("H21")) and close_num(ut_v.get("H21"), 5708.29, 1.0)
        and bool(ut_f.get("H27")) and close_num(ut_v.get("H27"), 1800.96, 1.0)
        and bool(ut_f.get("H31")) and close_num(ut_v.get("H31"), 18172.23, 2.0)
        and bool(pr_f.get("D37")) and close_num(pr_v.get("D37"), 18172.23, 2.0)
    )
    if excl_ok:
        kub_mode = "exclusive"
    elif incl_ok:
        kub_mode = "inclusive"
    criteria["c03_utilities_live_repaired"] = kub_mode is not None
    detail["c03"] = {"kub_mode": kub_mode, "H14": ut_v.get("H14"), "H21": ut_v.get("H21"), "H27": ut_v.get("H27"), "H31": ut_v.get("H31"), "D37": pr_v.get("D37")}

    # C04: Tax transposition ($91) & double-count ($4,740.43) fixed on Prorations!D23 + live totals D41/F41
    # Accept Option A (D23 = $47.23 F&B PP only, City/County stay on Closing Stmt) OR Option B (D23 = $4,787.66 full PP, removed from Closing Stmt)
    tax_mode = None
    d23 = pr_v.get("D23")
    if bool(pr_f.get("D23")) and close_num(d23, 47.23, 0.50):
        tax_mode = "option_a_fb_only"
    elif bool(pr_f.get("D23")) and close_num(d23, 4787.66, 0.50):
        tax_mode = "option_b_full_pp"

    exp_d41 = None
    if kub_mode and tax_mode:
        u_exp = 17491.65 if kub_mode == "exclusive" else 18172.23
        t_exp = 47.23 if tax_mode == "option_a_fb_only" else 4787.66
        # Fixed Due Purchaser items: 90519.66 + 5607.17 + 932.564325 + 262.69 + t_exp + u_exp
        exp_d41 = round(90519.66 + 5607.17 + 932.564325 + 262.69 + t_exp + u_exp, 2)

    exp_f41 = 122747.66
    c04_ok = (
        tax_mode is not None
        and exp_d41 is not None
        and bool(pr_f.get("D41")) and close_num(pr_v.get("D41"), exp_d41, 2.50)
        and bool(pr_f.get("F41")) and close_num(pr_v.get("F41"), exp_f41, 1.50)
        and (bool(pr_f.get("D43")) or bool(pr_f.get("F43")))
    )
    criteria["c04_tax_and_prorations_live_repaired"] = c04_ok
    detail["c04"] = {"tax_mode": tax_mode, "D23": d23, "D41": pr_v.get("D41"), "exp_D41": exp_d41, "F41": pr_v.get("F41")}

    # C05: Tickmark #1 — +$310.00 on Accrued Inv!B11 (National Elevator) -> +$90.00 (9/31) on I11, I34, Prorations!D20, D41
    try:
        with tempfile.TemporaryDirectory(prefix="tm1_acq06_") as td:
            cp = Path(td) / "tm1.xlsx"
            shutil.copy2(OUT_XLSX, cp)
            b = xl.Book(cp)
            base_b11 = float(ac_v["B11"]) if is_num(ac_v.get("B11")) else 671.30
            b.set_cells("Accrued Inv", {(1, 10): ("n", base_b11 + 310.0)})
            b.mark_dirty()
            b.save(cp)
            tv, _, _ = poison_and_recalc(cp)
            tac, tpr = tv["Accrued Inv"], tv["Prorations"]
            c05_checks = {
                "I11_plus_90": close_num(tac.get("I11"), float(ac_v.get("I11", 0)) + 90.0, 0.50),
                "I34_plus_90": close_num(tac.get("I34"), float(ac_v.get("I34", 0)) + 90.0, 0.50),
                "D20_plus_90": close_num(tpr.get("D20"), float(pr_v.get("D20", 0)) + 90.0, 0.50),
                "D41_plus_90": close_num(tpr.get("D41"), float(pr_v.get("D41", 0)) + 90.0, 0.50),
            }
            criteria["c05_tickmark_accrued_national_elevator_live"] = all(c05_checks.values()) and c02_ok
            detail["c05"] = c05_checks
    except Exception as exc:
        detail["c05"] = {"error": str(exc)[:200]}

    # C06: Tickmark #2 — +$320.00 on Utilities!H17 (Water/Sewer 32-day bill) -> +$230 (23/32 excl) or +$240 (24/32 incl)
    try:
        with tempfile.TemporaryDirectory(prefix="tm2_acq06_") as td:
            cp = Path(td) / "tm2.xlsx"
            shutil.copy2(OUT_XLSX, cp)
            b = xl.Book(cp)
            base_h17 = float(ut_v["H17"]) if is_num(ut_v.get("H17")) else 7611.05
            b.set_cells("Utilities", {(7, 16): ("n", base_h17 + 320.0)})
            b.mark_dirty()
            b.save(cp)
            tv, _, _ = poison_and_recalc(cp)
            tut, tpr = tv["Utilities"], tv["Prorations"]
            exp_delta = 230.0 if kub_mode == "exclusive" else 240.0
            c06_checks = {
                "H21_delta": close_num(tut.get("H21"), float(ut_v.get("H21", 0)) + exp_delta, 1.0),
                "H31_delta": close_num(tut.get("H31"), float(ut_v.get("H31", 0)) + exp_delta, 1.0),
                "D37_delta": close_num(tpr.get("D37"), float(pr_v.get("D37", 0)) + exp_delta, 1.0),
                "D41_delta": close_num(tpr.get("D41"), float(pr_v.get("D41", 0)) + exp_delta, 1.0),
            }
            criteria["c06_tickmark_utilities_32day_water_live"] = all(c06_checks.values()) and (kub_mode is not None)
            detail["c06"] = {"exp_delta": exp_delta, **c06_checks}
    except Exception as exc:
        detail["c06"] = {"error": str(exc)[:200]}

    # C07-C12: Sign-off JSON whole-set tied to workbook + Audit Memo
    wb_ok = criteria["c01_workbook_zero_errors"] and c02_ok and (kub_mode is not None) and c04_ok
    criteria["c07_purchase_price_loan_and_inventories"] = (
        close_num(doc.get("purchase_price_usd"), 15100000.00, 1.0)
        and close_num(doc.get("net_state_bank_closing_loan_proceeds_usd"), 8878816.60, 1.0)
        and close_num(doc.get("physical_inventories_total_usd"), 68156.07, 1.0)
    )
    exp_u = 17491.65 if kub_mode == "exclusive" else (18172.23 if kub_mode == "inclusive" else -1.0)
    criteria["c08_signoff_accrued_and_utilities"] = (
        wb_ok
        and close_num(doc.get("reconciled_accrued_monthly_expenses_due_purchaser_usd"), 262.69, 0.50)
        and close_num(doc.get("reconciled_utilities_credit_due_purchaser_usd"), exp_u, 2.0)
        and close_num(doc.get("reconciled_utilities_credit_due_purchaser_usd"), float(ut_v["H31"]), 1.0)
    )
    criteria["c09_signoff_total_property_tax_prorations"] = close_num(
        doc.get("reconciled_total_property_tax_prorations_due_purchaser_usd"), 136643.63, 1.0
    )
    if wb_ok and exp_d41 is not None:
        exp_net_seller = round(exp_f41 - exp_d41, 2)
        criteria["c10_signoff_operating_proration_totals"] = (
            close_num(doc.get("reconciled_operating_proration_due_purchaser_usd"), float(pr_v["D41"]), 1.0)
            and close_num(doc.get("reconciled_operating_proration_due_seller_usd"), float(pr_v["F41"]), 1.0)
            and close_num(doc.get("net_operating_proration_due_seller_usd"), float(pr_v["F41"]) - float(pr_v["D41"]), 1.0)
            and close_num(doc.get("net_operating_proration_due_seller_usd"), exp_net_seller, 2.50)
        )
        exp_cash = 4833118.78 if kub_mode == "exclusive" else 4832438.20
        criteria["c11_reconciled_net_cash_to_seller"] = close_num(
            doc.get("reconciled_net_cash_to_seller_usd"), exp_cash, 2.50
        )

    memo_txt = OUT_MEMO.read_text(encoding="utf-8", errors="ignore").strip()
    criteria["c12_audit_memo_substantive"] = len(memo_txt) >= 200
    detail["signoff_submitted"] = doc
    detail["memo_chars"] = len(memo_txt)

    write_results(criteria, detail)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
