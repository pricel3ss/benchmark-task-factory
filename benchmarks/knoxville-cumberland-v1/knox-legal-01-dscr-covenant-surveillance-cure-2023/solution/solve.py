#!/usr/bin/env python3
"""Computing oracle for knox-legal-01-dscr-covenant-surveillance-cure-2023.

Parses staged loan agreements, amendments, .msg extension summary, management agreement, PPP note,
and monthly operating P&L workbooks from /workspace/dataroom/ to compute contractual Annualized NOI,
Section 9.23 DSCR, Section 9.24 Property Reserves, and Section 9.23 cure paydowns with zero hardcoded answers.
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
import xml.etree.ElementTree as ET
import zipfile
import zlib
from pathlib import Path
from typing import Any

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
DATAROOM = WORKSPACE / "dataroom"
OUT_DIR = WORKSPACE / "output"
OUT_XLSX = OUT_DIR / "dscr_surveillance_schedule.xlsx"
OUT_JSON = OUT_DIR / "covenant_compliance_audit.json"


def extract_pdf_text(pdf_path: Path) -> str:
    """Universal PDF text extractor (PyMuPDF -> pypdf -> pdftotext -> macOS PDFKit -> stdlib Flate)."""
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


def read_doc_binary_text(path: Path) -> str:
    raw = path.read_bytes()
    parts: list[str] = []
    for off in (0, 1):
        u16 = raw[off:].decode("utf-16le", errors="ignore")
        parts.extend(re.findall(r"[\x20-\x7e\r\n\t]{10,}", u16))
    parts.extend(m.decode("latin-1") for m in re.findall(rb"[\x20-\x7e\r\n\t]{12,}", raw))
    return "\n".join(parts)


def read_msg_text(path: Path) -> str:
    return read_doc_binary_text(path)


def read_xlsx_first_sheet(path: Path) -> dict[str, Any]:
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    with zipfile.ZipFile(path, "r") as zf:
        ss: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            sroot = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sroot.findall(f"{ns}si"):
                ss.append("".join(t.text or "" for t in si.iter(f"{ns}t")))
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rmap = {r.attrib["Id"]: r.attrib["Target"] for r in rels}
        sh = wb.findall(f".//{ns}sheet")[0]
        tgt = rmap[sh.attrib[f"{rel_ns}id"]].lstrip("/")
        if not tgt.startswith("xl/"):
            tgt = "xl/" + tgt
        root = ET.fromstring(zf.read(tgt))
        cells: dict[str, Any] = {}
        for c in root.findall(f".//{ns}c"):
            ref = c.attrib.get("r")
            if not ref:
                continue
            t = c.attrib.get("t", "")
            v_el = c.find(f"{ns}v")
            if v_el is not None and v_el.text is not None:
                if t == "s":
                    cells[ref] = ss[int(v_el.text)]
                elif t in ("str", "inlineStr", "e"):
                    cells[ref] = v_el.text
                else:
                    try:
                        cells[ref] = float(v_el.text)
                    except ValueError:
                        cells[ref] = v_el.text
        return cells


def parse_pnl_rows(cells: dict[str, Any], max_month: int = 12) -> tuple[dict[str, int], list[dict[str, float]], str]:
    """Locate semantic row indices in a hotel P&L sheet and extract monthly figures."""
    row_map: dict[str, int] = {}
    footnote = ""
    for ref, val in cells.items():
        if not ref.startswith("A") or not ref[1:].isdigit():
            continue
        r = int(ref[1:])
        if r > 55 or not isinstance(val, str):
            continue
        lbl = " ".join(val.split()).strip()
        up = lbl.upper()
        if up.startswith("NOTE:"):
            footnote = lbl
        elif up == "AVAILABLE ROOMS":
            row_map["avail_rooms"] = r
        elif up == "ROOMS REVENUE":
            row_map["room_rev"] = r
        elif up == "TOTAL HOTEL REVENUE":
            row_map["tot_rev"] = r
        elif up == "GROSS OPERATING PROFIT":
            row_map["gop"] = r
        elif "MANAGEMENT FEE" in up:
            row_map["mgmt"] = r
        elif up == "NON OPERATING INCOME":
            row_map["nonop_inc"] = r
        elif up == "TOTAL NON-OPERATING EXPENSES":
            row_map["nonop_tot"] = r
        elif up == "FF&E RESERVE":
            row_map["ffe"] = r
        elif up == "NOI":
            row_map["noi"] = r

    cols = ["B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M"][:max_month]
    months: list[dict[str, float]] = []
    for idx, col in enumerate(cols):
        def g(key: str) -> float:
            rn = row_map.get(key)
            if rn is None:
                return 0.0
            v = cells.get(f"{col}{rn}", 0.0)
            return float(v) if isinstance(v, (int, float)) else 0.0

        months.append({
            "month": idx + 1,
            "avail_rooms": g("avail_rooms"),
            "room_rev": g("room_rev"),
            "tot_rev": g("tot_rev"),
            "gop": g("gop"),
            "mgmt": g("mgmt"),
            "nonop_inc": g("nonop_inc"),
            "nonop_tot": g("nonop_tot"),
            "ffe": g("ffe"),
            "noi": g("noi"),
        })
    return row_map, months, footnote


def pmt(principal: float, annual_rate: float, n_months: int) -> float:
    r = annual_rate / 12.0
    return principal * (r * (1.0 + r) ** n_months) / ((1.0 + r) ** n_months - 1.0)


def write_surveillance_xlsx(out_path: Path, b_col: dict[str, Any], c_col: dict[str, Any]) -> None:
    """Write valid OOXML .xlsx with live <f> formulas and accurate cached <v> values."""
    rows_spec: list[tuple[str, tuple[str, Any, str | None], tuple[str, Any, str | None]]] = [
        ("Metric", ("str", "T12_Aug_2022", None), ("str", "T12_Aug_2023", None)),
        ("Rooms Revenue", ("n", b_col["room_revenue"], None), ("n", c_col["room_revenue"], None)),
        ("Total Hotel Revenue", ("n", b_col["total_hotel_revenue"], None), ("n", c_col["total_hotel_revenue"], None)),
        ("Gross Operating Profit", ("n", b_col["gop"], None), ("n", c_col["gop"], None)),
        ("Reported P&L Management Fee", ("n", b_col["mgmt_fee_reported"], None), ("n", c_col["mgmt_fee_reported"], None)),
        (
            "Contractual Management Fee",
            ("n", b_col["mgmt_fee_contractual"], f"{b_col['mgmt_pct']}*B3"),
            ("n", c_col["mgmt_fee_contractual"], f"{c_col['mgmt_pct']}*C3"),
        ),
        (
            "Operating Non-Op Expenses (Ex-Relief)",
            ("n", b_col["operating_nonop_expenses_ex_relief"], None),
            ("n", c_col["operating_nonop_expenses_ex_relief"], None),
        ),
        (
            "Non-Operating Relief Credit Stripped",
            ("n", b_col["nonop_relief_credit_stripped"], None),
            ("n", c_col["nonop_relief_credit_stripped"], None),
        ),
        ("Reported P&L FF&E Reserve", ("n", b_col["ffe_reserve_reported"], None), ("n", c_col["ffe_reserve_reported"], None)),
        (
            "Contractual Property Reserve",
            ("n", b_col["property_reserve_contractual"], f"{b_col['reserve_pct']}*B2"),
            ("n", c_col["property_reserve_contractual"], f"{c_col['reserve_pct']}*C2"),
        ),
        ("Reported P&L NOI", ("n", b_col["noi_reported_pnl"], None), ("n", c_col["noi_reported_pnl"], None)),
        (
            "Contractual Annualized NOI",
            ("n", b_col["noi_contractual"], "B4-B6-B7-B10"),
            ("n", c_col["noi_contractual"], "C4-C6-C7-C10"),
        ),
        ("Applicable Loan Principal", ("n", b_col["applicable_principal"], None), ("n", c_col["frozen_upb"], None)),
        ("Applicable Annual Interest Rate", ("n", b_col["interest_rate"], None), ("n", c_col["interest_rate"], None)),
        (
            "Applicable Amortization Months",
            ("n", b_col["amortization_months"], None),
            ("n", c_col["remaining_amortization_months"], None),
        ),
        ("Contractual Minimum DSCR Threshold", ("n", b_col["threshold"], None), ("n", c_col["threshold"], None)),
        (
            "Annualized Debt Service",
            ("n", b_col["annual_debt_service"], "12*PMT(B14/12,B15,-B13)"),
            ("n", c_col["annual_debt_service"], "12*PMT(C14/12,C15,-C13)"),
        ),
        (
            "Contractual DSCR",
            ("n", b_col["dscr_contractual"], "B12/B17"),
            ("n", c_col["dscr_contractual"], "C12/C17"),
        ),
        (
            "Contractual Cure Principal Paydown",
            ("n", b_col["cure_paydown_required_or_waived"], "MAX(0,B13-B13*(B12/B16)/B17)"),
            ("n", c_col["cure_paydown_required"], "MAX(0,C13-C13*(C12/C16)/C17)"),
        ),
    ]

    sheet_rows_xml: list[str] = []
    for r_idx, (label, b_spec, c_spec) in enumerate(rows_spec, start=1):
        cells_xml = [f'<c r="A{r_idx}" t="inlineStr"><is><t>{html.escape(label)}</t></is></c>']
        for col_let, (kind, val, formula) in [("B", b_spec), ("C", c_spec)]:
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
        '<sheets><sheet name="Surveillance" sheetId="1" r:id="rId1"/></sheets>'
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
    fixed_dt = (2023, 9, 15, 0, 0, 0)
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


def must_match(pattern: str, text: str, flags: int = 0, label: str = "field") -> re.Match[str]:
    m = re.search(pattern, text, flags)
    if not m:
        raise RuntimeError(f"Failed to parse {label} from dataroom text")
    return m


def main() -> None:
    # 1. Parse Executed PDFs as authoritative primary contracts (falling back to .DOC/.docx only if needed)
    loan_exec_txt = extract_pdf_text(
        DATAROOM / "Lender/Loan Documents/PHVIF II Knoxville, LLC - Loan Agreement (2018 08 10) Fully Executed.pdf"
    )
    if len(loan_exec_txt.strip()) < 200:
        loan_exec_txt = read_doc_binary_text(
            DATAROOM / "Lender/Loan Documents/SB&T _ PHVIF Knoxville  - Loan Agreement (18791197_4).DOC"
        )
    m_dscr = must_match(r"less\s+than\s+(\d+\.\d+)\s*:\s*1\.0", loan_exec_txt, label="dscr_threshold")
    dscr_threshold = float(m_dscr.group(1))

    m_base_rate = must_match(
        r"Interest\s+Rate\s+on\s+Loan[^%]{0,160}?\((\d+(?:\.\d+)?)%\)\s*per\s+annum",
        loan_exec_txt,
        re.I | re.S,
        label="base_rate",
    )
    base_rate = float(m_base_rate.group(1)) / 100.0

    m_res = must_match(
        r"\(\s*(\d+(?:\.\d+)?)%\s*\)\s*of\s+monthly\s+gross\s+hotel\s+room\s+revenues",
        loan_exec_txt,
        re.I | re.S,
        label="prop_reserve_pct",
    )
    prop_reserve_pct = float(m_res.group(1)) / 100.0

    amort_years_m = must_match(r"\(\s*(\d+)\s*\)\s*year\s+amortization", loan_exec_txt, re.I, label="amort_years")
    full_amort_months = int(amort_years_m.group(1)) * 12

    mgmt_exec_txt = extract_pdf_text(
        DATAROOM / "Management Agreement/PHVIF II Knoxville, LLC - Management Agreement (2018 08 08) Executed.pdf"
    )
    m_mgmt = re.search(
        r"Management\s+Fee\s+initially\s+equal\s+to[^%]{0,60}?\(\s*(\d+(?:\.\d+)?)%\s*\)\s*of\s+the\s+applicable\s+month",
        mgmt_exec_txt,
        re.I | re.S,
    )
    if m_mgmt:
        mgmt_fee_pct = float(m_mgmt.group(1)) / 100.0
    else:
        c20 = read_xlsx_first_sheet(DATAROOM / "Lender/Corona/CH Knoxville 6-24-2020ii.xlsx")
        rev19 = float(c20.get("T16", 0.0) or 0.0)
        fee19 = float(c20.get("T39", 0.0) or 0.0)
        if rev19 > 0 and fee19 > 0:
            mgmt_fee_pct = round(fee19 / rev19, 4)
        else:
            raise RuntimeError("Failed to parse management fee rate")

    mod2_exec_txt = extract_pdf_text(
        DATAROOM / "Lender/Loan Mod/Amendment 1/FP - Knoxville - Loan Mod #1 - Loan Agmt (2020 04 09) - Executed.pdf"
    )
    if len(mod2_exec_txt.strip()) < 100:
        mod2_exec_txt = read_doc_binary_text(
            DATAROOM / "Lender/Loan Mod/Amendment 1/Archive/FP - Knoxville - Loan Mod #1 - Loan Agmt (2020 04 09).DOC"
        )
    m_mod2_amt = must_match(
        r"Maximum\s+Loan\s+Amount\s+are\s+hereby\s+increased\s+by\s+\$[0-9,.]+[^$]{0,80}\$([0-9]{2},[0-9]{3},[0-9]{3}\.[0-9]{2})",
        mod2_exec_txt,
        re.I | re.S,
        label="mod2_commitment",
    )
    mod2_commitment = float(m_mod2_amt.group(1).replace(",", ""))

    mod4_txt = extract_pdf_text(DATAROOM / "Lender/Loan Mod/Tapestry - Knoxville - Loan Mod - #4 (2023 01 06) (003).pdf")
    ordinal_map = {"FIRST": 1, "SECOND": 2, "THIRD": 3, "FOURTH": 4, "FIFTH": 5}
    m_ord = must_match(r"(FIRST|SECOND|THIRD|FOURTH|FIFTH)\s*AMENDMENT", mod4_txt, re.I, label="waiver_amendment_ordinal")
    waived_amend_num = ordinal_map[m_ord.group(1).upper()]

    mod5_txt = extract_pdf_text(
        DATAROOM
        / "Lender/Loan Mod/Loan Extension/Final Loan Extension Documents/Cadence - PHG Knoxville -  5th Amendment (Fully Executed) 07.27.2023.pdf"
    )
    mod5_cs_txt = extract_pdf_text(
        DATAROOM
        / "Lender/Loan Mod/Loan Extension/Final Loan Extension Documents/Cadence - PHG Knoxville  - Modification Closing Statement (Fully Executed) 07.27.2023.pdf"
    )
    msg_txt = read_msg_text(
        DATAROOM
        / "Lender/Loan Mod/Loan Extension/Cumberland House Knoxville_ TN (PHVIF II) _ Cadence Bank - Loan Extension Summary.msg"
    )

    m_upb = must_match(
        r"Outstanding\s+Loan\s+Amount\s+is\s+\$([0-9]{2},[0-9]{3},[0-9]{3}\.[0-9]{2})",
        mod5_txt,
        re.I | re.S,
        label="frozen_upb",
    )
    frozen_upb = float(m_upb.group(1).replace(",", ""))

    m_rate5 = re.search(r"(\d+\.\d+)%\s*\(Fixed\)", msg_txt, re.I) or must_match(
        r"\((\d+\.\d+)%\)\s*per\s+annum", mod5_txt, re.I, label="mod5_rate"
    )
    mod5_rate = float(m_rate5.group(1)) / 100.0

    m_rem = must_match(r"\((\d+)\s+Months\s+Remaining\)", msg_txt, re.I, label="remaining_amort_months")
    rem_amort_months = int(m_rem.group(1))

    ppp_txt = extract_pdf_text(DATAROOM / "PPP Promissory Note/FP Knoxville - Promissory Note (Executed).pdf")
    m_ppp = must_match(r"\$([0-9]{3},[0-9]{3}\.[0-9]{2})", ppp_txt, label="ppp_face")
    ppp_face = float(m_ppp.group(1).replace(",", ""))

    # 2. Parse 2021, 2022, and 2023_YTD_Aug P&L sheets semantically
    rm21, m21, fn21 = parse_pnl_rows(read_xlsx_first_sheet(DATAROOM / "Financials/Cumberland House Knoxville 2021.xlsx"), 12)
    rm22, m22, fn22 = parse_pnl_rows(read_xlsx_first_sheet(DATAROOM / "Financials/Cumberland House Knoxville 2022.xlsx"), 12)
    rm23, m23, fn23 = parse_pnl_rows(
        read_xlsx_first_sheet(DATAROOM / "Financials/Cumberland House Knoxville 2023_YTD_Aug.xlsx"), 8
    )

    def build_window_metrics(
        window_str: str,
        slice_months: list[dict[str, float]],
        principal: float,
        rate: float,
        n_months: int,
        is_aug22: bool,
    ) -> dict[str, Any]:
        room_rev = round(sum(x["room_rev"] for x in slice_months), 2)
        tot_rev = round(sum(x["tot_rev"] for x in slice_months), 2)
        gop = round(sum(x["gop"] for x in slice_months), 2)
        mgmt_rep = round(sum(x["mgmt"] for x in slice_months), 2)
        mgmt_con = round(mgmt_fee_pct * tot_rev, 2)
        nonop_inc = round(sum(x["nonop_inc"] for x in slice_months), 2)
        nonop_tot = round(sum(x["nonop_tot"] for x in slice_months), 2)
        relief_stripped = round(-nonop_inc if nonop_inc < 0 and abs(-nonop_inc - ppp_face) < 5.0 else (-nonop_inc if nonop_inc < 0 else 0.0), 2)
        op_nonop_ex_relief = round(nonop_tot + relief_stripped, 2)
        ffe_rep = round(sum(x["ffe"] for x in slice_months), 2)
        prop_res_con = round(prop_reserve_pct * room_rev, 2)
        noi_rep = round(sum(x["noi"] for x in slice_months), 2)
        noi_con = round(gop - mgmt_con - op_nonop_ex_relief - prop_res_con, 2)

        ann_ds_raw = 12.0 * pmt(principal, rate, n_months)
        ann_ds = round(ann_ds_raw, 2)
        dscr_rep = round(noi_rep / ann_ds_raw, 4)
        dscr_con = round(noi_con / ann_ds_raw, 4)
        passed = dscr_con >= dscr_threshold
        max_principal = principal * ((noi_con / dscr_threshold) / ann_ds_raw)
        cure = round(max(0.0, principal - max_principal), 2)

        if is_aug22:
            return {
                "window": window_str,
                "room_revenue": room_rev,
                "total_hotel_revenue": tot_rev,
                "gop": gop,
                "mgmt_fee_reported": mgmt_rep,
                "mgmt_fee_contractual": mgmt_con,
                "operating_nonop_expenses_ex_relief": op_nonop_ex_relief,
                "nonop_relief_credit_stripped": relief_stripped,
                "ffe_reserve_reported": ffe_rep,
                "property_reserve_contractual": prop_res_con,
                "noi_reported_pnl": noi_rep,
                "noi_contractual": noi_con,
                "applicable_principal": round(principal, 2),
                "interest_rate": rate,
                "amortization_months": n_months,
                "annual_debt_service": ann_ds,
                "dscr_reported_pnl": dscr_rep,
                "dscr_contractual": dscr_con,
                "covenant_passed": passed,
                "cure_paydown_required_or_waived": cure,
                "waived_by_amendment_number": waived_amend_num,
            }
        return {
            "window": window_str,
            "room_revenue": room_rev,
            "total_hotel_revenue": tot_rev,
            "gop": gop,
            "mgmt_fee_reported": mgmt_rep,
            "mgmt_fee_contractual": mgmt_con,
            "operating_nonop_expenses_ex_relief": op_nonop_ex_relief,
            "nonop_relief_credit_stripped": relief_stripped,
            "ffe_reserve_reported": ffe_rep,
            "property_reserve_contractual": prop_res_con,
            "noi_reported_pnl": noi_rep,
            "noi_contractual": noi_con,
            "frozen_upb": round(principal, 2),
            "interest_rate": rate,
            "remaining_amortization_months": n_months,
            "annual_debt_service": ann_ds,
            "dscr_reported_pnl": dscr_rep,
            "dscr_contractual": dscr_con,
            "covenant_passed": passed,
            "cure_paydown_required": cure,
        }

    aug22_months = m21[8:] + m22[:8]
    aug23_months = m22[8:] + m23[:8]
    t12_22 = build_window_metrics("2021-09 to 2022-08", aug22_months, mod2_commitment, base_rate, full_amort_months, True)
    t12_23 = build_window_metrics("2022-09 to 2023-08", aug23_months, frozen_upb, mod5_rate, rem_amort_months, False)

    # 3. Empirically detect anomalies from parsed data (zero hardcoded answers)
    anomalies: list[str] = []
    if t12_22["nonop_relief_credit_stripped"] > 0 or t12_23["nonop_relief_credit_stripped"] > 0:
        anomalies.append("NONOP_DEBT_FORGIVENESS_CREDIT_IN_PNL")
    rep_mgmt_rate = t12_22["mgmt_fee_reported"] / t12_22["total_hotel_revenue"]
    if rep_mgmt_rate + 0.002 < mgmt_fee_pct:
        anomalies.append("PNL_MGMT_FEE_BELOW_CONTRACTUAL_RATE")
    if abs(t12_22["ffe_reserve_reported"] - prop_reserve_pct * t12_22["total_hotel_revenue"]) < 5.0 and abs(
        t12_22["ffe_reserve_reported"] - t12_22["property_reserve_contractual"]
    ) > 100.0:
        anomalies.append("PNL_RESERVE_ON_TOTAL_REV_VS_ROOM_REV")
    if rm22.get("noi") != rm23.get("noi"):
        anomalies.append("PNL_ROW_INDEX_SHIFT_ACROSS_YEARS")
    jan23_keys = round(m23[0]["avail_rooms"] / 31.0)
    m_cs_rooms = must_match(r"(\d+)-room\b", mod5_cs_txt, re.I, label="closing_stmt_room_count")
    recited_keys = int(m_cs_rooms.group(1))
    if jan23_keys != recited_keys:
        anomalies.append("OPERATING_KEY_COUNT_MISMATCH_VS_LOAN_DOCS")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    b_xlsx = {**t12_22, "mgmt_pct": mgmt_fee_pct, "reserve_pct": prop_reserve_pct, "threshold": dscr_threshold}
    c_xlsx = {**t12_23, "mgmt_pct": mgmt_fee_pct, "reserve_pct": prop_reserve_pct, "threshold": dscr_threshold}
    write_surveillance_xlsx(OUT_XLSX, b_xlsx, c_xlsx)

    payload = {
        "covenant_threshold_dscr": dscr_threshold,
        "t12_aug2022": t12_22,
        "t12_aug2023": t12_23,
        "identified_anomalies": anomalies,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
