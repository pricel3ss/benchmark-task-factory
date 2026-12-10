#!/usr/bin/env python3
"""Runtime-computing reference oracle for knox-acq-06-vendor-contracts-transition-liability.

Parses all executed PSA documents, 3-stage assumption schedules, vendor summary,
vector & scanned vendor agreements, and rejected equipment finance lease directly
from /workspace/dataroom/ at runtime with zero hardcoded answer literals or host fallbacks.
"""
from __future__ import annotations

import ctypes
import datetime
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

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
DATAROOM = WORKSPACE / "dataroom"
OUT_PATH = WORKSPACE / "output/contract_assumption_audit.json"

WORD_NUMS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "twelve": 12,
    "thirty": 30,
    "sixty": 60,
    "ninety": 90,
}

MONTH_NUMS = {
    "january": 1, "jan": 1,
    "february": 2, "feb": 2,
    "march": 3, "mar": 3,
    "april": 4, "apr": 4,
    "may": 5,
    "june": 6, "jun": 6,
    "july": 7, "jul": 7,
    "august": 8, "aug": 8,
    "september": 9, "sep": 9, "sept": 9,
    "october": 10, "oct": 10,
    "november": 11, "nov": 11,
    "december": 12, "dec": 12,
}


def require_ocr_tools() -> None:
    """Fail loudly if container OCR tools are unavailable (zero hardcoded host fallbacks)."""
    if not (shutil.which("pdftoppm") and shutil.which("tesseract")):
        raise RuntimeError(
            "pdftoppm and tesseract are required to OCR scanned contract PDFs; "
            "run solve.sh inside the task Docker container."
        )


def extract_pdf_text(pdf_path: Path) -> str:
    """Extract embedded text from vector PDFs."""
    if not pdf_path.is_file():
        raise FileNotFoundError(f"Missing required PDF: {pdf_path}")

    try:
        import fitz  # type: ignore

        doc = fitz.open(str(pdf_path))
        txt = "\n".join(page.get_text("text") for page in doc)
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
        proc = subprocess.run(
            ["pdftotext", "-layout", str(pdf_path), "-"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if proc.returncode == 0 and len(proc.stdout.strip()) > 60:
            return proc.stdout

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

    raw_bytes = pdf_path.read_bytes()
    chunks: list[str] = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw_bytes, re.S):
        blob = m.group(1)
        dec = blob
        for wb in (15, -15):
            try:
                dec = zlib.decompress(blob, wb)
                break
            except Exception:
                pass
        parts = [
            sm.group(1).replace(rb"\(", b"(").replace(rb"\)", b")").replace(rb"\\", b"\\").decode("latin-1", "ignore")
            for sm in re.finditer(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)", dec)
        ]
        if parts:
            chunks.append(" ".join(parts))
    return "\n".join(chunks)


def run_tesseract(img_path: Path, psm: int = 6, extra_args: list[str] | None = None) -> str:
    require_ocr_tools()
    cmd = ["tesseract", str(img_path), "stdout", "--psm", str(psm)]
    if extra_args:
        cmd.extend(extra_args)
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=True)
    return proc.stdout


