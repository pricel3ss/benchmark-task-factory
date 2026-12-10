#!/usr/bin/env python3
"""Computing oracle for knox-legal-02-rebrand-underwriting-revision-2019.

Parses staged <= 2019-12-03 executed franchise termination/note documents, Tapestry #54762 Franchise
Agreement, Marriott LD Memo archive vs final correspondence, Legal/ draft decoys, and December 3, 2019
Budget Comparison v2 workbook, then surgically updates Closingv2.xlsm via _shared/xl/xl.py (never saving
via LibreOffice) and writes rebrand_ic_summary.json with zero hardcoded answer literals.
"""
from __future__ import annotations

import ctypes
import datetime
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
import zlib
from pathlib import Path
from typing import Any

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
DATAROOM = WORKSPACE / "dataroom"
OUT_DIR = WORKSPACE / "output"
OUT_XLSM = OUT_DIR / "knoxville_rebrand_model_2019_12.xlsm"
OUT_JSON = OUT_DIR / "rebrand_ic_summary.json"
HERE = Path(__file__).resolve().parent

for cand in [
    Path(os.environ.get("XL_HOME", "/opt/xl")),
    HERE.parent / "environment/tools/xl",
    HERE.parent.parent.parent / "lender-deals-v1/_shared/xl",
]:
    if (cand / "xl.py").is_file():
        sys.path.insert(0, str(cand))
        break

import xl  # type: ignore  # noqa: E402

WORD_NUMS = {
    "ONE": 1.0,
    "TWO": 2.0,
    "THREE": 3.0,
    "FOUR": 4.0,
    "FIVE": 5.0,
    "SIX": 6.0,
    "SEVEN": 7.0,
    "EIGHT": 8.0,
    "NINE": 9.0,
    "TEN": 10.0,
}

MONTH_MAP = {
    "JANUARY": 1,
    "FEBRUARY": 2,
    "MARCH": 3,
    "APRIL": 4,
    "MAY": 5,
    "JUNE": 6,
    "JULY": 7,
    "AUGUST": 8,
    "SEPTEMBER": 9,
    "OCTOBER": 10,
    "NOVEMBER": 11,
    "DECEMBER": 12,
}


def extract_pdf_text(pdf_path: Path) -> str:
    try:
        import fitz  # type: ignore

        doc = fitz.open(str(pdf_path))
        txt = "\n".join(page.get_text("text") for page in doc)
        if len(txt.strip()) > 40:
            return txt
    except Exception:
        pass

    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(str(pdf_path))
        txt = "\n".join((p.extract_text() or "") for p in reader.pages)
        if len(txt.strip()) > 40:
            return txt
    except Exception:
        pass

    if shutil.which("pdftotext"):
        try:
            proc = subprocess.run(
                ["pdftotext", "-layout", str(pdf_path), "-"],
                capture_output=True,
                text=True,
                timeout=20,
            )
            if proc.returncode == 0 and len(proc.stdout.strip()) > 40:
                return proc.stdout
        except Exception:
            pass

    if sys.platform == "darwin":
        try:
            objc = ctypes.cdll.LoadLibrary("/usr/lib/libobjc.A.dylib")
            ctypes.cdll.LoadLibrary("/System/Library/Frameworks/Foundation.framework/Foundation")
            ctypes.cdll.LoadLibrary("/System/Library/Frameworks/PDFKit.framework/PDFKit")
            objc.objc_getClass.restype = ctypes.c_void_p
            objc.objc_getClass.argtypes = [ctypes.c_char_p]
            objc.sel_registerName.restype = ctypes.c_void_p
            objc.sel_registerName.argtypes = [ctypes.c_char_p]
            msg0 = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
            msg1 = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(
                ("objc_msgSend", objc)
            )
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
                        txt = raw.decode("utf-8", "ignore")
                        if len(txt.strip()) > 40:
                            return txt
        except Exception:
            pass

    data = pdf_path.read_bytes()
    chunks: list[str] = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S):
        raw = m.group(1)
        try:
            dec = zlib.decompress(raw)
        except Exception:
            dec = raw
        parts = [
            sm.group(1).replace(rb"\(", b"(").replace(rb"\)", b")").replace(rb"\\", b"\\").decode("latin-1", "ignore")
            for sm in re.finditer(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)", dec)
        ]
        if parts:
            chunks.append("".join(parts))
    return "\n".join(chunks)


