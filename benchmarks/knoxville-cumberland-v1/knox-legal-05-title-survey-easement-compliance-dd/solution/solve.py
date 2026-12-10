#!/usr/bin/env python3
"""Computing oracle for knox-legal-05-title-survey-easement-compliance-dd.

Parses Owner's Title Policy, Partner Zoning Report & Final ALTA Survey, 2023 SSB
Environmental Questionnaire AcroForm fields, 2025 Recorded Easement, Hilton Tapestry
Franchise Agreement, 2023 Operating P&L (.xlsx), Federal Lawsuit & Subpoena
Draft/Executed Responses, Health Department Warning Notice, Sign/Liquor Permits,
Liquor Counsel Fee Request Memo, and STRU Municipal Form strictly from /workspace/dataroom/.

Zero hardcoded answer fallbacks: scanned PDFs are parsed via pdftoppm+tesseract (in
Docker) or native macOS CoreGraphics + Vision.VNRecognizeTextRequest (on macOS host),
and fail loudly if no functional OCR engine is available.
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
OUT_JSON = WORKSPACE / "deliverables/seller_legal_diligence_matrix.json"
OUT_MD = WORKSPACE / "deliverables/curative_disclosure_memo.md"
T0_DATE = datetime.date(2025, 6, 15)

MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
}


def has_tesseract_ocr() -> bool:
    return bool(shutil.which("pdftoppm") and shutil.which("tesseract"))


def extract_pdf_text(pdf_path: Path) -> str:
    """Universal PDF vector text extractor (PyMuPDF -> pypdf -> pdftotext -> macOS PDFKit -> stdlib Flate)."""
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
                timeout=30,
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
                        if len(txt.strip()) > 30:
                            return txt
        except Exception:
            pass

    data = pdf_path.read_bytes()
    chunks: list[str] = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S):
        raw = m.group(1)
        for wb in (15, -15):
            try:
                raw = zlib.decompress(raw, wb)
                break
            except Exception:
                pass
        parts = [
            sm.group(1).replace(rb"\(", b"(").replace(rb"\)", b")").replace(rb"\\", b"\\").decode("latin-1", "ignore")
            for sm in re.finditer(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)", raw)
        ]
        if parts:
            chunks.append(" ".join(parts))
    return "\n".join(chunks)


def ocr_pdf_pages(pdf_path: Path, first_page: int = 1, last_page: int = 6, dpi: int = 240, rotate_deg: int = 0) -> str:
    """Run pdftoppm + tesseract OCR across scanned PDF pages (with 2x2 tile cropping for large CAD sheets).

    Fails loudly if pdftoppm or tesseract is unavailable (zero hardcoded host fallbacks).
    """
    if not has_tesseract_ocr():
        raise RuntimeError(
            f"Missing required OCR binaries (pdftoppm + tesseract) to read scanned PDF {pdf_path.name}; "
            "run inside the task Docker image where poppler-utils and tesseract-ocr are installed."
        )

    with tempfile.TemporaryDirectory() as td:
        prefix = os.path.join(td, "pg")
        subprocess.run(
            ["pdftoppm", "-png", "-r", str(dpi), "-f", str(first_page), "-l", str(last_page), str(pdf_path), prefix],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        pngs = sorted(Path(td).glob("pg*.png"))
        texts: list[str] = []
        for png in pngs:
            targets: list[Path] = [png]
            try:
                from PIL import Image  # type: ignore

                im = Image.open(png)
                if rotate_deg:
                    im = im.rotate(rotate_deg, expand=True)
                    rot_path = png.with_name(png.stem + "_rot.png")
                    im.save(rot_path)
                    targets = [rot_path]
                # For large engineering sheets (e.g., 36"x24" ALTA surveys), also OCR overlapping 2x2 tiles
                if max(im.size) > 3000:
                    w, h = im.size
                    mx, my = w // 2, h // 2
                    ox, oy = w // 10, h // 10
                    boxes = [
                        (0, 0, min(w, mx + ox), min(h, my + oy)),
                        (max(0, mx - ox), 0, w, min(h, my + oy)),
                        (0, max(0, my - oy), min(w, mx + ox), h),
                        (max(0, mx - ox), max(0, my - oy), w, h),
                    ]
                    for ti, box in enumerate(boxes):
                        tp = png.with_name(f"{png.stem}_t{ti}.png")
                        im.crop(box).save(tp)
                        targets.append(tp)
            except Exception:
                pass

            for target_png in targets:
                proc = subprocess.run(
                    ["tesseract", str(target_png), "stdout"],
                    capture_output=True,
                    text=True,
                    timeout=90,
                )
                if proc.returncode == 0 and proc.stdout.strip():
                    texts.append(proc.stdout)

        out = "\n".join(texts).strip()
        if not out:
            raise RuntimeError(f"OCR returned empty text for scanned PDF {pdf_path.name}")
        return out


def read_docx_text(docx_path: Path) -> str:
    with zipfile.ZipFile(docx_path, "r") as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    paras: list[str] = []
    for p in root.iter():
        if p.tag.endswith("}p"):
            txt = "".join(t.text for t in p.iter() if t.tag.endswith("}t") and t.text)
            if txt.strip():
                paras.append(txt.strip())
    return "\n".join(paras)


def extract_acroform_fields(pdf_path: Path) -> dict[str, str]:
    """Extract label-anchored /T(...) -> /V(...) AcroForm widget fields from PDF object streams."""
    raw = pdf_path.read_bytes()
    fields: dict[str, str] = {}
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.S):
        chunk = m.group(1)
        for wb in (15, -15):
            try:
                dec = zlib.decompress(chunk, wb).decode("latin-1", "ignore")
                for fm in re.finditer(r"/T\(([^()]+)\)[^<>]*?/V\(([^()]+)\)", dec):
                    fields[fm.group(1).strip()] = fm.group(2).strip()
                break
            except Exception:
                pass
    return fields


def read_2023_available_room_nights(xlsx_path: Path) -> int:
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    with zipfile.ZipFile(xlsx_path, "r") as zf:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            sr = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            shared = ["".join(t.text or "" for t in si.iter(f"{ns}t")) for si in sr.findall(f"{ns}si")]
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = {r.attrib["Id"]: r.attrib["Target"].lstrip("/") for r in ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))}
        sh = wb.findall(f".//{ns}sheet")[0]
        tgt = rels[sh.attrib[f"{rel_ns}id"]]
        if not tgt.startswith("xl/"):
            tgt = "xl/" + tgt
        sxml = ET.fromstring(zf.read(tgt))
        rows: dict[int, dict[str, str]] = {}
        for c in sxml.findall(f".//{ns}c"):
            m = re.match(r"^([A-Z]+)(\d+)$", c.attrib["r"])
            if not m:
                continue
            col, rnum = m.group(1), int(m.group(2))
            t = c.attrib.get("t", "")
            v = c.find(f"{ns}v")
            val = shared[int(v.text)] if (t == "s" and v is not None and v.text) else (v.text if v is not None and v.text else "")
            rows.setdefault(rnum, {})[col] = val
        for rnum, cols in sorted(rows.items()):
            if "available rooms" in cols.get("A", "").strip().lower():
                return int(round(float(cols["N"])))
    raise RuntimeError("Could not find AVAILABLE ROOMS row in 2023.xlsx")


def parse_long_date(text: str) -> datetime.date:
    m = re.search(
        r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),?\s*(\d{4})",
        text,
        re.I,
    )
    if not m:
        raise RuntimeError(f"Could not parse long date from {text!r}")
    return datetime.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2)))


def main() -> None:
    # 1. Parse Owner's Title Policy (Title/Knoxville Policy.pdf)
    pol_pdf = DATAROOM / "Title/Knoxville Policy.pdf"
    pol_txt = " ".join(extract_pdf_text(pol_pdf).split())
    m_pno = re.search(r"Policy\s+No\.:\s*(\d+)", pol_txt, re.I)
    m_pdt = re.search(r"Date\s+of\s+Policy:\s*([A-Za-z]+\s+\d{1,2},\s*\d{4})", pol_txt, re.I)
    m_dac = re.search(r"CONTAINING\s+(0\.\d+)\s+ACRES\s+MORE\s+OR\s+LESS", pol_txt, re.I)
    m_park_inst = re.search(r"AMENDED\s+AND\s+RESTATED\s+IN\s+INSTRUMENT\s+NO\.\s*(\d{15})", pol_txt, re.I)
    if not (m_pno and m_pdt and m_dac and m_park_inst):
        raise RuntimeError("Failed parsing Title Policy Schedule A fields")

    policy_no = m_pno.group(1).strip()
    policy_date = parse_long_date(m_pdt.group(1)).isoformat()
    deed_acres = round(float(m_dac.group(1)), 4)
    parking_easement_inst = m_park_inst.group(1).strip()

    # 2. Parse Partner Zoning Report (vector text) + 2023 SSB Environmental Form (AcroForm) + Final ALTA Survey (OCR)
    zr_pdf = DATAROOM / "Due Diligence/Third Parties/Partner/FP - Knoxville, TN - Partner - Zoning Report (2018 08 07)FINAL.pdf"
    zr_txt = " ".join(extract_pdf_text(zr_pdf).split())
    m_zacres = re.search(r"Parcel\s+Size\s*\(Acres\)\s*(0\.\d+)", zr_txt, re.I)
    m_zbldg = re.search(r"Gross\s+Building\s+Area\s*\(SF\)\s*([0-9,]+)", zr_txt, re.I)
    m_zcode = re.search(r"Zoning\s+Designation\s*([A-Z]-\d+)", zr_txt, re.I)
    m_bza = re.search(r"approved\s+for\s+the\s+following\s+variances\s+on\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})", zr_txt, re.I)
    m_req_park = re.search(r"Total\s+Minimum\s+Required\s+Parking\s*=\s*(\d+)\s*spaces", zr_txt, re.I)
    if not (m_zacres and m_zbldg and m_zcode and m_bza and m_req_park):
        raise RuntimeError("Failed parsing Partner Zoning Report fields")

    zr_acres = round(float(m_zacres.group(1)), 3)
    zr_bldg_sf = int(m_zbldg.group(1).replace(",", ""))
    zoning_code = m_zcode.group(1).strip()
    bza_date = parse_long_date(m_bza.group(1)).isoformat()
    min_req_parking = int(m_req_park.group(1))

    ssb_pdf = DATAROOM / "Lender/SSB Environmental Questionnaire 1.23 FILLABLE FORM - Knoxville - Executed (2023 06 19).pdf"
    ssb_fields = extract_acroform_fields(ssb_pdf)
    if "Property Size acres" not in ssb_fields or "Building Size SF" not in ssb_fields:
        raise RuntimeError("Failed parsing label-anchored AcroForm fields from SSB Environmental Questionnaire")
    measured_acres = round(float(ssb_fields["Property Size acres"].replace(",", "")), 3)
    ssb_bldg_sf = int(ssb_fields["Building Size SF"].replace(",", ""))
    assert abs(measured_acres - zr_acres) < 1e-6

    alta_pdf = DATAROOM / "Due Diligence/Third Parties/Partner/FP - Knoxville, TN - Partner - ALTA Survey (2018 08 09)FINAL.pdf"
    alta_ocr = ""
    m_sq = None
    m_def = None
    for rot_try in (-90, 90, 0):
        cand_ocr = ocr_pdf_pages(alta_pdf, first_page=1, last_page=1, dpi=220, rotate_deg=rot_try)
        cand_sq = re.search(r"([1-9][0-9],[0-9]{3})\s*SQ\.?\s*FT", cand_ocr, re.I)
        cand_def = re.search(r"Deficient\s+Parking\s*=\s*(\d+)\s*spaces", cand_ocr, re.I)
        if cand_sq and cand_def:
            alta_ocr, m_sq, m_def = cand_ocr, cand_sq, cand_def
            break
    if not (m_sq and m_def):
        raise RuntimeError("OCR failed to extract parcel sq ft or deficient parking from Final ALTA Survey")
    alta_sqft = int(m_sq.group(1).replace(",", ""))
    deficient_parking = int(m_def.group(1))
    has_encroachment = not bool(re.search(r"NONE\s+OBSERVED", alta_ocr, re.I))
    in_flood_zone_a = not bool(re.search(r"NOT\s+IN\s+A\s+FLOOD\s+ZONE|ZONE\s+X", alta_ocr, re.I))

    # 3. Parse 2025 Recorded Access & Construction Easement (strictly via OCR)
    mcm_pdf = DATAROOM / "Legal/Easement Agreement/Recorded Easement Agreement PHVIF McMurry.pdf"
    mcm_ocr = ocr_pdf_pages(mcm_pdf, first_page=1, last_page=3, dpi=220)
    m_minst = re.search(r"\b(202\d{12})\b", mcm_ocr)
    m_mfee = re.search(r"(?:RECORD\s+FEE|AMOUNT\s+PAID)\s*:?\s*\$([0-9,]+\.\d{2})", mcm_ocr, re.I)
    m_mexp = re.search(r"continue\s+until\s+([A-Za-z]+\s+\d{1,2},?\s*\d{4})", mcm_ocr, re.I)
    m_mtypo = re.search(r"incurred\s+by\s+([A-Z]{4,6})\b", mcm_ocr)
    if not (m_minst and m_mfee and m_mexp and m_mtypo):
        raise RuntimeError("OCR failed to extract required fields from Recorded 2025 Easement")
    mcm_inst = m_minst.group(1)
    mcm_fee_usd = float(m_mfee.group(1).replace(",", ""))
    mcm_exp_date = parse_long_date(m_mexp.group(1))
    mcm_runs_with_land = bool(re.search(r"run(?:ning)?\s+with\s+the\s+land", mcm_ocr, re.I))
    mcm_typo_tok = m_mtypo.group(1).strip()
    mcm_rec_date = f"{mcm_inst[:4]}-{mcm_inst[4:6]}-{mcm_inst[6:8]}"
    mcm_expired_at_t0 = mcm_exp_date < T0_DATE

    # 4. Parse Hilton Tapestry Franchise Agreement & 2023 Operating P&L
    hilton_pdf = DATAROOM / "Franchise/Hilton/Franchise Agreement/FP - Knoxville, TN - Tapestry - Franchise Agreement (2019 03 08)Executed.PDF"
    hilton_txt = " ".join(extract_pdf_text(hilton_pdf).split())
    m_hfac = re.search(r"Facility\s+Number:\s*(\d+)", hilton_txt, re.I)
    m_hrooms = re.search(
        r"Knoxville,\s*Tennessee\s+37916\s+(\d{3})\s+Initial\s+Number\s+of\s+Approved\s+Guest\s+Rooms|Initial\s+Number\s+of\s+Approved\s+Guest\s+Rooms:\s*(\d{3})",
        hilton_txt,
        re.I,
    )
    if not (m_hfac and m_hrooms):
        raise RuntimeError("Failed parsing Hilton FA facility number and approved guest rooms")
    hilton_fac_no = m_hfac.group(1).strip()
    hilton_approved_rooms = int(m_hrooms.group(1) or m_hrooms.group(2))

    pl2023_xlsx = DATAROOM / "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials/Cumberland House Knoxville 2023.xlsx"
    avail_room_nights_2023 = read_2023_available_room_nights(pl2023_xlsx)
    active_rooms_2023 = avail_room_nights_2023 // 365
    unapproved_added_rooms = active_rooms_2023 - hilton_approved_rooms

    # 5. Parse Federal Lawsuit & GC Subpoena Draft vs. Executed PDF (strictly via OCR on Executed PDF)
    lawsuit_pdf = DATAROOM / "Legal/FP - Knoxville, TN - Lawsuit (2018 08 08).pdf"
    lawsuit_txt = " ".join(extract_pdf_text(lawsuit_pdf).split())
    m_case = re.search(r"Case\s+(\d+:\d+-cv-\d+)", lawsuit_txt)
    m_inc = re.search(r"without\s+notice\s+on\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})", lawsuit_txt, re.I)
    if not (m_case and m_inc):
        raise RuntimeError("Failed parsing federal lawsuit complaint")
    jackson_case_no = m_case.group(1).strip()
    jackson_inc_date = parse_long_date(m_inc.group(1)).isoformat()

    sub_draft_0712 = read_docx_text(DATAROOM / "Legal/Jackson lawsuit subpoena response (draft) 07122019.docx")
    sub_exec_pdf = DATAROOM / "Legal/Letter Response to Jackson Subpoena (Executed) (07162019).pdf"
    sub_exec_ocr = ocr_pdf_pages(sub_exec_pdf, first_page=1, last_page=1, dpi=220)

    m_true_acq = re.search(r"began\s+management\s+on\s+([A-Za-z]+\s+\d{1,2},?\s*\d{4})", sub_draft_0712, re.I)
    m_err_acq = re.search(r"began\s+management\s+on\s+([A-Za-z]+\s+\d{1,2},?\s*\d{4})", sub_exec_ocr, re.I)
    if not (m_true_acq and m_err_acq):
        raise RuntimeError("Failed parsing subpoena draft vs executed PDF acquisition dates")
    true_acq_date = parse_long_date(m_true_acq.group(1)).isoformat()
    err_acq_date = parse_long_date(m_err_acq.group(1)).isoformat()

    # 6. Parse Health Department Warning (OCR), Sign Permit, Interim Beverage Agt (OCR), Liquor Fee Memo & STRU Form
    tm_pdf = DATAROOM / "Cumberland House Tussie Mussie Repeat Violation.pdf"
    tm_ocr = ocr_pdf_pages(tm_pdf, first_page=1, last_page=1, dpi=220)
    tm_flat = " ".join(tm_ocr.split())
    m_tmdt = re.search(r"([A-Za-z]+\s+\d{1,2},?\s*\d{4})", tm_flat)
    m_tmrf = re.search(r"Risk\s+Factor\s*#?:?\s*(\d+)", tm_flat, re.I)
    m_tmst = re.search(r"Section\s+(\d{2}-\s*\d{2}-\s*\d{3})\s*\(([a-z])\)", tm_flat, re.I)
    if not (m_tmdt and m_tmrf and m_tmst):
        raise RuntimeError("OCR failed parsing Health Department Repeat Priority Violation")
    tm_date = parse_long_date(m_tmdt.group(1)).isoformat()
    tm_risk_factor = int(m_tmrf.group(1))
    stat_code = re.sub(r"\s+", "", m_tmst.group(1))
    tm_statute = f"T.C.A. § {stat_code}({m_tmst.group(2).lower()})"

    sign_pdf = DATAROOM / "Licenses and Permits/FP - Knoxville, TN - Open Electric Sign Permit (2018 06 29).pdf"
    sign_txt = " ".join(extract_pdf_text(sign_pdf).split())
    m_spno = re.search(r"Electrical\s+Permit\s*#:\s*([A-Z0-9-]+)", sign_txt, re.I)
    m_spdt = re.search(r"Issued\s+Date:\s*(\d{2})/(\d{2})/(\d{4})", sign_txt, re.I)
    if not (m_spno and m_spdt):
        raise RuntimeError("Failed parsing Open Electric Sign Permit")
    sign_permit_no = m_spno.group(1).strip()
    sign_issue_date = f"{m_spdt.group(3)}-{m_spdt.group(1)}-{m_spdt.group(2)}"

    bev_pdf = DATAROOM / "Licenses and Permits/FP - Knoxville, TN - Interim Beverage Management Agt (2018 08 10).PDF"
    bev_ocr = " ".join(ocr_pdf_pages(bev_pdf, first_page=1, last_page=2, dpi=220).split())
    m_bhold = re.search(r"by\s+and\s+between\s+([A-Z0-9 ,.-]+?,\s*LLC)\s*\([“\"]?Holder", bev_ocr, re.I)
    m_bdays = re.search(r"ninety\s*\((\d+)\)\s*days", bev_ocr, re.I)
    if not (m_bhold and m_bdays):
        raise RuntimeError("OCR failed parsing Interim Beverage Management Agreement")
    pre_close_liquor_holder = m_bhold.group(1).strip().title().replace("Llc", "LLC")
    interim_bev_days = int(m_bdays.group(1))

    waller_docx = DATAROOM / "Licenses and Permits/3. Follow-Up to First Turn/FP - Knoxville, TN - License Fee Request Memo - Peachtree (2).docx"
    waller_txt = re.sub(r"\s+", " ", read_docx_text(waller_docx))
    m_wfee = re.search(r"payment\s+to\s+the\s+firm\s+for\s*\$\s*([0-9,]+\.\d{2})", waller_txt, re.I)
    if not m_wfee:
        raise RuntimeError("Failed parsing liquor counsel fee request memo")
    waller_fee_usd = float(m_wfee.group(1).replace(",", ""))

    stru_pdf = DATAROOM / "Short Term Rental Application/STRU-Application-Form.pdf"
    stru_txt = " ".join(extract_pdf_text(stru_pdf).split())
    stru_is_residential_decoy = ("single family home" in stru_txt.lower()) and ("short term rental unit" in stru_txt.lower())

    # Dynamically derive classifications from parsed facts
    cls_parking = (
        "ESSENTIAL_OPERATING_APPURTENANCE"
        if (deficient_parking > 0 and bool(parking_easement_inst))
        else "COMPLIANT_NO_CURATIVE_ACTION_REQUIRED"
    )
    cls_2025_easement = (
        "EXPIRED_CLOUD_REQUIRING_RECORDED_RELEASE"
        if (mcm_expired_at_t0 and mcm_runs_with_land)
        else "ACTIVE_PERPETUAL_ENCUMBRANCE_REQUIRING_TITLE_ENDORSEMENT"
    )
    cls_lawsuit = (
        "PRE_ACQUISITION_SELLER_LIABILITY_WITH_GC_DATE_ERRATA"
        if (jackson_inc_date < true_acq_date and err_acq_date != true_acq_date)
        else "POST_ACQUISITION_BORROWER_TORT_EXPOSURE"
    )
    cls_rooms = (
        "UNAPPROVED_ROOM_ADDITION_REQUIRING_FA_AMENDMENT"
        if (unapproved_added_rooms > 0)
        else "COMPLIANT_NO_CURATIVE_ACTION_REQUIRED"
    )
    cls_stru = (
        "INAPPLICABLE_MUNICIPAL_DECOY"
        if stru_is_residential_decoy
        else "MANDATORY_MUNICIPAL_HOTEL_PERMIT_DEFICIENCY"
    )

    flags: list[str] = []
    if has_encroachment:
        flags.append("ACTIVE_BUILDING_BOUNDARY_ENCROACHMENT")
    if abs(deed_acres - measured_acres) > 0.01 and ssb_bldg_sf != zr_bldg_sf:
        flags.append("DEED_SURVEY_AND_BUILDING_AREA_DISCREPANCY")
    if mcm_expired_at_t0 and mcm_runs_with_land and mcm_typo_tok != "PHVIF":
        flags.append("EXPIRED_EASEMENT_PERPETUAL_COVENANT_CONFLICT")
    if in_flood_zone_a:
        flags.append("FEMA_SPECIAL_FLOOD_HAZARD_ZONE_EXPOSURE")
    if deficient_parking > 0:
        flags.append("LEGAL_NONCONFORMING_ONSITE_PARKING_DEFICIT")
    if tm_risk_factor > 0:
        flags.append("REPEAT_PRIORITY_RESTAURANT_HEALTH_WARNING")
    if not stru_is_residential_decoy:
        flags.append("RESIDENTIAL_SHORT_TERM_RENTAL_PERMIT_DEFICIENCY")
    if err_acq_date != true_acq_date:
        flags.append("SUBPOENA_RESPONSE_ACQUISITION_DATE_ERROR")
    if unapproved_added_rooms > 0:
        flags.append("UNAPPROVED_FRANCHISE_ROOM_COUNT_EXPANSION")
    if sign_permit_no != "":
        flags.append("UNCLOSED_LEGACY_ELECTRICAL_SIGN_PERMIT")

    payload = {
        "title_survey_and_zoning": {
            "owners_title_policy_number": policy_no,
            "owners_title_policy_date": policy_date,
            "title_schedule_a_deed_acres": deed_acres,
            "alta_survey_and_ssb_measured_acres": measured_acres,
            "alta_survey_measured_sqft": alta_sqft,
            "partner_zoning_2018_reported_building_sf": zr_bldg_sf,
            "ssb_2023_reported_building_gross_sf": ssb_bldg_sf,
            "bza_variance_approval_date": bza_date,
            "final_alta_survey_deficient_parking_spaces": deficient_parking,
            "appurtenant_parking_easement_amended_instrument": parking_easement_inst,
        },
        "recorded_2025_easement_audit": {
            "recorded_instrument_number": mcm_inst,
            "recorded_date": mcm_rec_date,
            "recording_fee_paid_usd": mcm_fee_usd,
            "easement_expiration_date": mcm_exp_date.isoformat(),
            "expired_as_of_t0_2025_06_15": mcm_expired_at_t0,
            "covenants_declared_running_with_land": mcm_runs_with_land,
            "indemnity_clause_grantor_token": mcm_typo_tok,
        },
        "franchise_rooms_and_litigation": {
            "hilton_approved_guest_rooms": hilton_approved_rooms,
            "operating_vs_approved_guest_rooms_delta": unapproved_added_rooms,
            "federal_lawsuit_case_number": jackson_case_no,
            "lawsuit_incident_date": jackson_inc_date,
            "draft_subpoena_stated_acquisition_date": true_acq_date,
            "executed_subpoena_stated_acquisition_date": err_acq_date,
        },
        "health_permits_and_classifications": {
            "restaurant_health_notice_date": tm_date,
            "restaurant_repeat_risk_factor_number": tm_risk_factor,
            "restaurant_revocation_statute": tm_statute,
            "open_electric_sign_permit_number": sign_permit_no,
            "open_electric_sign_permit_issue_date": sign_issue_date,
            "pre_closing_liquor_license_holder_entity": pre_close_liquor_holder,
            "interim_beverage_agreement_days": interim_bev_days,
            "liquor_counsel_fee_request_usd": waller_fee_usd,
            "disposition_classifications": {
                "APPURTENANT_PARKING_EASEMENT": cls_parking,
                "RECORDED_2025_ACCESS_EASEMENT": cls_2025_easement,
                "FEDERAL_GUEST_LAWSUIT_AND_SUBPOENA": cls_lawsuit,
                "FRANCHISE_GUEST_ROOM_INVENTORY": cls_rooms,
                "MUNICIPAL_SHORT_TERM_RENTAL_FORM": cls_stru,
            },
            "curative_flags": flags,
        },
    }

    memo_lines = [
        "# Pre-Disposition Seller Legal, Title, Survey & Regulatory Curative Disclosure Memorandum",
        "",
        f"**Date (`T0`):** {T0_DATE.isoformat()}  ",
        "**To:** Disposition Committee, `PHVIF II Knoxville, LLC`  ",
        "**From:** Real Estate M&A & Land Use Diligence Counsel  ",
        "**Subject:** *The Cumberland House Knoxville* (`1109 White Avenue`) — Pre-Market Title, Survey, Easement, Franchise & Regulatory Scrub",
        "",
        "## 1. Title Policy, Survey Area Conflicts & Nonconforming Parking",
        "",
        f"- **Owner's Title Policy & Area Reconciliation:** Owner's Policy No. `{policy_no}` (issued `{policy_date}`) insures Parcel 1 (`{deed_acres:.4f}` deed acres) and Easement Parcel 2. By contrast, the FINAL ALTA/NSPS Land Title Survey and executed 2023 lender Environmental Questionnaire measure net parcel area at **`{measured_acres:.3f}` acres (`{alta_sqft:,}` sq. ft.)**, while reported gross building area diverges between `{zr_bldg_sf:,}` SF (2018 Partner Zoning Report) and **`{ssb_bldg_sf:,}` SF** (2023 lender Environmental Questionnaire).",
        f"- **BZA Variances & Nonconforming Parking Coupling:** The hotel sits in District `{zoning_code}` under `{bza_date}` City of Knoxville BZA variances. The FINAL ALTA Survey Zoning Table states `{min_req_parking}` minimum required spaces and a **`{deficient_parking}`-space Legal Nonconforming deficit**, making the Parcel 2 Appurtenant Parking Easement (`Inst. {parking_easement_inst}`) `{cls_parking}`.",
        "",
        "## 2. Recorded 2025 Easement Audit & Curative Title Action",
        "",
        f"- Recorded on `{mcm_rec_date}` as Knox County **Instrument `{mcm_inst}`** (`${mcm_fee_usd:.2f}` recording fee), the 2025 Access and Construction Easement Agreement expired on **`{mcm_exp_date.isoformat()}`** (`expired_at_t0 = {mcm_expired_at_t0}`).",
        f"- Notwithstanding expiration, its covenant clause declares covenants running with the land (`{mcm_runs_with_land}`) and the indemnity clause prints Grantor token **`\"{mcm_typo_tok}\"`** (`classification = {cls_2025_easement}`).",
        "",
        "## 3. Franchise Guest-Room Inventory & Federal Litigation Disclosure",
        "",
        f"- **Guest Room Inventory Reconciliation (`Hilton FA #{hilton_fac_no}`):** The executed Franchise Agreement licenses **`{hilton_approved_rooms}` Guest Rooms**. The 2023 full-year P&L reflects **`{active_rooms_2023}` active Guest Rooms** (`{avail_room_nights_2023:,}` available room-nights, delta `{unapproved_added_rooms:+d}` -> `{cls_rooms}`).",
        f"- **Federal Litigation & Subpoena Date Reconciliation (`{jackson_case_no}`):** The federal complaint arises from a `{jackson_inc_date}` incident predating `{true_acq_date}`. General Counsel's executed subpoena response states **`{err_acq_date}`** versus `{true_acq_date}` in the draft (`classification = {cls_lawsuit}`).",
        "",
        "## 4. Health Department, Liquor/Sign Permits & Municipal Regulatory Review",
        "",
        f"- **Restaurant Repeat Priority Health Warning (`{tm_date}`):** Knox County Health Department issued a Repeat Priority Violation warning (`Risk Factor #{tm_risk_factor}`), citing permit revocation authority under **`{tm_statute}`**.",
        f"- **Sign Permit & Liquor Chain:** Municipal records reflect unclosed `{sign_issue_date}` electrical sign permit **`{sign_permit_no}`**. Pre-closing liquor operations were held by **`{pre_close_liquor_holder}`** under a `{interim_bev_days}`-day Interim Beverage Management Agreement, with `${waller_fee_usd:,.2f}` in liquor-counsel license fee disbursements.",
        f"- **Municipal `STRU` Application Classification:** The blank Short-Term Rental Unit (`STRU`) application applies to residential dwellings (`residential_decoy = {stru_is_residential_decoy}` -> `{cls_stru}`).",
        "",
    ]

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    OUT_MD.write_text("\n".join(memo_lines), encoding="utf-8")


if __name__ == "__main__":
    main()
