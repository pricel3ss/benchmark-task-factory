#!/usr/bin/env python3
"""Zero-spoiler 4-gate deterministic verifier for knox-exit-05-blind-nwc-audit.

Grades the agent's restated workbook & neutral executive sign-off WITHOUT forcing rigid
row ordering or leaking hidden traps in the prompt:
  1. gate_formula_and_untouched: Poisoned-cache headless LibreOffice recalc, zero formula
     errors, required summary/waterfall formulas intact, live 'PS BS' linkage in at least
     one populated (SPARE) row in H19:H26, and 100% untouched 'PS BS' & core historical rows.
  2. gate_bottom_line_restatement: Restated bottom-line Available Proceeds (H27), Net
     Available Proceeds (H35/M36/N36), Gross Deal XIRR (N41), and Equity Multiple (N42)
     match economic truth within fair CPA convention tolerance (+-$600 covering inclusive vs
     exclusive stub day-count / optional $9.67 trash proration adjustment, while missing any
     actual NWC or utility defect misses by $7,117 to $319,683).
  3. gate_tickmark_perturbations: 4 orthogonal accounting-invariance & cascade perturbations:
     - Pert A ('PS BS'!E10 Guest Ledger +$100k): H27/H35 stay invariant (+-$0.50)
     - Pert B ('PS BS'!E44 Accrued Prop Tax +$50k): H27/H35 stay invariant (+-$0.50)
     - Pert C ('PS BS'!E6 Operating Cash +$200k & H30 Holdback +$100k): H27 +$200k, H35 +$300k
     - Pert D ('PS BS'!E11 City Ledger +$50k): H27/H35 rise +$50k (proves only fixed <60d
       conveyed portion was reversed, leaving retained >=60d City Ledger intact!)
  4. gate_executive_signoff: Neutral controller_signoff.json matches actual_closing_date,
     HOLD_AND_RESTATE decision, ties to workbook H27/H35/N41/N42, and controller_memo.md exists.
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
OUT_JSON = WORKSPACE / "output/controller_signoff.json"
OUT_MEMO = WORKSPACE / "output/controller_memo.md"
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

REQUIRED_SUMMARY_FORMULAS = ["H18", "H27", "H35", "M36", "N36", "D22", "D23", "D24", "N41", "N42"]

# Economic truth:
#   H18 reported book NWC = 1,682,990.00
#   Conveyed assets double-counted = -193,133.14 (House Bank 2,500 + Guest Ledger 25,824 + <60d City Ledger 149,259.14 + F&B Inv 2,050 + Prepaid Other 13,500)
#   Settled liabilities double-deducted = +186,016.00 (Accrued Prop Tax 175,085 + Advance Deposits 10,931)
#   Unbilled pre-cutoff KUB meter-split stub (billed 09/17 $23,889 KUB invoice left untouched in A/P Trade
#   since no Oct 2025 A/P Aging subledger exists in the dataroom):
#     - Inclusive billing cycle (32d Electric / 30d Non-Electric, matching KUB printed cycle): -11,604.81 -> H27 = 19,164,353.43, H35 = 18,814,353.43, N41 = 0.099911, N42 = 1.742068
#     - Exclusive billing cycle (31d Electric / 29d Non-Electric): -11,989.73 -> H27 = 19,163,968.51, H35 = 18,813,968.51, N41 = 0.099908, N42 = 1.742037
#   Centered on midpoint 19,164,160.97 +- 250.00 (accepts both exact meter-split conventions + optional $9.67 WM credit,
#   while catching single-cycle KUB shortcuts (+$457), uncollected Cadence payoff gain-contingency padding (+$3,440),
#   or any omitted NWC asset/liability adjustment).
EXPECTED_BOTTOM_LINE: dict[str, tuple[float, float]] = {
    "H18": (1682990.00, 0.05),
    "H27": (19164160.97, 250.00),
    "H30": (-350000.00, 0.05),
    "H35": (18814160.97, 250.00),
    "M36": (18814160.97, 250.00),
    "N36": (18814160.97, 250.00),
    "N41": (0.099909, 5.0e-5),
    "N42": (1.742053, 2.0e-4),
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
    with tempfile.TemporaryDirectory(prefix="grade_exit05_blind_") as td:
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
        "gate_bottom_line_restatement": 0,
        "gate_tickmark_perturbations": 0,
        "gate_executive_signoff": 0,
    }
    detail: dict[str, Any] = {}

    if not OUT_XLSX.is_file() or not OUT_JSON.is_file() or not OUT_MEMO.is_file():
        detail["fatal"] = (
            f"Missing deliverable(s): xlsx={OUT_XLSX.is_file()}, "
            f"json={OUT_JSON.is_file()}, memo={OUT_MEMO.is_file()}"
        )
        write_results(numeric, detail)
        return

    try:
        raw_json = OUT_JSON.read_text(encoding="utf-8")
        if len(raw_json) > 100_000:
            detail["fatal"] = "JSON deliverable exceeds 100 KB limit"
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

    # Gate 1: Formula integrity + live 'PS BS' reference in (SPARE) rows H19:H26 + untouched protection
    missing_formulas = [c for c in REQUIRED_SUMMARY_FORMULAS if not sa_forms.get(c)]
    spare_ps_bs_refs = [
        f"H{r}"
        for r in range(19, 27)
        if "PS BS" in (sa_forms.get(f"H{r}") or "").upper()
    ]
    formula_errors = [
        f"{s}!{c}"
        for s, sv in wb_vals.items()
        for c, v in sv.items()
        if isinstance(v, dict) and "error" in v
    ]

    untouched_bad: list[str] = []
    src_cand = (
        SRC_XLSX
        if SRC_XLSX.is_file()
        else (
            Path(__file__).resolve().parent.parent
            / "environment/dataroom/Asset Sale/09. Sales Analysis/Cumberland House - Final Sales Analysis.xlsx"
        )
    )
    if src_cand.is_file():
        src_vals, _, _ = poison_and_recalc(src_cand)
        for ref, orig_v in src_vals["PS BS"].items():
            got_v = ps_vals.get(ref)
            if is_num(orig_v):
                if not close_num(got_v, float(orig_v), 1e-4):
                    untouched_bad.append(f"PS BS!{ref}")
            elif norm_str(got_v) != norm_str(orig_v):
                untouched_bad.append(f"PS BS!{ref}")
        protected_sa = (
            [f"H{r}" for r in range(11, 19)]
            + ["H30"]
            + [
                f"{col}{r}"
                for col in ("K", "L", "M")
                for r in range(11, 36)
                if f"{col}{r}" in src_vals["SALES ANALYSIS"]
            ]
        )
        for ref in protected_sa:
            orig_v = src_vals["SALES ANALYSIS"].get(ref)
            got_v = sa_vals.get(ref)
            if is_num(orig_v) and not close_num(got_v, float(orig_v), 0.02):
                untouched_bad.append(f"SALES ANALYSIS!{ref}")

    g1_ok = (
        len(missing_formulas) == 0
        and len(spare_ps_bs_refs) >= 1
        and len(formula_errors) == 0
        and len(untouched_bad) == 0
    )
    numeric["gate_formula_and_untouched"] = int(g1_ok)
    detail["gate_formula_and_untouched"] = {
        "ok": g1_ok,
        "missing_formulas": missing_formulas,
        "spare_ps_bs_formula_cells": spare_ps_bs_refs,
        "formula_errors": formula_errors[:10],
        "untouched_bad": untouched_bad[:10],
        "recalc_seconds": recalc_info.get("seconds"),
    }

    # Gate 2: Bottom-line restated economic proceeds & deal returns
    val_mismatches: dict[str, Any] = {}
    for cref, (exp_v, tol) in EXPECTED_BOTTOM_LINE.items():
        got_v = sa_vals.get(cref)
        if not close_num(got_v, exp_v, tol):
            val_mismatches[cref] = {"got": got_v, "expected": exp_v, "tol": tol}
    g2_ok = len(val_mismatches) == 0
    numeric["gate_bottom_line_restatement"] = int(g2_ok)
    detail["gate_bottom_line_restatement"] = {"ok": g2_ok, "mismatches": val_mismatches}

    # Gate 3: 4 Orthogonal Tickmark Accounting-Invariance & Waterfall Perturbations
    base_h27 = float(sa_vals["H27"]) if is_num(sa_vals.get("H27")) else 19164160.97
    base_h35 = float(sa_vals["H35"]) if is_num(sa_vals.get("H35")) else 18814160.97

    pert_specs = [
        {
            "name": "transferred_guest_ledger_invariance",
            "edits": [("PS BS", "E10", 125824.0)],  # +$100k conveyed Guest Ledger -> H18 +$100k, H27/H35 invariant
            "expected_sa": {
                "H18": (1782990.00, 0.05),
                "H27": (base_h27, 0.50),
                "H35": (base_h35, 0.50),
            },
        },
        {
            "name": "settled_accrued_prop_tax_invariance",
            "edits": [("PS BS", "E44", 225085.0)],  # +$50k settled Accrued Prop Tax -> H18 -$50k, H27/H35 invariant
            "expected_sa": {
                "H18": (1632990.00, 0.05),
                "H27": (base_h27, 0.50),
                "H35": (base_h35, 0.50),
            },
        },
        {
            "name": "retained_operating_cash_and_holdback_cascade",
            "edits": [("PS BS", "E6", 871479.0), ("SALES ANALYSIS", "H30", -250000.0)],  # +$200k cash, +$100k holdback
            "expected_sa": {
                "H18": (1882990.00, 0.05),
                "H27": (base_h27 + 200000.0, 0.50),
                "H35": (base_h35 + 300000.0, 0.50),
                "M36": (base_h35 + 300000.0, 0.50),
                "N36": (base_h35 + 300000.0, 0.50),
            },
        },
        {
            "name": "retained_city_ledger_responsiveness",
            "edits": [("PS BS", "E11", 518942.0)],  # +$50k extra City Ledger belongs to Seller -> H27/H35 rise +$50k
            "expected_sa": {
                "H18": (1732990.00, 0.05),
                "H27": (base_h27 + 50000.0, 0.50),
                "H35": (base_h35 + 50000.0, 0.50),
            },
        },
    ]

    pert_results: dict[str, Any] = {}
    g3_ok = True
    for pert in pert_specs:
        pname = pert["name"]
        try:
            with tempfile.TemporaryDirectory(prefix=f"pert05b_{pname}_") as td:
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

    # Gate 4: Neutral executive sign-off JSON + non-empty controller_memo.md (companion-gated on Gates 1-3)
    memo_txt = OUT_MEMO.read_text(encoding="utf-8", errors="ignore").strip()
    signoff_checks = {
        "actual_closing_date": norm_str(doc.get("actual_closing_date")) == "2025-10-02",
        "distribution_decision": norm_str(doc.get("distribution_decision")) == "HOLD_AND_RESTATE",
        "restated_available_proceeds_usd": close_num(doc.get("restated_available_proceeds_usd"), 19164160.97, 250.00),
        "restated_net_available_proceeds_after_holdback_usd": close_num(
            doc.get("restated_net_available_proceeds_after_holdback_usd"), 18814160.97, 250.00
        ),
        "restated_gross_deal_xirr_decimal": close_num(doc.get("restated_gross_deal_xirr_decimal"), 0.099909, 5.0e-5),
        "restated_gross_deal_equity_multiple_x": close_num(
            doc.get("restated_gross_deal_equity_multiple_x"), 1.742053, 2.0e-4
        ),
        "ties_to_workbook_h27": is_num(sa_vals.get("H27"))
        and close_num(doc.get("restated_available_proceeds_usd"), float(sa_vals["H27"]), 0.50),
        "ties_to_workbook_h35": is_num(sa_vals.get("H35"))
        and close_num(doc.get("restated_net_available_proceeds_after_holdback_usd"), float(sa_vals["H35"]), 0.50),
        "memo_substantive": len(memo_txt) >= 200,
    }
    g4_ok = all(signoff_checks.values()) and g1_ok and g2_ok and g3_ok
    numeric["gate_executive_signoff"] = int(g4_ok)
    detail["gate_executive_signoff"] = {
        "ok": g4_ok,
        "failed_checks": [k for k, ok in signoff_checks.items() if not ok],
        "memo_chars": len(memo_txt),
    }

    gates = [g1_ok, g2_ok, g3_ok, g4_ok]
    numeric["partial_score"] = round(sum(int(x) for x in gates) / len(gates), 4)
    numeric["reward"] = 1.0 if all(gates) else 0.0
    write_results(numeric, detail)


if __name__ == "__main__":
    main()
