#!/usr/bin/env python3
"""Computing oracle for knox-legal-06-covid-deferral-relief-reforecast-2020.

Parses CH Knoxville 6-24-2020ii.xlsx, Cumberland FYFCST 11-6-20 (002).xlsx, Executed 2020 First/Second/Third
Loan Amendments, Executed PPP Intercompany Promissory Note, and Official State of TN Business Relief Grant
Approval from /workspace/dataroom/ to build covid_liquidity_bridge_2020_11.xlsx (with live Excel <f> formulas
and deterministic zip timestamps) and covid_workout_audit.json with zero hardcoded answer literals.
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
import zipfile
import zlib
from pathlib import Path
from typing import Any

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
DATAROOM = WORKSPACE / "dataroom"
OUT_DIR = WORKSPACE / "output"
OUT_XLSX = OUT_DIR / "covid_liquidity_bridge_2020_11.xlsx"
OUT_JSON = OUT_DIR / "covid_workout_audit.json"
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


def ocr_scanned_pdf(pdf_path: Path, max_pages: int = 2) -> str:
    """OCR a scanned PDF strictly via pdftoppm + tesseract (fails loud if OCR tools are unavailable)."""
    pdftoppm = shutil.which("pdftoppm")
    tesseract = shutil.which("tesseract")
    if not pdftoppm or not tesseract:
        raise RuntimeError(
            f"OCR required for scanned executed PDF {pdf_path.name} but pdftoppm/tesseract not installed "
            f"(pdftoppm={pdftoppm}, tesseract={tesseract})"
        )
    import tempfile

    with tempfile.TemporaryDirectory(prefix="ocr_l06_") as td:
        prefix = Path(td) / "page"
        subprocess.run(
            [pdftoppm, "-png", "-r", "250", "-f", "1", "-l", str(max_pages), str(pdf_path), str(prefix)],
            check=True,
            capture_output=True,
        )
        texts: list[str] = []
        for img in sorted(Path(td).glob("page-*.png")):
            proc = subprocess.run([tesseract, str(img), "stdout", "--psm", "6"], check=True, capture_output=True, text=True)
            texts.append(proc.stdout)
        joined = "\n".join(texts).strip()
        if len(joined) < 40:
            raise RuntimeError(f"OCR extracted insufficient text from {pdf_path.name}")
        return joined


def must_match(pattern: str, text: str, flags: int = 0, label: str = "field") -> re.Match[str]:
    m = re.search(pattern, text, flags)
    if not m:
        raise RuntimeError(f"Failed to parse {label}")
    return m


def parse_text_date_to_iso(date_str: str) -> str:
    m = re.search(r"([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})", date_str.strip())
    if not m:
        raise RuntimeError(f"Unparseable date: {date_str!r}")
    mon = MONTH_MAP[m.group(1).upper()]
    return f"{int(m.group(3)):04d}-{mon:02d}-{int(m.group(2)):02d}"


def count_inclusive_months(start_str: str, end_str: str) -> int:
    s_iso = parse_text_date_to_iso(start_str)
    e_iso = parse_text_date_to_iso(end_str)
    sy, sm = int(s_iso[:4]), int(s_iso[5:7])
    ey, em = int(e_iso[:4]), int(e_iso[5:7])
    return (ey - sy) * 12 + (em - sm) + 1


def find_row_by_label(cells: dict[tuple[int, int], Any], target_upper: str, max_row: int = 60) -> int:
    for r in range(max_row):
        rec = cells.get((0, r))
        if rec:
            val = xl.stored(rec)
            if isinstance(val, str) and " ".join(val.split()).strip().upper() == target_upper:
                return r
    raise RuntimeError(f"Row label {target_upper!r} not found")


def write_bridge_xlsx(out_path: Path, nov_cols: list[dict[str, float]], con_amort: list[float]) -> None:
    def row3(key: str) -> list[float]:
        return [nov_cols[0][key], nov_cols[1][key], nov_cols[2][key]]

    av = row3("avail")
    rs = row3("sold")
    rr = row3("room_rev")
    tr = row3("tot_rev")
    gp = row3("gop")
    eb = row3("ebitda")
    it = row3("interest")
    am_rep = row3("amort")
    am_con = con_amort

    rows_spec: list[
        tuple[
            str,
            tuple[str, Any, str | None],
            tuple[str, Any, str | None],
            tuple[str, Any, str | None],
            tuple[str, Any, str | None],
        ]
    ] = [
        (
            "Metric",
            ("str", "Nov_2020", None),
            ("str", "Dec_2020", None),
            ("str", "Jan_2021", None),
            ("str", "Three_Month_Total", None),
        ),
        (
            "Available Room Nights",
            ("n", av[0], None),
            ("n", av[1], None),
            ("n", av[2], None),
            ("n", sum(av), "SUM(B2:D2)"),
        ),
        (
            "Rooms Sold",
            ("n", rs[0], None),
            ("n", rs[1], None),
            ("n", rs[2], None),
            ("n", sum(rs), "SUM(B3:D3)"),
        ),
        (
            "Occupancy Ratio",
            ("n", rs[0] / av[0], "B3/B2"),
            ("n", rs[1] / av[1], "C3/C2"),
            ("n", rs[2] / av[2], "D3/D2"),
            ("n", sum(rs) / sum(av), "E3/E2"),
        ),
        (
            "Rooms Revenue",
            ("n", rr[0], None),
            ("n", rr[1], None),
            ("n", rr[2], None),
            ("n", sum(rr), "SUM(B5:D5)"),
        ),
        (
            "Total Hotel Revenue",
            ("n", tr[0], None),
            ("n", tr[1], None),
            ("n", tr[2], None),
            ("n", sum(tr), "SUM(B6:D6)"),
        ),
        (
            "Gross Operating Profit",
            ("n", gp[0], None),
            ("n", gp[1], None),
            ("n", gp[2], None),
            ("n", sum(gp), "SUM(B7:D7)"),
        ),
        (
            "EBITDA",
            ("n", eb[0], None),
            ("n", eb[1], None),
            ("n", eb[2], None),
            ("n", sum(eb), "SUM(B8:D8)"),
        ),
        (
            "Forecast Cash Interest Expense",
            ("n", it[0], None),
            ("n", it[1], None),
            ("n", it[2], None),
            ("n", sum(it), "SUM(B9:D9)"),
        ),
        (
            "Borrower Reforecast Principal Amortization",
            ("n", am_rep[0], None),
            ("n", am_rep[1], None),
            ("n", am_rep[2], None),
            ("n", sum(am_rep), "SUM(B10:D10)"),
        ),
        (
            "Contractual Required Principal Amortization",
            ("n", am_con[0], None),
            ("n", am_con[1], None),
            ("n", am_con[2], None),
            ("n", sum(am_con), "SUM(B11:D11)"),
        ),
        (
            "Principal Amortization Variance (Reforecast minus Contractual)",
            ("n", am_rep[0] - am_con[0], "B10-B11"),
            ("n", am_rep[1] - am_con[1], "C10-C11"),
            ("n", am_rep[2] - am_con[2], "D10-D11"),
            ("n", sum(am_rep) - sum(am_con), "SUM(B12:D12)"),
        ),
        (
            "Borrower Forecast Net Cash Flow After Principal",
            ("n", eb[0] - it[0] - am_rep[0], "B8-B9-B10"),
            ("n", eb[1] - it[1] - am_rep[1], "C8-C9-C10"),
            ("n", eb[2] - it[2] - am_rep[2], "D8-D9-D10"),
            ("n", sum(eb) - sum(it) - sum(am_rep), "SUM(B13:D13)"),
        ),
        (
            "Contractual Net Cash Flow After Debt Service",
            ("n", eb[0] - it[0] - am_con[0], "B8-B9-B11"),
            ("n", eb[1] - it[1] - am_con[1], "C8-C9-C11"),
            ("n", eb[2] - it[2] - am_con[2], "D8-D9-D11"),
            ("n", sum(eb) - sum(it) - sum(am_con), "SUM(B14:D14)"),
        ),
    ]

    sheet_rows_xml: list[str] = []
    for r_idx, (label, b_sp, c_sp, d_sp, e_sp) in enumerate(rows_spec, start=1):
        cells_xml = [f'<c r="A{r_idx}" t="inlineStr"><is><t>{html.escape(label)}</t></is></c>']
        for col_let, (kind, val, formula) in [("B", b_sp), ("C", c_sp), ("D", d_sp), ("E", e_sp)]:
            if kind == "str":
                cells_xml.append(f'<c r="{col_let}{r_idx}" t="inlineStr"><is><t>{html.escape(str(val))}</t></is></c>')
            else:
                f_xml = f"<f>{html.escape(formula)}</f>" if formula else ""
                cells_xml.append(f'<c r="{col_let}{r_idx}">{f_xml}<v>{val}</v></c>')
        sheet_rows_xml.append(f'<row r="{r_idx}">{"".join(cells_xml)}</row>')

    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(sheet_rows_xml)}</sheetData>'
        "</worksheet>"
    )
    wb_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Liquidity_Bridge" sheetId="1" r:id="rId1"/></sheets>'
        "</workbook>"
    )
    wb_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        "</Relationships>"
    )
    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>'
        '<fills count="1"><fill><patternFill patternType="none"/></fill></fills>'
        '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/></cellXfs>'
        "</styleSheet>"
    )
    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    ct_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
        "</Types>"
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    fixed_dt = (2020, 11, 10, 0, 0, 0)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for arcname, payload_xml in [
            ("[Content_Types].xml", ct_xml),
            ("_rels/.rels", root_rels_xml),
            ("xl/workbook.xml", wb_xml),
            ("xl/_rels/workbook.xml.rels", wb_rels_xml),
            ("xl/styles.xml", styles_xml),
            ("xl/worksheets/sheet1.xml", sheet_xml),
        ]:
            zi = zipfile.ZipInfo(arcname, date_time=fixed_dt)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(zi, payload_xml.encode("utf-8"))


def main() -> None:
    # 1. Parse June 24, 2020 FY2020 Reforecast (CH Knoxville 6-24-2020ii.xlsx)
    b_jun = xl.Book(DATAROOM / "Lender/Corona/CH Knoxville 6-24-2020ii.xlsx")
    cj = b_jun.cells(list(b_jun.sheets)[0])

    # Locate Nov 2020, Dec 2020, and FY2020 Total columns semantically from row 3 headers
    nov_j_col = dec_j_col = tot_j_col = None
    for c_i in range(1, 20):
        rec = cj.get((c_i, 2))
        if rec and isinstance(xl.stored(rec), str):
            h = str(xl.stored(rec)).upper()
            if "NOVEMBER" in h and "2020" in h:
                nov_j_col = c_i
            elif "DECEMBER" in h and "2020" in h:
                dec_j_col = c_i
            elif "TOTAL" in h and tot_j_col is None:
                tot_j_col = c_i
    if nov_j_col is None or dec_j_col is None or tot_j_col is None:
        raise RuntimeError("Failed to locate Nov/Dec/Total columns in June 2020 reforecast")

    def gj(lbl_up: str, col_i: int) -> float:
        r_i = find_row_by_label(cj, lbl_up)
        return float(xl.stored(cj[(col_i, r_i)]))

    jun_nov_avail = gj("AVAILABLE ROOMS", nov_j_col)
    jun_keys = int(round(jun_nov_avail / 30.0))
    jun_fy_avail = int(round(gj("AVAILABLE ROOMS", tot_j_col)))
    jun_fy_sold = int(round(gj("ROOMS SOLD", tot_j_col)))
    jun_nov_sold = int(round(gj("ROOMS SOLD", nov_j_col)))
    jun_dec_sold = int(round(gj("ROOMS SOLD", dec_j_col)))
    jun_fy_rrev = round(gj("ROOMS REVENUE", tot_j_col), 2)
    jun_fy_trev = round(gj("TOTAL HOTEL REVENUE", tot_j_col), 2)
    jun_fy_gop = round(gj("GROSS OPERATING PROFIT", tot_j_col), 2)
    jun_fy_ebitda = round(gj("EBITDA", tot_j_col), 2)
    jun_fy_int = round(gj("INTEREST", tot_j_col), 2)
    jun_fy_net = round(gj("NET INCOME (LOSS)", tot_j_col), 2)

    # 2. Parse November 6, 2020 3-Month Reopening Reforecast (Cumberland FYFCST 11-6-20 (002).xlsx)
    b_nov = xl.Book(DATAROOM / "Lender/Corona/Cumberland FYFCST 11-6-20 (002).xlsx")
    cn = b_nov.cells(list(b_nov.sheets)[0])

    r_av = find_row_by_label(cn, "AVAILABLE ROOMS")
    r_so = find_row_by_label(cn, "ROOMS SOLD")
    r_rr = find_row_by_label(cn, "ROOMS REVENUE")
    r_tr = find_row_by_label(cn, "TOTAL HOTEL REVENUE")
    r_gp = find_row_by_label(cn, "GROSS OPERATING PROFIT")
    r_eb = find_row_by_label(cn, "EBITDA")
    r_in = find_row_by_label(cn, "INTEREST EXPENSE")
    r_am = find_row_by_label(cn, "AMORTIZATION")

    nov_months: list[dict[str, float]] = []
    month_ym = ["2020-11", "2020-12", "2021-01"]
    for idx, c_i in enumerate([1, 2, 3]):
        nov_months.append({
            "avail": float(xl.stored(cn[(c_i, r_av)])),
            "sold": float(xl.stored(cn[(c_i, r_so)])),
            "room_rev": float(xl.stored(cn[(c_i, r_rr)])),
            "tot_rev": float(xl.stored(cn[(c_i, r_tr)])),
            "gop": float(xl.stored(cn[(c_i, r_gp)])),
            "ebitda": float(xl.stored(cn[(c_i, r_eb)])),
            "interest": float(xl.stored(cn[(c_i, r_in)])),
            "amort": float(xl.stored(cn[(c_i, r_am)])),
        })

    nov_keys = int(round(nov_months[0]["avail"] / 30.0))
    e_am_rec = cn[(4, r_am)]
    e_am_val = round(float(xl.stored(e_am_rec)), 2)
    e_am_formula = str(e_am_rec.get("f") or "")
    true_3m_am = round(sum(m["amort"] for m in nov_months), 2)

    # 3. Parse Executed 2020 Amendments #1, #2, #3 (OCR Executed scan), PPP Note, and State of TN Grant Approval
    m1_txt = extract_pdf_text(DATAROOM / "Lender/Corona/Tapestry - Knoxville - Loan Mod - Corona (2020 04 04) - Fully Executed.pdf")
    m2_txt = extract_pdf_text(DATAROOM / "Lender/Loan Mod/Amendment 1/FP - Knoxville - Loan Mod #1 - Loan Agmt (2020 04 09) - Executed.pdf")
    m3_exec_path = DATAROOM / "Lender/Corona/Tapestry - Knoxville - Loan Mod - Corona 2nd Deferral (2020 07 09) Executed.pdf"
    m3_txt = ocr_scanned_pdf(m3_exec_path, max_pages=2)
    ppp_txt = extract_pdf_text(DATAROOM / "PPP Promissory Note/FP Knoxville - Promissory Note (Executed).pdf")
    grant_txt = extract_pdf_text(DATAROOM / "Lender/Corona/Tapestry - KNoxville - State of TN - Grant Approval (2020 07 26).pdf")

    m1_span = must_match(
        r"payment\s+due\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})\s+and\s+continuing\s+through\s*\(and\s+including\)\s*the\s+payment\s+due\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})",
        m1_txt,
        re.I | re.S,
        label="m1_span",
    )
    m3_span = must_match(
        r"payment\s+due\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})\s+and\s+continuing\s+through\s*\(and\s+including\)\s*the\s+payment\s+due\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})",
        m3_txt,
        re.I | re.S,
        label="m3_span",
    )
    total_def_months = count_inclusive_months(m1_span.group(1), m1_span.group(2)) + count_inclusive_months(
        m3_span.group(1), m3_span.group(2)
    )
    resumed_date = parse_text_date_to_iso(
        must_match(r"Monthly\s+interest\s+payments\s+shall\s+resume\s+with\s+the\s+payment\s+due\s+on\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})", m3_txt, re.I | re.S, label="resumed_date").group(1)
    )
    dist_permitted = not bool(re.search(r"Borrower\s+shall\s+make\s+no\s+Distributions", m1_txt, re.I))

    ext_conv_iso = parse_text_date_to_iso(
        must_match(r"Conversion\s+Date\s+is\s+extended\s+to\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})", m2_txt, re.I, label="ext_conv").group(1)
    )
    # Any month prior to ext_conv_iso[:7] is interest-only (0.00 contractual principal due)
    con_amort_months = [0.0 if ym < ext_conv_iso[:7] else nov_months[i]["amort"] for i, ym in enumerate(month_ym)]
    con_3m_am = round(sum(con_amort_months), 2)
    saved_3m_am = round(true_3m_am - con_3m_am, 2)

    tot_3m_ebitda = round(sum(m["ebitda"] for m in nov_months), 2)
    tot_3m_int = round(sum(m["interest"] for m in nov_months), 2)
    repaired_3m_ncf = round(tot_3m_ebitda - tot_3m_int - con_3m_am, 2)

    m_payee = must_match(r"pay\s+to\s+the\s+order\s+of\s+([A-Za-z0-9\s,&.'-]+?),\s*LLC(?:\s*,\s*LLC)?,\s+a\s+", ppp_txt, re.I | re.S, label="ppp_payee")
    ppp_payee = " ".join(m_payee.group(1).split()) + ", LLC"
    ppp_prin = float(must_match(r"\$([0-9]{3},[0-9]{3}\.[0-9]{2})", ppp_txt, label="ppp_prin").group(1).replace(",", ""))
    ppp_rate = float(must_match(r"\((\d+(?:\.\d+)?)%\)\s*per\s+annum", ppp_txt, re.I, label="ppp_rate").group(1)) / 100.0
    ppp_denom = int(must_match(r"\((\d{3})\s+days\s+per\s+year\)", ppp_txt, re.I, label="ppp_denom").group(1))
    ppp_mat = parse_text_date_to_iso(
        must_match(r"\(ii\)\s*([A-Za-z]+\s+\d{1,2},\s*\d{4})", ppp_txt, re.I, label="ppp_mat").group(1)
    )

    grant_amt = float(must_match(r"Amount\s*:\s*\$([0-9,]+\.[0-9]{2})", grant_txt, re.I, label="grant_amt").group(1).replace(",", ""))

    # 4. Empirically detect audit_flags (sorted A-Z)
    flags: list[str] = []
    if true_3m_am > 0 and con_3m_am == 0.0:
        flags.append("BORROWER_REFORECAST_BUDGETS_PRE_CONVERSION_PRINCIPAL_AMORTIZATION")
    if not dist_permitted:
        flags.append("DEFERRAL_AMENDMENTS_PROHIBIT_EQUITY_DISTRIBUTIONS_UNTIL_DEFERRED_INTEREST_PAID")
    if "MANAGEMENT" in ppp_payee.upper():
        flags.append("INTERCOMPANY_PPP_DEMAND_NOTE_PAYABLE_TO_HOTEL_MANAGER")
    if nov_keys > jun_keys:
        flags.append("PHYSICAL_ROOM_KEY_COUNT_INCREASED_BETWEEN_JUNE_AND_NOV_REFORECASTS")
    if abs(e_am_val - true_3m_am) > 1.0 and "D" not in e_am_formula.upper():
        flags.append("REFORECAST_AMORTIZATION_TOTAL_FORMULA_OMITS_THIRD_MONTH")
    flags.sort()

    write_bridge_xlsx(OUT_XLSX, nov_months, con_amort_months)

    payload = {
        "june_2020_fy_reforecast": {
            "implied_physical_room_keys": jun_keys,
            "fy2020_available_room_nights": jun_fy_avail,
            "fy2020_rooms_sold": jun_fy_sold,
            "nov_2020_projected_rooms_sold": jun_nov_sold,
            "dec_2020_projected_rooms_sold": jun_dec_sold,
            "fy2020_rooms_revenue_usd": jun_fy_rrev,
            "fy2020_total_hotel_revenue_usd": jun_fy_trev,
            "fy2020_gop_usd": jun_fy_gop,
            "fy2020_ebitda_usd": jun_fy_ebitda,
            "fy2020_interest_usd": jun_fy_int,
            "fy2020_net_income_loss_usd": jun_fy_net,
        },
        "november_2020_reopening_reforecast": {
            "implied_physical_room_keys": nov_keys,
            "three_month_available_room_nights": int(round(sum(m["avail"] for m in nov_months))),
            "monthly_rooms_sold_nov_dec_jan": [int(round(m["sold"])) for m in nov_months],
            "three_month_total_rooms_sold": int(round(sum(m["sold"] for m in nov_months))),
            "three_month_rooms_revenue_usd": round(sum(m["room_rev"] for m in nov_months), 2),
            "three_month_total_hotel_revenue_usd": round(sum(m["tot_rev"] for m in nov_months), 2),
            "three_month_gop_usd": round(sum(m["gop"] for m in nov_months), 2),
            "monthly_ebitda_nov_dec_jan_usd": [round(m["ebitda"], 2) for m in nov_months],
            "three_month_ebitda_usd": tot_3m_ebitda,
            "three_month_interest_expense_usd": tot_3m_int,
            "reforecast_monthly_amortization_usd": round(nov_months[0]["amort"], 2),
            "reforecast_stated_total_amortization_usd": e_am_val,
            "reforecast_summed_monthly_amortization_usd": true_3m_am,
            "contractual_three_month_amortization_due_usd": con_3m_am,
            "three_month_amortization_variance_usd": saved_3m_am,
            "contractual_three_month_net_cash_flow_after_debt_service_usd": repaired_3m_ncf,
        },
        "deferral_covenants_and_relief": {
            "total_deferred_interest_months_2020": total_def_months,
            "first_resumed_cash_interest_payment_date": resumed_date,
            "equity_distributions_permitted_while_deferred_interest_unpaid": dist_permitted,
            "ppp_note_payee_legal_name": ppp_payee,
            "ppp_note_principal_usd": ppp_prin,
            "ppp_note_interest_rate_decimal": ppp_rate,
            "ppp_note_day_count_denominator": ppp_denom,
            "ppp_note_outside_maturity_date": ppp_mat,
            "state_relief_grant_approved_amount_usd": grant_amt,
        },
        "audit_flags": flags,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
