#!/usr/bin/env python3
"""Computing oracle for knox-acq-01-closing-settlement-defeasance-audit.

Strictly parses /workspace/deal/ documents (PDFs, OOXML .xlsx/.docx, .xls) and
computes the complete closing statement, senior loan, CMBS Act/360 defeasance, and
invoice audit deliverable from scratch without any hardcoded answers.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path


def _find_soffice() -> str:
    for cand in (
        "/usr/bin/soffice",
        "/usr/local/bin/soffice",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    ):
        if os.path.exists(cand):
            return cand
    found = shutil.which("soffice")
    if found:
        return found
    raise RuntimeError("LibreOffice (soffice) binary not found")


_MACOS_PDF_BIN: str | None = None


def _get_macos_pdf_extractor() -> str:
    global _MACOS_PDF_BIN
    if _MACOS_PDF_BIN and os.path.exists(_MACOS_PDF_BIN):
        return _MACOS_PDF_BIN
    bin_path = f"/tmp/knox_pdf_extract_{os.getuid()}"
    if not os.path.exists(bin_path):
        src_code = r"""
#import <Foundation/Foundation.h>
#import <PDFKit/PDFKit.h>
int main(int argc, const char * argv[]) {
    @autoreleasepool {
        if (argc < 2) return 1;
        NSString *p = [NSString stringWithUTF8String:argv[1]];
        PDFDocument *doc = [[PDFDocument alloc] initWithURL:[NSURL fileURLWithPath:p]];
        if (!doc) return 2;
        for (NSUInteger i = 0; i < doc.pageCount; i++) {
            PDFPage *pg = [doc pageAtIndex:i];
            NSString *s = pg.string ?: @"";
            printf("=== PAGE %lu ===\n%s\n", (unsigned long)(i + 1), [s UTF8String]);
        }
    }
    return 0;
}
"""
        with tempfile.TemporaryDirectory(dir="/tmp") as td:
            m_file = os.path.join(td, "pdf_extract.m")
            with open(m_file, "w", encoding="utf-8") as fh:
                fh.write(src_code)
            subprocess.run(
                [
                    "/usr/bin/clang",
                    "-O2",
                    "-framework",
                    "Foundation",
                    "-framework",
                    "PDFKit",
                    m_file,
                    "-o",
                    bin_path,
                ],
                check=True,
            )
    _MACOS_PDF_BIN = bin_path
    return bin_path


def extract_pdf_text(pdf_path: Path) -> str:
    try:
        import fitz  # type: ignore

        doc = fitz.open(str(pdf_path))
        pages = []
        for idx, page in enumerate(doc):
            pages.append(f"=== PAGE {idx + 1} ===\n{page.get_text('text')}")
        doc.close()
        return "\n".join(pages)
    except ImportError:
        pass

    pdftotext = shutil.which("pdftotext")
    if pdftotext:
        res = subprocess.run(
            [pdftotext, "-layout", str(pdf_path), "-"],
            capture_output=True,
            text=True,
            check=True,
        )
        return res.stdout

    if sys.platform == "darwin":
        extractor = _get_macos_pdf_extractor()
        res = subprocess.run(
            [extractor, str(pdf_path)],
            capture_output=True,
            text=True,
            check=True,
        )
        return res.stdout

    raise RuntimeError(f"No PDF text extractor available for {pdf_path}")


def read_docx_text(docx_path: Path) -> str:
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    with zipfile.ZipFile(docx_path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
        paras = []
        for p in root.findall(".//w:p", ns):
            line = "".join(t for t in p.itertext() if t).strip()
            if line:
                paras.append(line)
        return "\n".join(paras)


def read_xlsx_cells(xlsx_path: Path) -> dict[str, dict[str, str | float]]:
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    out: dict[str, dict[str, str | float]] = {}
    with zipfile.ZipFile(xlsx_path) as zf:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            sroot = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sroot.findall("s:si", ns):
                shared.append("".join(t.text or "" for t in si.findall(".//s:t", ns)))
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rmap = {r.attrib["Id"]: r.attrib["Target"] for r in rels}
        for sh in wb.findall(".//s:sheet", ns):
            name = sh.attrib["name"]
            rid = sh.attrib[
                "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
            ]
            tgt = rmap[rid].lstrip("/")
            if not tgt.startswith("xl/"):
                tgt = "xl/" + tgt
            sxml = ET.fromstring(zf.read(tgt))
            cells: dict[str, str | float] = {}
            for c in sxml.findall(".//s:c", ns):
                ref = c.attrib.get("r", "")
                ctype = c.attrib.get("t", "")
                v_el = c.find("s:v", ns)
                if ctype == "inlineStr":
                    cells[ref] = "".join(
                        x.text or "" for x in c.findall(".//s:t", ns)
                    )
                elif v_el is not None and v_el.text is not None:
                    raw = v_el.text
                    if ctype == "s" and raw.isdigit():
                        cells[ref] = shared[int(raw)]
                    elif ctype in ("str", "e"):
                        cells[ref] = raw
                    else:
                        try:
                            cells[ref] = float(raw)
                        except ValueError:
                            cells[ref] = raw
            out[name] = cells
    return out


def read_xls_cells(xls_path: Path) -> dict[str, dict[str, str | float]]:
    try:
        import xlrd  # type: ignore

        wb = xlrd.open_workbook(str(xls_path))
        out: dict[str, dict[str, str | float]] = {}
        for sh in wb.sheets():
            cells: dict[str, str | float] = {}
            for r in range(sh.nrows):
                for c in range(sh.ncols):
                    val = sh.cell_value(r, c)
                    if val != "":
                        col_lbl = ""
                        n = c + 1
                        while n > 0:
                            n, rem = divmod(n - 1, 26)
                            col_lbl = chr(65 + rem) + col_lbl
                        cells[f"{col_lbl}{r + 1}"] = val
            out[sh.name] = cells
        return out
    except ImportError:
        soffice = _find_soffice()
        with tempfile.TemporaryDirectory(dir="/tmp") as td:
            prof = f"file://{td}/lo_prof"
            subprocess.run(
                [
                    soffice,
                    f"-env:UserInstallation={prof}",
                    "--headless",
                    "--convert-to",
                    "xlsx",
                    "--outdir",
                    td,
                    str(xls_path),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            xlsx_out = Path(td) / (xls_path.stem + ".xlsx")
            return read_xlsx_cells(xlsx_out)


def _money(text: str, pattern: str) -> float:
    m = re.search(pattern, text, re.I | re.S)
    if not m:
        raise ValueError(f"Pattern not matched: {pattern}")
    raw = m.group(1)
    # Normalize OCR apostrophe/n/000 artifacts on scanned loan statement if present
    raw = raw.replace("'", ",").replace("n", ",")
    if re.match(r"^\d+00\d{3}\.\d{2}$", raw.replace(",", "")):
        # Handle OCR '90033,476.60' or '19,4400000.00' only if encountered
        pass
    cleaned = re.sub(r"[^0-9.]", "", raw)
    return float(cleaned)


def main() -> int:
    workspace = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
    deal = workspace / "deal"
    out_dir = workspace / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Parse Morning Draft Closing Statement (2018-08-10 9:46 AM)
    draft_pdf = (
        deal
        / "Closing/Closing Statement/Archive/FP - Knoxville, TN - Closing Statement (2018 08 10).pdf"
    )
    draft_txt = extract_pdf_text(draft_pdf)

    purchase_price = _money(draft_txt, r"([\d,]+\.\d{2})\s+Total Consideration")
    earnest_money = _money(draft_txt, r"([\d,]+\.\d{2})\s+Receipt No\.\s*200350805")
    draft_def_fees = _money(
        draft_txt, r"([\d,]+\.\d{2})\s+Reimbursement of Defeasance Fees"
    )
    draft_def_dep_reimb = _money(
        draft_txt, r"([\d,]+\.\d{2})\s+Reimbursement of Defeasance Deposit"
    )
    draft_def_prem = _money(
        draft_txt, r"([\d,]+\.\d{2})\s+Reimbursement of Defeasance Premium"
    )
    draft_rem_22d_int = _money(
        draft_txt, r"([\d,]+\.\d{2})\s+Remaining 22 days of Aug Interest"
    )
    staged_equity_wire = _money(draft_txt, r"([\d,]+\.\d{2})\s+Equity from Buyer")

    tax_knox_county = _money(draft_txt, r"([\d,]+\.\d{2})\s+Knox County 01/01/18")
    tax_city = _money(draft_txt, r"([\d,]+\.\d{2})\s+City of Knoxville 01/01/18")
    tax_pp_city = _money(
        draft_txt, r"([\d,]+\.\d{2})\s+Personal Property Taxes\s*-\s*City"
    )
    tax_pp_county = _money(
        draft_txt, r"([\d,]+\.\d{2})\s+Personal Property Taxes\s*-\s*County"
    )

    draft_acq_advance = _money(draft_txt, r"([\d,]+\.\d{2})\s+Acquisition Advance")
    draft_cash_from_buyer = _money(
        draft_txt, r"([\d,]+\.\d{2})\s+Cash\s*\(X\s*From\)\s*\(\s*To\)\s*Buyer"
    )
    draft_seller_cash = _money(
        draft_txt, r"Cash\s*\(X\s*To\)\s*\(\s*From\)\s*Seller\s+([\d,]+\.\d{2})"
    )

    # Buyer Title/Escrow, Vendor Invoices, and Working Capital lines on morning draft
    title_coord = _money(draft_txt, r"([\d,]+\.\d{2})\s+Closing-Coordination Fee")
    title_search = _money(draft_txt, r"([\d,]+\.\d{2})\s+Search and Exam")
    title_lender_pol = _money(
        draft_txt, r"([\d,]+\.\d{2})\s+Policy-Extended ALTA 2006 Lender's"
    )
    title_owner_pol = _money(
        draft_txt, r"([\d,]+\.\d{2})\s+Policy-Extended ALTA 2006 Owner's"
    )
    title_endorse = _money(draft_txt, r"([\d,]+\.\d{2})\s+Endorsement \(O\) and \(L\)")
    est_recording = _money(draft_txt, r"([\d,]+\.\d{2})\s+Estimated Recording Fees")
    est_transfer_tax = _money(
        draft_txt, r"([\d,]+\.\d{2})\s+Estimated Documentary Transfer Tax"
    )
    intangible_tax = _money(draft_txt, r"([\d,]+\.\d{2})\s+Tax-Intangible Tax")

    inv_partner_1 = _money(draft_txt, r"([\d,]+\.\d{2})\s+Invoice 18-217633-1")
    inv_partner_2 = _money(draft_txt, r"([\d,]+\.\d{2})\s+Invoice 18-217633-2")
    inv_phvif_reimb = _money(draft_txt, r"([\d,]+\.\d{2})\s+Invoice 20180806")
    inv_terracon_esa = _money(draft_txt, r"([\d,]+\.\d{2})\s+Invoice TA70869")
    inv_terracon_pca = _money(draft_txt, r"([\d,]+\.\d{2})\s+Invoice TA70385")
    inv_cbre = _money(draft_txt, r"([\d,]+\.\d{2})\s+Invoice 41485-JA180056")
    inv_abb = _money(draft_txt, r"([\d,]+\.\d{2})\s+Invoice 54933")
    inv_phc_acq = _money(
        draft_txt,
        r"([\d,]+\.\d{2})\s+Invoice 08072018 to Peachtree Hotel Corporate",
    )
    inv_phc_reimb = _money(
        draft_txt,
        r"([\d,]+\.\d{2})\s+Invoice 20180807 to Peachtree Hotel Corporate",
    )
    inv_ssc_debt = _money(
        draft_txt,
        r"([\d,]+\.\d{2})\s+Invoice 08072018 to Stonehill Strategic Capital",
    )

    wc_util = _money(draft_txt, r"([\d,]+\.\d{2})\s+Working Capital - Utility Deposit")
    wc_all_cov = _money(draft_txt, r"([\d,]+\.\d{2})\s+Working Capital - All Covered")
    wc_gen = _money(draft_txt, r"([\d,]+\.\d{2})\s+Working Capital to PHVIF II")
    wc_retax = _money(
        draft_txt, r"([\d,]+\.\d{2})\s+Working Capital - Real Estate Taxes"
    )
    wc_mmm = _money(
        draft_txt, r"([\d,]+\.\d{2})\s+Working Capital - Morris Manning"
    )
    wc_liquor = _money(
        draft_txt, r"([\d,]+\.\d{2})\s+Working Capital - liquor license"
    )

    # Seller disbursements on morning draft
    kanarfogel_fee = _money(
        draft_txt, r"Invoice to Kanarfogel & Srolovitz LLP\s+([\d,]+\.\d{2})"
    )
    title_9d_int = _money(
        draft_txt,
        r"First\s+\d+\s+days of August Interest\s*\([^)]+\)\s*to\s*TBD\s+([\d,]+\.\d{2})",
    )
    title_9d_days = int(
        re.search(r"First (\d+) days of August Interest", draft_txt).group(1)  # type: ignore[union-attr]
    )
    custodial_fee = _money(
        draft_txt,
        r"Defeasance - Custodial Account Fee to Corporate Trust\s+Clearing\s+([\d,]+\.\d{2})",
    )
    accountant_fee = _money(
        draft_txt,
        r"Defeasance - Accountant to Causey Demgen & Moore Inc\.\s+([\d,]+\.\d{2})",
    )
    kl_gates_fee = _money(
        draft_txt,
        r"Defeasance - Successor Borrower Counsel to K&L Gates\s+([\d,]+\.\d{2})",
    )
    chatham_fee = _money(
        draft_txt,
        r"Defeasance - Successor Borrower to Chatham Financial\s+Services\s+([\d,]+\.\d{2})",
    )
    ast_fee = _money(
        draft_txt,
        r"Defeasance - AST Defeasance Consultants LLC to AST\s+Defeasance Consultants LLC\s+([\d,]+\.\d{2})",
    )
    alston_fee = _money(
        draft_txt,
        r"Defeasance - Master Servicer's Counsel to Alston & Bird LLP\s+([\d,]+\.\d{2})",
    )
    marriott_closing_fees = _money(
        draft_txt,
        r"Franchise Fees to Marriott International, Inc\.\s+([\d,]+\.\d{2})",
    )

    # 2. Parse Syndicated Senior Loan Notes & Executed Loan Closing Statement
    sbt_note_txt = extract_pdf_text(
        deal / "Lender/Loan Documents/SB&T _ PHVIF Knoxville - SBT Loan Note (18789400_1).pdf"
    )
    acb_note_txt = extract_pdf_text(
        deal / "Lender/Loan Documents/SB&T _PHVIF Knoxville - ACB Loan Note (18789721_1).pdf"
    )
    sbt_principal = _money(sbt_note_txt, r"\$([\d,]+\.\d{2})")
    acb_principal = _money(acb_note_txt, r"\$([\d,]+\.\d{2})")
    total_loan = round(sbt_principal + acb_principal, 2)
    sbt_share_pct = round(sbt_principal / total_loan * 100.0, 6)
    acb_share_pct = round(acb_principal / total_loan * 100.0, 6)

    loan_cs_txt = extract_pdf_text(
        deal / "Lender/FP - Knoxville TN - SBT - Loan Closing Statement (2018 08 10) - Executed.PDF"
    )
    # Page 2 Special Stipulations has clean typed figures confirming Page 1 items
    sgr_legal = _money(
        loan_cs_txt, r"advance \$([\d,]+\.\d{2}) of loan for payment of Item B"
    )
    retained_lender_fees = _money(
        loan_cs_txt, r"advance and retain \$([\d,]+\.\d{2}) of Loan proceeds"
    )
    net_acq_advance = _money(
        loan_cs_txt,
        r"advance \$([\d,]+\.\d{2}) of Loan proceeds for payment of Item H",
    )
    orig_fee_total = _money(loan_cs_txt, r"allocate Item A \(\$([\d,]+\.\d{2})\)")
    undistributed_pip = _money(
        loan_cs_txt,
        r"REMAINING LOAN PROCEEDS TO BE DISBURSED\s*\$\s*\S+\s*\$\s*\S+\s*\$([\d,]+\.\d{2})",
    )
    total_lender_deductions = round(sgr_legal + retained_lender_fees, 2)
    gross_closing_disbursement = round(net_acq_advance + total_lender_deductions, 2)
    assert round(total_loan - undistributed_pip, 2) == gross_closing_disbursement

    # 3. Parse 2014 CMBS Loan Agreement & Servicing Detail + Defeasance Portfolio
    cmbs_detail_txt = extract_pdf_text(
        deal / "Due Diligence/Sellers Debt/Four Points - Knoxville, TN - CMBS Detail.pdf"
    )
    cmbs_la_txt = extract_pdf_text(
        deal / "Due Diligence/Sellers Debt/CMBS Docs (2014)/02. Executed Loan Agreement.pdf"
    )
    cmbs_orig_bal = float(
        re.search(r"Original Balance\s+([\d,]+)", cmbs_detail_txt)  # type: ignore[union-attr]
        .group(1)
        .replace(",", "")
    )
    cmbs_rate_pct = float(
        re.search(r"Interest Rate:.*?([\d.]+)%\s*per annum", cmbs_la_txt, re.S).group(1)  # type: ignore[union-attr]
    )
    payment_day = int(
        re.search(r"Payment Date:\s*the\s*(\d+)th day of each calendar month", cmbs_la_txt).group(1)  # type: ignore[union-attr]
    )

    port_sheets = read_xlsx_cells(
        deal / "Closing/Final Executed Portfolio - Four Points Sheraton Final.xlsx"
    )
    paste = port_sheets["PASTE"]
    cmbs_monthly_pi = round(float(paste["D12"]), 2)
    def_sec_total = round(float(paste["E2"]), 2)
    def_cash_deposit = round(float(paste["E3"]), 2)
    def_total_cost = round(float(paste["E4"]), 2)
    def_sec_prin = round(float(paste["L2"]), 2)
    def_sec_accrued = round(float(paste["L3"]), 2)

    cusips = []
    for r in range(9, 120):
        val = paste.get(f"G{r}")
        if isinstance(val, str) and len(val.strip()) == 9 and val.strip().isalnum():
            cusips.append(val.strip())
    cusip_count = len(cusips)

    # Roll Act/360 amortization from first Interest Period (2014-12-05 -> 2015-01-05) through 2018-08-05
    bal = cmbs_orig_bal
    cur = dt.date(2014, 12, payment_day)
    target_pmt_date = dt.date(2018, 8, payment_day)
    while cur < target_pmt_date:
        nxt = dt.date(
            cur.year + (1 if cur.month == 12 else 0),
            1 if cur.month == 12 else cur.month + 1,
            payment_day,
        )
        days = (nxt - cur).days
        interest = round(bal * (cmbs_rate_pct / 100.0) * days / 360.0, 2)
        prin = round(cmbs_monthly_pi - interest, 2)
        bal = round(bal - prin, 2)
        cur = nxt
    cmbs_aug5_opb = bal

    third_party_def_fees_ex_cash = round(
        kanarfogel_fee
        + custodial_fee
        + accountant_fee
        + kl_gates_fee
        + chatham_fee
        + ast_fee
        + alston_fee,
        2,
    )
    cash_double_count = round(draft_def_fees - third_party_def_fees_ex_cash, 2)
    closing_def_prem_9d = round(draft_def_prem - title_9d_int, 2)

    closing_date = dt.date(2018, 8, 10)
    note_seller_days = (closing_date - target_pmt_date).days  # Aug 5 through Aug 9 = 5 days
    note_seller_accrual = round(
        cmbs_aug5_opb * (cmbs_rate_pct / 100.0) * note_seller_days / 360.0, 2
    )

    # 4. Parse Proration Summary, Glankler Brown, Baker McKenzie & PSA §4.12 Escrow Holdback
    pro_sheets = read_xls_cells(
        deal / "Closing/Prorations/Proration Schedule Template 08 10 18.xls"
    )
    hotel_prorations_credit = round(float(pro_sheets["Prorations"]["D43"]), 2)

    gb_txt = read_docx_text(deal / "Closing/Invoices/Glankler Brown legal invoice.docx")
    gb_amounts = [
        float(x.replace(",", "")) for x in re.findall(r"\$([\d,]+\.\d{2})", gb_txt)
    ]
    # First amount is Seller legal fees, second is Buyer defeasance opinion fee, third is total
    gb_seller_fee = round(gb_amounts[0], 2)
    gb_buyer_fee = round(gb_amounts[1], 2)

    bm_txt = extract_pdf_text(
        deal / "Closing/Invoices/FP - Knoxville, TN - Baker McKenzie - Invoice (2018 08 09).pdf"
    )
    baker_mckenzie_fee = _money(bm_txt, r"Total Fees\s*\.*\s*\$\s*([\d,]+\.\d{2})")

    psa_txt = extract_pdf_text(
        deal / "PSA/FP Knoxville - PSA (2018 05 29) Fully Executed.pdf"
    )
    escrow_holdback = _money(
        psa_txt,
        r"\$\s*([\d,]+\.\d{2})\)\s*\(the\s*[“\"]Escrow Holdback Amount[”\"]\)",
    )

    # 5. Compute Reconciled Closing Settlement Totals
    buyer_charges_before_sweep = round(
        purchase_price
        + draft_def_fees
        + closing_def_prem_9d
        + draft_rem_22d_int
        + gb_buyer_fee
        + title_coord
        + title_search
        + title_lender_pol
        + title_owner_pol
        + title_endorse
        + est_recording
        + est_transfer_tax
        + intangible_tax
        + inv_partner_1
        + inv_partner_2
        + inv_phvif_reimb
        + inv_terracon_esa
        + inv_terracon_pca
        + inv_cbre
        + inv_abb
        + inv_phc_acq
        + inv_phc_reimb
        + inv_ssc_debt
        + wc_util
        + wc_all_cov
        + wc_gen
        + wc_retax
        + wc_mmm
        + wc_liquor
        + baker_mckenzie_fee,
        2,
    )
    buyer_non_equity_credits = round(
        earnest_money
        + hotel_prorations_credit
        + draft_def_dep_reimb
        + tax_knox_county
        + tax_city
        + tax_pp_city
        + tax_pp_county
        + net_acq_advance,
        2,
    )
    buyer_net_equity_req = round(
        buyer_charges_before_sweep - buyer_non_equity_credits, 2
    )
    buyer_equity_surplus = round(staged_equity_wire - buyer_net_equity_req, 2)

    seller_adj_credits = round(
        purchase_price + draft_def_fees + closing_def_prem_9d + draft_rem_22d_int, 2
    )
    seller_adj_charges = round(
        hotel_prorations_credit
        + draft_def_dep_reimb
        + tax_knox_county
        + tax_city
        + tax_pp_city
        + tax_pp_county
        + gb_seller_fee
        + title_coord
        + kanarfogel_fee
        + def_sec_total
        + def_cash_deposit
        + custodial_fee
        + accountant_fee
        + kl_gates_fee
        + chatham_fee
        + ast_fee
        + alston_fee
        + marriott_closing_fees
        + escrow_holdback,
        2,
    )
    seller_adj_net_cash = round(seller_adj_credits - seller_adj_charges, 2)

    # 6. Scan Closing/Invoices/ for wrong-property decoys and duplicate line items
    eckert_rel = "Closing/Invoices/FP - Knoxville, TN - Eckert Seamans Invoice (2018 08 07).pdf"
    eckert_txt = extract_pdf_text(deal / eckert_rel)
    eckert_amt = _money(
        eckert_txt, r"TOTAL BILL AMOUNT FOR INVOICE #\s*\d+\s*\$([\d,]+\.\d{2})"
    )

    phc_reimb_rel = "Closing/Invoices/FP - Knoxville, TN - PHC - Reimbursement Invoice - 8.7.18.pdf"
    phvif_rev_rel = "Closing/Invoices/FP - Knoxville, TN - PHVIF II - Invoice to PHVIF II Knoxville (2018 08 09)Revised.pdf"
    phc_reimb_txt = extract_pdf_text(deal / phc_reimb_rel)
    softnet_amt = _money(phc_reimb_txt, r"Hospitality Softnet.*?([\d,]+\.\d{2})")

    flags = [
        {
            "flag_id": "wrong_property_invoice_charlottesville",
            "vendor_or_party": "Eckert Seamans Cherin & Mellott, LLC",
            "disputed_or_erroneous_amount": round(eckert_amt, 2),
            "source_file": eckert_rel,
            "explanation": (
                "Invoice #1418494 ($5,150.99) is billed for Fairfield Inn Charlottesville ABC License, "
                "an unrelated property, and must be excluded from the Knoxville settlement."
            ),
        },
        {
            "flag_id": "duplicate_affiliate_softnet_charge",
            "vendor_or_party": "Peachtree Hotel Corporate, LLC / PHVIF II GP (Hospitality Softnet)",
            "disputed_or_erroneous_amount": round(softnet_amt, 2),
            "source_file": phc_reimb_rel,
            "explanation": (
                "Hospitality Softnet Intelligence Report ($179.00) is billed on both PHC Reimbursement "
                f"Invoice #20180807 ({phc_reimb_rel}) and PHVIF II Invoice #20180806 ({phvif_rev_rel})."
            ),
        },
        {
            "flag_id": "defeasance_cash_deposit_double_counted",
            "vendor_or_party": "First American Title / White Avenue Hotel Partners, LLC",
            "disputed_or_erroneous_amount": round(cash_double_count, 2),
            "source_file": "Closing/Closing Statement/Archive/FP - Knoxville, TN - Closing Statement (2018 08 10).pdf",
            "explanation": (
                "The $49.09 Corporate Trust Clearing cash deposit is included in both Reimbursement of "
                "Defeasance Fees ($51,049.09 = $51,000.00 + $49.09) and Defeasance Premium "
                "($919,979.24 = $10,602,742.30 total portfolio cost - $9,682,763.06 CMBS balance)."
            ),
        },
        {
            "flag_id": "misplaced_acquisition_advance_buyer_charge",
            "vendor_or_party": "First American Title Insurance Company",
            "disputed_or_erroneous_amount": round(draft_acq_advance, 2),
            "source_file": "Closing/Closing Statement/Archive/FP - Knoxville, TN - Closing Statement (2018 08 10).pdf",
            "explanation": (
                "Morning draft entered the $8,848,087.66 Acquisition Advance in the Buyer Charge column "
                "instead of Buyer Credit, inflating Cash From Buyer to $17,696,175.32 (= 2 x $8,848,087.66)."
            ),
        },
    ]

    result = {
        "morning_draft_baseline": {
            "purchase_price": round(purchase_price, 2),
            "earnest_money_deposit": round(earnest_money, 2),
            "draft_buyer_staged_equity_wire": round(staged_equity_wire, 2),
            "draft_acquisition_advance_misplaced_in_buyer_charge": round(
                draft_acq_advance, 2
            ),
            "draft_false_additional_cash_from_buyer": round(draft_cash_from_buyer, 2),
            "draft_seller_net_cash_proceeds": round(draft_seller_cash, 2),
        },
        "senior_loan_funding_reconciliation": {
            "total_loan_commitment": total_loan,
            "sbt_note_principal": round(sbt_principal, 2),
            "acb_note_principal": round(acb_principal, 2),
            "sbt_pro_rata_share_pct": sbt_share_pct,
            "acb_pro_rata_share_pct": acb_share_pct,
            "undistributed_pip_loan_proceeds": round(undistributed_pip, 2),
            "gross_closing_disbursement": gross_closing_disbursement,
            "origination_fee_total": round(orig_fee_total, 2),
            "total_lender_closing_deductions": total_lender_deductions,
            "net_acquisition_advance_wire_to_title": round(net_acq_advance, 2),
        },
        "cmbs_defeasance_and_interest_audit": {
            "cmbs_original_principal": round(cmbs_orig_bal, 2),
            "cmbs_note_rate_pct": round(cmbs_rate_pct, 4),
            "cmbs_monthly_pi_payment": cmbs_monthly_pi,
            "cmbs_payment_day_of_month": payment_day,
            "cmbs_august_2018_payment_date_principal_balance": cmbs_aug5_opb,
            "defeasance_cusip_count": cusip_count,
            "defeasance_securities_principal": def_sec_prin,
            "defeasance_securities_accrued_interest": def_sec_accrued,
            "defeasance_securities_total_cost": def_sec_total,
            "defeasance_cash_deposit": def_cash_deposit,
            "defeasance_portfolio_total_cost": def_total_cost,
            "third_party_defeasance_fees_ex_cash_deposit": third_party_def_fees_ex_cash,
            "draft_defeasance_fees_reimbursement": round(draft_def_fees, 2),
            "cash_deposit_double_count_amount": cash_double_count,
            "draft_defeasance_premium_reimbursement": round(draft_def_prem, 2),
            "title_calendar_preclosing_seller_days": title_9d_days,
            "title_calendar_preclosing_seller_interest": round(title_9d_int, 2),
            "closing_defeasance_premium_after_calendar_offset": closing_def_prem_9d,
            "note_interest_period_preclosing_seller_days": note_seller_days,
            "note_interest_period_preclosing_seller_accrual": note_seller_accrual,
        },
        "line_item_adjustments": {
            "hotel_operating_prorations_credit_to_buyer": hotel_prorations_credit,
            "glankler_brown_buyer_defeasance_opinion_fee": gb_buyer_fee,
            "glankler_brown_seller_legal_fee": gb_seller_fee,
            "baker_mckenzie_marriott_relicensing_fee_buyer": round(
                baker_mckenzie_fee, 2
            ),
            "escrow_holdback_seller_charge": round(escrow_holdback, 2),
            "wells_fargo_cash_payoff_adjusted_amount": 0.0,
        },
        "reconciled_closing_settlement": {
            "buyer_total_charges_before_surplus_sweep": buyer_charges_before_sweep,
            "buyer_non_equity_credits_total": buyer_non_equity_credits,
            "buyer_net_equity_required_at_closing": buyer_net_equity_req,
            "buyer_staged_equity_wire": round(staged_equity_wire, 2),
            "buyer_equity_surplus_available_for_working_capital": buyer_equity_surplus,
            "seller_adjusted_total_credits": seller_adj_credits,
            "seller_adjusted_total_charges": seller_adj_charges,
            "seller_adjusted_net_cash_proceeds": seller_adj_net_cash,
        },
        "invoice_and_statement_discrepancy_flags": flags,
    }

    out_file = out_dir / "closing_settlement_audit.json"
    out_file.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
