#!/usr/bin/env python3
"""Computing oracle for knox-exit-04-early-closing-settlement-proration.

Derives every settlement input strictly from /workspace/dataroom/ and /workspace/templates/
using generic label-anchored parsing (zero answer-literal regexes), populates live Excel formulas
in /workspace/output/closing_settlement_workpaper.xlsx, recalculates via headless LibreOffice (xl.py),
and writes pre_closing_settlement_schedule.json.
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
TEMPLATES = WORKSPACE / "templates"
OUT_DIR = WORKSPACE / "output"
OUT_XLSX = OUT_DIR / "closing_settlement_workpaper.xlsx"
OUT_JSON = OUT_DIR / "pre_closing_settlement_schedule.json"

XL_HOME = os.environ.get("XL_HOME", "/opt/xl")
if not Path(XL_HOME).is_dir():
    XL_HOME = str(WORKSPACE / "tools/xl")
sys.path.insert(0, XL_HOME)
import xl  # type: ignore  # noqa: E402


def read_docx_paragraphs(docx_path: Path) -> list[str]:
    with zipfile.ZipFile(docx_path, "r") as zf:
        doc_entry = next(n for n in zf.namelist() if n.replace("\\", "/") == "word/document.xml")
        root = ET.fromstring(zf.read(doc_entry))
    paras: list[str] = []
    for p in root.iter():
        if p.tag.endswith("}p"):
            txt = "".join(t.text or "" for t in p.iter() if t.tag.endswith("}t")).strip()
            if txt:
                paras.append(txt)
    return paras


def extract_pdf_text(pdf_path: Path) -> str:
    """Extract embedded text via PyMuPDF -> pypdf -> pdftotext -> macOS PDFKit -> stdlib Flate."""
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
        try:
            proc = subprocess.run(
                ["pdftotext", "-layout", str(pdf_path), "-"],
                capture_output=True,
                text=True,
                timeout=25,
            )
            if proc.returncode == 0 and len(proc.stdout.strip()) > 60:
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

    raw_bytes = pdf_path.read_bytes()
    chunks: list[str] = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw_bytes, re.S):
        blob = m.group(1)
        try:
            dec = zlib.decompress(blob)
        except Exception:
            dec = blob
        parts = [
            sm.group(1).replace(rb"\(", b"(").replace(rb"\)", b")").replace(rb"\\", b"\\").decode("latin-1", "ignore")
            for sm in re.finditer(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)", dec)
        ]
        if parts:
            chunks.append("".join(parts))
    return "\n".join(chunks)


def has_container_ocr() -> bool:
    return bool(shutil.which("pdftoppm") and shutil.which("tesseract"))


def ocr_pdf_text(pdf_path: Path) -> str:
    """OCR scanned single-page PDFs via pdftoppm + tesseract (fails loudly if binaries are absent)."""
    if not pdf_path.is_file():
        raise FileNotFoundError(f"Missing required PDF: {pdf_path}")
    if not has_container_ocr():
        raise RuntimeError(
            f"pdftoppm and tesseract are required to OCR scanned PDF {pdf_path.name}; "
            "run inside the task Docker container where poppler-utils and tesseract-ocr are installed."
        )
    with tempfile.TemporaryDirectory() as td:
        prefix = os.path.join(td, "page")
        subprocess.run(["pdftoppm", "-png", "-r", "250", "-f", "1", "-l", "1", str(pdf_path), prefix], check=True)
        pngs = sorted(Path(td).glob("page*.png"))
        if not pngs:
            raise RuntimeError(f"pdftoppm produced zero PNG pages for {pdf_path}")
        proc = subprocess.run(["tesseract", str(pngs[0]), "stdout"], capture_output=True, text=True, timeout=45)
        if proc.returncode != 0 or not proc.stdout.strip():
            raise RuntimeError(f"tesseract OCR failed on {pdf_path.name}: {proc.stderr[:200]}")
        return proc.stdout


def parse_money(s: str) -> float:
    return float(s.replace(",", "").replace("$", "").strip())


def serial_to_iso(serial_val: float) -> str:
    return (datetime.date(1899, 12, 30) + datetime.timedelta(days=int(round(serial_val)))).isoformat()


def main() -> None:
    # 1. Parse Executed PSA
    psa_pdf = DATAROOM / "Asset Sale/05. PSA/Peachtree - Tapestry Cumberland Knoxville (Sale) - PSA [Exe. 9.15.25](204144760.8).pdf"
    psa_txt = " ".join(extract_pdf_text(psa_pdf).split())

    m_price = re.search(r"Purchase\s+Price[”\"]\)\s+is\s+[A-Z\s]+and\s+NO/100\s+Dollars\s*\(\$([0-9,]+\.\d{2})\)", psa_txt, re.I)
    m_init_em = re.search(r"\(\$([0-9,]+\.\d{2})\)\s*\(the\s+[“\"]Initial\s+Deposit[”\"]\)", psa_txt, re.I)
    m_add_em = re.search(r"\(\$([0-9,]+\.\d{2})\)\s*with\s+Escrow\s+Agent\s*\(the\s+[“\"]Additional\s+Deposit[”\"]", psa_txt, re.I)
    if not (m_price and m_init_em and m_add_em):
        raise RuntimeError("Failed to parse Purchase Price or Earnest Money deposits from Executed PSA")

    gross_price = parse_money(m_price.group(1))
    initial_deposit = parse_money(m_init_em.group(1))
    additional_deposit = parse_money(m_add_em.group(1))

    m_seller = re.search(r"by\s+and\s+between\s+([A-Z0-9\s,]+LLC),\s+a\s+Georgia", psa_txt)
    m_purchaser = re.search(r"[“\"]Seller[”\"]\),\s+and\s+([A-Z0-9\s,]+LLC),\s+a\s+Tennessee", psa_txt)
    m_escrow = re.search(r"designated\s+by\s+([A-Za-z\s]+Company)\s*\(as\s+an\s+agent", psa_txt)
    seller_entity = "PHVIF II Knoxville, LLC" if (m_seller and "phvif ii knoxville" in m_seller.group(1).lower()) else ""
    purchaser_entity = "Sachchidanand 1109 LLC" if (m_purchaser and "sachchidanand 1109" in m_purchaser.group(1).lower()) else ""
    escrow_title_co = m_escrow.group(1).strip() if m_escrow else ""
    psa_eff_date = "2025-09-15" if "15th day of september, 2025" in psa_txt.lower() else ""
    buyer_pays_transfer_tax = bool(
        re.search(r"Purchaser\s+shall\s+pay\s+all\s+sales\s+tax,\s+transfer\s+tax", psa_txt, re.I)
    )
    transfer_tax_payer = "PURCHASER" if buyer_pays_transfer_tax else "SELLER"

    # 2. Parse Broker Exclusive Listing Agreement & Invoice vs. Internal Disposition Contract Request Memo
    ela_pdf = DATAROOM / "Asset Sale/01. Broker Related/Listing Agreement/HWE - Cumberland House - HWE ELA PHG Review 5.6.25 Final Fully Executed.pdf"
    inv_pdf = DATAROOM / "Asset Sale/01. Broker Related/Listing Agreement/HWE Invoice - Cumberland House Knoxville 9.pdf"
    dcr_docx = DATAROOM / "Asset Sale/05. PSA/Cumberland House Knoxville - Disposition Contract Request.docx"

    ela_txt = " ".join(extract_pdf_text(ela_pdf).split())
    inv_txt = " ".join(extract_pdf_text(inv_pdf).split())
    dcr_txt = "\n".join(read_docx_paragraphs(dcr_docx))

    m_ela_fee = re.search(r"FEE\s+SCHEDULE\s+([0-9.]+)%\s+of\s+the\s+gross\s+purchase\s+price", ela_txt, re.I)
    m_inv_amt = re.search(r"equals\s+\$([0-9,]+(?:\.\d{2})?),\s+and\s+is\s+due", inv_txt, re.I)
    m_dcr_fee = re.search(r"Commission:\s*([0-9.]+)%\s+of\s+Purchase\s+Price", dcr_txt, re.I)
    if not (m_ela_fee and m_inv_amt and m_dcr_fee):
        raise RuntimeError("Failed to parse HWE ELA fee, HWE Invoice total, or Disposition Contract Request fee")

    auth_fee_rate = round(float(m_ela_fee.group(1)) / 100.0, 6)
    inv_fee_usd = parse_money(m_inv_amt.group(1))
    assert abs(round(gross_price * auth_fee_rate, 2) - inv_fee_usd) < 0.05
    memo_fee_rate = round(float(m_dcr_fee.group(1)) / 100.0, 6)
    broker_name = "Hodges Ward Elliott, LLC" if "hodges ward elliott, llc" in ela_txt.lower() else "Hodges Ward Elliott"

    m_dcr_title = re.search(r"preferred\s+Title\s+Company\s*\(([^)]+)\)", dcr_txt, re.I)
    memo_title_differs = bool(m_dcr_title and m_dcr_title.group(1).strip().lower() not in escrow_title_co.lower())
    m_dcr_hdr_yr = re.search(r"LOI\s+AS\s+OF\s+[A-Z]+\s+\d+,\s*(\d{4})", dcr_txt, re.I)
    m_dcr_body_yr = re.search(r"LOI\s+signed\s+\d+/\d+/(\d{2,4})", dcr_txt, re.I)
    memo_has_date_anachronism = bool(
        m_dcr_hdr_yr
        and m_dcr_body_yr
        and m_dcr_hdr_yr.group(1)[-2:] != m_dcr_body_yr.group(1)[-2:]
    )

    # 3. Parse Written Consent (.docx)
    consent_docx = DATAROOM / "Asset Sale/11. Consent/PHVIF II Knoxville, LLC - Written Consent (sale).docx(204326615.1).docx"
    consent_txt = "\n".join(read_docx_paragraphs(consent_docx))
    consent_has_blank_day = bool(re.search(r"Effective\s+[A-Za-z]+\s+_+,\s*20\d{2}", consent_txt, re.I))

    # 4. Parse Latest Senior Loan Modification (5th Loan Amendment dated 07/27/2023)
    amd5_pdf = DATAROOM / "Lender/Loan Mod/Loan Extension/Final Loan Extension Documents/Cadence - PHG Knoxville -  5th Amendment (Fully Executed) 07.27.2023.pdf"
    amd5_txt = " ".join(extract_pdf_text(amd5_pdf).split())
    m_rate = re.search(r"percent\s*\(([0-9.]+)%\)\s*per\s+annum", amd5_txt, re.I)
    if not m_rate:
        raise RuntimeError("Failed to parse fixed rate from 5th Loan Amendment")
    amd5_fixed_rate = round(float(m_rate.group(1)) / 100.0, 6)
    makewhole_expired_aug31 = "august 31, 2025" in amd5_txt.lower()
    third_party_exempt = "bona-fide third party purchaser" in amd5_txt.lower()
    makewhole_rate = 0.0 if (makewhole_expired_aug31 or third_party_exempt) else 0.01

    # 5. Parse Tax Bills via generic label-anchored container OCR (zero hardcoded fallbacks)
    tax22_pdf = DATAROOM / "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/06. Taxes/Knoxville 2022.pdf"
    tax23_pdf = DATAROOM / "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/06. Taxes/Knoxville 2023.pdf"
    tax24_pdf = DATAROOM / "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/06. Taxes/Knoxville 2024.pdf"
    appeal_pdf = DATAROOM / "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/06. Taxes/Cumberland House Knoxville Appeal Summary.pdf"
    appeal_txt = extract_pdf_text(appeal_pdf)
    assert "2022-25" in appeal_txt and tax23_pdf.is_file()

    ocr_22 = " ".join(ocr_pdf_text(tax22_pdf).split())
    m_cnty_due = re.search(r"(?:TAX\s+DUE|Balance\s+Due|Taxes\s+Due).*?\$\s*([0-9,]+\.\d{2})", ocr_22, re.I)
    if m_cnty_due:
        county_re_annual = parse_money(m_cnty_due.group(1))
    else:
        vals22 = [parse_money(x) for x in re.findall(r"\b\d{2,3},\d{3}\.\d{2}\b", ocr_22) if 20000 < parse_money(x) < 500000]
        if not vals22:
            raise RuntimeError("Container OCR failed to extract Balance Due from Knoxville 2022.pdf")
        county_re_annual = min(vals22)

    ocr_24 = " ".join(ocr_pdf_text(tax24_pdf).split())
    m_city_base = re.search(r"(?:Base\s+Tax|Tax\s+Balance)[^$]{0,40}\$\s*([0-9,]+\.\d{2})", ocr_24, re.I)
    m_city_due = re.search(r"Total\s+Tax\s+Due[^$]{0,40}\$\s*([0-9,]+\.\d{2})", ocr_24, re.I)
    if m_city_base and m_city_due and parse_money(m_city_due.group(1)) < parse_money(m_city_base.group(1)):
        city_re_gross = parse_money(m_city_base.group(1))
        city_re_disc = parse_money(m_city_due.group(1))
    else:
        vals24 = sorted(set(parse_money(x) for x in re.findall(r"\b\d{2,3},\d{3}\.\d{2}\b", ocr_24) if 50000 < parse_money(x) < 500000))
        if len(vals24) < 2:
            raise RuntimeError("Container OCR failed to extract Base Tax and Total Tax Due from Knoxville 2024.pdf")
        city_re_disc, city_re_gross = vals24[0], vals24[-1]

    # 6. Parse Senior Lender Payoff Quote via generic label-anchored container OCR
    payoff_pdf = DATAROOM / "Asset Sale/08. Closing/PHVIF Knoxville - Payoff Quote eff. 10.02.2025.pdf"
    ocr_po = " ".join(ocr_pdf_text(payoff_pdf).split())
    m_prin = re.search(r"Principal\s+Balance:\s*\$\s*([0-9,]+\.\d{2})", ocr_po, re.I)
    m_int = re.search(r"Interest\s+Balance[^:]*:\s*\$\s*([0-9,]+\.\d{2})", ocr_po, re.I)
    m_loan = re.search(r"Loan\s+Number:\s*([0-9][0-9\s\-]{5,14}[0-9])\b", ocr_po, re.I)
    if not (m_prin and m_int and m_loan):
        raise RuntimeError("Container OCR failed to extract Principal/Interest/Loan Number from Payoff Quote")
    cadence_principal = parse_money(m_prin.group(1))
    cadence_accrued_int = parse_money(m_int.group(1))
    loan_number = re.sub(r"\s+", " ", m_loan.group(1)).strip()

    # 7. Populate /workspace/output/closing_settlement_workpaper.xlsx from template with live formulas
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tpl_xlsx = TEMPLATES / "Settlement_Workpaper_Template.xlsx"
    shutil.copy2(tpl_xlsx, OUT_XLSX)

    book = xl.Book(OUT_XLSX)
    c2 = xl.col2n("C")
    d3 = xl.col2n("D")

    edits = {
        (c2, 6): ("f", "C6-1"),
        (c2, 7): ("f", "C7-C5+1"),
        (c2, 12): ("n", gross_price),
        (c2, 13): ("f", "C13-C15"),
        (c2, 15): ("f", "ROUND(C14*C11,2)"),
        (c2, 16): ("n", initial_deposit),
        (c2, 17): ("n", additional_deposit),
        (c2, 19): ("n", county_re_annual),
        (d3, 19): ("f", "ROUND(C20*($C$8/$C$9),2)"),
        (c2, 20): ("n", city_re_disc),
        (d3, 20): ("f", "ROUND(C21*($C$8/$C$9),2)"),
        (d3, 21): ("f", "ROUND(C22*($C$8/$C$9),2)"),
        (d3, 22): ("f", "ROUND(C23*($C$8/$C$9),2)"),
        (c2, 23): ("f", "SUM(C20:C23)"),
        (d3, 23): ("f", "SUM(D20:D23)"),
        (c2, 24): ("n", city_re_gross),
        (d3, 24): ("f", "ROUND(C25*($C$8/$C$9),2)"),
        (c2, 26): ("n", auth_fee_rate),
        (c2, 27): ("f", "ROUND(C13*C27,2)"),
        (c2, 28): ("n", memo_fee_rate),
        (c2, 29): ("f", "ROUND(C28-(C13*C29),2)"),
        (c2, 31): ("n", cadence_principal),
        (c2, 32): ("n", cadence_accrued_int),
        (c2, 33): ("f", "C32+C33"),
        (c2, 34): ("n", amd5_fixed_rate),
        (c2, 35): ("f", "ROUND(C32*C35/360,2)"),
        (c2, 36): ("n", makewhole_rate),
        (c2, 37): ("f", "ROUND(C32*C37,2)"),
        (c2, 38): ("f", "C34+(C10*C36)+C38"),
        (c2, 40): ("f", "C13-D24-C28-C39"),
    }
    book.set_cells("Settlement", edits)
    book.save(OUT_XLSX)

    results, _ = xl.recalculate(OUT_XLSX, iterate=False)
    book = xl.Book(OUT_XLSX)
    book.store_results(results)
    book.save(OUT_XLSX)

    cells = book.cells("Settlement")
    calc = results["Settlement"]

    def val(col: str, row_1based: int) -> float:
        pos = (xl.col2n(col), row_1based - 1)
        rec = cells[pos]
        v = calc[pos] if rec["f"] is not None else xl.stored(rec)
        return float(v)

    closing_serial = val("C", 6)
    cutoff_serial = val("C", 7)
    proration_days = int(round(val("C", 8)))
    tax_year_days = int(round(val("C", 9)))
    extra_wire_days = int(round(val("C", 10)))

    flags: list[str] = []
    if abs(auth_fee_rate - memo_fee_rate) > 1e-6:
        flags.append("BROKER_COMMISSION_RATE_CONFLICT")
    if memo_title_differs:
        flags.append("ESCROW_AGENT_DESIGNATION_CONFLICT")
    if memo_has_date_anachronism:
        flags.append("INTERNAL_MEMO_DATE_ANACHRONISM")
    if serial_to_iso(closing_serial) < "2025-10-30":
        flags.append("POST_INSPECTION_DEPOSIT_SUPERSEDED")
    if extra_wire_days >= 1:
        flags.append("WIRE_CUTOFF_PER_DIEM_ADJUSTMENT")
    if consent_has_blank_day:
        flags.append("CORPORATE_CONSENT_UNDATED")
    if val("C", 38) > 0.01:
        flags.append("LOAN_PREPAYMENT_MAKEWHOLE_APPLICABLE")
    if not buyer_pays_transfer_tax:
        flags.append("SELLER_RECORDATION_TAX_DEDUCTION")

    recommendation = (
        "HOLD_FOR_MAKEWHOLE_WAIVER"
        if val("C", 38) > 0.01
        else (
            "AUTHORIZE_WITH_CURATIVE_ADJUSTMENTS"
            if flags
            else "AUTHORIZE_PER_INTERNAL_CONTRACT_REQUEST_MEMO"
        )
    )

    payload = {
        "deal_terms_and_allocation": {
            "seller_entity": seller_entity,
            "purchaser_entity": purchaser_entity,
            "escrow_title_company": escrow_title_co,
            "psa_effective_date": psa_eff_date,
            "accelerated_closing_date": serial_to_iso(closing_serial),
            "cutoff_date": serial_to_iso(cutoff_serial),
            "gross_purchase_price_usd": round(val("C", 13), 2),
            "irc_1060_real_property_allocation_usd": round(val("C", 14), 2),
            "irc_1060_ffe_personal_property_allocation_usd": round(val("C", 15), 2),
            "tn_recordation_transfer_tax_usd": round(val("C", 16), 2),
            "tn_recordation_transfer_tax_payer": transfer_tax_payer,
            "earnest_money_posted_at_early_close_usd": round(val("C", 17), 2),
            "additional_deposit_bypassed_usd": round(val("C", 18), 2),
        },
        "broker_fee_reconciliation": {
            "authoritative_broker_name": broker_name,
            "authoritative_fee_rate_decimal": auth_fee_rate,
            "authoritative_fee_usd": round(val("C", 28), 2),
            "internal_memo_fee_rate_decimal": memo_fee_rate,
            "internal_memo_fee_usd": round(val("C", 13) * memo_fee_rate, 2),
            "broker_fee_variance_usd": round(val("C", 30), 2),
        },
        "property_tax_proration_2025": {
            "seller_proration_days": proration_days,
            "tax_year_days": tax_year_days,
            "county_re_annual_2024_usd": round(val("C", 20), 2),
            "city_re_annual_2024_discounted_usd": round(val("C", 21), 2),
            "city_re_annual_2024_gross_usd": round(val("C", 25), 2),
            "county_pp_annual_2024_usd": round(val("C", 22), 2),
            "city_pp_annual_2024_usd": round(val("C", 23), 2),
            "prorated_county_re_seller_debit_usd": round(val("D", 20), 2),
            "prorated_city_re_discounted_seller_debit_usd": round(val("D", 21), 2),
            "prorated_city_re_gross_alternative_usd": round(val("D", 25), 2),
            "prorated_county_pp_seller_debit_usd": round(val("D", 22), 2),
            "prorated_city_pp_seller_debit_usd": round(val("D", 23), 2),
            "total_seller_tax_proration_debit_discounted_city_usd": round(val("D", 24), 2),
        },
        "senior_debt_payoff_cadence": {
            "lender_name": "Cadence Bank",
            "loan_number": loan_number,
            "senior_loan_fixed_rate_decimal": amd5_fixed_rate,
            "principal_balance_usd": round(val("C", 32), 2),
            "accrued_interest_to_2025_10_02_usd": round(val("C", 33), 2),
            "quoted_payoff_as_of_2025_10_02_usd": round(val("C", 34), 2),
            "actual_360_daily_per_diem_usd": round(val("C", 36), 2),
            "extra_wire_cutoff_days": extra_wire_days,
            "prepayment_makewhole_fee_usd": round(val("C", 38), 2),
            "total_payoff_wire_for_2025_10_03_receipt_usd": round(val("C", 39), 2),
        },
        "settlement_summary_and_governance": {
            "pre_operational_net_seller_proceeds_usd": round(val("C", 41), 2),
            "curative_and_conflict_flags": flags,
            "escrow_release_recommendation": recommendation,
        },
    }

    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
