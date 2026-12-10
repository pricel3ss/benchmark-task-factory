#!/usr/bin/env python3
"""6-Layer deterministic .xlsx + JSON verifier for knox-pip-02-draw-ledger-repair-closeout-recon."""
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
OUT_XLSX = WORKSPACE / "output/draw_schedule_repaired.xlsx"
OUT_JSON = WORKSPACE / "output/closeout_reconciliation.json"
START_XLSX = WORKSPACE / "dataroom/PIP & Renovation/Draws/Four Points - Knoxville, TN - Draw Schedule (2022 01 28).xlsx"

_parents = Path(__file__).resolve().parents
_xl_cands = [os.environ.get("XL_HOME", ""), "/opt/xl"]
if len(_parents) > 1:
    _xl_cands.append(str(_parents[1] / "environment/tools/xl"))
if len(_parents) > 3:
    _xl_cands.append(str(_parents[3] / "lender-deals-v1/_shared/xl"))
for cand_xl in _xl_cands:
    if cand_xl and Path(cand_xl, "xl.py").is_file():
        sys.path.insert(0, cand_xl)
        break

import xl  # type: ignore  # noqa: E402


ERROR_PREFIXES = ("#REF!", "#NAME?", "#VALUE!", "#DIV/0!", "#N/A", "#NUM!", "#NULL!", "Err:")


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def close_num(got: Any, expected: float, tol: float = 0.02) -> bool:
    return is_num(got) and abs(float(got) - expected) <= tol


def is_err_val(v: Any) -> bool:
    return isinstance(v, dict) or (isinstance(v, str) and any(v.strip().startswith(p) for p in ERROR_PREFIXES))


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


def poison_cached_formula_values(src: Path, dst: Path) -> None:
    """Poison all cached <v> tags inside formula cells so stored caches can never mask missing/broken formulas."""
    shutil.copy2(src, dst)
    book = xl.Book(dst)
    cell_re = re.compile(rb'<c r="([A-Z]+\d+)"([^>]*?)>(.*?)</c>', re.S)
    ftag_re = re.compile(rb"<f(?:\s[^>]*)?(?:/>|>.*?</f>)", re.S)
    vtag_re = re.compile(rb"<v[^>]*>.*?</v>", re.S)
    t_attr_re = re.compile(rb'\s+t="[^"]*"')

    for s in book.sheets:
        pname = book.part(s)

        def _poison(m: re.Match[bytes]) -> bytes:
            ref_b, attrs_b, inner_b = m.group(1), m.group(2), m.group(3)
            if not ftag_re.search(inner_b):
                return m.group(0)
            clean_attrs = t_attr_re.sub(b"", attrs_b)
            no_v = vtag_re.sub(b"", inner_b)
            return b'<c r="' + ref_b + b'"' + clean_attrs + b">" + no_v + b"<v>-777777777.77</v></c>"

        book.parts[pname] = cell_re.sub(_poison, book.parts[pname])
    book.save(dst)


def recalc_poisoned(xlsx_path: Path) -> tuple[xl.Book, dict[str, dict[str, Any]]]:
    with tempfile.TemporaryDirectory(prefix="pip02_poison_") as td:
        p_xlsx = Path(td) / "poisoned.xlsx"
        poison_cached_formula_values(xlsx_path, p_xlsx)
        results, _ = xl.recalculate(p_xlsx, iterate=True)
    book = xl.Book(xlsx_path)
    state: dict[str, dict[str, Any]] = {}
    for s in book.sheets:
        calc = results.get(s, {})
        state[s] = {
            xl.a1(*pos): (calc.get(pos) if rec["f"] is not None else xl.stored(rec))
            for pos, rec in book.cells(s).items()
        }
    return book, state