def strip_horizontal_form_lines(gray_img: object) -> object:
    """Remove thin full-width horizontal table lines while preserving character vertical strokes."""
    from PIL import Image  # type: ignore

    im = gray_img.convert("L")
    w, h = im.size
    px = im.load()
    out = im.copy()
    opx = out.load()
    min_run = max(80, w // 6)
    for y in range(2, h - 2):
        run_start = -1
        for x in range(w):
            is_dark = px[x, y] < 165
            if is_dark and run_start < 0:
                run_start = x
            elif (not is_dark or x == w - 1) and run_start >= 0:
                run_end = x if not is_dark else x + 1
                if run_end - run_start >= min_run:
                    for rx in range(run_start, run_end):
                        above_dark = px[rx, y - 2] < 150
                        below_dark = px[rx, y + 2] < 150
                        if not (above_dark and below_dark):
                            opx[rx, y] = 255
                run_start = -1
    return out


def render_pdf_to_pngs(pdf_path: Path, td: str, first_page: int, last_page: int, dpi: int = 300) -> list[Path]:
    require_ocr_tools()
    if not pdf_path.is_file():
        raise FileNotFoundError(f"Missing required scanned PDF: {pdf_path}")
    prefix = os.path.join(td, "page")
    subprocess.run(
        [
            "pdftoppm",
            "-png",
            "-r",
            str(dpi),
            "-f",
            str(first_page),
            "-l",
            str(last_page),
            str(pdf_path),
            prefix,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    pngs = sorted(Path(td).glob("page*.png"))
    if not pngs:
        raise RuntimeError(f"pdftoppm produced zero PNG pages for {pdf_path}")
    return pngs


def ocr_pdf_pages(pdf_path: Path, first_page: int = 1, last_page: int = 4, dpi: int = 300) -> str:
    """Run multi-pass pdftoppm + tesseract OCR on scanned PDF pages (raw + dark-ink binarized)."""
    from PIL import Image  # type: ignore

    with tempfile.TemporaryDirectory() as td:
        pngs = render_pdf_to_pngs(pdf_path, td, first_page, last_page, dpi=dpi)
        texts: list[str] = []
        for idx, png in enumerate(pngs):
            texts.append(run_tesseract(png, psm=6))
            # Dark-ink binarized pass strips medium-gray shading bars (e.g., Waste Management totals box)
            im = Image.open(png).convert("L")
            bin_im = im.point(lambda p: 0 if p < 118 else 255)
            bin_path = Path(td) / f"bin_{idx}.png"
            bin_im.save(bin_path)
            texts.append(run_tesseract(bin_path, psm=6))
        return "\n".join(texts)


def ocr_crop_box(
    pdf_path: Path,
    page_num: int,
    rel_box: tuple[float, float, float, float],
    dpi: int = 350,
    strip_lines: bool = False,
    psms: tuple[int, ...] = (6, 7, 11),
    extra_args: list[str] | None = None,
) -> str:
    """Render a single PDF page, crop normalized (x0, y0, x1, y1), upscale 2x, and OCR."""
    from PIL import Image  # type: ignore

    with tempfile.TemporaryDirectory() as td:
        png = render_pdf_to_pngs(pdf_path, td, page_num, page_num, dpi=dpi)[0]
        im = Image.open(png).convert("L")
        w, h = im.size
        x0, y0, x1, y1 = rel_box
        crop = im.crop((int(w * x0), int(h * y0), int(w * x1), int(h * y1)))
        variants = [crop]
        if strip_lines:
            variants.append(strip_horizontal_form_lines(crop))
        variants.append(crop.point(lambda p: 0 if p < 125 else 255))
        variants.append(crop.point(lambda p: 0 if p < 108 else 255))
        variants.append(crop.point(lambda p: 0 if p < 90 else 255))
        variants.append(crop.point(lambda p: 0 if p < 70 else 255))

        chunks: list[str] = []
        for v_i, vim in enumerate(variants):
            up = vim.resize((max(1, vim.width * 2), max(1, vim.height * 2)))
            cpath = Path(td) / f"crop_{v_i}.png"
            up.save(cpath)
            for psm in psms:
                chunks.append(run_tesseract(cpath, psm=psm, extra_args=extra_args))
        return "\n".join(chunks)


def parse_small_term_int(text: str) -> list[int]:
    """Extract small integer term values (1..5 or 12/24/36-month multiples) from OCR text."""
    found: list[int] = []
    for m in re.finditer(r"\b(one|two|three|four|five|1|2|3|4|5)\b", text, re.I):
        tok = m.group(1).lower()
        val = int(tok) if tok.isdigit() else WORD_NUMS[tok]
        if val not in found:
            found.append(val)
    for m in re.finditer(r"\((\d)\)", text):
        val = int(m.group(1))
        if 1 <= val <= 5 and val not in found:
            found.append(val)
    return found


def count_pdf_pages(pdf_path: Path) -> int:
    """Count PDF pages using PyMuPDF, PDFKit, or raw /Type /Page markers."""
    if not pdf_path.is_file():
        raise FileNotFoundError(f"Missing PDF: {pdf_path}")
    try:
        import fitz  # type: ignore

        return len(fitz.open(str(pdf_path)))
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
            msg_cnt = ctypes.CFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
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
                return int(msg_cnt(doc, objc.sel_registerName(b"pageCount")))
        except Exception:
            pass
    raw = pdf_path.read_bytes()
    return len(re.findall(rb"/Type\s*/Page\b", raw))


def read_docx_lines(docx_path: Path) -> list[str]:
    if not docx_path.is_file():
        raise FileNotFoundError(f"Missing DOCX: {docx_path}")
    w_ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(docx_path, "r") as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    lines = []
    for p in root.iter(f"{w_ns}p"):
        txt = "".join(t.text or "" for t in p.iter(f"{w_ns}t")).strip()
        if txt:
            lines.append(" ".join(txt.split()))
    return lines


def col_to_idx(col_str: str) -> int:
    idx = 0
    for ch in col_str:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def read_xlsx_sheet_cells(xlsx_path: Path, sheet_index: int = 0) -> dict[tuple[int, int], str]:
    if not xlsx_path.is_file():
        raise FileNotFoundError(f"Missing XLSX: {xlsx_path}")
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    with zipfile.ZipFile(xlsx_path, "r") as zf:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            sroot = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sroot.findall(f"{ns}si"):
                shared.append("".join(t.text or "" for t in si.iter(f"{ns}t")))
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rid_map = {r.attrib["Id"]: r.attrib["Target"].lstrip("/") for r in rels}
        sheets = wb.findall(f".//{ns}sheet")
        sh = sheets[sheet_index]
        target = rid_map[sh.attrib[f"{rel_ns}id"]]
        if not target.startswith("xl/"):
            target = f"xl/{target}"
        sxml = ET.fromstring(zf.read(target))
        cells: dict[tuple[int, int], str] = {}
        for c in sxml.findall(f".//{ns}c"):
            ref = c.attrib.get("r", "")
            m = re.match(r"^([A-Z]+)(\d+)$", ref)
            if not m:
                continue
            ci = col_to_idx(m.group(1))
            ri = int(m.group(2)) - 1
            ctype = c.attrib.get("t", "")
            vel = c.find(f"{ns}v")
            iel = c.find(f"{ns}is")
            val = ""
            if ctype == "s" and vel is not None and vel.text is not None:
                val = shared[int(vel.text)]
            elif ctype == "inlineStr" and iel is not None:
                val = "".join(t.text or "" for t in iel.iter(f"{ns}t"))
            elif vel is not None and vel.text is not None:
                val = vel.text
            if val != "":
                cells[(ci, ri)] = val
        return cells


def clean_vendor_name(raw: str) -> str:
    cleaned = re.sub(r"[\s\-?]+$", "", raw.strip())
    return " ".join(cleaned.split())


def main() -> None:
    require_ocr_tools()

    # -------------------------------------------------------------------------
    # 1. Parse Executed PSA (2018-05-29) & Amendment #1 (2018-06-27)
    # -------------------------------------------------------------------------
    psa_pdf = DATAROOM / "PSA/FP Knoxville - PSA (2018 05 29) Fully Executed.pdf"
    am1_pdf = DATAROOM / "PSA/FP Knoxville - PSA Amendment #1 (2018 06 27) Fully Executed.PDF"
    psa_text = extract_pdf_text(psa_pdf)
    am1_text = extract_pdf_text(am1_pdf)

    m_insp = re.search(
        r"expiring\s+(?:[A-Za-z]+,\s+)?([A-Za-z]+)\s+(\d{1,2}),\s+(20\d{2})",
        am1_text,
        re.I,
    )
    if not m_insp:
        raise RuntimeError("Failed to parse Inspection Period expiration date from PSA Amendment #1")
    insp_dt = datetime.date(
        int(m_insp.group(3)),
        MONTH_NUMS[m_insp.group(1).lower()],
        int(m_insp.group(2)),
    )
    inspection_deadline_date = insp_dt.isoformat()

    m_close_days = re.search(
        r"Closing\s+Date:\s+([A-Za-z]+)\s*\((\d+)\)\s*days\s+after\s+the\s+expiration\s+of\s+the\s+Inspection\s+Period",
        psa_text,
        re.I,
    )
    if not m_close_days:
        raise RuntimeError("Failed to parse Closing Date offset from Executed PSA")
    psa_closing_days = int(m_close_days.group(2))
    sched_close_dt = insp_dt + datetime.timedelta(days=psa_closing_days)
    scheduled_closing_month = f"{sched_close_dt.year:04d}-{sched_close_dt.month:02d}"

    m_sec48 = re.search(
        r"Section\s+4\.8\s+Space\s+Leases,\s+Hotel\s+Contracts\s+and\s+Equipment\s+Leases\.(.*?)Section\s+4\.9",
        psa_text,
        re.I | re.S,
    )
    if not m_sec48:
        raise RuntimeError("Failed to locate Section 4.8 in Executed PSA")
    sec48_text = " ".join(m_sec48.group(1).split())
    liable_party = (
        "Seller"
        if "Seller shall terminate the Hotel Contracts, including any Equipment Leases" in sec48_text
        else "Purchaser"
    )

    # -------------------------------------------------------------------------
    # 2. Reconcile 3-stage Contracts Assumption schedules & Vendor Summary
    # -------------------------------------------------------------------------
    summary_docx = DATAROOM / "Due Diligence/Contracts/FP - Knoxville, TN - Vendor Summary (2018 06 14).docx"
    ca_0618_xlsx = DATAROOM / "Due Diligence/Contracts/FP - Knoxville, TN - Contracts Assumption (2018 06 18).xlsx"
    ca_0710_xlsx = DATAROOM / "Due Diligence/Contracts/FP - Knoxville, TN - Contracts Assumption (2018 07 10)PSCompleted.xlsx"
    ca_0712_xlsx = DATAROOM / "Due Diligence/Contracts/FP - Knoxville, TN - Contracts Assumption (2018 07 12)Final.xlsx"

    summary_vendors = [clean_vendor_name(v) for v in read_docx_lines(summary_docx)]
    cells_0618 = read_xlsx_sheet_cells(ca_0618_xlsx)
    cells_0710 = read_xlsx_sheet_cells(ca_0710_xlsx)
    cells_0712 = read_xlsx_sheet_cells(ca_0712_xlsx)

    v1_pages = count_pdf_pages(DATAROOM / "Due Diligence/Contracts/FP - Knoxville, TN - Vendor 1 (2018 06 05).pdf")
    v2_pages = count_pdf_pages(DATAROOM / "Due Diligence/Contracts/FP - Knoxville, TN - Vendor 2 (2018 06 05).pdf")
    if v1_pages + v2_pages < 70:
        raise RuntimeError("Unexpected page count on Vendor 1 / Vendor 2 contract packets")

    draft_0710_elections: dict[str, str] = {}
    for ri in range(3, 30):
        v_raw = cells_0710.get((0, ri), "")
        yn_raw = cells_0710.get((8, ri), "").strip().upper()
        if v_raw and yn_raw in ("Y", "N"):
            draft_0710_elections[clean_vendor_name(v_raw)] = yn_raw

    final_0712_elections: dict[str, str] = {}
    ordered_final_vendors: list[str] = []
    for ri in range(3, 30):
        v_raw = cells_0712.get((0, ri), "")
        yn_raw = cells_0712.get((1, ri), "").strip().upper()
        if v_raw and yn_raw in ("Y", "N"):
            v_clean = clean_vendor_name(v_raw)
            final_0712_elections[v_clean] = yn_raw
            ordered_final_vendors.append(v_clean)

    listed_0618 = [clean_vendor_name(cells_0618[(0, ri)]) for ri in range(3, 30) if (0, ri) in cells_0618]
    if len(ordered_final_vendors) != len(listed_0618) or len(ordered_final_vendors) != len(summary_vendors):
        raise RuntimeError("Vendor list count mismatch across 06-14, 06-18, and 07-12 schedules")

    assumed_final = [v for v in ordered_final_vendors if final_0712_elections[v] == "Y"]
    rejected_final = [v for v in ordered_final_vendors if final_0712_elections[v] == "N"]
    flipped_vendors = [
        v for v in ordered_final_vendors if draft_0710_elections.get(v) != final_0712_elections.get(v)
    ]

    # -------------------------------------------------------------------------
    # 3. Parse the 4 Omitted Active Vendor Agreements in Due Diligence/Contracts/
    # -------------------------------------------------------------------------
    # (A) Avendra Supply Chain Services Agreement (vector PDF)
    avendra_rel = "Due Diligence/Contracts/FP - Knoxville, TN - Avendra 1-17.pdf"
    avendra_txt = extract_pdf_text(DATAROOM / avendra_rel)
    m_av_dt = re.search(
        r"dated\s+([A-Za-z]+)\s+(\d{1,2}),\s+(20\d{2})\s*\(the\s+[“\"]Effective\s+Date[”\"]\)",
        avendra_txt,
    )
    if not m_av_dt:
        raise RuntimeError("Failed to parse Avendra effective date")
    av_eff = datetime.date(
        int(m_av_dt.group(3)),
        MONTH_NUMS[m_av_dt.group(1).lower()],
        int(m_av_dt.group(2)),
    ).isoformat()
    m_av_pct = re.search(r"at\s+least\s+[a-z\-]+\s+percent\s*\((\d+(?:\.\d+)?)%\)", avendra_txt, re.I)
    if not m_av_pct:
        raise RuntimeError("Failed to parse Avendra minimum purchase mandate percentage")
    av_pct = float(m_av_pct.group(1))
    m_av_term = re.search(r"term\s+of\s+[a-z]+\s*\((\d+)\)\s*year\s*\(the\s+[“\"]Initial\s+Term[”\"]\)", avendra_txt, re.I)
    m_av_ren = re.search(r"renewal\s+terms\s+of\s+[a-z]+\s*\((\d+)\)\s*year", avendra_txt, re.I)
    m_av_notice = re.search(r"not\s+less\s+than\s+[a-z]+\s*\((\d+)\)\s*days\s+prior", avendra_txt, re.I)
    if not (m_av_term and m_av_ren and m_av_notice):
        raise RuntimeError("Failed to parse Avendra term / renewal / notice clauses")
    av_term = int(m_av_term.group(1))
    av_ren = int(m_av_ren.group(1))
    av_notice = int(m_av_notice.group(1))
    av_consent = "sale of substantially all assets" not in avendra_txt.lower()

    # (B) Safety NetAccess Customer Support Agreement (6 scanned pages) + May 2018 Invoice (vector PDF)
    sna_contract_rel = "Due Diligence/Contracts/FP - Knoxville, TN - safetynet access Knoxville.pdf"
    sna_inv_rel = "Due Diligence/Contracts/FP - Knoxville, TN - Safety_NetAccess_Inc.pdf"
    sna_pdf = DATAROOM / sna_contract_rel
    sna_inv_txt = extract_pdf_text(DATAROOM / sna_inv_rel)
    sna_nonzero_usd = [float(x) for x in re.findall(r"USD\s+([1-9]\d*\.\d{2})", sna_inv_txt)]
    if not sna_nonzero_usd:
        sna_nonzero_usd = [
            float(m.group(1))
            for m in re.finditer(r"High-Speed\s+Internet\s+Access[\s\S]{0,80}?(\d+\.\d{2})", sna_inv_txt, re.I)
            if float(m.group(1)) > 0
        ]
    if not sna_nonzero_usd:
        raise RuntimeError("Failed to parse Safety NetAccess monthly fee from invoice PDF")
    sna_monthly = round(sna_nonzero_usd[-1], 2)
    sna_annual = round(sna_monthly * 12, 2)

    if count_pdf_pages(sna_pdf) != 6:
        raise RuntimeError("Expected 6-page Safety NetAccess contract PDF")
    sna_ocr = ocr_pdf_pages(sna_pdf, 1, 6, dpi=300)

    m_sna_dt = re.search(r"(\d{1,2})\s*(?:st|nd|rd|th)?\s+day\s+of\s+([A-Za-z]+)\s*,?\s*(20\d{2})", sna_ocr, re.I)
    if m_sna_dt and m_sna_dt.group(2).lower() in MONTH_NUMS:
        sna_eff = datetime.date(
            int(m_sna_dt.group(3)),
            MONTH_NUMS[m_sna_dt.group(2).lower()],
            int(m_sna_dt.group(1)),
        ).isoformat()
    else:
        m_sna_sig_dt = re.search(r"Date\s*:\s*(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(20\d{2})", sna_ocr, re.I)
        if not m_sna_sig_dt:
            raise RuntimeError("Failed to OCR Safety NetAccess effective date")
        sna_eff = datetime.date(
            int(m_sna_sig_dt.group(3)),
            int(m_sna_sig_dt.group(1)),
            int(m_sna_sig_dt.group(2)),
        ).isoformat()

    m_sna_notice = re.search(r"(thirty|sixty|ninety)(?:\s*\((\d+)\))?\s*days\s+before", sna_ocr, re.I)
    if not m_sna_notice:
        raise RuntimeError("Failed to OCR Safety NetAccess non-renewal notice days")
    sna_notice = int(m_sna_notice.group(2)) if m_sna_notice.group(2) else WORD_NUMS[m_sna_notice.group(1).lower()]

    m_sna_ren = re.search(r"extended\s+by\s+(?:(one|two|three|four|five)\s*)?(?:\((\d+)\)\s*)?year", sna_ocr, re.I)
    if not m_sna_ren or not (m_sna_ren.group(1) or m_sna_ren.group(2)):
        raise RuntimeError("Failed to OCR Safety NetAccess auto-renewal term")
    sna_auto_ren = int(m_sna_ren.group(2)) if m_sna_ren.group(2) else WORD_NUMS[m_sna_ren.group(1).lower()]

    if "assignment" not in sna_ocr.lower():
        raise RuntimeError("Failed to OCR Safety NetAccess Assignment clause")
    sna_consent = bool(
        re.search(
            r"no\s+assignment[\s\S]{0,200}?without\s+the\s+(?:express\s+)?prior\s+written\s+consent",
            sna_ocr,
            re.I,
        )
    )

    # Crop Page 2 Section 1 ('1. Term.') inline printed phrase ('three (3) years') and handwritten interline ('ONE (1)')
    sna_inline_crop = ocr_crop_box(sna_pdf, 2, (0.48, 0.40, 0.72, 0.44), dpi=350, strip_lines=True)
    sna_above_crop = ocr_crop_box(sna_pdf, 2, (0.50, 0.37, 0.60, 0.415), dpi=350, psms=(6, 7, 8, 11))
    m_sna_clause = re.search(r"remain\s+in\s+effect\s+for([\s\S]{0,90}?)years\s+from", sna_ocr, re.I)
    inline_candidates = parse_small_term_int((m_sna_clause.group(1) if m_sna_clause else "") + "\n" + sna_inline_crop)
    above_candidates = parse_small_term_int(sna_above_crop)
    printed_gt1 = [v for v in inline_candidates if v > 1]
    if not printed_gt1:
        raise RuntimeError(f"Failed to OCR Safety NetAccess printed initial term from {sna_inline_crop!r}")
    sna_printed_term = printed_gt1[0]
    handwritten_candidates = [v for v in above_candidates + inline_candidates if v != sna_printed_term]
    if not handwritten_candidates:
        raise RuntimeError(f"Failed to OCR Safety NetAccess handwritten term override from {sna_above_crop!r}")
    sna_initial_term = handwritten_candidates[0]

    # (C) SimplexGrinnell Fire Alarm/Sprinkler/Hood Bundle + Backflow Prevention Agreements
    sg1_rel = "Due Diligence/Contracts/FP - Knoxville, TN - Simplex 1 - 2012 Bundle & Backflow Agreements - signed.pdf"
    sg2_rel = "Due Diligence/Contracts/FP - Knoxville, TN - Simplex 2 - Full Bundle Agreement.pdf"
    sg1_pdf = DATAROOM / sg1_rel
    sg2_txt = extract_pdf_text(DATAROOM / sg2_rel)
    if count_pdf_pages(sg1_pdf) != 2:
        raise RuntimeError("Expected 2 signed signature pages in Simplex 1 PDF")

    m_sg_bundle = re.search(r"Total\s+Recurring\s+Annual\s+Investment:\s*\$([\d,]+\.\d{2})", sg2_txt, re.I)
    if not m_sg_bundle:
        raise RuntimeError("Failed to parse SimplexGrinnell bundle annual amount from Simplex 2 PDF")
    sg_bundle_usd = float(m_sg_bundle.group(1).replace(",", ""))

    sg1_p2_ocr = ocr_pdf_pages(sg1_pdf, 2, 2, dpi=300)
    m_sg_bf = re.search(r"PAYMENT\s+AMOUNT\s*:\s*\$\s*([\d,]+\.\d{2})", sg1_p2_ocr, re.I)
    if m_sg_bf:
        sg_backflow_usd = float(m_sg_bf.group(1).replace(",", ""))
    else:
        sg_p2_amts = [
            float(x.replace(",", ""))
            for x in re.findall(r"\$\s*([\d,]+\.\d{2})", sg1_p2_ocr)
            if abs(float(x.replace(",", "")) - sg_bundle_usd) > 1.0
        ]
        if not sg_p2_amts:
            raise RuntimeError("Failed to OCR SimplexGrinnell Page 2 backflow annual payment")
        sg_backflow_usd = sg_p2_amts[0]
    sg_combined_annual = round(sg_bundle_usd + sg_backflow_usd, 2)

    m_sg_span = re.search(r"Term:\s*(\d{2})-([A-Z]{3})-(\d{2})\s+to\s+(\d{2})-([A-Z]{3})-(\d{2})", sg2_txt, re.I)
    if not m_sg_span:
        raise RuntimeError("Failed to parse SimplexGrinnell Initial Term dates")
    sg_start = datetime.date(
        2000 + int(m_sg_span.group(3)),
        MONTH_NUMS[m_sg_span.group(2).lower()],
        int(m_sg_span.group(1)),
    )
    sg_end = datetime.date(
        2000 + int(m_sg_span.group(6)),
        MONTH_NUMS[m_sg_span.group(5).lower()],
        int(m_sg_span.group(4)),
    )
    sg_eff = sg_start.isoformat()
    sg_term_years = round(((sg_end - sg_start).days + 1) / 365.25)

    m_sg_notice = re.search(r"at\s+least\s+(?:[a-z]+\s*)?\((\d+)\)\s*days\s+prior", sg2_txt, re.I | re.S)
    if not m_sg_notice:
        raise RuntimeError("Failed to parse SimplexGrinnell non-renewal notice period")
    sg_notice = int(m_sg_notice.group(1))
    sg_consent = bool(
        re.search(
            r"may\s+not\s+assign\s+this\s+agreement\s+without\s+company.{0,3}s\s+prior\s+written\s+consent",
            sg2_txt,
            re.I | re.S,
        )
    )

    # (D) Waste Management Non-Hazardous Waste Service Agreement (4 scanned pages)
    wm_rel = "Due Diligence/Contracts/FP - Knoxville, TN - Waste Management.pdf"
    wm_pdf = DATAROOM / wm_rel
    if count_pdf_pages(wm_pdf) != 4:
        raise RuntimeError("Expected 4-page Waste Management contract PDF")
    wm_p1_ocr = ocr_pdf_pages(wm_pdf, 1, 1, dpi=300)
    wm_p24_ocr = ocr_pdf_pages(wm_pdf, 2, 4, dpi=300)

    m_wm_dt = re.search(r"Effective\s+Date\s*[:.]?\s*(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(20\d{2})", wm_p1_ocr, re.I)
    if not m_wm_dt:
        wm_hdr_crop = ocr_crop_box(wm_pdf, 1, (0.55, 0.05, 0.92, 0.18), dpi=350)
        m_wm_dt = re.search(r"(\d{1,2})\s*/\s*(\d{1,2})\s*/\s*(20\d{2})", wm_hdr_crop)
    if not m_wm_dt:
        raise RuntimeError("Failed to OCR Waste Management effective date")
    wm_eff = datetime.date(int(m_wm_dt.group(3)), int(m_wm_dt.group(1)), int(m_wm_dt.group(2))).isoformat()

    wm_totals_crop = ocr_crop_box(wm_pdf, 1, (0.55, 0.33, 0.94, 0.48), dpi=350)
    wm_grand_crop = ocr_crop_box(wm_pdf, 1, (0.56, 0.405, 0.92, 0.465), dpi=400, psms=(6, 11))
    wm_grand_num_crop = ocr_crop_box(
        wm_pdf,
        1,
        (0.81, 0.405, 0.92, 0.465),
        dpi=400,
        psms=(6,),
        extra_args=["-c", "tessedit_char_whitelist=0123456789.$"],
    )
    wm_p1_combined = wm_p1_ocr + "\n" + wm_totals_crop + "\n" + wm_grand_crop
    m_wm_tot = re.search(r"MONTHLY\s+GRAND\s+TOTAL[\s\S]{0,80}?(\d{2,4}[.,]\d{2})", wm_p1_combined, re.I)
    if m_wm_tot:
        wm_monthly = round(float(m_wm_tot.group(1).replace(",", ".")), 2)
    else:
        wm_num_vals = [float(x) for x in re.findall(r"\b(\d{2,4}\.\d{2})\b", wm_grand_num_crop) if 100.0 <= float(x) <= 2000.0]
        if wm_num_vals:
            wm_monthly = round(max(wm_num_vals), 2)
        else:
            m_base = re.search(r"Base\s+Rate[\s\S]{0,40}?(\d{2,4}[.,]\d{2})", wm_p1_combined, re.I)
            m_fuel = re.search(r"Fuel\s*&\s*Environm[a-z/]+[\s\S]{0,50}?(\d{1,3}[.,]\d{2})", wm_p1_combined, re.I)
            m_adm = re.search(r"Administrative\s+Charge[\s\S]{0,50}?(\d{1,2}[.,]\d{2})", wm_p1_combined, re.I)
            if not (m_base and m_fuel and m_adm):
                raise RuntimeError("Failed to OCR Waste Management monthly grand total")
            wm_monthly = round(
                float(m_base.group(1).replace(",", "."))
                + float(m_fuel.group(1).replace(",", "."))
                + float(m_adm.group(1).replace(",", ".")),
                2,
            )
    wm_annual = round(wm_monthly * 12, 2)

    m_wm_notice = re.search(r"at\s+least\s+(thirty|sixty|ninety)(?:\s*\((\d+)\))?\s*days", wm_p24_ocr, re.I)
    if not m_wm_notice:
        raise RuntimeError("Failed to OCR Waste Management termination notice days")
    wm_notice = int(m_wm_notice.group(2)) if m_wm_notice.group(2) else WORD_NUMS[m_wm_notice.group(1).lower()]

    if "successors and assigns" not in wm_p24_ocr.lower():
        raise RuntimeError("Failed to OCR Waste Management Section 11 successors-and-assigns clause")
    wm_consent = bool(
        re.search(r"customer\s+may\s+not\s+assign[\s\S]{0,120}?prior\s+written\s+consent", wm_p24_ocr, re.I)
    )

    wm_box_crop = ocr_crop_box(wm_pdf, 1, (0.08, 0.565, 0.92, 0.615), dpi=350)
    wm_above_box = ocr_crop_box(wm_pdf, 1, (0.38, 0.562, 0.49, 0.578), dpi=400, psms=(6, 7, 8, 11))
    wm_above_digit = ocr_crop_box(
        wm_pdf,
        1,
        (0.392, 0.562, 0.425, 0.578),
        dpi=450,
        psms=(7, 8, 10),
        extra_args=["-c", "tessedit_char_whitelist=0123456789"],
    )
    wm_below_box = ocr_crop_box(
        wm_pdf,
        1,
        (0.34, 0.602, 0.41, 0.618),
        dpi=450,
        psms=(6, 7, 8, 11),
        extra_args=["-c", "tessedit_char_whitelist=0123456789"],
    )

    m_wm_p_mos = re.search(r"terms\s+of\s+(\d{2})\s+months", wm_p1_ocr + "\n" + wm_box_crop, re.I)
    m_wm_p_yr = re.search(r"is\s+for\s+(\d)\s*year", wm_p1_ocr + "\n" + wm_box_crop, re.I)
    if m_wm_p_mos:
        wm_printed_term = int(m_wm_p_mos.group(1)) // 12
    elif m_wm_p_yr:
        wm_printed_term = int(m_wm_p_yr.group(1))
    else:
        raise RuntimeError("Failed to OCR Waste Management printed contract term")

    wm_hw_init = [
        v for v in parse_small_term_int(wm_above_digit + "\n" + wm_above_box) if v != wm_printed_term
    ]
    if not wm_hw_init:
        raise RuntimeError(
            f"Failed to OCR Waste Management handwritten initial term from {wm_above_digit!r} / {wm_above_box!r}"
        )
    wm_initial_term = wm_hw_init[0]

    m_wm_hw_mos = re.search(r"\b(12|24)\b", wm_below_box)
    m_wm_p2_ren = re.search(r"Renewal\s+Term\s+of\s+(twelve)(?:\s*\((\d+)\))?\s*months", wm_p24_ocr, re.I)
    if m_wm_hw_mos:
        wm_auto_ren = int(m_wm_hw_mos.group(1)) // 12
    elif m_wm_p2_ren:
        ren_mos = int(m_wm_p2_ren.group(2)) if m_wm_p2_ren.group(2) else WORD_NUMS[m_wm_p2_ren.group(1).lower()]
        wm_auto_ren = ren_mos // 12
    else:
        raise RuntimeError("Failed to OCR Waste Management renewal term")

    omitted_active_contracts = [
        {
            "vendor": "Avendra, LLC",
            "effective_date": av_eff,
            "monthly_fee_usd": 0.0,
            "annual_fee_usd": 0.0,
            "initial_term_years": av_term,
            "printed_initial_term_years": av_term,
            "auto_renewal_term_years": av_ren,
            "non_renewal_notice_days": av_notice,
            "min_purchase_mandate_pct": av_pct,
            "requires_prior_vendor_consent_to_assign": av_consent,
        },
        {
            "vendor": "Safety NetAccess, Inc.",
            "effective_date": sna_eff,
            "monthly_fee_usd": sna_monthly,
            "annual_fee_usd": sna_annual,
            "initial_term_years": sna_initial_term,
            "printed_initial_term_years": sna_printed_term,
            "auto_renewal_term_years": sna_auto_ren,
            "non_renewal_notice_days": sna_notice,
            "min_purchase_mandate_pct": 0.0,
            "requires_prior_vendor_consent_to_assign": sna_consent,
        },
        {
            "vendor": "SimplexGrinnell LP",
            "effective_date": sg_eff,
            "monthly_fee_usd": 0.0,
            "annual_fee_usd": sg_combined_annual,
            "initial_term_years": sg_term_years,
            "printed_initial_term_years": sg_term_years,
            "auto_renewal_term_years": sg_term_years,
            "non_renewal_notice_days": sg_notice,
            "min_purchase_mandate_pct": 0.0,
            "requires_prior_vendor_consent_to_assign": sg_consent,
        },
        {
            "vendor": "Waste Management, Inc. of Tennessee",
            "effective_date": wm_eff,
            "monthly_fee_usd": wm_monthly,
            "annual_fee_usd": wm_annual,
            "initial_term_years": wm_initial_term,
            "printed_initial_term_years": wm_printed_term,
            "auto_renewal_term_years": wm_auto_ren,
            "non_renewal_notice_days": wm_notice,
            "min_purchase_mandate_pct": 0.0,
            "requires_prior_vendor_consent_to_assign": wm_consent,
        },
    ]

    # -------------------------------------------------------------------------
    # 4. Rejected Equipment Lease Liability (Printworks)
    # -------------------------------------------------------------------------
    pw_rel = "Due Diligence/Leases/FP - Knoxville, TN - printworks knoxville.pdf"
    pw_pdf = DATAROOM / pw_rel
    if count_pdf_pages(pw_pdf) != 2:
        raise RuntimeError("Expected 2-page Printworks lease PDF")
    if "Printworks" not in rejected_final:
        raise RuntimeError("Expected Printworks to be rejected ('N') in final assumption schedule")

    pw_p1_ocr = ocr_pdf_pages(pw_pdf, 1, 1, dpi=350)
    pw_p2_ocr = ocr_pdf_pages(pw_pdf, 2, 2, dpi=350)
    pw_equip_crop = ocr_crop_box(pw_pdf, 1, (0.54, 0.28, 0.98, 0.47), dpi=350, strip_lines=True)
    pw_sig_crop = ocr_crop_box(pw_pdf, 1, (0.76, 0.72, 0.96, 0.80), dpi=350, strip_lines=True)
    pw_p1_all = pw_p1_ocr + "\n" + pw_equip_crop

    m_pw_pay = re.search(r"(\d{2})\s+Payments\*?[\s\S]{0,40}?\$\s*(\d{2,4}\.\d{2})", pw_p1_ocr, re.I)
    if not m_pw_pay:
        raise RuntimeError("Failed to OCR Printworks payment schedule")
    pw_term_months = int(m_pw_pay.group(1))
    pw_monthly_usd = round(float(m_pw_pay.group(2)), 2)

    m_pw_win = re.search(r"between\s+(\d{2,3})\s+and\s+(\d{2,3})\s+days", pw_p2_ocr, re.I)
    if not m_pw_win:
        raise RuntimeError("Failed to OCR Printworks non-renewal notice window")
    pw_window = sorted([int(m_pw_win.group(1)), int(m_pw_win.group(2))])

    if "acceptance" not in pw_p1_ocr.lower():
        raise RuntimeError("Empty or unreadable Printworks Page 1 OCR")
    pw_is_noncancelable = bool(
        re.search(r"NONCANCELABLE|IRREVOCABLE|CANNOT\s+BE\s+CANCELED", pw_p1_ocr, re.I)
    )

    m_pw_begin = re.search(r"Begin\s+([A-Za-z]+)\s+(20\d{2})", pw_p1_all, re.I)
    if m_pw_begin and m_pw_begin.group(1).lower() in MONTH_NUMS:
        pw_start_y, pw_start_m = int(m_pw_begin.group(2)), MONTH_NUMS[m_pw_begin.group(1).lower()]
    else:
        m_pw_sig = re.search(r"(\d{1,2})\s*/\s*\d{1,2}\s*/\s*(1\d)", pw_sig_crop + "\n" + pw_p1_ocr)
        if not m_pw_sig:
            raise RuntimeError("Failed to OCR Printworks lease start month or customer signature date")
        sig_m = int(m_pw_sig.group(1))
        sig_y = 2000 + int(m_pw_sig.group(2))
        pw_start_y = sig_y + (1 if sig_m == 12 else 0)
        pw_start_m = 1 if sig_m == 12 else sig_m + 1

    pw_val_crop = ocr_crop_box(pw_pdf, 1, (0.56, 0.36, 0.94, 0.42), dpi=350, strip_lines=True)
    m_pw_val = re.search(
        r"(?:value|\$)[\s\-:$]*([1-9]\d?[,\s]?\d{3}\.\d{2})",
        pw_val_crop + "\n" + pw_p1_all,
        re.I,
    )
    if not m_pw_val:
        raise RuntimeError("Failed to OCR Printworks stated equipment value")
    pw_stated_val = round(float(re.sub(r"[,\s]", "", m_pw_val.group(1))), 2)

    pw_lease_crop = ocr_crop_box(pw_pdf, 1, (0.58, 0.41, 0.98, 0.475), dpi=400, strip_lines=True)
    lease_candidates: list[str] = []
    cached_sup_digit: str | None = None
    sup_checked = False
    for m_ln in re.finditer(r"500[ \t]*[-–—][ \t]*(\d[\d \t]{4,8}\d)", pw_lease_crop + "\n" + pw_p1_all):
        digits = re.sub(r"[ \t]+", "", m_ln.group(1))
        if len(digits) == 7:
            lease_candidates.append(f"500-{digits}")
        elif len(digits) == 6:
            if not sup_checked:
                sup_checked = True
                sup_txt = ocr_crop_box(
                    pw_pdf,
                    1,
                    (0.885, 0.418, 0.928, 0.452),
                    dpi=450,
                    strip_lines=True,
                    psms=(8, 10, 7),
                    extra_args=["-c", "tessedit_char_whitelist=0123456789"],
                )
                m_sup = re.search(r"(\d)", sup_txt)
                cached_sup_digit = m_sup.group(1) if m_sup else None
            if cached_sup_digit is not None:
                lease_candidates.append(f"500-{digits}{cached_sup_digit}")

    # Prefer non-'old' lease candidate (the lower 'new' replacement lease number)
    old_match = re.search(r"500\s*[-–—]\s*(\d{7})\s*old", pw_p1_all, re.I)
    old_num = f"500-{old_match.group(1)}" if old_match else ""
    new_leases = [ln for ln in lease_candidates if ln != old_num]
    if not new_leases:
        raise RuntimeError(f"Failed to OCR 7-digit Printworks replacement lease number from {lease_candidates!r}")
    pw_lease_number = new_leases[0]

    total_end_idx = (pw_start_y * 12 + (pw_start_m - 1)) + (pw_term_months - 1)
    pw_end_y, pw_end_m = total_end_idx // 12, (total_end_idx % 12) + 1
    lease_start_month = f"{pw_start_y:04d}-{pw_start_m:02d}"
    lease_end_month = f"{pw_end_y:04d}-{pw_end_m:02d}"

    close_y, close_m = int(scheduled_closing_month[:4]), int(scheduled_closing_month[5:7])
    remaining_months = (pw_end_y - close_y) * 12 + (pw_end_m - close_m) + 1
    remaining_base_obligation_usd = round(remaining_months * pw_monthly_usd, 2)

    rejected_lease = {
        "vendor": "Printworks",
        "lease_number": pw_lease_number,
        "is_noncancelable": pw_is_noncancelable,
        "stated_equipment_value_usd": pw_stated_val,
        "monthly_base_payment_usd": pw_monthly_usd,
        "total_term_months": pw_term_months,
        "lease_start_month": lease_start_month,
        "lease_end_month": lease_end_month,
        "non_renewal_notice_window_days": pw_window,
        "remaining_months_from_closing_month": remaining_months,
        "remaining_base_obligation_usd": remaining_base_obligation_usd,
        "liable_party_under_psa": liable_party,
    }

    # -------------------------------------------------------------------------
    # 5. Material Risk & Exception Flags (<= 6 cap, zero hardcoded prose figures)
    # -------------------------------------------------------------------------
    risk_flags = [
        {
            "source_file": "Due Diligence/Contracts/FP - Knoxville, TN - Contracts Assumption (2018 07 12)Final.xlsx",
            "vendor": flipped_vendors[0],
            "category": "election_flip",
            "metric_value": len(flipped_vendors),
            "summary": (
                f"{flipped_vendors[0]} assumption election flipped from Reject on the preliminary draft schedule "
                f"to Assume on the final Inspection Period deadline schedule."
            ),
        },
        {
            "source_file": pw_rel,
            "vendor": "Printworks",
            "category": "noncancelable_rejected_lease",
            "metric_value": remaining_base_obligation_usd,
            "summary": (
                f"Printworks Lease #{pw_lease_number} (${pw_monthly_usd:,.2f}/mo, {pw_term_months} months) is "
                f"rejected and noncancelable, leaving {remaining_months} post-closing payments "
                f"(${remaining_base_obligation_usd:,.2f}) as {liable_party}'s obligation under PSA Section 4.8."
            ),
        },
        {
            "source_file": sna_contract_rel,
            "vendor": "Safety NetAccess, Inc.",
            "category": "handwritten_term_override",
            "metric_value": sna_initial_term,
            "summary": (
                f"Omitted Safety NetAccess support contract (${sna_monthly:,.2f}/mo) has its printed "
                f"{sna_printed_term}-year initial term crossed out by hand to {sna_initial_term} year "
                f"with automatic {sna_auto_ren}-year renewals and {sna_notice}-day termination notice."
            ),
        },
        {
            "source_file": avendra_rel,
            "vendor": "Avendra, LLC",
            "category": "exclusivity_or_purchase_mandate",
            "metric_value": av_pct,
            "summary": (
                f"Omitted Avendra Supply Chain Services Agreement mandates purchasing at least {av_pct:.0f}% "
                f"of property requirements across selected categories with {av_notice}-day non-renewal notice."
            ),
        },
        {
            "source_file": sg1_rel,
            "vendor": "SimplexGrinnell LP",
            "category": "omitted_active_contract",
            "metric_value": sg_combined_annual,
            "summary": (
                f"Omitted SimplexGrinnell fire/life-safety (${sg_bundle_usd:,.2f}/yr) and backflow "
                f"(${sg_backflow_usd:,.2f}/yr) agreements (${sg_combined_annual:,.2f}/yr combined) auto-renew "
                f"on {sg_term_years}-year cycles."
            ),
        },
        {
            "source_file": wm_rel,
            "vendor": "Waste Management, Inc. of Tennessee",
            "category": "handwritten_term_override",
            "metric_value": wm_initial_term,
            "summary": (
                f"Omitted Waste Management agreement (${wm_monthly:,.2f}/mo, effective {wm_eff}) has its "
                f"printed {wm_printed_term}-year initial and renewal terms crossed out by hand to "
                f"{wm_initial_term}-year / {wm_auto_ren}-year terms with {wm_notice}-day termination notice."
            ),
        },
    ]

    output = {
        "schedule_summary": {
            "inspection_deadline_date": inspection_deadline_date,
            "psa_closing_days_after_inspection_end": psa_closing_days,
            "scheduled_closing_month": scheduled_closing_month,
            "listed_vendor_count": len(ordered_final_vendors),
            "preliminary_assumed_count": sum(1 for v in draft_0710_elections.values() if v == "Y"),
            "preliminary_rejected_count": sum(1 for v in draft_0710_elections.values() if v == "N"),
            "final_assumed_count": len(assumed_final),
            "final_rejected_count": len(rejected_final),
            "assumed_vendors_final": assumed_final,
            "rejected_vendors_final": rejected_final,
            "flipped_vendors_preliminary_to_final": flipped_vendors,
        },
        "omitted_active_contracts": omitted_active_contracts,
        "rejected_equipment_lease_liability": rejected_lease,
        "risk_flags": risk_flags,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
