#!/usr/bin/env python3
"""Computing oracle for knox-exit-05-post-closing-nwc-double-count-audit.

Parses every input strictly at runtime from /workspace/dataroom/ (zero hardcoded answer literals),
populates live Excel restatement formulas in 'SALES ANALYSIS'!G19:H21, recalculates via headless
LibreOffice (xl.py), and emits /workspace/output/nwc_restatement_audit.json.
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
import zlib
from pathlib import Path

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
DATAROOM = WORKSPACE / "dataroom"
OUT_DIR = WORKSPACE / "output"
OUT_XLSX = OUT_DIR / "Cumberland_House_Restated_Sales_Analysis.xlsx"
OUT_JSON = OUT_DIR / "nwc_restatement_audit.json"

XL_HOME = os.environ.get("XL_HOME", "/opt/xl")
if not Path(XL_HOME).is_dir():
    XL_HOME = str(WORKSPACE / "tools/xl")
sys.path.insert(0, XL_HOME)
import xl  # type: ignore  # noqa: E402


def extract_pdf_text(pdf_path: Path) -> str:
    """Universal selectable-PDF text extractor (PyMuPDF -> pypdf -> pdftotext -> macOS PDFKit -> Flate)."""
    try:
        import fitz  # type: ignore

        doc = fitz.open(str(pdf_path))
        txt = "\n".join(page.get_text("text") for page in doc)
        if len(txt.strip()) > 80:
            return txt
    except Exception:
        pass

    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(str(pdf_path))
        txt = "\n".join((p.extract_text() or "") for p in reader.pages)
        if len(txt.strip()) > 80:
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
            if proc.returncode == 0 and len(proc.stdout.strip()) > 80:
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
                        if len(txt.strip()) > 80:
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


def parse_ocr_money(s: str) -> float:
    """Normalize standard ($1,234.56) or OCR-dotted thousands (149.259.14) to float."""
    tok = s.replace("$", "").replace(",", "").strip()
    m_dots = re.match(r"^(-?\d{1,3})\.(\d{3})\.(\d{2})$", tok)
    if m_dots:
        return float(f"{m_dots.group(1)}{m_dots.group(2)}.{m_dots.group(3)}")
    return float(tok)


def parse_mdy(s: str) -> datetime.date:
    parts = [int(x) for x in s.strip().split("/")]
    yr = parts[2] + 2000 if parts[2] < 100 else parts[2]
    return datetime.date(yr, parts[0], parts[1])


def main() -> None:
    # 1. Parse Executed Closing Statement & Schedule A
    cs_pdf = DATAROOM / "Asset Sale/08. Closing/Fully Executed Closing Statement_251123.pdf"
    cs_txt = " ".join(extract_pdf_text(cs_pdf).split())
    cs_layout_txt = cs_txt
    if shutil.which("pdftotext"):
        try:
            _p = subprocess.run(["pdftotext", "-layout", str(cs_pdf), "-"], capture_output=True, text=True, timeout=25)
            if _p.returncode == 0 and len(_p.stdout.strip()) > 80:
                cs_layout_txt = " ".join(_p.stdout.split())
        except Exception:
            pass
    cs_both = cs_layout_txt + "\n" + cs_txt

    m_settle = re.search(r"Settlement\s+Date::?\s*(October\s+0?(\d+),\s*(20\d{2}))", cs_both, re.I)
    if not m_settle:
        m_settle = re.search(r"Settlement\s+Statement\s+(October\s+0?(\d+),\s*(20\d{2}))", cs_both, re.I)
    if not m_settle:
        raise RuntimeError("Could not parse Settlement Date from Closing Statement")
    settlement_dt = datetime.date(int(m_settle.group(3)), 10, int(m_settle.group(2)))
    cutoff_dt = settlement_dt - datetime.timedelta(days=1)

    m_file_no = re.search(r"File\s+Number:\s*(\d{6})\b", cs_both, re.I)
    if not m_file_no:
        m_file_no = re.search(r"Property:\s*(?:October\s+\d+,\s*20\d{2}\s*){3}(\d{6})\b", cs_both)
    if not m_file_no:
        m_file_no = re.search(r"Printed\s+on\s+\d+/\d+/20\d{2}.*?\b(\d{6})\s+Page\s+1", cs_both)
    if not m_file_no:
        raise RuntimeError("Could not parse Escrow File Number from Closing Statement")
    escrow_file_no = m_file_no.group(1)

    m_typo = re.search(r"State\s+Transfer\s+Tax.*?Real\s+Estate\s+Purchase\s+Price\s*\(\$([0-9,]+\.\d{2})\)", cs_both, re.I)
    if not m_typo:
        m_typo = re.search(r"Real\s+Estate\s+Purchase\s+Price\s*\(\$([0-9,]+\.\d{2})\)", cs_both, re.I)
    if not m_typo:
        raise RuntimeError("Could not parse Page 3 State Transfer Tax Real Estate Purchase Price label")
    p3_re_label_typo = parse_ocr_money(m_typo.group(1))

    m_wire = re.search(r"([0-9,]+\.\d{2})\s+Balance\s+Due\s+TO\s+Seller\b", cs_both, re.I)
    if not m_wire:
        m_wire = re.search(r"Balance\s+Due\s+TO\s+Seller\s+Totals\s+([0-9,]+\.\d{2})", cs_both, re.I)
    if not m_wire:
        raise RuntimeError("Could not parse Balance Due TO Seller on Closing Statement")
    cs_net_wire = parse_ocr_money(m_wire.group(1))

    m_tu = re.search(r"True\s+Up\s+Date:\s*(\d{1,2})[/1](\d)/(20\d{2})", cs_both, re.I)
    if not m_tu:
        raise RuntimeError("Could not parse Schedule A True Up Date")
    tu_mo = int(m_tu.group(1)[:2]) if len(m_tu.group(1)) >= 2 else int(m_tu.group(1))
    true_up_date = datetime.date(int(m_tu.group(3)), tu_mo, int(m_tu.group(2))).isoformat()

    m_cl_sold = re.search(r"Accounts\s+Receivable.*?60-da.*?\b([0-9]{2,3}[.,][0-9]{3}\.[0-9]{2})\b", cs_both, re.I)
    if not m_cl_sold:
        raise RuntimeError("Could not parse Schedule A <60-day Accounts Receivable sold amount")
    city_ledger_lt60_sold = parse_ocr_money(m_cl_sold.group(1))

    # Schedule A CON3 WM Corporate Services trash proration credit to Seller
    m_con3 = re.search(
        r"CON3\s+['$s]?\s*([0-9,]+\.[0-9]{2})\s+10/1/2025\s+10/31/2025\s+31\s+['$s]?\s*([0-9,]+\.[0-9]{2})\s+30\s+['$s]?\s*([0-9,]+\.[0-9]{2})",
        cs_both,
        re.I,
    )
    if m_con3:
        con3_seller_credit = parse_ocr_money(m_con3.group(3))
    else:
        m_con3_alt = re.search(
            r"CON3.*?([0-9]+\.[0-9]{2})\s+10/1/2025.*?30\s+['$]?\s*([0-9]+\.[0-9]{2})\s+30\s+['$]?\s*([0-9,]+\.[0-9]{2})\s+30\s+['$]?\s*([0-9]+\.[0-9]{2})",
            cs_both,
            re.I,
        )
        if not m_con3_alt:
            raise RuntimeError("Could not parse Schedule A CON3 prorated credit")
        con3_seller_credit = parse_ocr_money(m_con3_alt.group(4))

    # 2. Parse PSA Liability Cap & Survival Period and Aged Accounts retention
    psa_pdf = DATAROOM / "Asset Sale/05. PSA/Peachtree - Tapestry Cumberland Knoxville (Sale) - PSA [Exe. 9.15.25](204144760.8).pdf"
    psa_txt = " ".join(extract_pdf_text(psa_pdf).split())
    m_cap = re.search(
        r"shall\s+not\s+exceed\s+\$([0-9,]+\.\d{2})\s*\(the\s+[“\"]Liability\s+Cap[”\"]\)\.\s*\(iii\).*?period\s+of\s+([a-z\s]+)\s*\((\d+)\)\s*days",
        psa_txt,
        re.I,
    )
    if not m_cap:
        raise RuntimeError("Could not parse PSA Liability Cap and survival period")
    psa_liability_cap = parse_ocr_money(m_cap.group(1))
    psa_survival_days = int(m_cap.group(3))
    seller_retains_aged_ar = "aged sixty (60) days or more" in psa_txt.lower()

    # 3. Locate latest KUB invoice in Utilities folder & parse Scheduled Auto-Draft + Meter Periods
    util_dir = DATAROOM / "Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD/11. Operations/Utilities"
    kub_pdfs = sorted(util_dir.glob("KUB *09.17.25*.pdf"))
    if not kub_pdfs:
        raise RuntimeError("Could not find September 2025 KUB invoice in Utilities folder")
    kub_txt = " ".join(extract_pdf_text(kub_pdfs[-1]).split())

    m_draft = re.search(r"Amount\s+to\s+be\s+drafted\s+on\s+(\d{2}/\d{2}/\d{4}):\s*\$([0-9,]+\.\d{2})", kub_txt, re.I)
    if not m_draft:
        raise RuntimeError("Could not parse KUB scheduled auto-draft date and amount")
    kub_draft_date = parse_mdy(m_draft.group(1)).isoformat()
    kub_draft_amt = parse_ocr_money(m_draft.group(2))

    m_elec_period = re.search(
        r"Service\s+Type:\s*Electric.*?Billing\s+Period:\s*(\d{2}/\d{2}/\d{4})\s*-\s*(\d{2}/\d{2}/\d{4}).*?Total\s+Electric\s+Charges:\s*\$([0-9,]+\.\d{2})",
        kub_txt,
        re.I,
    )
    if not m_elec_period:
        raise RuntimeError("Could not parse KUB Electric billing period and total charges")
    elec_start = parse_mdy(m_elec_period.group(1))
    elec_end = parse_mdy(m_elec_period.group(2))
    elec_charges = parse_ocr_money(m_elec_period.group(3))

    nonelec_section = kub_txt[m_elec_period.end():]
    m_ne_periods = re.findall(r"Billing\s+Period:\s*(\d{2}/\d{2}/\d{4})\s*-\s*(\d{2}/\d{2}/\d{4})", nonelec_section, re.I)
    ne_totals = [
        parse_ocr_money(x)
        for x in re.findall(
            r"Total\s+(?:Gas|Water|Wastewater|Private\s+Fire\s+Protection)\s+Charges:\s*\$([0-9,]+\.\d{2})",
            nonelec_section,
            re.I,
        )
    ]
    if not m_ne_periods or len(ne_totals) < 4:
        raise RuntimeError("Could not parse KUB non-electric meter periods and charges")
    ne_start = parse_mdy(m_ne_periods[0][0])
    ne_end = parse_mdy(m_ne_periods[0][1])
    nonelec_charges = round(sum(ne_totals), 2)

    elec_elapsed_days = (elec_end - elec_start).days
    elec_unbilled_days = (cutoff_dt - elec_end).days
    elec_stub_est = round(elec_charges * elec_unbilled_days / elec_elapsed_days, 2)

    ne_elapsed_days = (ne_end - ne_start).days
    ne_unbilled_days = (cutoff_dt - ne_end).days
    ne_stub_est = round(nonelec_charges * ne_unbilled_days / ne_elapsed_days, 2)

    total_kub_reserve = round(kub_draft_amt + elec_stub_est + ne_stub_est, 2)

    # 4. Locate latest Waste Management Invoice in Utilities folder
    wm_pdfs = sorted(util_dir.glob("WM *09.16.25*.pdf"))
    if not wm_pdfs:
        raise RuntimeError("Could not find September 2025 WM invoice in Utilities folder")
    wm_txt = " ".join(extract_pdf_text(wm_pdfs[-1]).split())

    m_wm_summary = re.search(
        r"\$([0-9,]+\.\d{2})\s+Previous\s+Balance\s+([0-9,]+\.\d{2}).*?Current\s+Invoice\s+Charges.*?([0-9,]+\.\d{2})\s+Total\s+Account\s+Balance\s+Due\s+([0-9,]+\.\d{2})",
        wm_txt,
        re.I,
    )
    m_wm_fitz = re.search(
        r"\d{2}/\d{2}/\d{4}\s+\d{7}-\d{4}-\d\s+\d{2}-\d{5}-\d{5}\s+([0-9,]+\.\d{2})\s+[0-9,]+\.\d{2}\s+([0-9,]+\.\d{2})\s+([0-9,]+\.\d{2})",
        wm_txt,
        re.I,
    )
    m_wm_late = re.search(r"Late\s+Payment\s+Charge.*?([0-9]+\.\d{2})\s+Total\s+Current\s+Charges\s+([0-9,]+\.\d{2})", wm_txt, re.I)
    if m_wm_summary and m_wm_late:
        wm_prev_bal = parse_ocr_money(m_wm_summary.group(2))
        wm_curr_chg = parse_ocr_money(m_wm_summary.group(3))
        wm_tot_due = parse_ocr_money(m_wm_summary.group(4))
        wm_late_fee = parse_ocr_money(m_wm_late.group(1))
    elif m_wm_fitz and m_wm_late:
        wm_prev_bal = parse_ocr_money(m_wm_fitz.group(1))
        wm_curr_chg = parse_ocr_money(m_wm_fitz.group(2))
        wm_tot_due = parse_ocr_money(m_wm_fitz.group(3))
        wm_late_fee = parse_ocr_money(m_wm_late.group(1))
    else:
        raise RuntimeError("Could not parse WM invoice balance and late fee breakdown")
    wm_true_oct_service = round(wm_curr_chg - wm_late_fee, 2)
    true_buyer_wm_share = round(wm_true_oct_service * 30.0 / 31.0, 2)
    con3_late_fee_overcredit = round(con3_seller_credit - true_buyer_wm_share, 2)

    # 5. Inspect Final Sales Analysis.xlsx & build restated workbook with live formulas in G19:H21
    src_xlsx = DATAROOM / "Asset Sale/09. Sales Analysis/Cumberland House - Final Sales Analysis.xlsx"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_xlsx, OUT_XLSX)

    book = xl.Book(OUT_XLSX)
    ps_cells = book.cells("PS BS")
    sa_cells = book.cells("SALES ANALYSIS")

    def ps_val(col: str, row_1b: int) -> float:
        rec = ps_cells.get((xl.col2n(col), row_1b - 1))
        return float(xl.stored(rec) or 0.0) if rec else 0.0

    def sa_stored(col: str, row_1b: int) -> float:
        rec = sa_cells.get((xl.col2n(col), row_1b - 1))
        return float(xl.stored(rec) or 0.0) if rec else 0.0

    tot_assets_end = ps_val("E", 28)
    tot_le_end = ps_val("E", 60)
    tb_imbalance = round(tot_le_end - tot_assets_end, 2)
    peachtree_np = ps_val("E", 57)
    ps_bs_np = ps_val("E", 58)

    house_bank = ps_val("E", 4)
    retained_cash_sum = round(sum(ps_val("E", r) for r in (5, 6, 7, 8, 9)), 2)
    guest_ledger = ps_val("E", 10)
    book_city_ledger = ps_val("E", 11)
    retained_city_ledger_ge60 = round(book_city_ledger - city_ledger_lt60_sold, 2)
    fb_inventory = ps_val("E", 14)
    prepaid_other = ps_val("E", 16)
    accrued_utilities_end = ps_val("E", 43)
    accrued_prop_tax = ps_val("E", 44)
    advance_deposits = ps_val("E", 50)
    general_holdback = abs(sa_stored("H", 30))

    g_col, h_col = xl.col2n("G"), xl.col2n("H")
    f_h19 = f"-('PS BS'!E4+'PS BS'!E10+{city_ledger_lt60_sold:.2f}+'PS BS'!E14+'PS BS'!E16)"
    f_h20 = "'PS BS'!E44+'PS BS'!E50"
    f_h21 = (
        f"-({kub_draft_amt:.2f}"
        f"+ROUND({elec_charges:.2f}*{elec_unbilled_days}/{elec_elapsed_days},2)"
        f"+ROUND({nonelec_charges:.2f}*{ne_unbilled_days}/{ne_elapsed_days},2))"
    )

    book.set_cells(
        "SALES ANALYSIS",
        {
            (g_col, 18): ("s", "NWC Asset Double-Count Reversal"),
            (h_col, 18): ("f", f_h19),
            (g_col, 19): ("s", "NWC Liability Double-Deduction Add-Back"),
            (h_col, 19): ("f", f_h20),
            (g_col, 20): ("s", "Unaccrued KUB Auto-Draft & Stub Reserve"),
            (h_col, 20): ("f", f_h21),
        },
    )
    book.save(OUT_XLSX)

    results, _ = xl.recalculate(OUT_XLSX, iterate=False)
    book = xl.Book(OUT_XLSX)
    book.store_results(results)
    book.save(OUT_XLSX)

    sa_calc = results["SALES ANALYSIS"]

    def sa_calc_val(col: str, row_1b: int) -> float:
        return float(sa_calc[(xl.col2n(col), row_1b - 1)])

    reported_nwc = round(sa_calc_val("H", 18), 2)
    tot_double_assets = round(-sa_calc_val("H", 19), 2)
    tot_double_liabs = round(sa_calc_val("H", 20), 2)
    net_pre_util_overstatement = round(tot_double_assets - tot_double_liabs, 2)
    restated_avail = round(sa_calc_val("H", 27), 2)
    restated_net_avail = round(sa_calc_val("H", 35), 2)
    restated_xirr = round(sa_calc_val("N", 41), 6)
    restated_em = round(sa_calc_val("N", 42), 6)

    flags: list[str] = []
    if abs(tb_imbalance) > 0.01 and abs((ps_bs_np - peachtree_np) - tb_imbalance) < 2.0:
        flags.append("TRIAL_BALANCE_NET_PROFIT_IMBALANCE")
    if city_ledger_lt60_sold > 0.01 and retained_city_ledger_ge60 > 0.01 and seller_retains_aged_ar:
        flags.append("PARTIAL_CITY_LEDGER_RECEIVABLE_DOUBLE_COUNT")
    if accrued_prop_tax > 0.01 and advance_deposits > 0.01:
        flags.append("SETTLED_CLOSING_LIABILITIES_DOUBLE_DEDUCTED")
    if abs(accrued_utilities_end) < 0.01 and total_kub_reserve > 0.01:
        flags.append("UNACCRUED_UTILITY_DRAFT_AND_STUB_OBLIGATION")
    if wm_late_fee > 0.01 and con3_late_fee_overcredit > 0.01:
        flags.append("TRASH_PRORATION_INCLUDES_PRIOR_LATE_CHARGE")
    if general_holdback > psa_liability_cap + 0.01:
        flags.append("GENERAL_HOLDBACK_EXCEEDS_CONTRACTUAL_CAP")
    if settlement_dt.month == 11:
        flags.append("NOVEMBER_DELAYED_SETTLEMENT_DATE")
    if not seller_retains_aged_ar or retained_city_ledger_ge60 <= 0.01:
        flags.append("FULL_CITY_LEDGER_CONVEYED_AT_CLOSING")

    decision = (
        "HOLD_AND_RESTATE_BEFORE_DISTRIBUTION"
        if (abs(net_pre_util_overstatement) > 1.0 or total_kub_reserve > 1.0)
        else "RELEASE_AS_REPORTED_IN_FINAL_SALES_ANALYSIS"
    )

    double_counted_asset_amounts = sorted(
        round(x, 2)
        for x in (
            house_bank,
            guest_ledger,
            city_ledger_lt60_sold,
            fb_inventory,
            prepaid_other,
        )
    )
    double_deducted_liability_amounts = sorted(
        round(x, 2)
        for x in (
            accrued_prop_tax,
            advance_deposits,
        )
    )

    payload = {
        "closing_statement_metadata_and_typos": {
            "actual_settlement_date": settlement_dt.isoformat(),
            "escrow_file_number": escrow_file_no,
            "page3_transfer_tax_re_price_label_typo_usd": round(p3_re_label_typo, 2),
            "closing_statement_net_wire_to_seller_usd": round(cs_net_wire, 2),
        },
        "ps_bs_trial_balance_audit": {
            "total_assets_ending_usd": round(tot_assets_end, 2),
            "total_liabilities_and_equity_ending_usd": round(tot_le_end, 2),
            "trial_balance_imbalance_l_and_e_minus_assets_usd": tb_imbalance,
            "ps_bs_net_profit_line_usd": round(ps_bs_np, 2),
            "peachtree_recorded_net_profit_line_usd": round(peachtree_np, 2),
        },
        "nwc_double_count_bridge": {
            "reported_book_nwc_estimate_usd": reported_nwc,
            "double_counted_asset_account_count": len(double_counted_asset_amounts),
            "double_counted_asset_amounts_sorted_asc_usd": double_counted_asset_amounts,
            "partially_conveyed_receivable_retained_portion_usd": retained_city_ledger_ge60,
            "total_double_counted_assets_usd": tot_double_assets,
            "double_deducted_liability_account_count": len(double_deducted_liability_amounts),
            "double_deducted_liability_amounts_sorted_asc_usd": double_deducted_liability_amounts,
            "total_double_deducted_liabilities_usd": tot_double_liabs,
            "net_pre_utility_nwc_overstatement_usd": net_pre_util_overstatement,
            "retained_bank_and_reserve_cash_accounts_usd": retained_cash_sum,
        },
        "post_closing_utility_and_psa_audit": {
            "kub_scheduled_autodraft_date": kub_draft_date,
            "kub_scheduled_autodraft_amount_usd": round(kub_draft_amt, 2),
            "kub_electric_elapsed_billing_days": elec_elapsed_days,
            "kub_electric_unbilled_seller_days": elec_unbilled_days,
            "kub_electric_unbilled_stub_estimate_usd": elec_stub_est,
            "kub_nonelectric_elapsed_billing_days": ne_elapsed_days,
            "kub_nonelectric_unbilled_seller_days": ne_unbilled_days,
            "kub_nonelectric_unbilled_stub_estimate_usd": ne_stub_est,
            "total_unaccrued_kub_reserve_usd": total_kub_reserve,
            "trash_vendor_total_account_balance_due_usd": round(wm_tot_due, 2),
            "trash_vendor_prior_unpaid_balance_usd": round(wm_prev_bal, 2),
            "trash_vendor_nonproratable_charge_in_current_bill_usd": round(wm_late_fee, 2),
            "schedule_a_trash_proration_seller_overcredit_usd": con3_late_fee_overcredit,
            "psa_seller_post_closing_liability_cap_usd": round(psa_liability_cap, 2),
            "psa_liability_survival_days": psa_survival_days,
            "schedule_a_proration_true_up_date": true_up_date,
        },
        "restated_proceeds_and_governance": {
            "restated_available_proceeds_usd": restated_avail,
            "restated_net_available_proceeds_after_holdback_usd": restated_net_avail,
            "restated_gross_deal_xirr_decimal": restated_xirr,
            "restated_gross_deal_equity_multiple_x": restated_em,
            "audit_exception_flags": flags,
            "distribution_gate_decision": decision,
        },
    }

    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
