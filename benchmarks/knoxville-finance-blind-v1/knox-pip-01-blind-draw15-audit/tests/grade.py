#!/usr/bin/env python3
"""Mercor-style 12-criterion non-brittle verifier for knox-pip-01-blind-draw15-audit (T0 = 2021-02-10)."""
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
OUT_XLSX = WORKSPACE / "output/knoxville_draw15_schedule_repaired.xlsx"
OUT_JSON = WORKSPACE / "output/draw15_audit_signoff.json"
OUT_MEMO = WORKSPACE / "output/draw15_audit_memo.md"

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
REQUIRED_SHEETS = ["LENDER", "Summary", "Draw Detail", "Adjustments", "OS&E BreakDown (D14)"]


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def close_num(got: Any, exp: float, tol: float) -> bool:
    return is_num(got) and abs(float(got) - exp) <= tol


def poison_and_recalc(xlsx_path: Path) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, str]], list[str]]:
    with tempfile.TemporaryDirectory(prefix="grade_d15_") as td:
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
        "c02_summary_live_repaired_totals": False,
        "c03_lender_sheet_ties_to_summary": False,
        "c04_tickmark_truncated_sumifs_repaired": False,
        "c05_tickmark_loan_mod_no_double_count": False,
        "c06_modified_loan_commitment": False,
        "c07_reconciled_loan_drawn_and_undrawn_pre_escrow": False,
        "c08_reconciled_equity_increase": False,
        "c09_draw15_gross_and_exhibit_a_stated": False,
        "c10_draw15_true_remaining_retainage": False,
        "c11_draw15_net_new_loan_advance": False,
        "c12_post_escrow_availability_and_memo": False,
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

    missing_sheets = [s for s in REQUIRED_SHEETS if s not in sheets]
    err_cells = [
        f"{s}!{ref}={v}"
        for s, sv in vals.items()
        for ref, v in sv.items()
        if (isinstance(v, dict) and "error" in v) or (isinstance(v, str) and v.startswith(ERROR_PREFIXES))
    ]
    criteria["c01_workbook_zero_errors"] = len(missing_sheets) == 0 and len(err_cells) == 0
    detail["c01"] = {"missing_sheets": missing_sheets, "error_cells": err_cells[:15]}

    sa_v, sa_f = vals.get("Summary", {}), forms.get("Summary", {})
    sum_expected = {
        "E9": (21332443.00, 1.0, False),
        "I8": (-968874.95, 1.0, True),
        "I9": (1000000.00, 1.0, True),
        "I11": (31125.05, 1.0, True),
        "I52": (31125.05, 1.0, True),
        "U9": (630399.86, 1.0, True),
        "W8": (2354262.67, 1.0, True),
        "W9": (20515152.07, 1.0, True),
        "X9": (817290.93, 1.0, True),
        "W11": (31201461.73, 1.0, True),
        "W52": (31201461.73, 1.0, True),
    }
    c02_bad = {}
    for ref, (exp, tol, need_f) in sum_expected.items():
        got, has_f = sa_v.get(ref), bool(sa_f.get(ref))
        if not close_num(got, exp, tol) or (need_f and not has_f):
            c02_bad[ref] = {"got": got, "expected": exp, "has_formula": has_f}
    criteria["c02_summary_live_repaired_totals"] = len(c02_bad) == 0
    detail["c02"] = {"mismatches": c02_bad}

    lender_v, lender_f = vals.get("LENDER", {}), forms.get("LENDER", {})
    lender_live_nums = [float(lender_v[ref]) for ref in lender_f if is_num(lender_v.get(ref))]
    has_l_drawn = any(abs(x - 20515152.07) <= 1.0 for x in lender_live_nums)
    has_l_undrawn = any(abs(x - 817290.93) <= 1.0 for x in lender_live_nums)
    has_l_total = any(abs(x - 31201461.73) <= 1.0 for x in lender_live_nums)
    lender_errs = [c for c in err_cells if c.startswith("LENDER!")]
    criteria["c03_lender_sheet_ties_to_summary"] = len(lender_errs) == 0 and has_l_drawn and has_l_undrawn and has_l_total
    detail["c03"] = {"has_drawn": has_l_drawn, "has_undrawn": has_l_undrawn, "has_total": has_l_total, "errs": lender_errs[:5]}

    # C04: Tickmark #1 — Append $50,000 Draw #5 General Contractor item past row 371
    try:
        with tempfile.TemporaryDirectory(prefix="tm1_d15_") as td:
            cp = Path(td) / "tm1.xlsx"
            shutil.copy2(OUT_XLSX, cp)
            b = xl.Book(cp)
            dd = b.cells("Draw Detail")
            append_row_0 = max(max(ri for (_, ri) in dd) + 1, 375)
            b.set_cells("Draw Detail", {
                (1, append_row_0): ("s", "Tickmark Test Contractor"),
                (2, append_row_0): ("s", "General Contractor"),
                (3, append_row_0): ("n", 5.0),
                (6, append_row_0): ("n", 50000.0),
            })
            b.mark_dirty()
            b.save(cp)
            tv, _, _ = poison_and_recalc(cp)
            tsa = tv["Summary"]
            c04_checks = {
                "K20_plus_50k": close_num(tsa.get("K20"), float(sa_v.get("K20", 0)) + 50000.0, 1.0),
                "W52_plus_50k": close_num(tsa.get("W52"), float(sa_v.get("W52", 0)) + 50000.0, 1.0),
                "W9_plus_50k": close_num(tsa.get("W9"), float(sa_v.get("W9", 0)) + 50000.0, 1.0),
                "X9_minus_50k": close_num(tsa.get("X9"), float(sa_v.get("X9", 0)) - 50000.0, 1.0),
            }
            criteria["c04_tickmark_truncated_sumifs_repaired"] = all(c04_checks.values()) and criteria["c02_summary_live_repaired_totals"]
            detail["c04"] = c04_checks
    except Exception as exc:
        detail["c04"] = {"error": str(exc)[:200]}

    # C05: Tickmark #2 — +$10,000 Draw #3 fee -> W9 tracks I9 with zero +I52 double-count (accepts equivalent fixes!)
    try:
        with tempfile.TemporaryDirectory(prefix="tm2_d15_") as td:
            cp = Path(td) / "tm2.xlsx"
            shutil.copy2(OUT_XLSX, cp)
            b = xl.Book(cp)
            dd = b.cells("Draw Detail")
            target_fee_pos, target_fee_val = None, None
            for (ci, ri), rec in sorted(dd.items()):
                if ci == 3 and isinstance(rec.get("v"), (int, float)) and int(round(float(rec["v"]))) == 3:
                    cat = str(dd.get((2, ri), {}).get("v") or "").strip()
                    amt = dd.get((6, ri), {}).get("v")
                    if cat != "Equity Increase" and "lender" not in cat.lower() and isinstance(amt, (int, float)) and amt > 100.0:
                        target_fee_pos, target_fee_val = (6, ri), float(amt)
                        break
            if target_fee_pos is None or target_fee_val is None:
                raise RuntimeError("Could not locate Draw #3 fee row")
            b.set_cells("Draw Detail", {target_fee_pos: ("n", target_fee_val + 10000.0)})
            b.mark_dirty()
            b.save(cp)
            tv, _, _ = poison_and_recalc(cp)
            tsa = tv["Summary"]
            d_i9 = (float(tsa["I9"]) - float(sa_v["I9"])) if (is_num(tsa.get("I9")) and is_num(sa_v.get("I9"))) else float("nan")
            d_w9 = (float(tsa["W9"]) - float(sa_v["W9"])) if (is_num(tsa.get("W9")) and is_num(sa_v.get("W9"))) else float("nan")
            i8_t, i9_t, i10_t = float(tsa.get("I8", 0) or 0), float(tsa.get("I9", 0) or 0), float(tsa.get("I10", 0) or 0)
            e9_t, w9_t = float(tsa.get("E9", 0) or 0), float(tsa.get("W9", 0) or 0)
            c05_checks = {
                "I52_plus_10k": close_num(tsa.get("I52"), 41125.05, 1.0),
                "W52_plus_10k": close_num(tsa.get("W52"), 31211461.73, 1.0),
                "I11_equals_sum_I8_I10": close_num(tsa.get("I11"), i8_t + i9_t + i10_t, 1.0),
                "W9_tracks_I9_no_double_count": math.isfinite(d_i9) and math.isfinite(d_w9) and abs(d_w9 - d_i9) <= 1.0 and (abs(d_i9 - 10000.0) <= 1.0 or abs(d_i9) <= 1.0),
                "X9_equals_E9_minus_W9": close_num(tsa.get("X9"), e9_t - w9_t, 1.0),
            }
            criteria["c05_tickmark_loan_mod_no_double_count"] = all(c05_checks.values()) and criteria["c02_summary_live_repaired_totals"]
            detail["c05"] = c05_checks
    except Exception as exc:
        detail["c05"] = {"error": str(exc)[:200]}

    wb_ok = criteria["c01_workbook_zero_errors"] and criteria["c02_summary_live_repaired_totals"]
    criteria["c06_modified_loan_commitment"] = close_num(doc.get("modified_loan_commitment_usd"), 21332443.00, 1.0)
    criteria["c07_reconciled_loan_drawn_and_undrawn_pre_escrow"] = (
        wb_ok
        and close_num(doc.get("reconciled_cumulative_loan_drawn_pre_escrow_usd"), 20515152.07, 1.0)
        and close_num(doc.get("reconciled_undrawn_loan_availability_pre_escrow_usd"), 817290.93, 1.0)
        and close_num(doc.get("reconciled_cumulative_loan_drawn_pre_escrow_usd"), float(sa_v["W9"]), 1.0)
        and close_num(doc.get("reconciled_undrawn_loan_availability_pre_escrow_usd"), float(sa_v["X9"]), 1.0)
    )
    criteria["c08_reconciled_equity_increase"] = (
        wb_ok
        and close_num(doc.get("reconciled_cumulative_equity_increase_usd"), 2354262.67, 1.0)
        and close_num(doc.get("reconciled_cumulative_equity_increase_usd"), float(sa_v["W8"]), 1.0)
    )
    criteria["c09_draw15_gross_and_exhibit_a_stated"] = (
        close_num(doc.get("draw15_submitted_gross_request_usd"), 630399.86, 1.0)
        and close_num(doc.get("draw15_exhibit_a_requested_retainage_usd"), 274877.00, 1.0)
    )
    criteria["c10_draw15_true_remaining_retainage"] = close_num(doc.get("draw15_true_remaining_retainage_usd"), 258623.50, 1.0)
    criteria["c11_draw15_net_new_loan_advance"] = close_num(doc.get("draw15_net_new_loan_advance_if_escrow_funds_retainage_usd"), 371776.36, 1.5)
    memo_txt = OUT_MEMO.read_text(encoding="utf-8", errors="ignore").strip()
    criteria["c12_post_escrow_availability_and_memo"] = (
        close_num(doc.get("reconciled_undrawn_loan_availability_after_escrow_offset_usd"), 1075914.43, 1.5)
        and len(memo_txt) >= 200
    )
    detail["signoff_submitted"] = doc
    detail["memo_chars"] = len(memo_txt)
    write_results(criteria, detail)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
