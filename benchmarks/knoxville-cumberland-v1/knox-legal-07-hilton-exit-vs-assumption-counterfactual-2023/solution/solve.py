#!/usr/bin/env python3
"""Computing oracle for knox-legal-07-hilton-exit-vs-assumption-counterfactual-2023.

Parses Executed Hilton Tapestry FA #54762, 2018 Tapestry FDD Item 5, AIA G704 Substantial
Completion Certificate, FY2021 & FY2022 Operating P&Ls (.xlsx), Senior Loan Agreement §3.5,
Fourth Amendment (Mod #4), 2019 Marriott Promissory Note, and the Competing LOIs & Servicer
Statement workbook (.xlsx) from /workspace/dataroom/ to compute all exit-friction and
net-proceeds figures dynamically.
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
import xml.etree.ElementTree as ET
import zipfile
import zlib
from pathlib import Path


WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
DATAROOM = WORKSPACE / "dataroom"
OUT_JSON = WORKSPACE / "deliverables/brand_exit_vs_assumption_analysis.json"
OUT_MD = WORKSPACE / "deliverables/disposition_friction_memo.md"
T0_DATE = datetime.date(2023, 1, 15)

MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
}

WORD_NUMS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "twenty-four": 24, "thirty-six": 36, "sixty": 60,
}


def extract_pdf_text(pdf_path: Path) -> str:
    """Universal PDF text extractor (PyMuPDF -> pypdf -> pdftotext -> macOS PDFKit -> stdlib Flate)."""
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
                timeout=30,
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


def col_to_idx(col_str: str) -> int:
    idx = 0
    for ch in col_str:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def read_xlsx_grid(xlsx_path: Path) -> dict[str, dict[int, dict[str, object]]]:
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    with zipfile.ZipFile(xlsx_path, "r") as zf:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            sr = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            shared = ["".join(t.text or "" for t in si.iter(f"{ns}t")) for si in sr.findall(f"{ns}si")]
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = {r.attrib["Id"]: r.attrib["Target"].lstrip("/") for r in ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))}
        out: dict[str, dict[int, dict[str, object]]] = {}
        for sh in wb.findall(f".//{ns}sheet"):
            sname = sh.attrib["name"]
            tgt = rels[sh.attrib[f"{rel_ns}id"]]
            if not tgt.startswith("xl/"):
                tgt = "xl/" + tgt
            sxml = ET.fromstring(zf.read(tgt))
            rows: dict[int, dict[str, object]] = {}
            for c in sxml.findall(f".//{ns}c"):
                m = re.match(r"^([A-Z]+)(\d+)$", c.attrib["r"])
                if not m:
                    continue
                col, rnum = m.group(1), int(m.group(2))
                t = c.attrib.get("t", "")
                vel = c.find(f"{ns}v")
                iel = c.find(f"{ns}is")
                val: object = ""
                if t == "s" and vel is not None and vel.text is not None:
                    val = shared[int(vel.text)]
                elif t == "inlineStr" and iel is not None:
                    val = "".join(x.text or "" for x in iel.iter(f"{ns}t"))
                elif vel is not None and vel.text is not None:
                    try:
                        val = float(vel.text)
                    except ValueError:
                        val = vel.text
                rows.setdefault(rnum, {})[col] = val
            out[sname] = rows
    return out


def parse_monthly_rooms_revenue_sum(xlsx_path: Path) -> float:
    sheets = read_xlsx_grid(xlsx_path)
    first_sheet = next(iter(sheets.values()))
    month_cols = ["B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M"]
    for rnum, cols in sorted(first_sheet.items()):
        label = str(cols.get("A", "")).strip().lower()
        if label == "rooms revenue":
            return round(sum(float(cols.get(mc, 0.0) or 0.0) for mc in month_cols), 2)
    raise RuntimeError(f"Could not find ROOMS REVENUE row in {xlsx_path}")


def parse_long_date(text: str) -> datetime.date:
    m = re.search(
        r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s*(\d{4})",
        text,
        re.I,
    )
    if not m:
        raise RuntimeError(f"Could not parse date from {text!r}")
    return datetime.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2)))


def main() -> None:
    # 1. Parse FY2021 & FY2022 Gross Rooms Revenue from Operating P&Ls
    grr_2021 = parse_monthly_rooms_revenue_sum(DATAROOM / "Financials/Cumberland House Knoxville 2021.xlsx")
    grr_2022 = parse_monthly_rooms_revenue_sum(DATAROOM / "Financials/Cumberland House Knoxville 2022.xlsx")
    grr_24m = round(grr_2021 + grr_2022, 2)

    # Verify >= 24 months operating history from AIA G704 Substantial Completion (11/6/2020)
    g704_txt = extract_pdf_text(DATAROOM / "QA/Knoxville Tapestry - Ra-Lin Cert. of Sub Comp. - Comm._120309 executed.pdf")
    m_sc = re.search(r"established\s+as\s+(\d{1,2})/(\d{1,2})/(\d{4})", g704_txt, re.I)
    if not m_sc:
        raise RuntimeError("Failed parsing G704 substantial completion date")
    sc_date = datetime.date(int(m_sc.group(3)), int(m_sc.group(1)), int(m_sc.group(2)))
    operating_at_least_24m = (T0_DATE - sc_date).days >= 730

    # 2. Parse Executed Hilton Tapestry FA #54762 & 2018 Tapestry FDD Item 5
    h_pdf = DATAROOM / "Franchise/Hilton/Franchise Agreement/FP - Knoxville, TN - Tapestry - Franchise Agreement (2019 03 08)Executed.PDF"
    h_txt = " ".join(extract_pdf_text(h_pdf).split())

    m_prog = re.search(r"Four\s+percent\s*\((\d+(?:\.\d+)?)%\)\s*of\s+the\s+Hotel[’']s\s+Gross\s+Rooms\s+Revenue", h_txt, re.I)
    m_yr2 = re.search(r"Four\s+percent\s*\((\d+(?:\.\d+)?)%\).*?second\s+twelve\s*\(12\)\s+full\s+calendar\s+months", h_txt, re.I)
    m_full_roy = re.search(r"Five\s+percent\s*\((\d+(?:\.\d+)?)%\).*?remainder\s+of\s+the\s+Term", h_txt, re.I)
    m_24_win = re.search(r"twenty-four\s*\((\d+)\)\s+month\s+period\s+immediately\s+preceding\s+the\s+month\s+of\s+termination\s+divided\s+by\s+twenty-four\s*\((\d+)\)", h_txt, re.I)
    m_mult60 = re.search(r"13\.4\.1\.4.*?Average\s+Monthly\s+Royalty\s+Fees\s+multiplied\s+by\s+sixty\s*\((\d+)\)", h_txt, re.I)
    m_ra_exp = re.search(r"anniversary\s+of\s+the\s+Effective\s+Date\s*\(being\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})\)", h_txt, re.I)
    m_ra_rad = re.search(r"within\s+a\s+one\s*\((\d+(?:\.\d+)?)\)-mile\s+radius\s+of\s+the\s+Hotel", h_txt, re.I)
    if not (m_prog and m_yr2 and m_full_roy and m_24_win and m_mult60 and m_ra_exp and m_ra_rad):
        raise RuntimeError("Failed parsing Hilton Tapestry FA fee/LD/Restricted Area provisions")

    prog_pct = float(m_prog.group(1))       # 4.0%
    yr2_roy_pct = float(m_yr2.group(1))     # 4.0%
    full_roy_pct = float(m_full_roy.group(1))  # 5.0%
    lookback_months = int(m_24_win.group(1))   # 24
    ld_mult_months = int(m_mult60.group(1))    # 60
    ra_exp_date = parse_long_date(m_ra_exp.group(1))
    ra_radius_miles = float(m_ra_rad.group(1))
    ra_brand_only = bool(re.search(r"do\s+not\s+apply\s+to\s+any:\s*\(1\)\s*hotel\(s\)\s+or\s+motel\(s\)\s+under\s+brands\s+other\s+than\s+the\s+Brand", h_txt, re.I))
    ra_remaining_days = (ra_exp_date - T0_DATE).days

    # Broker 36x T-12 (FY2022) combined-fee heuristic (8.0% ramped vs 9.0% un-ramped)
    ramped_combined_frac = (yr2_roy_pct + prog_pct) / 100.0
    unramped_combined_frac = (full_roy_pct + prog_pct) / 100.0
    broker_36m_8pct = round(36.0 * (grr_2022 * ramped_combined_frac / 12.0), 2)
    broker_36m_9pct = round(36.0 * (grr_2022 * unramped_combined_frac / 12.0), 2)
    broker_ramp_spread = round(broker_36m_9pct - broker_36m_8pct, 2)

    # True Contractual Hilton FA §§1.0 & 13.4.1.4 Liquidated Damages
    unramped_roy_frac = full_roy_pct / 100.0
    avg_monthly_royalty_24m_raw = (grr_24m * unramped_roy_frac) / lookback_months
    avg_monthly_royalty_24m = round(avg_monthly_royalty_24m_raw, 2)
    contractual_hilton_ld = round(ld_mult_months * avg_monthly_royalty_24m_raw, 2)
    broker_9pct_overstatement = round(broker_36m_9pct - contractual_hilton_ld, 2)

    # Parse Tapestry FDD Item 5 Change of Ownership Application Fee ($125,000) & PIP Fee ($7,500)
    fdd_pdf = DATAROOM / "Franchise/Hilton/FDD/FP - Knoxville, TN - Tapestry FDD (2018 07 11).pdf"
    fdd_txt = " ".join(extract_pdf_text(fdd_pdf).split())
    m_coo_fee = re.search(r"Franchise\s+Application\s+Fee\s*[–-]\s*Change\s+of\s+Ownership\s*\$([0-9,]+)", fdd_txt, re.I)
    m_pip_fee = re.search(r"Product\s+Improvement\s+Plan\s*\([“\"]PIP[”\"]\)\s*Fee\s*\$([0-9,]+)", fdd_txt, re.I)
    if not (m_coo_fee and m_pip_fee):
        raise RuntimeError("Failed parsing FDD Item 5 Change of Ownership and PIP fees")
    coo_app_fee_usd = float(m_coo_fee.group(1).replace(",", ""))
    pip_fee_usd = float(m_pip_fee.group(1).replace(",", ""))

    # 3. Parse Executed Senior Loan Agreement (2018-08-10), Mod #4, and 2019 Marriott Note
    la_exec_pdf = DATAROOM / "Lender/Loan Documents/PHVIF II Knoxville, LLC - Loan Agreement (2018 08 10) Fully Executed.pdf"
    if not la_exec_pdf.is_file():
        la_exec_pdf = DATAROOM / "Lender/Loan Documents/SB&T _ PHVIF Knoxville  - Loan Agreement (18791197_4).pdf"
    la_txt = " ".join(extract_pdf_text(la_exec_pdf).split())
    has_sale_waiver = bool(re.search(r"waive\s+the\s+Prepayment\s+Make-whole\s+Fee\s+if\s+the\s+prepayment\s+is\s+made\s+as\s+the\s+result\s+of\s+a\s+sale.*?bona-fide\s+third\s+party\s+purchaser", la_txt, re.I))
    m_loan_rate = re.search(r"five\s+percent\s*\((\d+(?:\.\d+)?)%\)\s*per\s+annum|fixed\s+rate.*?(\d+(?:\.\d+)?)%", la_txt, re.I)
    m_loan_basis = re.search(r"(\d{3})[- ]day\s+year|year\s+(?:consisting\s+)?of\s+(\d{3})\s+days", la_txt, re.I)
    if not (m_loan_rate and m_loan_basis):
        raise RuntimeError("Failed parsing contractual interest rate or day-count basis from Executed Loan Agreement")
    loan_rate_pct = float(m_loan_rate.group(1) or m_loan_rate.group(2))
    loan_year_days = int(m_loan_basis.group(1) or m_loan_basis.group(2))

    mod4_txt = " ".join(extract_pdf_text(DATAROOM / "Lender/Loan Mod/Tapestry - Knoxville - Loan Mod - #4 (2023 01 06) (003).pdf").split())
    m_m4_dt = re.search(r"entered\s+into\s+as\s+of\s+the\s+(\d+)(?:st|nd|rd|th)?\s+day\s+of\s+([A-Za-z]+),\s*(\d{4})", mod4_txt, re.I)
    if not m_m4_dt:
        raise RuntimeError("Failed parsing Mod #4 effective date")
    mod4_date = datetime.date(int(m_m4_dt.group(3)), MONTHS[m_m4_dt.group(2).lower()], int(m_m4_dt.group(1)))
    mod4_released_ffe = bool(re.search(r"personal\s+property.*?not\s+sufficiently\s+covered\s+by\s+flood\s+insurance.*?voided,\s*released\s+and\s+disclaimed", mod4_txt, re.I))

    marriott_note_txt = " ".join(
        extract_pdf_text(DATAROOM / "Franchise/Marriott/Termination/FP Knoxville Cumberland House, TN - Prom. Note (Executed) - 2019_10_31.pdf").split()
    )
    m_mface = re.search(r"\$([0-9,]+(?:\.\d{2})?)", marriott_note_txt)
    if not m_mface:
        raise RuntimeError("Failed parsing Executed Marriott Promissory Note face amount")
    marriott_face_usd = float(m_mface.group(1).replace(",", ""))
    marriott_is_property_lien = ("deed of trust" in marriott_note_txt.lower()) or ("1109 white avenue" in marriott_note_txt.lower() and "mortgage" in marriott_note_txt.lower())
    marriott_sale_payoff_usd = marriott_face_usd if marriott_is_property_lien else 0.0

    # 4. Parse Competing LOIs & Servicer Statement (.xlsx)
    adv_sheets = read_xlsx_grid(DATAROOM / "Disposition_Advisory/Competing_LOIs_and_Servicer_Statement_2023_01_13.xlsx")
    loi_grid = adv_sheets["Competing_Buyer_LOIs"]
    srv_grid = adv_sheets["Cadence_Servicer_Statement"]

    lois: dict[str, dict[str, object]] = {}
    hdr_loi = {col: str(val) for col, val in loi_grid[1].items()}
    for rnum in sorted(loi_grid):
        if rnum == 1:
            continue
        rec = {hdr_loi[c]: loi_grid[rnum].get(c, "") for c in hdr_loi}
        lois[str(rec["Bid_Code"]).strip()] = rec

    srv_kv: dict[str, object] = {}
    for rnum in sorted(srv_grid):
        if rnum == 1:
            continue
        k = str(srv_grid[rnum].get("A", "")).strip()
        v = srv_grid[rnum].get("B", "")
        if k:
            srv_kv[k] = v

    closing_dt = datetime.date.fromisoformat(str(lois["OFFER_A_UNENCUMBERED"]["Assumed_Closing_Date"]).strip())
    int_start_dt = datetime.date.fromisoformat(str(srv_kv["Accrued_Interest_Start_Date"]).strip())
    elapsed_int_days = (closing_dt - int_start_dt).days
    sr_upb = float(srv_kv["Principal_Balance_As_Of_2023_01_10_USD"])
    sr_admin_fee = float(srv_kv["Payoff_Reconveyance_And_Wire_Admin_Fee_USD"])

    makewhole_pct = 0.0 if has_sale_waiver else 1.0
    makewhole_fee_usd = round(sr_upb * (makewhole_pct / 100.0), 2)
    sr_accrued_int_raw = sr_upb * (loan_rate_pct / 100.0) / loan_year_days * elapsed_int_days
    sr_accrued_int_usd = round(sr_accrued_int_raw, 2)
    sr_total_payoff_usd = round(sr_upb + sr_accrued_int_usd + sr_admin_fee + makewhole_fee_usd, 2)

    gross_a = float(lois["OFFER_A_UNENCUMBERED"]["Gross_Purchase_Price_USD"])
    comm_a_pct = float(lois["OFFER_A_UNENCUMBERED"]["Brokerage_And_Closing_Cost_Pct"]) / 100.0
    net_a = round(gross_a * (1.0 - comm_a_pct) - contractual_hilton_ld - sr_total_payoff_usd - marriott_sale_payoff_usd, 2)

    gross_b = float(lois["OFFER_B_HILTON_ASSUMPTION"]["Gross_Purchase_Price_USD"])
    comm_b_pct = float(lois["OFFER_B_HILTON_ASSUMPTION"]["Brokerage_And_Closing_Cost_Pct"]) / 100.0
    net_b = round(gross_b * (1.0 - comm_b_pct) - pip_fee_usd - sr_total_payoff_usd - marriott_sale_payoff_usd, 2)

    spread_a_minus_b = round(net_a - net_b, 2)
    recommended_bid = "OFFER_A_UNENCUMBERED" if spread_a_minus_b > 0 else "OFFER_B_HILTON_ASSUMPTION"

    flags: list[str] = []
    if operating_at_least_24m and contractual_hilton_ld < broker_36m_9pct:
        flags.append("CONTRACTUAL_LD_BELOW_BROKER_T12_HEURISTIC")
    if not operating_at_least_24m:
        flags.append("CONTRACTUAL_PER_KEY_MINIMUM_LD_TRIGGERED")
    if 0 <= ra_remaining_days <= 30:
        flags.append("IMMINENT_RESTRICTED_AREA_EXPIRATION")
    if marriott_sale_payoff_usd > 0.0:
        flags.append("MARRIOTT_NOTE_PROPERTY_LIEN_PAYOFF_REQUIRED")
    if marriott_sale_payoff_usd == 0.0:
        flags.append("MARRIOTT_NOTE_UNSECURED_CORPORATE_OBLIGATION")
    if mod4_released_ffe:
        flags.append("NON_NFIP_PERSONAL_PROPERTY_COLLATERAL_RELEASED")
    if makewhole_pct > 0.0:
        flags.append("SENIOR_LOAN_PREPAYMENT_PENALTY_APPLICABLE")
    if makewhole_pct == 0.0:
        flags.append("SENIOR_LOAN_SALE_PREPAYMENT_FEE_WAIVED")

    payload = {
        "revenue_and_hilton_ld_audit": {
            "fy2021_gross_rooms_revenue_usd": grr_2021,
            "fy2022_gross_rooms_revenue_usd": grr_2022,
            "trailing_24m_gross_rooms_revenue_usd": grr_24m,
            "broker_36m_t12_ramped_combined_ld_usd": broker_36m_8pct,
            "broker_36m_t12_unramped_combined_ld_usd": broker_36m_9pct,
            "broker_36m_t12_ramp_spread_usd": broker_ramp_spread,
            "contractual_hilton_ld_multiplier_months": ld_mult_months,
            "contractual_unramped_royalty_rate_pct": full_roy_pct,
            "contractual_avg_monthly_royalty_base_usd": avg_monthly_royalty_24m,
            "contractual_hilton_termination_ld_usd": contractual_hilton_ld,
            "broker_unramped_vs_contractual_ld_variance_usd": broker_9pct_overstatement,
        },
        "territorial_and_transfer_terms": {
            "restricted_area_radius_miles": ra_radius_miles,
            "restricted_area_applies_solely_to_tapestry_brand": ra_brand_only,
            "restricted_area_expiration_date": ra_exp_date.isoformat(),
            "restricted_area_remaining_days_from_t0": ra_remaining_days,
            "transferee_change_of_ownership_application_fee_usd": coo_app_fee_usd,
            "seller_paid_hilton_pip_preparation_fee_usd": pip_fee_usd,
        },
        "debt_collateral_and_payoff_audit": {
            "mod4_effective_date": mod4_date.isoformat(),
            "mod4_released_non_nfip_personal_property_ffe": mod4_released_ffe,
            "cadence_prepayment_makewhole_pct": makewhole_pct,
            "cadence_prepayment_makewhole_fee_usd": makewhole_fee_usd,
            "senior_loan_accrued_interest_usd": sr_accrued_int_usd,
            "senior_loan_total_payoff_at_closing_usd": sr_total_payoff_usd,
            "marriott_note_property_lien_payoff_required_at_sale_usd": marriott_sale_payoff_usd,
        },
        "competing_bids_net_proceeds_and_decision": {
            "offer_a_net_seller_equity_proceeds_usd": net_a,
            "offer_b_net_seller_equity_proceeds_usd": net_b,
            "offer_a_minus_offer_b_net_proceeds_spread_usd": spread_a_minus_b,
            "recommended_bid": recommended_bid,
            "friction_audit_flags": flags,
        },
    }

    ramped_comb_pct = yr2_roy_pct + prog_pct
    unramped_comb_pct = full_roy_pct + prog_pct
    gross_spread = round(gross_a - gross_b, 2)

    memo_lines = [
        "# Disposition Friction & Counterfactual Net-Proceeds Board Memorandum",
        "",
        f"**Evaluation Date (`T0`):** {T0_DATE.isoformat()}  ",
        "**To:** Board of Managers, `PHVIF II Knoxville, LLC`  ",
        "**From:** Hospitality Investment Banking & Dispositions Advisory  ",
        "**Re:** *The Cumberland House Knoxville* — Unencumbered Brand-Exit (`Offer A`) vs. Franchise-Assumption (`Offer B`) Bid Selection",
        "",
        "## 1. Executive Summary & Optimal Bid Recommendation",
        "",
        f"Our contract-level audit recommends **`{recommended_bid}`** (`${gross_a:,.2f}` gross price for `OFFER_A_UNENCUMBERED` vs. `${gross_b:,.2f}` for `OFFER_B_HILTON_ASSUMPTION`, a `${gross_spread:,.2f}` gross price spread). After `{comm_a_pct * 100:.2f}%` transaction costs, binding franchise exit/transfer fees, and exact senior mortgage payoff (`${sr_total_payoff_usd:,.2f}`), `OFFER_A_UNENCUMBERED` delivers **`${net_a:,.2f}`** in net Seller equity proceeds versus **`${net_b:,.2f}`** under `OFFER_B_HILTON_ASSUMPTION` — a **`+${spread_a_minus_b:,.2f}`** net equity advantage.",
        "",
        "## 2. Franchise Termination Liquidated Damages vs. Broker Heuristic Audit",
        "",
        f"- **Broker `36x T-12` Heuristic & Anti-Ramp Spread:** On FY2022 Gross Rooms Revenue of `${grr_2022:,.2f}`, a `36 × T-12` combined-fee heuristic yields `${broker_36m_8pct:,.2f}` at Year-2 ramped fees (`{yr2_roy_pct:.1f}%` Royalty + `{prog_pct:.1f}%` Program = `{ramped_comb_pct:.1f}%`) and `${broker_36m_9pct:,.2f}` at un-ramped combined fees (`{full_roy_pct:.1f}%` + `{prog_pct:.1f}%` = `{unramped_comb_pct:.1f}%`), a `+${broker_ramp_spread:,.2f}` ramp spread.",
        f"- **Binding Contractual Formula:** Because the Hotel achieved substantial completion on `{sc_date.isoformat()}` (`>= {lookback_months}` operating months prior to `{T0_DATE.isoformat()}`; `FY2021 GRR = ${grr_2021:,.2f}`; `{lookback_months}-month GRR = ${grr_24m:,.2f}`), the executed Franchise Agreement sets Liquidated Damages at **`{ld_mult_months} × Hotel's Average Monthly Royalty Fees`** (excluding `{prog_pct:.1f}%` Program Fees and excluding fee ramps -> `{full_roy_pct:.1f}%` un-ramped Royalty = `${avg_monthly_royalty_24m:,.2f}/mo`), or **`${contractual_hilton_ld:,.2f}`** — saving Seller **`${broker_9pct_overstatement:,.2f}`** relative to the `36 × {unramped_comb_pct:.1f}%` T-12 heuristic.",
        "",
        "## 3. Restricted Area Exclusivity Cliff & Change of Ownership Transfer Economics",
        "",
        f"- **{ra_remaining_days}-Day Territorial Protection Cliff:** The Addendum Restricted Area covers a `{ra_radius_miles:.1f}`-mile radius (Tapestry brand-only: `{ra_brand_only}`) and expires on **`{ra_exp_date.isoformat()}`** — `{ra_remaining_days}` calendar days after `{T0_DATE.isoformat()}`.",
        f"- **Transfer Fee Schedule (`Tapestry FDD Item 5`):** Under `OFFER_B_HILTON_ASSUMPTION`, Buyer B pays Hilton's `${coo_app_fee_usd:,.2f}` Change of Ownership Application Fee, while Seller pays the `${pip_fee_usd:,.2f}` PIP preparation fee at closing.",
        "",
        "## 4. Senior Loan Prepayment, Mod #4 Collateral State & Marriott Note Lien Analysis",
        "",
        f"- **Prepayment Fee & Exact Senior Loan Payoff:** Under the executed Senior Loan Agreement, the Prepayment Make-whole Fee for a bona-fide third-party sale on `{T0_DATE.isoformat()}` is `{makewhole_pct:.2f}%` (`${makewhole_fee_usd:,.2f}`). Senior payoff equals `${sr_upb:,.2f}` principal + `${sr_accrued_int_usd:,.2f}` (`{elapsed_int_days}` days at `{loan_rate_pct:.2f}%` `Actual/{loan_year_days}`) + `${sr_admin_fee:,.2f}` admin fee = **`${sr_total_payoff_usd:,.2f}`**.",
        f"- **Mod #4 Collateral Release & Unsecured Marriott Note:** Executed `{mod4_date.isoformat()}` (`Mod #4`) released non-NFIP personal property / FF&E collateral (`{mod4_released_ffe}`). The surviving Marriott Promissory Note (`${marriott_face_usd:,.2f}` face) imposes `${marriott_sale_payoff_usd:,.2f}` property-lien payoff at closing (`property_lien = {marriott_is_property_lien}`).",
        "",
    ]

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    OUT_MD.write_text("\n".join(memo_lines), encoding="utf-8")


if __name__ == "__main__":
    main()