def expected_lender_grid(sum_state: dict[str, Any]) -> dict[str, float]:
    """Compute exact expected value for all 154 required numeric cells on LENDER from repaired Summary."""
    def sv(col: str, row: int) -> float:
        v = sum_state.get(f"{col}{row}", 0.0)
        return float(v) if is_num(v) else 0.0

    cols_j_to_s = ["J", "K", "L", "M", "N", "O", "P", "Q", "R", "S"]
    cols_t_to_aa = ["T", "U", "V", "W", "X", "Y", "Z", "AA"]

    def sum_for_lcol(lcol: str, rows: list[int]) -> float:
        if lcol == "C":
            return sum(sv("C", r) for r in rows)
        if lcol == "D":
            return sum(sv("D", r) for r in rows)
        if lcol == "E":
            return sum(sv("C", r) + sv("D", r) for r in rows)
        if lcol == "F":
            return sum(sv("F", r) for r in rows)
        if lcol == "G":
            return sum(sv("G", r) + sv("H", r) for r in rows)
        if lcol == "H":
            return sum(sv("I", r) for r in rows)
        if lcol == "I":
            return sum(sv(sc, r) for sc in cols_j_to_s for r in rows)
        if lcol == "J":
            return sum(sv(sc, r) for sc in cols_t_to_aa for r in rows)
        if lcol == "K":
            return sum(sv("AB", r) for r in rows)
        if lcol == "M":
            return sum(sv("AD", r) for r in rows)
        if lcol == "N":
            return sum(sv("AE", r) for r in rows)
        raise ValueError(lcol)

    val_cols = ["C", "D", "E", "F", "G", "H", "I", "J", "K", "M", "N"]
    pct_cols = ["F", "G", "H", "I", "J", "K", "M", "N"]
    row_map = {
        8: [8],
        9: [9],
        10: [10],
        17: [15, 16],
        18: [19, 20, 21, 22],
        19: [38],
        20: list(range(25, 38)),
        22: [41, 42, 43, 44],
        23: [45, 46],
        24: [49, 50],
    }
    exp: dict[str, float] = {}
    for lr, srows in row_map.items():
        for lc in val_cols:
            exp[f"{lc}{lr}"] = sum_for_lcol(lc, srows)
    for lc in val_cols:
        exp[f"{lc}11"] = exp[f"{lc}8"] + exp[f"{lc}9"] + exp[f"{lc}10"]
        exp[f"{lc}27"] = sum(exp[f"{lc}{r}"] for r in (17, 18, 19, 20, 22, 23, 24))
        exp[f"{lc}32"] = 0.0
    e27 = exp["E27"]
    for lc in pct_cols:
        exp[f"{lc}28"] = exp[f"{lc}27"] / e27
    return exp


def apply_edits_safe(book: xl.Book, sheet: str, edits: dict[tuple[int, int], tuple[str, object]]) -> None:
    cur = book.cells(sheet)
    non_anchors = {p: v for p, v in edits.items() if cur.get(p, {}).get("anchor") != p}
    anchors = {p: v for p, v in edits.items() if cur.get(p, {}).get("anchor") == p}
    if non_anchors:
        book.set_cells(sheet, non_anchors)
    if anchors:
        book.set_cells(sheet, anchors)