def read_docx_text(path: Path) -> str:
    with zipfile.ZipFile(path, "r") as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    return " ".join(el.text for el in root.iter() if el.tag.endswith("}t") and el.text)


def parse_text_date_to_iso(date_str: str) -> str:
    m = re.search(r"([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})", date_str.strip())
    if not m:
        raise RuntimeError(f"Unparseable date string: {date_str!r}")
    mon = MONTH_MAP[m.group(1).upper()]
    return f"{int(m.group(3)):04d}-{mon:02d}-{int(m.group(2)):02d}"


def must_match(pattern: str, text: str, flags: int = 0, label: str = "field") -> re.Match[str]:
    m = re.search(pattern, text, flags)
    if not m:
        raise RuntimeError(f"Failed to parse {label}")
    return m


def sync_xlsm_caches_and_deterministic_zip(xlsm_path: Path, calc_results: dict[str, dict[tuple[int, int], Any]]) -> None:
    """Update cached <v> values inside formula cells of xlsm_path using calc_results without saving via LibreOffice,
    and stamp deterministic ZipInfo timestamps (2019, 12, 3, 0, 0, 0).
    """
    book = xl.Book(xlsm_path)
    cell_re = re.compile(rb'<c r="([A-Z]+)(\d+)"([^>]*?)(?:/>|>(.*?)</c>)', re.S)
    ftag_re = re.compile(rb"(<f\b[^>]*?(?:/>|>.*?</f>))", re.S)
    t_attr_re = re.compile(rb'\s+t="[^"]*"')

    for sname, part_name in book.sheets.items():
        s_calc = calc_results.get(sname)
        if not s_calc:
            continue
        raw = book.parts[part_name]

        def repl_cell(m: re.Match[bytes]) -> bytes:
            col_b, row_b, attrs, body = m.group(1), m.group(2), m.group(3), m.group(4)
            if not body:
                return m.group(0)
            fm = ftag_re.search(body)
            if not fm:
                return m.group(0)
            c_idx = xl.col2n(col_b.decode("ascii"))
            r_idx = int(row_b) - 1
            if (c_idx, r_idx) not in s_calc:
                return m.group(0)
            val = s_calc[(c_idx, r_idx)]
            clean_attrs = t_attr_re.sub(b"", attrs)
            f_xml = fm.group(1)
            head = b'<c r="' + col_b + row_b + b'"' + clean_attrs
            if val is None:
                return head + b">" + f_xml + b"</c>"
            if isinstance(val, bool):
                return head + b' t="b">' + f_xml + (b"<v>1</v>" if val else b"<v>0</v>") + b"</c>"
            if isinstance(val, (int, float)):
                return head + b">" + f_xml + b"<v>" + repr(float(val)).encode("ascii") + b"</v></c>"
            esc_s = str(val).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").encode("utf-8")
            return head + b' t="str">' + f_xml + b"<v>" + esc_s + b"</v></c>"

        book.parts[part_name] = cell_re.sub(repl_cell, raw)

    fixed_dt = (2019, 12, 3, 0, 0, 0)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in book.infos:
            zi = zipfile.ZipInfo(info.filename, date_time=fixed_dt)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = info.external_attr
            zout.writestr(zi, book.parts[info.filename])
    xlsm_path.write_bytes(buf.getvalue())


