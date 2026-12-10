#!/usr/bin/env python3
"""Computing oracle for knox-legal-03-syndicated-debt-state-machine-2023.

Parses staged executed origination loan documents, notes, sequential amendments #1-#5, closing statements,
and recorded deeds of trust from /workspace/dataroom/ to build syndicate_loan_state_ledger.xlsx (with live
Excel <f> formulas and deterministic zip timestamps) and agency_legal_collateral_audit.json with zero
hardcoded answer literals.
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
OUT_XLSX = OUT_DIR / "syndicate_loan_state_ledger.xlsx"
OUT_JSON = OUT_DIR / "agency_legal_collateral_audit.json"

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

    with tempfile.TemporaryDirectory(prefix="ocr_l03_") as td:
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
    m = re.search(r"([A-Za-z]+)\s+(\d{1,2})[',]?\s*(\d{4})", date_str.strip())
    if m:
        mon = MONTH_MAP[m.group(1).upper()]
        return f"{int(m.group(3)):04d}-{mon:02d}-{int(m.group(2)):02d}"
    m2 = re.search(r"(\d{1,2})(?:st|nd|rd|th)\s+day\s+of\s+([A-Za-z]+),\s*(\d{4})", date_str.strip(), re.I)
    if m2:
        mon = MONTH_MAP[m2.group(2).upper()]
        return f"{int(m2.group(3)):04d}-{mon:02d}-{int(m2.group(1)):02d}"
    m3 = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})", date_str.strip())
    if m3:
        return f"{int(m3.group(3)):04d}-{int(m3.group(1)):02d}-{int(m3.group(2)):02d}"
    raise RuntimeError(f"Unparseable date: {date_str!r}")


def count_inclusive_months(start_str: str, end_str: str) -> int:
    s_iso = parse_text_date_to_iso(start_str)
    e_iso = parse_text_date_to_iso(end_str)
    sy, sm = int(s_iso[:4]), int(s_iso[5:7])
    ey, em = int(e_iso[:4]), int(e_iso[5:7])
    return (ey - sy) * 12 + (em - sm) + 1


def write_syndicate_xlsx(out_path: Path, s0: dict[str, Any], s2: dict[str, Any], s5: dict[str, Any]) -> None:
    lead_sh = s0["lead_note"] / s0["comm"]
    co_sh = s0["co_note"] / s0["comm"]

    rows_spec: list[tuple[str, tuple[str, Any, str | None], tuple[str, Any, str | None], tuple[str, Any, str | None]]] = [
        ("Metric", ("str", "Origination_State0", None), ("str", "Upsize_State2", None), ("str", "Extension_State5", None)),
        (
            "Governing Total Loan Commitment or Frozen UPB",
            ("n", s0["comm"], None),
            ("n", s2["comm"], None),
            ("n", s5["upb"], None),
        ),
        (
            "Lead Lender Executed Note Face or Originating Principal",
            ("n", s0["lead_note"], None),
            ("n", s2["lead_exec_note"], None),
            ("n", 0.0, None),
        ),
        (
            "Co-Lender Executed Note Face or Originating Principal",
            ("n", s0["co_note"], None),
            ("n", s2["co_exec_note"], None),
            ("n", 0.0, None),
        ),
        (
            "Lead Lender Originating Pro-Rata Share",
            ("n", lead_sh, "B3/B2"),
            ("n", lead_sh, "B5"),
            ("n", lead_sh, "B5"),
        ),
        (
            "Co-Lender Originating Pro-Rata Share",
            ("n", co_sh, "B4/B2"),
            ("n", co_sh, "B6"),
            ("n", co_sh, "B6"),
        ),
        (
            "Lead Lender Exact Pro-Rata Principal Allocation",
            ("n", s0["comm"] * lead_sh, "B2*B5"),
            ("n", s2["comm"] * lead_sh, "C2*C5"),
            ("n", s5["upb"] * lead_sh, "D2*D5"),
        ),
        (
            "Co-Lender Exact Pro-Rata Principal Allocation",
            ("n", s0["comm"] * co_sh, "B2*B6"),
            ("n", s2["comm"] * co_sh, "C2*C6"),
            ("n", s5["upb"] * co_sh, "D2*D6"),
        ),
        (
            "Absolute Note Face vs Exact Pro-Rata Shift",
            ("n", abs(s0["lead_note"] - s0["comm"] * lead_sh), "ABS(B3-B7)"),
            ("n", abs(s2["lead_exec_note"] - s2["comm"] * lead_sh), "ABS(C3-C7)"),
            ("n", 0.0, None),
        ),
        (
            "Contractual Shared Loan or Extension Fee Total",
            ("n", s0["fee"], None),
            ("n", s2["fee"], None),
            ("n", s5["fee"], None),
        ),
        (
            "Lead Lender Allocated Loan or Extension Fee",
            ("n", s0["fee"] * lead_sh, "B10*B5"),
            ("n", s2["fee"] * lead_sh, "C10*C5"),
            ("n", s5["fee"] * lead_sh, "D10*D5"),
        ),
        (
            "Co-Lender Allocated Loan or Extension Fee",
            ("n", s0["fee"] * co_sh, "B10*B6"),
            ("n", s2["fee"] * co_sh, "C10*C6"),
            ("n", s5["fee"] * co_sh, "D10*D6"),
        ),
        (
            "Applicable Annual Interest Rate",
            ("n", s0["rate"], None),
            ("n", s2["rate"], None),
            ("n", s5["rate"], None),
        ),
    ]

    sheet_rows_xml: list[str] = []
    for r_idx, (label, b_sp, c_sp, d_sp) in enumerate(rows_spec, start=1):
        cells_xml = [f'<c r="A{r_idx}" t="inlineStr"><is><t>{html.escape(label)}</t></is></c>']
        for col_let, (kind, val, formula) in [("B", b_sp), ("C", c_sp), ("D", d_sp)]:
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
        '<sheets><sheet name="Syndicate_Ledger" sheetId="1" r:id="rId1"/></sheets>'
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
    fixed_dt = (2023, 8, 15, 0, 0, 0)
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
    # State 0: 2018-08-10 Origination
    la_txt = extract_pdf_text(DATAROOM / "Lender/Loan Documents/PHVIF II Knoxville, LLC - Loan Agreement (2018 08 10) Fully Executed.pdf")
    sbt_note_txt = extract_pdf_text(DATAROOM / "Lender/Loan Documents/SB&T _ PHVIF Knoxville - SBT Loan Note (18789400_1).pdf")
    acb_note_txt = extract_pdf_text(DATAROOM / "Lender/Loan Documents/SB&T _PHVIF Knoxville - ACB Loan Note (18789721_1).pdf")
    cs0_txt = extract_pdf_text(DATAROOM / "Lender/Loan Documents/PHVIF II Knoxville, LLC - Loan Closing Statement (2018 08 10) Fully Executed.PDF")

    m_s0_date = must_match(r"DATE\s+OF\s+CLOSING:\s*([A-Za-z]+\s+\d{1,2}[',]?\s*\d{4})", cs0_txt, re.I, label="s0_date")
    s0_date = parse_text_date_to_iso(m_s0_date.group(1))

    sbt_note0 = float(must_match(r"\$([0-9]{2},[0-9]{3},[0-9]{3}\.[0-9]{2})", sbt_note_txt, label="sbt_note0").group(1).replace(",", ""))
    acb_note0 = float(must_match(r"\$([0-9]{1,2},[0-9]{3},[0-9]{3}\.[0-9]{2})", acb_note_txt, label="acb_note0").group(1).replace(",", ""))
    init_comm = round(sbt_note0 + acb_note0, 2)
    lead_share = sbt_note0 / init_comm
    co_share = acb_note0 / init_comm

    m_rem0 = re.search(
        r"REMAINING\s+LOAN\s+PROCEEDS\s+TO\s+BE\s+DISBURSED.*?\$([0-9]{2},[0-9]{3},[0-9]{3}\.[0-9]{2})",
        cs0_txt,
        re.I | re.S,
    ) or re.search(
        r"\$([0-9]{2},[0-9]{3},[0-9]{3}\.[0-9]{2})[\s\S]{0,120}?REMAINING\s+LOAN\s+PROCEEDS\s+TO\s+BE\s+DISBURSED",
        cs0_txt,
        re.I | re.S,
    )
    if m_rem0:
        rem_undrawn0 = float(m_rem0.group(1).replace(",", ""))
    else:
        stip_amts = [
            float(x.replace(",", ""))
            for x in re.findall(
                r"Lender\s+shall\s+advance(?:\s+and\s+retain)?\s+\$([0-9,]+\.[0-9]{2})\s+of\s+[Ll]oan",
                cs0_txt,
                re.I,
            )
        ]
        if len(stip_amts) < 3:
            raise RuntimeError("Failed to parse rem_undrawn0")
        rem_undrawn0 = round(init_comm - sum(stip_amts[:3]), 2)
    disbursed0 = round(init_comm - rem_undrawn0, 2)

    orig_fee0 = float(
        must_match(r"allocate\s+Item\s+A\s*\(\$([0-9,]+\.[0-9]{2})\)", cs0_txt, re.I, label="orig_fee0")
        .group(1)
        .replace(",", "")
    )

    base_rate = float(
        must_match(r"Interest\s+Rate\s+on\s+Loan[^%]{0,160}?\((\d+(?:\.\d+)?)%\)\s*per\s+annum", la_txt, re.I | re.S, label="base_rate").group(1)
    ) / 100.0
    init_conv = parse_text_date_to_iso(
        must_match(r"Beginning\s+on\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})\s*\(the\s*[“\"]?Conversion\s+Date", la_txt, re.I, label="init_conv").group(1)
    )
    init_mat = parse_text_date_to_iso(
        must_match(r"Maturity\s+Date:\s*([A-Za-z]+\s+\d{1,2},\s*\d{4})", la_txt, re.I, label="init_mat").group(1)
    )

    # State 1: First Amendment (Corona Deferral #1)
    m1_txt = extract_pdf_text(DATAROOM / "Lender/Corona/Tapestry - Knoxville - Loan Mod - Corona (2020 04 04) - Fully Executed.pdf")
    s1_date = parse_text_date_to_iso(must_match(r"as\s+of\s+the\s+(\d{1,2}(?:st|nd|rd|th)\s+day\s+of\s+[A-Za-z]+,\s*\d{4})", m1_txt, re.I, label="s1_date").group(1))
    m1_span = must_match(
        r"payment\s+due\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})\s+and\s+continuing\s+through\s*\(and\s+including\)\s*the\s+payment\s+due\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})",
        m1_txt,
        re.I | re.S,
        label="m1_span",
    )
    s1_months = count_inclusive_months(m1_span.group(1), m1_span.group(2))

    # State 2: Second Amendment (misfiled in Lender/Loan Mod/Amendment 1/)
    m2_dir = DATAROOM / "Lender/Loan Mod/Amendment 1"
    m2_txt = extract_pdf_text(m2_dir / "FP - Knoxville - Loan Mod #1 - Loan Agmt (2020 04 09) - Executed.pdf")
    m2_sbt_note_txt = extract_pdf_text(m2_dir / "FP - Knoxville - Loan Mod #1 - Note - SB&T (2020 04 09) - Executed.pdf")
    m2_acb_note_txt = extract_pdf_text(m2_dir / "FP - Knoxville - Loan Mod #1 - Note - ACB (2020 04 09) - Executed.pdf")
    cs2_txt = extract_pdf_text(m2_dir / "FP - Knoxville - Loan Mod #1 - Closing Statement (2020 04 14) - Executed.pdf")
    dot1_txt = extract_pdf_text(m2_dir / "FP - Knoxville - Loan Mod #1 - Deed of Trust (2020 04 14) - Executed.Recorded.PDF")

    s2_date = parse_text_date_to_iso(must_match(r"DATE\s+OF\s+CLOSING:\s*([A-Za-z]+\s+\d{1,2},\s*\d{4})", cs2_txt, re.I, label="s2_date").group(1))
    m_up = must_match(
        r"Maximum\s+Loan\s+Amount\s+are\s+hereby\s+increased\s+by\s+\$([0-9,]+\.[0-9]{2}).*?to\s+\$([0-9,]+\.[0-9]{2})",
        m2_txt,
        re.I | re.S,
        label="s2_upsize",
    )
    upsize_amt = float(m_up.group(1).replace(",", ""))
    mod_comm = float(m_up.group(2).replace(",", ""))

    lead_exec_note2 = float(must_match(r"\$([0-9]{2},[0-9]{3},[0-9]{3}\.[0-9]{2})", m2_sbt_note_txt, label="lead_note2").group(1).replace(",", ""))
    co_exec_note2 = float(must_match(r"\$([0-9]{1,2},[0-9]{3},[0-9]{3}\.[0-9]{2})", m2_acb_note_txt, label="co_note2").group(1).replace(",", ""))
    lead_exact2 = round(mod_comm * lead_share, 2)
    co_exact2 = round(mod_comm * co_share, 2)
    note_shift_abs = round(abs(lead_exec_note2 - lead_exact2), 2)

    req_equity2 = float(
        must_match(r"Equity\s+Requirement\s+is\s+increased\s+by\s+\$[0-9,.]+\s+to\s+\$([0-9,]+\.[0-9]{2})", m2_txt, re.I, label="req_eq2")
        .group(1)
        .replace(",", "")
    )
    gross_reimb2 = float(
        must_match(r"EQUITY\s+OVER\s+FUNDING\s+\$([0-9,]+\.[0-9]{2})", cs2_txt, re.I | re.S, label="gross_reimb2")
        .group(1)
        .replace(",", "")
    )
    mod_fee2 = float(
        must_match(r"allocate\s+Item\s+A\s*\(\$([0-9,]+\.[0-9]{2})\)", cs2_txt, re.I, label="mod_fee2")
        .group(1)
        .replace(",", "")
    )
    ext_conv2 = parse_text_date_to_iso(
        must_match(r"Conversion\s+Date\s+is\s+extended\s+to\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})", m2_txt, re.I, label="ext_conv2").group(1)
    )

    dot1_date = parse_text_date_to_iso(must_match(r"REC'D\s+FOR\s+REC\s+(\d{1,2}/\d{1,2}/\d{4})", dot1_txt, re.I, label="dot1_date").group(1))
    dot1_rec_fee = float(must_match(r"RECORD\s+FEE:\s*\$([0-9,]+\.[0-9]{2})", dot1_txt, re.I, label="dot1_rec_fee").group(1).replace(",", ""))
    m_mtax = must_match(
        r"M\.\s*TAX:\s*\$([0-9,]+\.[0-9]{2})\s+T\.\s*TAX:\s*\$[0-9,.]+[\s\S]{0,160}?\b(\d{13,17})\b",
        dot1_txt,
        re.I,
        label="dot1_mtax_inst",
    )
    dot1_mtax = float(m_mtax.group(1).replace(",", ""))
    dot1_inst = m_mtax.group(2)

    # State 3 & State 4 (strictly OCR EXECUTED scanned Third Amendment; fails loud if OCR unavailable)
    m3_exec_path = DATAROOM / "Lender/Corona/Tapestry - Knoxville - Loan Mod - Corona 2nd Deferral (2020 07 09) Executed.pdf"
    m3_txt = ocr_scanned_pdf(m3_exec_path, max_pages=2)
    m4_txt = extract_pdf_text(DATAROOM / "Lender/Loan Mod/Tapestry - Knoxville - Loan Mod - #4 (2023 01 06) (003).pdf")
    m5_txt = extract_pdf_text(
        DATAROOM / "Lender/Loan Mod/Loan Extension/Final Loan Extension Documents/Cadence - PHG Knoxville -  5th Amendment (Fully Executed) 07.27.2023.pdf"
    )
    cs5_txt = extract_pdf_text(
        DATAROOM / "Lender/Loan Mod/Loan Extension/Final Loan Extension Documents/Cadence - PHG Knoxville  - Modification Closing Statement (Fully Executed) 07.27.2023.pdf"
    )

    # Extract Third Amendment effective date from Fifth Amendment recital ("Third Amendment to Loan Agreement, dated July 9, 2020")
    s3_date = parse_text_date_to_iso(
        must_match(r"Third\s+Amendment\s+to\s+Loan\s+Agreement,\s+dated\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})", m5_txt, re.I | re.S, label="s3_date").group(1)
    )
    m3_span = must_match(
        r"payment\s+due\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})\s+and\s+continuing\s+through\s*\(and\s+including\)\s*the\s+payment\s+due\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})",
        m3_txt,
        re.I | re.S,
        label="m3_span",
    )
    s3_months = count_inclusive_months(m3_span.group(1), m3_span.group(2))

    stale_amends: list[int] = []
    for anum, atxt in [(3, m3_txt), (4, m4_txt), (5, m5_txt)]:
        m_rec = re.search(r"principal\s+face\s+amount\s+of\s+\$([0-9,]+\.[0-9]{2})", atxt, re.I | re.S)
        if m_rec and abs(float(m_rec.group(1).replace(",", "")) - init_comm) < 1.0:
            stale_amends.append(anum)

    # State 5: Fifth Amendment
    s5_date = parse_text_date_to_iso(must_match(r"DATE\s+OF\s+CLOSING:\s*([A-Za-z]+\s+\d{1,2},\s*\d{4})", cs5_txt, re.I, label="s5_date").group(1))
    m_co5 = must_match(r"between\s+Cadence\s+Bank\s+and\s+([A-Za-z]+\s+Bank\s*,?\s*N\.A\.)", cs5_txt, re.I | re.S, label="co5_name")
    co5_raw = " ".join(m_co5.group(1).split())
    co5_name = re.sub(r"\s+N\.A\.$", ", N.A.", co5_raw) if ", N.A." not in co5_raw else co5_raw

    frozen_upb = float(
        must_match(r"Outstanding\s+Loan\s+Amount\s+is\s+\$([0-9,]+\.[0-9]{2})", m5_txt, re.I | re.S, label="frozen_upb")
        .group(1)
        .replace(",", "")
    )
    rate5 = float(must_match(r"\((\d+\.\d+)%\)\s*per\s+annum", m5_txt, re.I, label="rate5").group(1)) / 100.0
    ext_mat5 = parse_text_date_to_iso(
        must_match(r"Maturity\s+Date\s+is\s+extended\s+to\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})", m5_txt, re.I, label="ext_mat5").group(1)
    )
    ext_fee5 = float(
        must_match(r"allocate\s+Item\s+A\s*\(\$([0-9,]+\.[0-9]{2})\)", cs5_txt, re.I, label="ext_fee5")
        .group(1)
        .replace(",", "")
    )
    tot_eq_check5 = float(
        must_match(r"Borrower\s+shall\s+pay\s+Lender\s+\$([0-9,]+\.[0-9]{2})", cs5_txt, re.I, label="tot_eq_check5")
        .group(1)
        .replace(",", "")
    )
    m_prepay = must_match(
        r"between\s+the\s+date\s+of\s+this\s+Amendment\s+and\s+([A-Za-z]+\s+\d{1,2},\s*\d{4}),\s*inclusive.*?\((\d+(?:\.\d+)?)%\)",
        m5_txt,
        re.I | re.S,
        label="prepay5",
    )
    prepay_exp5 = parse_text_date_to_iso(m_prepay.group(1))
    prepay_rate5 = float(m_prepay.group(2)) / 100.0

    # Empirically detect audit_flags (sorted A-Z)
    flags: list[str] = []
    if note_shift_abs > 0.01:
        flags.append("AMENDED_UPSIZE_NOTES_DEVIATE_FROM_ORIGINATING_PRORATA_PRINCIPAL")
    if "SUCCESSOR BY MERGER TO STATE BANK" in m5_txt.upper() and "SOUTHSTATE" in co5_name.upper():
        flags.append("BOTH_SYNDICATE_LENDERS_CHANGED_NAME_OR_ENTITY_BY_FIFTH_AMENDMENT")
    if "RELEASE OF PERSONAL PROPERTY" in m4_txt.upper() and "FLOOD" in m4_txt.upper():
        flags.append("FOURTH_AMENDMENT_RELEASES_NON_NFIP_PERSONAL_PROPERTY_COLLATERAL")
    if "Georgia Records" in dot1_txt and ".00.00" in dot1_txt:
        flags.append("RECORDED_DOT_MOD_1_CITES_WRONG_STATE_AND_DUPLICATE_CENTS_TYPO")
    if len(stale_amends) >= 2:
        flags.append("STALE_INITIAL_LOAN_COMMITMENT_RECITED_POST_UPSIZE")
    if m2_dir.name == "Amendment 1" and "SECOND AMENDMENT" in m2_txt.upper():
        flags.append("UPSIZE_AMENDMENT_FOLDER_LABEL_MISMATCHES_LEGAL_ORDINAL")
    flags.sort()

    write_syndicate_xlsx(
        OUT_XLSX,
        {"comm": init_comm, "lead_note": sbt_note0, "co_note": acb_note0, "fee": orig_fee0, "rate": base_rate},
        {"comm": mod_comm, "lead_exec_note": lead_exec_note2, "co_exec_note": co_exec_note2, "fee": mod_fee2, "rate": base_rate},
        {"upb": frozen_upb, "fee": ext_fee5, "rate": rate5},
    )

    payload = {
        "state_0_origination": {
            "closing_date": s0_date,
            "initial_commitment_usd": init_comm,
            "lead_lender_note_usd": sbt_note0,
            "co_lender_note_usd": acb_note0,
            "total_disbursed_at_closing_usd": disbursed0,
            "remaining_undrawn_proceeds_usd": rem_undrawn0,
            "shared_origination_fee_total_usd": orig_fee0,
            "lead_lender_origination_fee_usd": round(orig_fee0 * lead_share, 2),
            "co_lender_origination_fee_usd": round(orig_fee0 * co_share, 2),
            "initial_conversion_date": init_conv,
            "initial_maturity_date": init_mat,
        },
        "state_1_first_amendment": {
            "effective_date": s1_date,
            "deferred_payment_months_count": s1_months,
        },
        "state_2_second_amendment": {
            "closing_date": s2_date,
            "loan_upsize_amount_usd": upsize_amt,
            "modified_commitment_usd": mod_comm,
            "lead_lender_exact_prorata_note_usd": lead_exact2,
            "co_lender_exact_prorata_note_usd": co_exact2,
            "lead_lender_executed_note_face_usd": lead_exec_note2,
            "co_lender_executed_note_face_usd": co_exec_note2,
            "executed_note_rounding_shift_abs_usd": note_shift_abs,
            "required_borrower_project_equity_usd": req_equity2,
            "gross_equity_overfunding_reimbursement_usd": gross_reimb2,
            "shared_modification_fee_total_usd": mod_fee2,
            "lead_lender_modification_fee_usd": round(mod_fee2 * lead_share, 2),
            "co_lender_modification_fee_usd": round(mod_fee2 * co_share, 2),
            "extended_conversion_date": ext_conv2,
            "recorded_dot_mod_date": dot1_date,
            "recorded_dot_mod_instrument_number": dot1_inst,
            "recorded_dot_mod_tn_mortgage_tax_usd": dot1_mtax,
            "recorded_dot_mod_recording_fee_usd": dot1_rec_fee,
        },
        "state_3_and_4_interim_amendments": {
            "third_amendment_effective_date": s3_date,
            "third_amendment_deferred_months_count": s3_months,
            "amendment_numbers_with_stale_initial_commitment_recital": stale_amends,
        },
        "state_5_fifth_amendment": {
            "closing_date": s5_date,
            "co_lender_successor_legal_name": co5_name,
            "frozen_upb_total_usd": frozen_upb,
            "lead_lender_allocated_upb_usd": round(frozen_upb * lead_share, 2),
            "co_lender_allocated_upb_usd": round(frozen_upb * co_share, 2),
            "modified_interest_rate_decimal": rate5,
            "extended_maturity_date": ext_mat5,
            "shared_extension_fee_total_usd": ext_fee5,
            "lead_lender_extension_fee_usd": round(ext_fee5 * lead_share, 2),
            "co_lender_extension_fee_usd": round(ext_fee5 * co_share, 2),
            "total_closing_equity_disbursement_usd": tot_eq_check5,
            "reset_prepayment_penalty_rate_decimal": prepay_rate5,
            "reset_prepayment_penalty_expiration_date": prepay_exp5,
        },
        "audit_flags": flags,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
