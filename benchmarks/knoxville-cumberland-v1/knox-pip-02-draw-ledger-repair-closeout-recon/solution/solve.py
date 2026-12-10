#!/usr/bin/env python3
"""Computing oracle for knox-pip-02-draw-ledger-repair-closeout-recon.

Repairs the live 5-sheet Draw Schedule workbook via XML-preserving xl.py edits (never saving through
LibreOffice) and computes the closeout reconciliation report strictly from /workspace/dataroom/ files.
"""
from __future__ import annotations

import ctypes
import html
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
DATAROOM = WORKSPACE / "dataroom"
OUT_XLSX = WORKSPACE / "output/draw_schedule_repaired.xlsx"
OUT_JSON = WORKSPACE / "output/closeout_reconciliation.json"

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


def extract_pdf_text(pdf_path: Path) -> str:
    try:
        import fitz  # type: ignore

        doc = fitz.open(str(pdf_path))
        txt = "\n".join(p.get_text("text") for p in doc)
        if len(txt.strip()) > 60:
            return txt
    except Exception:
        pass
    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(str(pdf_path))
        txt = "\n".join((p.extract_text() or "") for p in reader.pages)
        if len(txt.strip()) > 60:
            return txt
    except Exception:
        pass
    if shutil.which("pdftotext"):
        proc = subprocess.run(["pdftotext", "-layout", str(pdf_path), "-"], capture_output=True, text=True, timeout=20)
        if proc.returncode == 0 and len(proc.stdout.strip()) > 60:
            return proc.stdout
    if sys.platform == "darwin":
        objc = ctypes.cdll.LoadLibrary("/usr/lib/libobjc.A.dylib")
        ctypes.cdll.LoadLibrary("/System/Library/Frameworks/Foundation.framework/Foundation")
        ctypes.cdll.LoadLibrary("/System/Library/Frameworks/PDFKit.framework/PDFKit")
        objc.objc_getClass.restype = ctypes.c_void_p
        objc.objc_getClass.argtypes = [ctypes.c_char_p]
        objc.sel_registerName.restype = ctypes.c_void_p
        objc.sel_registerName.argtypes = [ctypes.c_char_p]
        msg0 = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
        msg1 = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
        msg_utf8 = ctypes.CFUNCTYPE(ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
        ns_path = msg1(
            objc.objc_getClass(b"NSString"),
            objc.sel_registerName(b"stringWithUTF8String:"),
            str(pdf_path.resolve()).encode("utf-8"),
        )
        ns_url = msg1(objc.objc_getClass(b"NSURL"), objc.sel_registerName(b"fileURLWithPath:"), ns_path)
        doc = msg1(
            msg0(objc.objc_getClass(b"PDFDocument"), objc.sel_registerName(b"alloc")),
            objc.sel_registerName(b"initWithURL:"),
            ns_url,
        )
        if doc:
            s = msg0(doc, objc.sel_registerName(b"string"))
            if s:
                raw = msg_utf8(s, objc.sel_registerName(b"UTF8String"))
                if raw:
                    return raw.decode("utf-8", "ignore")
    raise RuntimeError(f"Could not extract text from {pdf_path}")


def apply_sheet_edits_safe(book: xl.Book, sheet: str, edits: dict[tuple[int, int], tuple[str, object]]) -> None:
    cur = book.cells(sheet)
    non_anchors = {pos: val for pos, val in edits.items() if cur.get(pos, {}).get("anchor") != pos}
    anchors = {pos: val for pos, val in edits.items() if cur.get(pos, {}).get("anchor") == pos}
    if non_anchors:
        book.set_cells(sheet, non_anchors)
    if anchors:
        book.set_cells(sheet, anchors)


def sync_cached_values_via_lo(xlsx_path: Path) -> dict[str, dict[tuple[int, int], object]]:
    """Recalculate a temp copy in headless LibreOffice and sync <v> cache tags back into XML."""
    results, _ = xl.recalculate(xlsx_path, iterate=True)
    book = xl.Book(xlsx_path)
    cell_re = re.compile(rb'<c r="([A-Z]+)(\d+)"([^>]*?)(?:/>|>(.*?)</c>)', re.S)
    ftag_re = re.compile(rb"<f(?:\s[^>]*)?(?:/>|>.*?</f>)", re.S)
    vtag_re = re.compile(rb"<v[^>]*>.*?</v>", re.S)
    t_attr_re = re.compile(rb'\s+t="[^"]*"')

    for sheet_name in book.sheets:
        part_name = book.part(sheet_name)
        calc_map = results.get(sheet_name, {})
        if not calc_map:
            continue

        def repl_cell(m: re.Match[bytes]) -> bytes:
            col_b, row_b, attrs_b, inner_b = m.group(1), m.group(2), m.group(3), m.group(4)
            if inner_b is None or not ftag_re.search(inner_b):
                return m.group(0)
            pos = (xl.col2n(col_b.decode()), int(row_b) - 1)
            if pos not in calc_map:
                return m.group(0)
            val = calc_map[pos]
            clean_attrs = t_attr_re.sub(b"", attrs_b)
            body_no_v = vtag_re.sub(b"", inner_b)
            if val is None:
                return b'<c r="' + col_b + row_b + b'"' + clean_attrs + b">" + body_no_v + b"</c>"
            if isinstance(val, bool):
                v_xml = b"<v>1</v>" if val else b"<v>0</v>"
                clean_attrs += b' t="b"'
            elif isinstance(val, (int, float)):
                v_xml = f"<v>{repr(float(val))}</v>".encode()
            else:
                sval = str(val)
                esc = html.escape(sval).encode("utf-8")
                if sval.startswith("#") or sval.startswith("Err:"):
                    clean_attrs += b' t="e"'
                else:
                    clean_attrs += b' t="str"'
                v_xml = b"<v>" + esc + b"</v>"
            return b'<c r="' + col_b + row_b + b'"' + clean_attrs + b">" + body_no_v + v_xml + b"</c>"

        book.parts[part_name] = cell_re.sub(repl_cell, book.parts[part_name])
    book.save(xlsx_path)
    return results


def summary_expr_for_lender(lender_col: str, s_row0: int, s_row1: int | None = None) -> str:
    """Build exact Summary reference formula for a LENDER column and Summary row (or inclusive row span)."""
    single_map = {"C": "C", "D": "D", "E": "E", "F": "F", "H": "I", "K": "AB", "M": "AD", "N": "AE"}
    span_map = {"G": ("G", "H"), "I": ("J", "S"), "J": ("T", "AA")}
    r1 = s_row0 if s_row1 is None else s_row1
    if lender_col in single_map:
        sc = single_map[lender_col]
        if s_row0 == r1:
            return f"Summary!{sc}{s_row0}"
        return f"SUM(Summary!{sc}{s_row0}:{sc}{r1})"
    sc0, sc1 = span_map[lender_col]
    return f"SUM(Summary!{sc0}{s_row0}:{sc1}{r1})"


def _canon_cat(lbl: str) -> str:
    s = lbl.strip().lower()
    if s in ("gc - rooms/public space", "gc - exterior", "general contractor"):
        return "combined_general_contractor"
    if "directtv" in s or "directv" in s:
        return "directv"
    if "operating equipment" in s:
        return "ose"
    if s.startswith("branding"):
        return "branding"
    return s


def main() -> None:
    OUT_XLSX.parent.mkdir(parents=True, exist_ok=True)
    # Dynamically locate latest 2022 Draw Schedule workbook & final closeout renovation budget
    ds_candidates = sorted(DATAROOM.glob("PIP & Renovation/Draws/*Draw Schedule*.xlsx"))
    src_ds = ds_candidates[-1]
    src_fb = next(p for p in sorted(DATAROOM.glob("PIP & Renovation/Estimates/*.xlsx")) if "FINAL" in p.name.upper())
    src_lm = next(
        p
        for p in sorted(DATAROOM.glob("PIP & Renovation/Draws/**/*Loan Mod*/*.pdf"))
        if "TOTAL LOAN PROCEEDS DISBURSED" in extract_pdf_text(p).upper()
    )

    # 1. Parse Loan Modification Closing Statement
    lm_txt = " ".join(extract_pdf_text(src_lm).split())
    m_tot_proc = re.search(r"TOTAL\s+LOAN\s+PROCEEDS\s+DISBURSED\s+AT\s+CLOSING\s+\$([0-9,]+\.\d{2})", lm_txt, re.I)
    m_bal_borr = re.search(r"Balance\s+to\s+Borrower\s*-\s*\$([0-9,]+\.\d{2})", lm_txt, re.I)
    if not (m_tot_proc and m_bal_borr):
        raise RuntimeError("Failed to parse Loan Modification Closing Statement totals")
    draw3_gross_loan = float(m_tot_proc.group(1).replace(",", ""))
    draw3_net_wire = float(m_bal_borr.group(1).replace(",", ""))
    draw3_closing_fees = round(draw3_gross_loan - draw3_net_wire, 2)

    # 2. Load starting Draw Schedule workbook & capture pre-repair reported cumulative loan drawn
    book_orig = xl.Book(src_ds)
    orig_summary = book_orig.cells("Summary")
    unrepaired_ad9 = round(float(orig_summary[(29, 8)]["v"]), 2)
    modified_loan_commitment = round(float(orig_summary[(4, 8)]["v"]), 2)

    shutil.copy2(src_ds, OUT_XLSX)
    book = xl.Book(OUT_XLSX)

    # Discover Loan Mod draw number and Equity Increase row dynamically from Draw Detail
    dd_cells = book.cells("Draw Detail")
    draw_lm_eq_pos = None
    loan_mod_draw_num = None
    for (ci, ri), rec in dd_cells.items():
        if ci == 2 and str(rec.get("v") or "").strip() == "Equity Increase":
            desc = str(dd_cells.get((4, ri), {}).get("v") or "")
            d_val = dd_cells.get((3, ri), {}).get("v")
            if isinstance(d_val, (int, float)) and ("loan mod" in desc.lower() or abs(float(dd_cells.get((6, ri), {}).get("v") or 0.0) + draw3_gross_loan) < 1.0):
                draw_lm_eq_pos = (6, ri)
                loan_mod_draw_num = int(round(float(d_val)))
                break
    if draw_lm_eq_pos is None or loan_mod_draw_num is None:
        raise RuntimeError("Could not locate Loan Mod Equity Increase row in Draw Detail")
    apply_sheet_edits_safe(book, "Draw Detail", {draw_lm_eq_pos: ("n", -draw3_net_wire)})

    # Repair B: Summary full-range SUMIFS (align shorter Draw Detail end-row to full end-row across all columns)
    sum_cells = book.cells("Summary")
    max_dd_end_row = max(
        int(m.group(1))
        for rec in sum_cells.values()
        if rec.get("f")
        for m in re.finditer(r"'Draw Detail'!\$[A-Z]+\$7:\$[A-Z]+\$(\d+)", str(rec["f"]))
    )
    sum_edits: dict[tuple[int, int], tuple[str, object]] = {}
    for pos, rec in sum_cells.items():
        f_txt = str(rec.get("f") or "")
        if "'Draw Detail'!" in f_txt and rec.get("kind") != "shared":
            new_f = re.sub(
                r"('Draw Detail'!\$[A-Z]+\$7:\$[A-Z]+\$)(\d+)",
                lambda mm: f"{mm.group(1)}{max_dd_end_row}",
                f_txt,
            )
            if new_f != f_txt:
                sum_edits[pos] = ("f", new_f)

    # Locate Loan Mod draw column on Summary dynamically via row 13 draw index
    lm_sum_col = next(
        ci
        for (ci, ri), rec in sum_cells.items()
        if ri == 12 and isinstance(rec.get("v"), (int, float)) and int(round(float(rec["v"]))) == loan_mod_draw_num
    )
    lm_col_let = xl.a1(lm_sum_col, 0)[:-1]
    sum_edits[(lm_sum_col, 10)] = ("f", f"SUM({lm_col_let}8:{lm_col_let}10)")
    sum_edits[(29, 8)] = ("f", "SUM(F9:AC9)")
    apply_sheet_edits_safe(book, "Summary", sum_edits)

    # Repair C: Rebuild LENDER tab cleanly with partition-complete live formulas
    lender_edits: dict[tuple[int, int], tuple[str, object]] = {}
    col_headers = {
        "C": "Original Budget",
        "D": "Adjustments",
        "E": "Adjusted Budget",
        "F": "Closing",
        "G": "Equity Draws (1-2)",
        "H": "Loan Mod (Draw 3)",
        "I": "2020 Draws (4-13)",
        "J": "2021 Draws (14-21)",
        "K": "Final Draw (22)",
        "M": "Spent to Date",
        "N": "Remaining",
    }
    val_cols = ["C", "D", "E", "F", "G", "H", "I", "J", "K", "M", "N"]
    draw_pct_cols = ["F", "G", "H", "I", "J", "K", "M", "N"]

    for col_l, h_text in col_headers.items():
        ci = xl.col2n(col_l)
        lender_edits[(ci, 6)] = ("s", h_text)
        lender_edits[(ci, 14)] = ("s", h_text)

    row_specs_sources = [
        (8, "Equity Increase", (8, None)),
        (9, "Lender - State Bank and Trust Company", (9, None)),
        (10, "Equity - PHVIF II Knoxville, LLC", (10, None)),
    ]
    for l_row, label, (sr0, sr1) in row_specs_sources:
        ri = l_row - 1
        lender_edits[(1, ri)] = ("s", label)
        for col_l in val_cols:
            ci = xl.col2n(col_l)
            if col_l == "E":
                lender_edits[(ci, ri)] = ("f", f"C{l_row}+D{l_row}")
            elif col_l == "M":
                lender_edits[(ci, ri)] = ("f", f"SUM(F{l_row}:K{l_row})")
            elif col_l == "N":
                lender_edits[(ci, ri)] = ("f", f"E{l_row}-M{l_row}")
            else:
                lender_edits[(ci, ri)] = ("f", summary_expr_for_lender(col_l, sr0, sr1))

    lender_edits[(1, 10)] = ("s", "Total")
    for col_l in val_cols:
        ci = xl.col2n(col_l)
        lender_edits[(ci, 10)] = ("f", f"SUM({col_l}8:{col_l}10)")

    row_specs_uses = [
        (17, "Acquisition", (15, 16)),
        (18, "Construction & Deferred Maintenance", (19, 22)),
        (19, "Operating Equipment (OSE)", (38, None)),
        (20, "FF&E, Equipment, Signage & Tech", (25, 37)),
        (22, "Professional Fees", (41, 44)),
        (23, "Defeasance & Liquidated Damages", (45, 46)),
        (24, "Working Capital & Contingency", (49, 50)),
    ]
    for l_row, label, (sr0, sr1) in row_specs_uses:
        ri = l_row - 1
        lender_edits[(1, ri)] = ("s", label)
        for col_l in val_cols:
            ci = xl.col2n(col_l)
            if col_l == "E":
                lender_edits[(ci, ri)] = ("f", f"C{l_row}+D{l_row}")
            elif col_l == "M":
                lender_edits[(ci, ri)] = ("f", f"SUM(F{l_row}:K{l_row})")
            elif col_l == "N":
                lender_edits[(ci, ri)] = ("f", f"E{l_row}-M{l_row}")
            else:
                lender_edits[(ci, ri)] = ("f", summary_expr_for_lender(col_l, sr0, sr1))

    for ci in range(1, 15):
        lender_edits[(ci, 24)] = ("clear", None)
    lender_edits[(xl.col2n("L"), 31)] = ("clear", None)

    lender_edits[(1, 26)] = ("s", "Total Project Cost")
    lender_edits[(1, 31)] = ("s", "Check vs Summary")
    for col_l in val_cols:
        ci = xl.col2n(col_l)
        lender_edits[(ci, 26)] = ("f", f"SUM({col_l}17:{col_l}26)")
        sum52_expr = summary_expr_for_lender(col_l, 52, None)
        lender_edits[(ci, 31)] = ("f", f"{sum52_expr}-{col_l}27")
    for col_l in draw_pct_cols:
        ci = xl.col2n(col_l)
        lender_edits[(ci, 27)] = ("f", f"{col_l}27/$E$27")

    apply_sheet_edits_safe(book, "LENDER", lender_edits)
    book.save(OUT_XLSX)

    # Sync cached <v> values via headless LibreOffice on a throwaway temp copy
    calc_res = sync_cached_values_via_lo(OUT_XLSX)
    repaired_sum_calc = calc_res["Summary"]

    repaired_ad8 = round(float(repaired_sum_calc[(29, 7)]), 2)
    repaired_ad9 = round(float(repaired_sum_calc[(29, 8)]), 2)
    repaired_ae9 = round(float(repaired_sum_calc[(30, 8)]), 2)
    overstatement_fixed = round(unrepaired_ad9 - repaired_ad9, 2)

    # 3. Dynamically match all 21 comparable PIP renovation categories across Final Budget & Draw Schedule
    fb_book = xl.Book(src_fb)
    fb_cells = fb_book.cells("Budget")

    fb_total_row = next(
        ri
        for (ci, ri), rec in fb_cells.items()
        if ci == 1 and str(rec.get("v") or "").strip() == "Total"
    )
    fb_total_pip = float(fb_cells[(4, fb_total_row)]["v"])

    pip_rows_0idx = list(range(18, 22)) + list(range(24, 38)) + list(range(40, 44))
    ds_pip_adj = sum(float(repaired_sum_calc.get((4, r), orig_summary.get((4, r), {}).get("v") or 0.0)) for r in pip_rows_0idx)
    ds_pip_drawn = sum(float(repaired_sum_calc.get((29, r), orig_summary.get((29, r), {}).get("v") or 0.0)) for r in pip_rows_0idx)
    ds_pip_rem = sum(float(repaired_sum_calc.get((30, r), orig_summary.get((30, r), {}).get("v") or 0.0)) for r in pip_rows_0idx)

    ds_cat_map: dict[str, float] = {}
    for r in pip_rows_0idx:
        lbl = str(orig_summary.get((1, r), {}).get("v") or "").strip()
        val = float(repaired_sum_calc.get((4, r), orig_summary.get((4, r), {}).get("v") or 0.0))
        ck = _canon_cat(lbl)
        ds_cat_map[ck] = ds_cat_map.get(ck, 0.0) + val

    fb_cat_map: dict[str, float] = {}
    skip_fb = {"construction", "total construction", "ff&e", "total ff&e", "professional fees", "total professional fees", "continency", "construction contingency", "total"}
    for r in range(8, fb_total_row):
        lbl_raw = str(fb_cells.get((1, r), {}).get("v") or "").strip()
        v_raw = fb_cells.get((4, r), {}).get("v")
        if not lbl_raw or not isinstance(v_raw, (int, float)):
            continue
        # Row 17 is section header 'FF&E' (E=None), Row 18 is line item 'FF&E' (E=float)
        if lbl_raw.lower() in skip_fb and not (lbl_raw == "FF&E" and isinstance(v_raw, (int, float))):
            continue
        if lbl_raw.lower() == "professional fees":
            continue
        ck = _canon_cat(lbl_raw)
        if ck in ds_cat_map:
            fb_cat_map[ck] = fb_cat_map.get(ck, 0.0) + float(v_raw)

    nonzero_deltas: list[tuple[str, float]] = []
    for ck, ds_val in ds_cat_map.items():
        delta = round(fb_cat_map.get(ck, 0.0) - ds_val, 2)
        if abs(delta) >= 0.01:
            nonzero_deltas.append((ck, delta))

    nonzero_deltas.sort(key=lambda kv: abs(kv[1]), reverse=True)
    largest_delta = nonzero_deltas[0][1]
    second_largest_delta = nonzero_deltas[1][1]
    remaining_three_sorted = sorted(d for _, d in nonzero_deltas[2:])

    # Dynamically locate vendor aging statement PDF in Additional Owner Buyout explaining largest variance
    ed_pdf = next(p for p in sorted(DATAROOM.glob("PIP & Renovation/Additional Owner Buyout/**/*.pdf")))
    ed_txt = extract_pdf_text(ed_pdf)
    ed_vendor_line = next((ln.strip() for ln in ed_txt.splitlines() if ln.strip()), "")
    ed_credit = 0.0
    ed_open_gross = 0.0
    for ln in ed_txt.splitlines():
        m_cr = re.search(r"\b0\.00\s+([0-9,]+\.\d{2})\s+\1-", ln)
        if m_cr:
            ed_credit = round(ed_credit + float(m_cr.group(1).replace(",", "")), 2)
        else:
            m_inv = re.search(r"\b\d{7,10}\s+\d{2}/\d{2}/\d{4}\s+\S+\s+([0-9,]+\.\d{2})\s+0\.00\s+\1\b", ln)
            if m_inv:
                ed_open_gross = round(ed_open_gross + float(m_inv.group(1).replace(",", "")), 2)

    report = {
        "loan_mod_and_debt_capacity": {
            "loan_mod_sponsor_draw_num": loan_mod_draw_num,
            "modified_loan_commitment_usd": modified_loan_commitment,
            "loan_mod_gross_loan_proceeds_usd": round(draw3_gross_loan, 2),
            "loan_mod_closing_fees_usd": round(draw3_closing_fees, 2),
            "loan_mod_net_equity_reimbursement_wire_usd": round(draw3_net_wire, 2),
            "unrepaired_reported_cumulative_loan_drawn_usd": unrepaired_ad9,
            "repaired_true_cumulative_loan_drawn_usd": repaired_ad9,
            "loan_drawn_overstatement_fixed_usd": overstatement_fixed,
            "repaired_true_undrawn_loan_commitment_usd": repaired_ae9,
            "repaired_cumulative_equity_increase_contributed_usd": repaired_ad8,
        },
        "pip_budget_vs_draw_schedule_bridge": {
            "final_closeout_budget_total_pip_usd": round(fb_total_pip, 2),
            "draw_schedule_pip_drawn_to_date_usd": round(ds_pip_drawn, 2),
            "draw_schedule_pip_remaining_unspent_adjusted_usd": round(ds_pip_rem, 2),
            "draw_schedule_pip_adjusted_subtotal_usd": round(ds_pip_adj, 2),
            "total_pip_variance_fb_minus_ds_usd": round(fb_total_pip - ds_pip_adj, 2),
            "nonzero_pip_category_variance_count": len(nonzero_deltas),
            "largest_variance_vendor_name": ed_vendor_line,
            "largest_variance_category_delta_fb_minus_ds_usd": largest_delta,
            "largest_variance_vendor_open_invoices_gross_usd": round(ed_open_gross, 2),
            "largest_variance_vendor_unapplied_payment_credit_usd": round(ed_credit, 2),
            "second_largest_variance_category_delta_fb_minus_ds_usd": second_largest_delta,
            "remaining_three_nonzero_category_variances_sorted_asc_usd": remaining_three_sorted,
        },
    }
    OUT_JSON.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