def read_sheet_label_map(book: xl.Book, sheet_name: str, label_col: int, val_col: int) -> dict[str, float]:
    out: dict[str, float] = {}
    cells = book.cells(sheet_name)
    max_r = max((r for (_, r) in cells), default=0)
    for r in range(max_r + 1):
        lrec = cells.get((label_col, r))
        vrec = cells.get((val_col, r))
        if not lrec:
            continue
        lbl = xl.stored(lrec)
        val = xl.stored(vrec) if vrec else None
        if isinstance(lbl, str) and isinstance(val, (int, float)):
            key = " ".join(lbl.split()).strip()
            out[key] = float(val)
    return out


def ocr_pdf_last_page_if_available(pdf_path: Path) -> str:
    if shutil.which("tesseract"):
        try:
            import fitz  # type: ignore

            doc = fitz.open(str(pdf_path))
            pix = doc[-1].get_pixmap(dpi=200)
            with tempfile.TemporaryDirectory() as td:
                img = Path(td) / "p.png"
                pix.save(str(img))
                proc = subprocess.run(["tesseract", str(img), "stdout"], capture_output=True, text=True, timeout=20)
                if proc.returncode == 0:
                    return proc.stdout
        except Exception:
            pass
    return ""


def main() -> None:
    # 1. Parse Executed Marriott Termination Agreement & Note (2019-10-31)
    ta_txt = extract_pdf_text(
        DATAROOM / "Franchise/Marriott/Termination/FP Knoxville Cumberland House, TN - TA (Executed) - 2019_10_31.pdf"
    )
    note_txt = extract_pdf_text(
        DATAROOM / "Franchise/Marriott/Termination/FP Knoxville Cumberland House, TN - Prom. Note (Executed) - 2019_10_31.pdf"
    )

    m_dep = must_match(r"terminated\s+as\s+of[^(\n]{0,40}on\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})", ta_txt, re.I, label="departure_date")
    departure_date_iso = parse_text_date_to_iso(m_dep.group(1))

    m_cash_ld = must_match(r"\(i\)\s*\$([0-9,]+(?:\.\d{2})?)\s+on\s+or\s+before", ta_txt, re.I, label="upfront_cash_ld")
    upfront_cash_ld = float(m_cash_ld.group(1).replace(",", ""))

    m_def_note = must_match(r"\(ii\)[^$]{0,120}\$([0-9,]+(?:\.\d{2})?)\s*\(the\s+[“\"]Deferred\s+Fee[”\"]\)", ta_txt, re.I | re.S, label="contingent_note")
    contingent_note_principal = float(m_def_note.group(1).replace(",", ""))

    m_rem_fee = must_match(r"System\s+Removal\s+Fee\s+of\s+\$([0-9,]+(?:\.\d{2})?)", ta_txt, re.I, label="system_removal_fee")
    system_removal_fee = float(m_rem_fee.group(1).replace(",", ""))

    # 2. Parse Prior Brand Expiration Date directly from native vector Business Letter
    bl_txt = extract_pdf_text(DATAROOM / "Franchise/Marriott/Business Letter - FP Knoxville Cumberland House, TN - DKSKW.PDF")
    m_bl = must_match(r"expiration\s+date\s+of\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})", bl_txt, re.I, label="prior_expiration_date")
    prior_exp_iso = parse_text_date_to_iso(m_bl.group(1))

    # 3. Parse LD Memo Archive drafts vs Final 08-13 Clean v2 supply room counts
    prelim_counts: list[int] = []
    for p in sorted((DATAROOM / "Franchise/Marriott/Marriott LD Memo/Archive").glob("*.docx")):
        txt = read_docx_text(p)
        for m in re.finditer(r"\b(\d{3})\s+(?:new\s+)?(?:Marriott\s+)?rooms\b", txt, re.I):
            val = int(m.group(1))
            if val > 300:
                prelim_counts.append(val)
    prelim_supply_rooms = max(prelim_counts)

    final_memo_txt = read_docx_text(
        DATAROOM / "Franchise/Marriott/Marriott LD Memo/FP - Knoxville TN - Email (2019 08 13) (Clean)v2.docx"
    )
    m_fin_sup = must_match(r"result\s+in\s+(\d{3})\s+new\s+Marriott\s+rooms", final_memo_txt, re.I, label="final_supply_rooms")
    final_supply_rooms = int(m_fin_sup.group(1))

    # 4. Parse Executed Hilton Tapestry Franchise Agreement (#54762)
    tap_txt = extract_pdf_text(
        DATAROOM / "Franchise/Hilton/Franchise Agreement/FP - Knoxville, TN - Tapestry - Franchise Agreement (2019 03 08)Executed.PDF"
    )
    m_fac = must_match(r"Facility\s+Number:\s*(\d+)", tap_txt, re.I, label="facility_number")
    facility_num = int(m_fac.group(1))

    m_prog = must_match(
        r"Monthly\s+Program\s+Fee:.*?(\d+(?:\.\d+)?)%\)\s*of\s+the\s+Hotel",
        tap_txt,
        re.I | re.S,
        label="program_fee",
    )
    prog_rate = round(float(m_prog.group(1)) / 100.0, 4)

    royalty_block = tap_txt[tap_txt.rfind("Monthly Royalty Fee:") :]
    r_pcts = [round(float(x) / 100.0, 4) for x in re.findall(r"\((\d+(?:\.\d+)?)%\)\s*of\s+the\s+Hotel", royalty_block)]
    if len(r_pcts) < 3:
        raise RuntimeError(f"Expected 3 stepped royalty rates, got {r_pcts}")
    roy_y1, roy_y2, roy_y3 = r_pcts[0], r_pcts[1], r_pcts[2]

    # 5. Parse December 3, 2019 Budget Comparison v2 workbook & Closingv2.xlsm baseline
    bc_book = xl.Book(DATAROOM / "Lender/FP - Knoxville, TN - Budget Comparison (2019 12 03)v2.xlsx")
    comp_col_b = read_sheet_label_map(bc_book, "Comparison", 0, 1)  # Budget at Close
    comp_col_c = read_sheet_label_map(bc_book, "Comparison", 0, 2)  # Dec 3 Revised
    mitul_col_c = read_sheet_label_map(bc_book, "Mitul Updated", 1, 2)
    mitul_cells = bc_book.cells("Mitul Updated")

    closing_src = DATAROOM / "Model/Four Points - Knoxville, TN Model (2018 09 24)Closingv2.xlsm"
    closing_book = xl.Book(closing_src)
    reno_orig_cells = closing_book.cells("Renovation & AP")

    prior_conseq_ld = float(xl.stored(reno_orig_cells[xl.split_ref("Renovation & AP!G35")[1:3]]))
    closing_budgeted_ld = float(comp_col_b["Liquidated Damages"])
    ld_variance = round(upfront_cash_ld - closing_budgeted_ld, 2)

    revised_contingency_rate = float(xl.stored(mitul_cells[xl.split_ref("Mitul Updated!B37")[1:3]]))
    renovation_ex_ose_total = round(float(mitul_col_c["Total"]), 2)
    revised_construction_total = round(float(comp_col_c["Total Construction"]), 2)
    revised_ffe_total = round(float(comp_col_c["Total FF&E"]), 2)
    revised_contingency_sched = round(float(comp_col_c["Contingency at x% of Total Development Cost"]), 2)
    bc_total_project_cost = round(float(comp_col_c["Total Project Cost"]), 2)
    bc_funding_gap = round(float(comp_col_c["Uses - Sources"]), 2)

    # 6. Surgically update Closingv2.xlsm -> OUT_XLSM via xl.Book (zero LibreOffice .xlsm saves!)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(closing_src, OUT_XLSM)
    mod_book = xl.Book(OUT_XLSM)

    # Update Cover Page brand header semantically
    cp_cells = mod_book.cells("Cover Page")
    cp_edits: dict[tuple[int, int], tuple[str, Any]] = {}
    for pos, rec in cp_cells.items():
        if xl.stored(rec) == "Four Points by Sheraton":
            cp_edits[pos] = ("s", "Tapestry Collection by Hilton")
    if not cp_edits:
        raise RuntimeError("Could not locate brand subtitle on Cover Page")
    mod_book.set_cells("Cover Page", cp_edits)

    # Map Renovation & AP primary Cost column (col C = index 2) by label in col B (index 1)
    reno_cells = mod_book.cells("Renovation & AP")
    reno_edits: dict[tuple[int, int], tuple[str, Any]] = {}
    label_alias = {"Brand Training": "Branding Consultant"}

    for (c_idx, r_idx), rec in reno_cells.items():
        if c_idx != 1:
            continue
        lbl_val = xl.stored(rec)
        if isinstance(lbl_val, str):
            lbl = " ".join(lbl_val.split()).strip()
            lookup = label_alias.get(lbl, lbl)
            if lbl in {
                "GC - Rooms",
                "GC - Exterior",
                "GC - Public Space",
                "Deferred Maintenance",
                "FF&E",
                "Fitness Center",
                "Patio Furniture",
                "Exterior Signage",
                "Kitchen Equipment & Related",
                "Laundry Equipment",
                "DirecTV",
                "IT/Technology",
                "Connect and Print (Business Center)",
                "Hotel PMS/MICROS",
                "Interior Signage",
                "Operating Equipment (OSE)",
                "Brand Training",
                "Architecture and Design",
                "Misc. Reimburseables",
            }:
                reno_edits[(2, r_idx)] = ("n", float(comp_col_c[lookup]))
            elif lbl == "Liquidated Damages":
                reno_edits[(2, r_idx)] = ("n", upfront_cash_ld)
        elif isinstance(lbl_val, (int, float)) and 0.05 < float(lbl_val) < 0.15:
            # Contingency rate input cell adjacent to Contingency formula cell
            c_rec = reno_cells.get((2, r_idx))
            if c_rec and c_rec.get("f"):
                reno_edits[(1, r_idx)] = ("n", revised_contingency_rate)

    mod_book.set_cells("Renovation & AP", reno_edits)

    # Update CF Analysis - Input Projected Years 1-3 Franchise, Royalty & Preferred Guest Fees
    cf_cells = mod_book.cells("CF Analysis - Input")
    fee_row_idx = None
    for (c_idx, r_idx), rec in cf_cells.items():
        sval = xl.stored(rec)
        if isinstance(sval, str) and "FRANCHISE, ROYALTY" in sval.upper():
            fee_row_idx = r_idx
            break
    if fee_row_idx is None:
        raise RuntimeError("Could not locate Franchise, Royalty & Preferred Guest Fees row")

    # Locate the first 3 projected % columns on fee_row_idx (X, AB, AF) while leaving Years 4 & 5 (AJ, AN) formulas intact
    pct_cols = sorted(
        c_idx
        for (c_idx, r_idx), rec in cf_cells.items()
        if r_idx == fee_row_idx and c_idx >= 20 and isinstance(xl.stored(rec), (int, float)) and float(xl.stored(rec)) <= 0.25
    )
    if len(pct_cols) < 5:
        raise RuntimeError(f"Expected 5 projected franchise % columns, found {pct_cols}")
    mod_book.set_cells(
        "CF Analysis - Input",
        {
            (pct_cols[0], fee_row_idx): ("n", round(roy_y1 + prog_rate, 4)),
            (pct_cols[1], fee_row_idx): ("n", round(roy_y2 + prog_rate, 4)),
            (pct_cols[2], fee_row_idx): ("n", round(roy_y3 + prog_rate, 4)),
        },
    )
    mod_book.save(OUT_XLSM)

    # Recalculate via headless LibreOffice on a throwaway copy and sync cached <v> values into OUT_XLSM
    with tempfile.TemporaryDirectory(prefix="recalc_l02_") as td:
        tmp_copy = Path(td) / "recalc_copy.xlsm"
        shutil.copy2(OUT_XLSM, tmp_copy)
        calc_res, _ = xl.recalculate(tmp_copy, iterate=True)
    sync_xlsm_caches_and_deterministic_zip(OUT_XLSM, calc_res)

    def gcalc(sheet: str, a1_ref: str) -> float:
        _, c_i, r_i, _, _ = xl.split_ref(f"{sheet}!{a1_ref}")
        v = calc_res[sheet][(c_i, r_i)]
        return float(v)

    # 7. Empirically detect non-spoiled audit_flags (sorted A-Z)
    flags: list[str] = []
    r28_serial = float(xl.stored(reno_orig_cells[xl.split_ref("Renovation & AP!R28")[1:3]]))
    r28_date = (datetime.date(1899, 12, 30) + datetime.timedelta(days=int(round(r28_serial)))).isoformat()
    if r28_date[:7] != prior_exp_iso[:7]:
        flags.append("CLOSING_MODEL_EXPIRATION_DATE_FORMULA_OFF_BY_ONE_MONTH")

    tva_decoy_txt = extract_pdf_text(DATAROOM / "Legal/FP - Knoxville, TN - Promissory Note (2019 10 24).pdf")
    if ("Fort Myers" in tva_decoy_txt or "DK-S79" in tva_decoy_txt) and "DK-SKW" in note_txt:
        flags.append("MISLABELED_LEGAL_FOLDER_TERMINATION_DRAFT_WRONG_PROPERTY_REF")

    flags.sort()

    summary = {
        "prior_franchise_exit": {
            "prior_brand_contractual_expiration_date": prior_exp_iso,
            "system_departure_date": departure_date_iso,
            "prior_consequential_ld_claim_usd": round(prior_conseq_ld, 2),
            "closing_budgeted_ld_usd": round(closing_budgeted_ld, 2),
            "executed_upfront_cash_ld_usd": round(upfront_cash_ld, 2),
            "upfront_cash_ld_variance_vs_closing_budget_usd": ld_variance,
            "executed_contingent_note_principal_usd": round(contingent_note_principal, 2),
            "system_removal_fee_usd": round(system_removal_fee, 2),
            "preliminary_memo_downtown_new_supply_rooms": prelim_supply_rooms,
            "final_memo_downtown_new_supply_rooms": final_supply_rooms,
        },
        "new_franchise_terms": {
            "approved_facility_number": facility_num,
            "royalty_rate_year1_decimal": roy_y1,
            "royalty_rate_year2_decimal": roy_y2,
            "royalty_rate_year3_plus_decimal": roy_y3,
            "program_fee_rate_decimal": prog_rate,
        },
        "december_2019_budget_comparison": {
            "revised_construction_total_usd": revised_construction_total,
            "revised_ffe_total_with_ose_usd": revised_ffe_total,
            "revised_contingency_schedule_usd": revised_contingency_sched,
            "companion_renovation_tab_total_usd": renovation_ex_ose_total,
            "total_project_cost_usd": bc_total_project_cost,
            "uses_minus_sources_funding_gap_usd": bc_funding_gap,
        },
        "revised_xlsm_model_outputs": {
            "model_renovation_ap_total_usd": round(gcalc("Renovation & AP", "C39"), 2),
            "model_total_project_cost_usd": round(gcalc("Assumptions", "D18"), 2),
            "model_developer_equity_required_usd": round(gcalc("Assumptions", "E40"), 2),
            "model_year1_franchise_fee_usd": round(gcalc("CF Analysis - Input", "W45"), 2),
            "model_year2_franchise_fee_usd": round(gcalc("CF Analysis - Input", "AA45"), 2),
            "model_year3_franchise_fee_usd": round(gcalc("CF Analysis - Input", "AE45"), 2),
            "model_year1_noi_usd": round(gcalc("CF Analysis - Input", "W67"), 2),
            "model_year3_noi_usd": round(gcalc("CF Analysis - Input", "AE67"), 2),
            "model_terminal_gross_valuation_usd": round(gcalc("Assumptions", "C29"), 2),
        },
        "audit_flags": flags,
    }
    OUT_JSON.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