def main() -> None:
    numeric: dict[str, float | int] = {
        "reward": 0.0,
        "partial_score": 0.0,
        "gate_poisoned_lo_recalc_zero_errors": 0,
        "gate_xml_formula_integrity_and_untouched": 0,
        "gate_summary_and_draw3_exact": 0,
        "gate_lender_executive_sheet_exact": 0,
        "gate_three_live_tickmark_perturbations": 0,
        "gate_closeout_reconciliation_json": 0,
    }
    detail: dict[str, Any] = {}

    if not OUT_XLSX.is_file() or not OUT_JSON.is_file():
        detail["fatal"] = f"Missing deliverable(s): xlsx={OUT_XLSX.is_file()}, json={OUT_JSON.is_file()}"
        write_results(numeric, detail)
        return

    try:
        start_book = xl.Book(START_XLSX)
        ans_book, state = recalc_poisoned(OUT_XLSX)
    except Exception as exc:
        detail["fatal"] = f"Workbook recalculation failed: {exc}"
        write_results(numeric, detail)
        return

    # Gate 1: Poisoned-cache LibreOffice recalculation produces 0 formula errors across all 5 sheets
    required_sheets = {"LENDER", "Summary", "Draw Detail", "Adjustments", "OS&E BreakDown (D14)"}
    missing_sheets = sorted(required_sheets - set(ans_book.sheets))
    err_cells: list[str] = []
    for s in required_sheets & set(ans_book.sheets):
        for ref, val in state.get(s, {}).items():
            if is_err_val(val):
                err_cells.append(f"{s}!{ref}={val}")
    g1_ok = (not missing_sheets) and (len(err_cells) == 0)
    numeric["gate_poisoned_lo_recalc_zero_errors"] = int(g1_ok)
    detail["gate_poisoned_lo_recalc_zero_errors"] = {
        "ok": g1_ok,
        "missing_sheets": missing_sheets,
        "error_cell_count": len(err_cells),
        "error_examples": err_cells[:15],
    }

    # Gate 2: XML <f> Formula Integrity & Untouched Input/Formula Preservation
    val_cols = ["C", "D", "E", "F", "G", "H", "I", "J", "K", "M", "N"]
    pct_cols = ["F", "G", "H", "I", "J", "K", "M", "N"]
    req_lender_f_refs = (
        [f"{c}{r}" for r in (8, 9, 10, 11, 17, 18, 19, 20, 22, 23, 24, 27, 32) for c in val_cols]
        + [f"{c}28" for c in pct_cols]
    )
    ans_lender_cells = ans_book.cells("LENDER") if "LENDER" in ans_book.sheets else {}
    missing_lender_f = [
        ref for ref in req_lender_f_refs
        if not ans_lender_cells.get(xl.a1_to_pos(ref) if hasattr(xl, "a1_to_pos") else (xl.col2n(re.match(r"([A-Z]+)", ref).group(1)), int(re.search(r"(\d+)", ref).group(1)) - 1), {}).get("f")
    ]

    # Check untouched formulas (normalized <f> text) and untouched inputs across Summary, Draw Detail, Adjustments, OS&E BreakDown (D14)
    def _norm_f(f_txt: str) -> str:
        return re.sub(r"\s+", "", f_txt.lstrip("=")).replace("_xlfn.", "").replace("_XLFN.", "").upper()

    missing_untouched_f: list[str] = []
    mutated_untouched_inputs: list[str] = []
    for s in ("Summary", "Draw Detail", "Adjustments", "OS&E BreakDown (D14)"):
        if s not in ans_book.sheets:
            continue
        sc_start = start_book.cells(s)
        sc_ans = ans_book.cells(s)
        for pos, rec in sc_start.items():
            ref = xl.a1(*pos)
            # Only Draw Detail!G105 (and optionally G106 if paired with I9) is allowed to change as a typed input
            if s == "Draw Detail" and ref in ("G105", "G106"):
                continue
            ans_rec = sc_ans.get(pos)
            if rec.get("f") is not None:
                # Summary SUMIFS cells referencing 'Draw Detail'! (repaired to full row range) and optional Summary!E/I/AD/AE adjustment cells are legitimately edited
                is_repaired_sumifs = (
                    s == "Summary"
                    and ("'Draw Detail'!" in str(rec.get("f")) or bool(re.match(r"^(E|I|AD|AE)\d+$", ref)))
                )
                if ans_rec is None or ans_rec.get("f") is None:
                    missing_untouched_f.append(f"{s}!{ref}")
                elif not is_repaired_sumifs and _norm_f(str(ans_rec["f"])) != _norm_f(str(rec["f"])):
                    missing_untouched_f.append(f"{s}!{ref}(altered)")
            else:
                v0 = xl.stored(rec)
                v1 = xl.stored(ans_rec) if ans_rec is not None else None
                if v0 in (None, "") and v1 in (None, ""):
                    continue
                if is_num(v0) and is_num(v1):
                    if abs(float(v0) - float(v1)) > 1e-4:
                        mutated_untouched_inputs.append(f"{s}!{ref}")
                elif str(v0).strip() != str(v1).strip():
                    mutated_untouched_inputs.append(f"{s}!{ref}")

    # Also confirm Summary F..Q SUMIFS contain no leftover $235 truncation
    ans_sum_cells = ans_book.cells("Summary") if "Summary" in ans_book.sheets else {}
    leftover_235 = [
        xl.a1(*pos) for pos, rec in ans_sum_cells.items()
        if rec.get("f") and "$235" in str(rec.get("f"))
    ]

    g2_ok = (
        len(missing_lender_f) == 0
        and len(missing_untouched_f) == 0
        and len(mutated_untouched_inputs) == 0
        and len(leftover_235) == 0
    )
    numeric["gate_xml_formula_integrity_and_untouched"] = int(g2_ok)
    detail["gate_xml_formula_integrity_and_untouched"] = {
        "ok": g2_ok,
        "missing_lender_formulas": missing_lender_f[:12],
        "missing_untouched_formulas": missing_untouched_f[:12],
        "mutated_untouched_inputs": mutated_untouched_inputs[:12],
        "leftover_row235_truncations": leftover_235[:12],
    }

    # Gate 3: Repaired Summary & Draw #3 Capital-Stack Exact Accuracy
    sum_st = state.get("Summary", {})
    check_cols = [
        "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O",
        "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z", "AA", "AB", "AD", "AE",
    ]
    bad_row63 = [f"{c}63={sum_st.get(f'{c}63')}" for c in check_cols if not close_num(sum_st.get(f"{c}63"), 0.0, 0.02)]
    i11_f = str(ans_sum_cells.get((8, 10), {}).get("f") or "").upper().replace(" ", "")
    ad9_f = str(ans_sum_cells.get((29, 8), {}).get("f") or "").upper().replace(" ", "")

    g3_checks = {
        "I8_net_equity_reimb": close_num(sum_st.get("I8"), -968874.95, 0.02),
        "I9_gross_loan_mod": close_num(sum_st.get("I9"), 1000000.00, 0.02),
        "I11_total_sources_draw3": close_num(sum_st.get("I11"), 31125.05, 0.02) and ("I8" in i11_f and "I10" in i11_f and "I52" not in i11_f),
        "AD8_cum_equity_increase": close_num(sum_st.get("AD8"), 2354262.67, 0.02),
        "AD9_cum_sbt_loan_drawn": close_num(sum_st.get("AD9"), 20828157.45, 0.02) and ("I52" not in ad9_f),
        "AE8_rem_equity_increase": close_num(sum_st.get("AE8"), -31125.05, 0.02),
        "AE9_true_undrawn_loan": close_num(sum_st.get("AE9"), 504285.55, 0.02),
        "AD11_total_sources_drawn": close_num(sum_st.get("AD11"), 31514467.11, 0.05),
        "AD52_total_uses_drawn": close_num(sum_st.get("AD52"), 31514467.11, 0.05),
        "AE11_total_remaining": close_num(sum_st.get("AE11"), 473160.50, 0.05),
        "row63_all_zero_checks": len(bad_row63) == 0,
    }
    g3_ok = all(g3_checks.values())
    numeric["gate_summary_and_draw3_exact"] = int(g3_ok)
    detail["gate_summary_and_draw3_exact"] = {"ok": g3_ok, "checks": g3_checks, "bad_row63": bad_row63[:8]}

    # Gate 4: Rebuilt LENDER Executive Sheet 154-Cell Exactness
    lender_st = state.get("LENDER", {})
    exp_lender = expected_lender_grid(sum_st)
    wrong_lender: list[str] = []
    for ref, want in exp_lender.items():
        got = lender_st.get(ref)
        tol = 1e-5 if ref.endswith("28") else 0.05
        if not close_num(got, want, tol):
            wrong_lender.append(f"{ref}: got={got!r}, want={want:.4f}")
    # Ensure Row 25 and L32 have no leftover values/errors
    row25_dirty = [
        f"{xl.a1(c, 24)}={lender_st.get(xl.a1(c, 24))!r}"
        for c in range(1, 15)
        if lender_st.get(xl.a1(c, 24)) not in (None, "", 0, 0.0)
    ]
    l32_dirty = lender_st.get("L32") not in (None, "", 0, 0.0)
    g4_ok = g3_ok and len(wrong_lender) == 0 and len(row25_dirty) == 0 and (not l32_dirty)
    numeric["gate_lender_executive_sheet_exact"] = int(g4_ok)
    detail["gate_lender_executive_sheet_exact"] = {
        "ok": g4_ok,
        "wrong_count": len(wrong_lender),
        "wrong_examples": wrong_lender[:12],
        "row25_dirty": row25_dirty,
        "l32_dirty": l32_dirty,
    }

    # Gate 5: Three Live Tickmark Driver Perturbations
    p1_ok = p2_ok = p3_ok = False
    p_details: dict[str, Any] = {}
    if g1_ok and g3_ok and g4_ok:
        # Perturbation 1: Add $125,000 General Contractor item in Draw #9 at Draw Detail Row 385 (tests $596 F..Q fix + LENDER link)
        with tempfile.TemporaryDirectory(prefix="pip02_p1_") as td1:
            t1 = Path(td1) / "p1.xlsx"
            shutil.copy2(OUT_XLSX, t1)
            b1 = xl.Book(t1)
            apply_edits_safe(b1, "Draw Detail", {(2, 384): ("s", "General Contractor"), (3, 384): ("n", 9.0), (6, 384): ("n", 125000.0)})
            b1.save(t1)
            _, st1 = recalc_poisoned(t1)
            p1_ok = (
                close_num(float(st1["Summary"]["O20"]) - float(sum_st["O20"]), 125000.0, 0.05)
                and close_num(float(st1["Summary"]["AD20"]) - float(sum_st["AD20"]), 125000.0, 0.05)
                and close_num(float(st1["Summary"]["AD9"]) - float(sum_st["AD9"]), 125000.0, 0.05)
                and close_num(float(st1["LENDER"]["I18"]) - float(lender_st["I18"]), 125000.0, 0.05)
                and close_num(float(st1["LENDER"]["M18"]) - float(lender_st["M18"]), 125000.0, 0.05)
            )
            p_details["p1_row385_draw9_gc_plus_125k"] = p1_ok

        # Perturbation 2: Add +$40,000 to Draw Detail!G355 (Draw #19 Exterior Signage -> Summary!Y30 -> LENDER!J20 & N9)
        with tempfile.TemporaryDirectory(prefix="pip02_p2_") as td2:
            t2 = Path(td2) / "p2.xlsx"
            shutil.copy2(OUT_XLSX, t2)
            b2 = xl.Book(t2)
            g355_0 = float(xl.stored(b2.cells("Draw Detail")[(6, 354)]))
            apply_edits_safe(b2, "Draw Detail", {(6, 354): ("n", g355_0 + 40000.0)})
            b2.save(t2)
            _, st2 = recalc_poisoned(t2)
            p2_ok = (
                close_num(float(st2["Summary"]["Y30"]) - float(sum_st["Y30"]), 40000.0, 0.05)
                and close_num(float(st2["Summary"]["AE9"]) - float(sum_st["AE9"]), -40000.0, 0.05)
                and close_num(float(st2["LENDER"]["J20"]) - float(lender_st["J20"]), 40000.0, 0.05)
                and close_num(float(st2["LENDER"]["N9"]) - float(lender_st["N9"]), -40000.0, 0.05)
            )
            p_details["p2_draw19_signage_plus_40k"] = p2_ok

        # Perturbation 3: Add +$250,000 to SBT Loan Commitment row in Adjustments (Col C = source label, Col E = amount)
        with tempfile.TemporaryDirectory(prefix="pip02_p3_") as td3:
            t3 = Path(td3) / "p3.xlsx"
            shutil.copy2(OUT_XLSX, t3)
            b3 = xl.Book(t3)
            adj_cells = b3.cells("Adjustments")
            sbt_adj_pos = None
            for (ci, ri), rec in adj_cells.items():
                if ci == 2 and "State Bank and Trust" in str(rec.get("v") or ""):
                    if is_num(xl.stored(adj_cells.get((4, ri), {}))):
                        sbt_adj_pos = (4, ri)
                        break
            if sbt_adj_pos is not None:
                v_orig = float(xl.stored(adj_cells[sbt_adj_pos]))
                apply_edits_safe(b3, "Adjustments", {sbt_adj_pos: ("n", v_orig + 250000.0)})
                b3.save(t3)
                _, st3 = recalc_poisoned(t3)
                p3_ok = (
                    close_num(float(st3["Summary"]["E9"]) - float(sum_st["E9"]), 250000.0, 0.05)
                    and close_num(float(st3["Summary"]["AE9"]) - float(sum_st["AE9"]), 250000.0, 0.05)
                    and close_num(float(st3["LENDER"]["E9"]) - float(lender_st["E9"]), 250000.0, 0.05)
                    and close_num(float(st3["LENDER"]["N9"]) - float(lender_st["N9"]), 250000.0, 0.05)
                )
            p_details["p3_adjustments_loan_commitment_plus_250k"] = p3_ok

    g5_ok = p1_ok and p2_ok and p3_ok
    numeric["gate_three_live_tickmark_perturbations"] = int(g5_ok)
    detail["gate_three_live_tickmark_perturbations"] = {"ok": g5_ok, "probes": p_details}

    # Gate 6: Closeout Reconciliation JSON Report
    try:
        if OUT_JSON.stat().st_size > 200_000:
            raise ValueError("JSON deliverable exceeds 200 KB anti-dump limit")
        jdoc = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    except Exception as exc:
        jdoc = {}
        detail["json_parse_error"] = str(exc)

    j1 = jdoc.get("loan_mod_and_debt_capacity") if isinstance(jdoc, dict) and isinstance(jdoc.get("loan_mod_and_debt_capacity"), dict) else {}
    j2 = jdoc.get("pip_budget_vs_draw_schedule_bridge") if isinstance(jdoc, dict) and isinstance(jdoc.get("pip_budget_vs_draw_schedule_bridge"), dict) else {}

    v_name_norm = str(j2.get("largest_variance_vendor_name") or "").strip().lower()
    rem3 = j2.get("remaining_three_nonzero_category_variances_sorted_asc_usd")
    rem3_ok = (
        isinstance(rem3, list)
        and len(rem3) == 3
        and close_num(rem3[0], -0.10, 0.02)
        and close_num(rem3[1], -0.09, 0.02)
        and close_num(rem3[2], 0.38, 0.02)
    )
    g6_checks = {
        "loan_mod_sponsor_draw_num": close_num(j1.get("loan_mod_sponsor_draw_num"), 3.0, 1e-6),
        "modified_loan_commitment_usd": close_num(j1.get("modified_loan_commitment_usd"), 21332443.00, 0.05),
        "loan_mod_gross_loan_proceeds_usd": close_num(j1.get("loan_mod_gross_loan_proceeds_usd"), 1000000.00, 0.05),
        "loan_mod_closing_fees_usd": close_num(j1.get("loan_mod_closing_fees_usd"), 31125.05, 0.02),
        "loan_mod_net_equity_reimbursement_wire_usd": close_num(j1.get("loan_mod_net_equity_reimbursement_wire_usd"), 968874.95, 0.02),
        "unrepaired_reported_cumulative_loan_drawn_usd": close_num(j1.get("unrepaired_reported_cumulative_loan_drawn_usd"), 20859282.50, 0.05),
        "repaired_true_cumulative_loan_drawn_usd": close_num(j1.get("repaired_true_cumulative_loan_drawn_usd"), 20828157.45, 0.05),
        "loan_drawn_overstatement_fixed_usd": close_num(j1.get("loan_drawn_overstatement_fixed_usd"), 31125.05, 0.02),
        "repaired_true_undrawn_loan_commitment_usd": close_num(j1.get("repaired_true_undrawn_loan_commitment_usd"), 504285.55, 0.05),
        "repaired_cumulative_equity_increase_contributed_usd": close_num(j1.get("repaired_cumulative_equity_increase_contributed_usd"), 2354262.67, 0.05),
        "final_closeout_budget_total_pip_usd": close_num(j2.get("final_closeout_budget_total_pip_usd"), 13049178.74, 0.05),
        "draw_schedule_pip_drawn_to_date_usd": close_num(j2.get("draw_schedule_pip_drawn_to_date_usd"), 12930834.06, 0.05),
        "draw_schedule_pip_remaining_unspent_adjusted_usd": close_num(j2.get("draw_schedule_pip_remaining_unspent_adjusted_usd"), 116559.99, 0.05),
        "draw_schedule_pip_adjusted_subtotal_usd": close_num(j2.get("draw_schedule_pip_adjusted_subtotal_usd"), 13047394.05, 0.05),
        "total_pip_variance_fb_minus_ds_usd": close_num(j2.get("total_pip_variance_fb_minus_ds_usd"), 1784.69, 0.02),
        "nonzero_pip_category_variance_count": close_num(j2.get("nonzero_pip_category_variance_count"), 5.0, 1e-6),
        "largest_variance_vendor_name": ("edward don" in v_name_norm or "ed don" in v_name_norm),
        "largest_variance_category_delta_fb_minus_ds_usd": close_num(j2.get("largest_variance_category_delta_fb_minus_ds_usd"), 1829.85, 0.02),
        "largest_variance_vendor_open_invoices_gross_usd": close_num(j2.get("largest_variance_vendor_open_invoices_gross_usd"), 12921.51, 0.02),
        "largest_variance_vendor_unapplied_payment_credit_usd": close_num(j2.get("largest_variance_vendor_unapplied_payment_credit_usd"), 11091.66, 0.02),
        "second_largest_variance_category_delta_fb_minus_ds_usd": close_num(j2.get("second_largest_variance_category_delta_fb_minus_ds_usd"), -45.35, 0.02),
        "remaining_three_nonzero_category_variances_sorted_asc_usd": rem3_ok,
    }
    g6_ok = all(g6_checks.values())
    numeric["gate_closeout_reconciliation_json"] = int(g6_ok)
    detail["gate_closeout_reconciliation_json"] = {"ok": g6_ok, "checks": g6_checks}

    gates = [g1_ok, g2_ok, g3_ok, g4_ok, g5_ok, g6_ok]
    if g1_ok and g2_ok and g5_ok:
        numeric["partial_score"] = round(sum(int(x) for x in gates) / len(gates), 4)
    else:
        numeric["partial_score"] = 0.0
    numeric["reward"] = 1.0 if all(gates) else 0.0
    write_results(numeric, detail)


if __name__ == "__main__":
    main()
