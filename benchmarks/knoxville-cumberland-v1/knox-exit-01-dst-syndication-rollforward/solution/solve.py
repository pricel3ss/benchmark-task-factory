#!/usr/bin/env python3
"""Computing oracle for knox-exit-01-dst-syndication-rollforward.

Parses every structuring parameter strictly at runtime from the September 2024 Capital Markets Term
Sheet (.md) and senior loan 5th Amendment (.pdf) in /workspace/dataroom/ (zero hardcoded answer
literals), updates the September 2024 DST working draft (.xlsm) via OOXML-preserving xl.Book,
converges circular bridge-carry capitalization via headless LibreOffice (xl.recalculate(..., iterate=True)),
and emits /workspace/output/TAP_Knoxville_DST_Model_2024_09.xlsm and /workspace/output/dst_syndication_memo.json.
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
OUT_XLSM = OUT_DIR / "TAP_Knoxville_DST_Model_2024_09.xlsm"
OUT_JSON = OUT_DIR / "dst_syndication_memo.json"

XL_HOME = os.environ.get("XL_HOME", "/opt/xl")
if not Path(XL_HOME).is_dir():
    XL_HOME = str(WORKSPACE / "tools/xl")
sys.path.insert(0, XL_HOME)
import xl  # type: ignore  # noqa: E402

MONTH_MAP = {
    "january": 1, "february": 2, "march": 3, "april": 4,
    "may": 5, "june": 6, "july": 7, "august": 8,
    "september": 9, "october": 10, "november": 11, "december": 12,
}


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


def iso_to_excel_serial(iso_date: str) -> float:
    dt = datetime.date.fromisoformat(iso_date.strip())
    return float((dt - datetime.date(1899, 12, 30)).days)


def parse_money(s: str) -> float:
    return float(s.replace("$", "").replace(",", "").strip())


def parse_pct_decimal(s: str) -> float:
    return round(float(s.replace("%", "").strip()) / 100.0, 8)


def parse_long_date(month_name: str, day_str: str, year_str: str) -> str:
    return datetime.date(int(year_str), MONTH_MAP[month_name.lower()], int(day_str)).isoformat()


def must_match(pattern: str, text: str, label: str) -> re.Match[str]:
    m = re.search(pattern, text, re.I | re.M)
    if not m:
        raise RuntimeError(f"Failed to parse {label!r} from term sheet / document")
    return m


def main() -> None:
    # 1. Locate and parse the September 2024 Capital Markets Term Sheet
    ts_files = sorted(DATAROOM.rglob("*Term_Sheet*2024*.md"))
    if not ts_files:
        raise RuntimeError("Could not locate September 2024 Capital Markets Term Sheet in dataroom")
    ts_txt = ts_files[-1].read_text(encoding="utf-8")

    pricing_guidance = parse_money(must_match(r"Broker Pricing Guidance:\*\*\s*`\$([0-9,]+(?:\.\d+)?)`", ts_txt, "pricing_guidance").group(1))
    purchase_price = parse_money(must_match(r"DST Purchase Price Paid to Fund II Seller:\*\*\s*`\$([0-9,]+(?:\.\d+)?)`", ts_txt, "purchase_price").group(1))
    dd_iso = must_match(r"Due Diligence Commencement Date:\*\*\s*`(\d{4}-\d{2}-\d{2})`", ts_txt, "dd_date").group(1)
    close_iso = must_match(r"Projected DST Closing / Purchase Date:\*\*\s*`(\d{4}-\d{2}-\d{2})`", ts_txt, "close_date").group(1)
    hold_years = float(must_match(r"DST Venture Hold Period:\*\*\s*`(\d+)`\s*years", ts_txt, "hold_years").group(1))
    acq_fee_rate = parse_pct_decimal(must_match(r"Sponsor Acquisition Fee Rate:\*\*\s*`([0-9.]+%)`", ts_txt, "acq_fee_rate").group(1))
    misc_per_key_fee = parse_money(must_match(r"Miscellaneous Per-Key Closing Fee Allowance:\*\*\s*`\$([0-9,]+(?:\.\d+)?)`", ts_txt, "misc_per_key").group(1))
    addl_reserves = parse_money(must_match(r"Additional Upfront Trust Reserves Funded at Closing:\*\*\s*`\$([0-9,]+(?:\.\d+)?)`", ts_txt, "addl_reserves").group(1))
    load_rate = parse_pct_decimal(must_match(r"Upfront DST Syndication & Offering Load Rate:\*\*\s*`([0-9.]+%)`", ts_txt, "load_rate").group(1))
    exit_cap_rate = parse_pct_decimal(must_match(r"Terminal Valuation Exit Cap Rate[^:]*:\*\*\s*`([0-9.]+%)`", ts_txt, "exit_cap").group(1))

    ameris_rate = parse_pct_decimal(must_match(r"Ameris Bank Bridge Interest Rate:\*\*\s*`([0-9.]+%)`", ts_txt, "ameris_rate").group(1))
    peachtree_rate = parse_pct_decimal(must_match(r"Peachtree Co-Bridge Equity Interest Rate:\*\*\s*`([0-9.]+%)`", ts_txt, "peachtree_rate").group(1))
    bridge_points = parse_money(must_match(r"Upfront Bridge Facility Points:\*\*\s*`\$([0-9,]+(?:\.\d+)?)`", ts_txt, "bridge_points").group(1))
    bridge_expenses = parse_money(must_match(r"Bridge Legal & Administrative Expenses:\*\*\s*`\$([0-9,]+(?:\.\d+)?)`", ts_txt, "bridge_expenses").group(1))
    interest_reserve = parse_money(must_match(r"Bridge Interest Reserve:\*\*\s*`\$([0-9,]+(?:\.\d+)?)`", ts_txt, "interest_reserve").group(1))

    monthly_sales: dict[int, float] = {}
    for mo_idx in range(1, 8):
        m_mo = must_match(rf"Month\s+{mo_idx}:\*\*\s*`\$([0-9,]+(?:\.\d+)?)`", ts_txt, f"month_{mo_idx}_sales")
        monthly_sales[mo_idx] = parse_money(m_mo.group(1))

    init_ffe_rate = parse_pct_decimal(must_match(r"Initial Pre-Renovation Years[^:]*:\*\*\s*`([0-9.]+%)`", ts_txt, "init_ffe").group(1))
    yr3_ffe_rate = parse_pct_decimal(must_match(r"Year 3 \(2027 Renovation Year\):\*\*\s*`([0-9.]+%)`", ts_txt, "yr3_ffe").group(1))
    post_ffe_rate = parse_pct_decimal(must_match(r"Post-Renovation Years[^:]*:\*\*\s*`([0-9.]+%)`", ts_txt, "post_ffe").group(1))
    soft_goods_per_key = int(round(parse_money(must_match(r"7-Year Soft-Goods Refresh Budget:\*\*.*?`\$([0-9,]+(?:\.\d+)?)`\s*per\s*key", ts_txt, "soft_goods_per_key").group(1))))
    unavail_months = float(must_match(r"Length of Unavailability`\s*in the market displacement block to\s*`([0-9.]+)`\s*months", ts_txt, "unavail_months").group(1))

    amf_rates: list[float] = []
    mt_rates: list[float] = []
    for yr in range(1, 11):
        m_yr = must_match(
            rf"\|\s*\*\*Year\s+{yr}(?:\s*\([^)]*\))?\*\*\s*\|\s*`([0-9.]+%)`\s*\|\s*`([0-9.]+%)`\s*\|",
            ts_txt,
            f"amf_mt_year_{yr}",
        )
        amf_rates.append(parse_pct_decimal(m_yr.group(1)))
        mt_rates.append(parse_pct_decimal(m_yr.group(2)))

    disp_fee_pct = int(round(float(must_match(r"Subordinate\s+`([0-9.]+)%`\s+Disposition-Fee", ts_txt, "disp_fee_pct").group(1))))

    # 2. Parse Cadence Bank 5th Amendment (07.27.2023) for maturity & prepayment make-whole clause
    amend5_files = sorted(DATAROOM.rglob("*5th Amendment*Executed*.pdf"))
    if not amend5_files:
        raise RuntimeError("Could not locate executed 5th Amendment PDF in dataroom")
    amend5_txt = " ".join(extract_pdf_text(amend5_files[-1]).split())

    m_mat = must_match(r"Maturity\s+Date\s+is\s+extended\s+to\s+([A-Za-z]+)\s+(\d{1,2}),\s*(20\d{2})", amend5_txt, "5th_amend_maturity")
    cadence_maturity_iso = parse_long_date(m_mat.group(1), m_mat.group(2), m_mat.group(3))

    m_mw = must_match(r"Prepayment\s+Make-whole\s+Fee\s+payable.*?equal\s+to\s+[a-z\s-]*\((\d+(?:\.\d+)?%)\)", amend5_txt, "5th_amend_makewhole_rate")
    cadence_makewhole_rate = parse_pct_decimal(m_mw.group(1))

    m_free = must_match(r"No\s+Prepayment\s+Make-whole\s+Fee\s+shall\s+be\s+due.*?from\s+and\s+after\s+([A-Za-z]+)\s+(\d{1,2}),\s*(20\d{2})", amend5_txt, "5th_amend_free_date")
    cadence_free_window_iso = parse_long_date(m_free.group(1), m_free.group(2), m_free.group(3))
    days_to_open_window = (datetime.date.fromisoformat(cadence_free_window_iso) - datetime.date.fromisoformat(close_iso)).days
    waiver_requires_bona_fide_3p = "bona-fide third party purchaser" in amend5_txt.lower()

    # 3. Copy September 2024 working draft .xlsm and apply all roll-forward edits via xl.Book (preserving VBA!)
    draft_files = sorted(DATAROOM.rglob("*DST Working Draft (2024 09)*.xlsm"))
    if not draft_files:
        raise RuntimeError("Could not locate September 2024 DST Working Draft .xlsm in dataroom")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(draft_files[-1], OUT_XLSM)

    wb = xl.Book(OUT_XLSM)
    cols_10yr = ["C", "D", "E", "F", "G", "H", "I", "J", "K", "L"]

    updates_by_sheet: dict[str, dict[str, tuple[str, object]]] = {
        "Scenarios": {
            "E16": ("n", acq_fee_rate),
            "E28": ("n", init_ffe_rate),
            "E29": ("n", post_ffe_rate),
            "E35": ("n", hold_years),
        },
        "Assumptions": {
            "D7": ("n", pricing_guidance),
            "D9": ("n", purchase_price),
            "D10": ("f", "'Ameris Carry'!D29"),
            "D11": ("n", addl_reserves),
            "B20": ("n", misc_per_key_fee),
            "B22": ("n", load_rate),
            "E26": ("n", iso_to_excel_serial(dd_iso)),
            "E27": ("n", iso_to_excel_serial(close_iso)),
            "B62": ("n", exit_cap_rate),
            "I62": ("f", "'Inv Analysis'!P36+'Inv Analysis'!M25+'Inv Analysis'!M29+'Inv Analysis'!M30"),
        },
        "Ameris Carry": {
            "I5": ("n", ameris_rate),
            "I6": ("n", peachtree_rate),
            **{f"G{12 + mo}": ("n", monthly_sales[mo]) for mo in range(1, 8)},
            "D24": ("n", bridge_points),
            "D27": ("n", bridge_expenses),
            "D31": ("n", interest_reserve),
        },
        "Reserve Schedule": {
            "D21": ("f", f"Assumptions!$E$5*{soft_goods_per_key}"),
        },
        "5 YR CF Analysis": {
            "AF49": ("n", yr3_ffe_rate),
        },
        "Market Performance - Input": {
            "V86": ("n", unavail_months),
        },
        "MT & AMF Inputs": {
            **{f"{c}14": ("n", r_val) for c, r_val in zip(cols_10yr, amf_rates)},
            **{f"{c}15": ("n", r_val) for c, r_val in zip(cols_10yr, mt_rates)},
            "M11": ("f", "AVERAGE(C11:L11)"),
            "M12": ("f", "AVERAGE(C12:L12)"),
            "M14": ("f", "AVERAGE(C14:L14)"),
            "M15": ("f", "AVERAGE(C15:L15)"),
        },
        "Inv Analysis": {
            "C43": ("f", "SUM(C25:N25)+SUM(C29:N29)+SUM(C30:N30)+P36"),
            "C44": ("f", f"SUM(C25:N25)*{disp_fee_pct}%"),
            "C46": ("f", "IF(C43>C44,\"PASS\",\"FAIL\")"),
        },
    }

    for sname, emap in updates_by_sheet.items():
        cell_map = {}
        for cref, tv in emap.items():
            _, ci, ri, _, _ = xl.split_ref(f"'{sname}'!{cref}")
            cell_map[(ci, ri)] = tv
        wb.set_cells(sname, cell_map)
    wb.save(OUT_XLSM)

    # 4. Iterative headless LibreOffice recalculation to converge circular bridge-carry & upfront load
    results, _ = xl.recalculate(OUT_XLSM, iterate=True)
    wb = xl.Book(OUT_XLSM)
    wb.store_results(results)
    wb.save(OUT_XLSM)

    def val(sheet: str, cref: str) -> object:
        _, ci, ri, _, _ = xl.split_ref(f"'{sheet}'!{cref}")
        if (ci, ri) in results.get(sheet, {}):
            return results[sheet][(ci, ri)]
        rec = wb.cells(sheet).get((ci, ri))
        return xl.stored(rec) if rec else 0.0

    def fnum(sheet: str, cref: str) -> float:
        v = val(sheet, cref)
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            raise RuntimeError(f"Expected numeric value at {sheet}!{cref}, got {v!r}")
        return float(v)

    ref_error_sheets_count = sum(
        1
        for smap in results.values()
        if any(isinstance(v, dict) and v.get("error") == "#REF!" for v in smap.values())
    )

    ongoing_reserves = fnum("Assumptions", "D21")
    tot_initial_reserves = fnum("Reserve Schedule", "B9")
    acq_fee_usd = fnum("Assumptions", "D16")
    ameris_init_bal = fnum("Ameris Carry", "D4")
    peachtree_init_eq = fnum("Ameris Carry", "D5")
    net_ameris_carry = fnum("Ameris Carry", "D29")
    upfront_load_usd = fnum("Assumptions", "D22")
    tot_dst_equity = fnum("Assumptions", "D24")
    basis_per_key = fnum("Assumptions", "E24")

    yr3_soft_goods = fnum("Reserve Schedule", "D21")
    yr3_disp_occ = fnum("Market Performance - Input", "V90")
    yr3_end_res = fnum("Reserve Schedule", "D13")
    yr10_end_res = fnum("Reserve Schedule", "K13")
    avg_amf_10yr = fnum("MT & AMF Inputs", "M14")
    avg_mt_10yr = fnum("MT & AMF Inputs", "M15")
    yr1_dist = fnum("MT & AMF Inputs", "C7")
    yr1_coc = fnum("MT & AMF Inputs", "C8")

    yr10_adj_noi = fnum("Assumptions", "C61")
    yr10_gross_tv = fnum("Inv Analysis", "M25")
    yr10_res_cashout = fnum("Inv Analysis", "M30")
    inv_10yr_xirr = fnum("Inv Analysis", "C39")
    inv_10yr_em = fnum("Inv Analysis", "P41")
    net_roc_excess = fnum("Inv Analysis", "C43")
    sub_disp_fee = fnum("Inv Analysis", "C44")
    hurdle_status = str(val("Inv Analysis", "C46")).strip()

    # Check circular dependency existence dynamically
    ameris_cells = wb.cells("Ameris Carry")
    assump_cells = wb.cells("Assumptions")
    d10_f = (assump_cells.get((xl.col2n("D"), 9), {}).get("f") or "")
    i7_f = (ameris_cells.get((xl.col2n("I"), 6), {}).get("f") or "")
    is_circular_carry = ("Ameris Carry" in d10_f) and ("Assumptions" in i7_f)

    flags: list[str] = []
    if close_iso < cadence_free_window_iso and waiver_requires_bona_fide_3p and cadence_makewhole_rate > 0.0:
        flags.append("AFFILIATE_DST_PREPAYMENT_MAKEWHOLE_EXPOSURE")
    else:
        flags.append("BONA_FIDE_THIRD_PARTY_MAKEWHOLE_WAIVER_APPLIES")

    if is_circular_carry:
        flags.append("CIRCULAR_BRIDGE_CARRY_CAPITALIZATION_LOOP")
    if ref_error_sheets_count > 0:
        flags.append("LEGACY_UNREFERENCED_SHEETS_CONTAIN_REF_ERRORS")
    if hurdle_status == "PASS" and net_roc_excess > sub_disp_fee:
        flags.append("SUBORDINATE_DISPOSITION_FEE_HURDLE_CLEARED")
    else:
        flags.append("SUBORDINATE_DISPOSITION_FEE_HURDLE_FAILED")

    if unavail_months > 0.0 and yr3_disp_occ < 0.70 and amf_rates[2] < amf_rates[1] and yr1_coc >= 0.06:
        flags.append("YEAR3_RENOVATION_DISPLACEMENT_AND_FEE_SCULPT")
    if tot_initial_reserves <= 0.01:
        flags.append("ZERO_UPFRONT_TRUST_RESERVE_STRUCTURE")

    flags.sort()
    recommendation = (
        "APPROVE_SYNDICATION_SUBJECT_TO_LENDER_MAKEWHOLE_WAIVER"
        if hurdle_status == "PASS"
        else "REJECT_SYNDICATION_SUBORDINATE_DISPOSITION_FEE_FAILS"
    )

    payload = {
        "capitalization_and_bridge_carry": {
            "additional_upfront_trust_reserves_usd": round(addl_reserves, 2),
            "ongoing_upfront_trust_reserves_usd": round(ongoing_reserves, 2),
            "total_initial_trust_reserves_usd": round(tot_initial_reserves, 2),
            "acquisition_fee_rate_decimal": round(acq_fee_rate, 6),
            "senior_bridge_initial_loan_balance_usd": round(ameris_init_bal, 2),
            "sponsor_initial_cobridge_equity_usd": round(peachtree_init_eq, 2),
            "upfront_syndication_load_rate_decimal": round(load_rate, 6),
            "all_in_dst_basis_per_key_usd": round(basis_per_key, 2),
        },
        "operations_reserves_and_fee_sculpting": {
            "year3_soft_goods_refresh_budget_usd": round(yr3_soft_goods, 2),
            "year3_displaced_occupancy_decimal": round(yr3_disp_occ, 6),
            "year3_ending_trust_reserve_balance_usd": round(yr3_end_res, 2),
            "year10_ending_trust_reserve_balance_usd": round(yr10_end_res, 2),
            "sculpted_10yr_avg_amf_rate_decimal": round(avg_amf_10yr, 6),
            "sculpted_10yr_avg_mt_rate_decimal": round(avg_mt_10yr, 6),
            "year1_net_investor_distribution_usd": round(yr1_dist, 2),
        },
        "terminal_exit_and_subordinate_fee_gate": {
            "year10_adjusted_terminal_noi_usd": round(yr10_adj_noi, 2),
            "year10_gross_terminal_value_usd": round(yr10_gross_tv, 2),
            "year10_reserve_cashout_to_investors_usd": round(yr10_res_cashout, 2),
            "dst_investor_10yr_equity_multiple_x": round(inv_10yr_em, 6),
            "net_return_of_capital_excess_usd": round(net_roc_excess, 2),
            "disposition_fee_hurdle_status": hurdle_status,
        },
        "fund_ii_debt_prepayment_and_model_audit": {
            "senior_loan_prepayment_makewhole_rate_decimal": round(cadence_makewhole_rate, 6),
            "days_from_dst_close_to_open_prepayment_window": days_to_open_window,
            "legacy_sheets_with_ref_errors_count": ref_error_sheets_count,
            "structuring_and_covenant_flags": flags,
            "syndication_gate_recommendation": recommendation,
        },
    }

    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
