#!/usr/bin/env python3
"""Computing oracle for knox-acq-02-cutoff-prorations-trueup-audit.

Parses the August 10, 2018 Proration Schedule workbook, all four inventory workbooks,
the executed Closing Statement, PSA, Contract Assumption Final workbook, and scanned
utility/prepaid backup PDFs (strictly via pdftoppm/fitz + tesseract OCR; raises if OCR
is unavailable or fails to extract required dates) to compute every true-up figure from scratch.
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
from typing import Any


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
        pages = [f"=== PAGE {i + 1} ===\n{p.get_text('text')}" for i, p in enumerate(doc)]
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


def ocr_pdf_pages(pdf_path: Path, page_numbers_1based: list[int]) -> dict[int, str]:
    tesseract = shutil.which("tesseract")
    if not tesseract:
        raise RuntimeError(
            f"tesseract OCR binary not found on PATH; cannot OCR scanned PDF {pdf_path}"
        )
    out: dict[int, str] = {}
    with tempfile.TemporaryDirectory(dir="/tmp") as td:
        pdftoppm = shutil.which("pdftoppm")
        if pdftoppm:
            for pno in page_numbers_1based:
                prefix = os.path.join(td, f"p_{pno}")
                subprocess.run(
                    [
                        pdftoppm,
                        "-r",
                        "300",
                        "-f",
                        str(pno),
                        "-l",
                        str(pno),
                        "-png",
                        str(pdf_path),
                        prefix,
                    ],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                pngs = sorted(Path(td).glob(f"p_{pno}*.png"))
                if not pngs:
                    raise RuntimeError(
                        f"pdftoppm produced no PNG output for {pdf_path} page {pno}"
                    )
                res = subprocess.run(
                    [tesseract, str(pngs[0]), "stdout", "--psm", "6"],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                out[pno] = res.stdout
        else:
            try:
                import fitz  # type: ignore
            except ImportError as exc:
                raise RuntimeError(
                    f"Neither pdftoppm nor PyMuPDF (fitz) available to rasterize {pdf_path}"
                ) from exc

            doc = fitz.open(str(pdf_path))
            for pno in page_numbers_1based:
                pix = doc[pno - 1].get_pixmap(dpi=300)
                png_path = os.path.join(td, f"fitz_{pno}.png")
                pix.save(png_path)
                res = subprocess.run(
                    [tesseract, png_path, "stdout"],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                out[pno] = res.stdout
            doc.close()
    return out


def load_xlsx_grid(xlsx_path: Path) -> dict[str, dict[int, dict[str, tuple[Any, str | None, str]]]]:
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    res: dict[str, dict[int, dict[str, tuple[Any, str | None, str]]]] = {}
    with zipfile.ZipFile(xlsx_path) as zf:
        ss: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            for si in ET.fromstring(zf.read("xl/sharedStrings.xml")).findall("s:si", ns):
                ss.append("".join(t.text or "" for t in si.findall(".//s:t", ns)))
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
            rows: dict[int, dict[str, tuple[Any, str | None, str]]] = {}
            for row in sxml.findall(".//s:row", ns):
                rn = int(row.attrib["r"])
                rc: dict[str, tuple[Any, str | None, str]] = {}
                for c in row.findall("s:c", ns):
                    col = re.sub(r"\d+", "", c.attrib["r"])
                    ctype = c.attrib.get("t", "")
                    ve = c.find("s:v", ns)
                    fe = c.find("s:f", ns)
                    val: Any = ve.text if ve is not None else None
                    if ctype == "s" and val is not None and str(val).isdigit():
                        val = ss[int(val)]
                    elif ctype == "inlineStr":
                        val = "".join(x.text or "" for x in c.findall(".//s:t", ns))
                    elif val is not None and ctype not in ("str", "e"):
                        try:
                            val = float(val)
                        except ValueError:
                            pass
                    rc[col] = (val, fe.text if fe is not None else None, ctype)
                rows[rn] = rc
            res[name] = rows
    return res


def load_any_workbook_grid(
    wb_path: Path,
) -> dict[str, dict[int, dict[str, tuple[Any, str | None, str]]]]:
    if wb_path.suffix.lower() in (".xlsx", ".xlsm"):
        return load_xlsx_grid(wb_path)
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
                str(wb_path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return load_xlsx_grid(Path(td) / (wb_path.stem + ".xlsx"))


def _excel_serial_to_date(serial: float) -> dt.date:
    return dt.date(1899, 12, 30) + dt.timedelta(days=int(round(serial)))


def _parse_mmddyy(s: str) -> dt.date:
    parts = [int(p) for p in s.strip().split("/")]
    yr = parts[2] + 2000 if parts[2] < 100 else parts[2]
    return dt.date(yr, parts[0], parts[1])


def main() -> int:
    workspace = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
    deal = workspace / "deal"
    out_dir = workspace / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    pro_rel = "Closing/Prorations/Proration Schedule Template 08 10 18.xls"
    pro_grid = load_any_workbook_grid(deal / pro_rel)
    summary = pro_grid["Prorations"]

    closing_serial = float(summary[4]["C"][0])
    closing_date = _excel_serial_to_date(closing_serial)  # 2018-08-10 (Cut-Off 12:01 AM)
    seller_last_day = closing_date - dt.timedelta(days=1)

    prelim_due_purchaser = float(summary[41]["D"][0])
    prelim_due_seller = float(summary[41]["F"][0])
    prelim_net_credit_buyer = float(summary[43]["D"][0])

    # Frozen baseline items on Prorations summary
    adv_deposits = float(summary[12]["D"][0])
    half_room_rev = float(summary[13]["D"][0])
    half_room_tax = float(summary[14]["D"][0])
    guest_ledger = float(summary[10]["F"][0])
    postage = float(summary[15]["F"][0])
    prorata_monthly = float(summary[19]["F"][0])
    house_banks = float(summary[29]["F"][0])

    # 1. Personal Property Tax Audit
    pp_sched_entered = float(summary[23]["D"][0])
    tax_tab = pro_grid["Real Estate Tax"]
    pp_tab_sum = float(tax_tab[30]["H"][0])

    cs_rel = "Closing/Closing Statement/FP - Knoxville, TN - Closing Statement (2018 08 10) Fully Executed.pdf"
    cs_txt = extract_pdf_text(deal / cs_rel)
    pro_block_m = re.search(r"(?:^|\n)\s*Prorations\s*\n(.*?)(?:^|\n)\s*Attorney\b", cs_txt, re.S)
    pro_block = pro_block_m.group(1) if pro_block_m else ""
    raw_pro_amts = [
        float(tok.replace(",", ""))
        for tok in re.findall(r"(?<!\$)([\d,]+\.\d{2})", pro_block)
    ]
    seen_pro_amts: list[float] = []
    for v in raw_pro_amts:
        if raw_pro_amts.count(v) >= 2 and v not in seen_pro_amts:
            seen_pro_amts.append(v)
    # In Prorations section: [County RE, City RE, City PP, County PP]
    city_pp_credited = seen_pro_amts[2]
    county_pp_credited = seen_pro_amts[3]
    already_credited_cs = round(city_pp_credited + county_pp_credited, 2)
    audited_pp_remaining = round(pp_tab_sum - already_credited_cs, 2)
    pp_net_adj_buyer = round(audited_pp_remaining - pp_sched_entered, 2)

    # 2. Municipal Utilities Accrual Audit
    util_tab = pro_grid["Utilities"]
    prelim_utilities = float(util_tab[31]["H"][0])
    elec_bill_amt = float(util_tab[11]["H"][0])
    water_bill_amt = float(util_tab[17]["H"][0])
    gas_bill_amt = float(util_tab[24]["H"][0])

    util_rel = "Closing/Prorations/utilities.pdf"
    util_ocr = ocr_pdf_pages(deal / util_rel, [1, 3])
    p1_periods = re.findall(
        r"(\d{1,2}/\d{1,2}/\d{2,4})\s*[-–—]\s*(\d{1,2}/\d{1,2}/\d{2,4})",
        util_ocr[1],
    )
    if len(p1_periods) < 2:
        raise RuntimeError(
            f"OCR failed to extract Electric and Gas billing periods from {util_rel} p.1: {p1_periods!r}"
        )
    elec_start, elec_end = _parse_mmddyy(p1_periods[0][0]), _parse_mmddyy(
        p1_periods[0][1]
    )
    gas_start, gas_end = _parse_mmddyy(p1_periods[1][0]), _parse_mmddyy(
        p1_periods[1][1]
    )
    p3_periods = re.findall(
        r"(\d{1,2}/\d{1,2}/\d{2,4})\s*[-–—]\s*(\d{1,2}/\d{1,2}/\d{2,4})",
        util_ocr[3],
    )
    if not p3_periods:
        raise RuntimeError(
            f"OCR failed to extract Water/Sewer billing period from {util_rel} p.3"
        )
    water_start, water_end = _parse_mmddyy(p3_periods[0][0]), _parse_mmddyy(
        p3_periods[0][1]
    )

    elec_cycle_days = (elec_end - elec_start).days + 1
    water_cycle_days = (water_end - water_start).days + 1
    gas_cycle_days = (gas_end - gas_start).days + 1

    elec_seller_days = (seller_last_day - elec_end).days
    water_seller_days = (seller_last_day - water_end).days
    gas_seller_days = (seller_last_day - gas_end).days

    elec_accrual = elec_bill_amt / elec_cycle_days * elec_seller_days
    water_accrual = water_bill_amt / water_cycle_days * water_seller_days
    gas_accrual = gas_bill_amt / gas_cycle_days * gas_seller_days
    audited_utilities_total = elec_accrual + water_accrual + gas_accrual
    util_net_adj_buyer = round(audited_utilities_total - prelim_utilities, 2)

    # 3. Accrued Monthly Vendor Expenses Audit
    acc_tab = pro_grid["Accrued Inv"]
    prelim_accrued = float(acc_tab[34]["I"][0])
    misprorated_count = 0
    overwritten_prelim = 0.0
    overwritten_audited = 0.0
    audited_accrued_sum = 0.0
    for rn in range(10, 33):
        rc = acc_tab.get(rn, {})
        amt = rc.get("B", (0.0, None, ""))[0]
        if not isinstance(amt, (int, float)) or amt <= 0:
            continue
        days_in_p = float(rc["F"][0])
        days_before = float(rc["H"][0])
        i_val, i_formula, _ = rc["I"]
        corr_row = round((amt / days_in_p) * days_before, 2)
        audited_accrued_sum = round(audited_accrued_sum + corr_row, 2)
        if abs(float(i_val) - corr_row) > 0.01:
            misprorated_count += 1
            overwritten_prelim = round(overwritten_prelim + float(i_val), 2)
            overwritten_audited = round(overwritten_audited + corr_row, 2)
    accrued_net_adj_buyer = round(audited_accrued_sum - prelim_accrued, 2)

    # 4. Prepaid Contracts & Memberships Audit
    prep_tab = pro_grid["Prepaids"]
    prelim_prepaids = float(prep_tab[48]["I"][0])

    assum_grid = load_any_workbook_grid(
        deal / "Due Diligence/Contracts/FP - Knoxville, TN - Contracts Assumption (2018 07 12)Final.xlsx"
    )["Sheet1"]
    assumed_names = [
        str(rc["A"][0]).strip().lower()
        for rn, rc in assum_grid.items()
        if rn >= 4 and "A" in rc and str(rc.get("B", ("",))[0]).strip().upper() == "Y"
    ]

    prep_rel = "Closing/Prorations/Prepaids.pdf"
    prep_ocr = ocr_pdf_pages(deal / prep_rel, [14, 15])
    m_p14 = re.search(r"(\d{1,2}/\d{1,2}/20\d{2})", prep_ocr[14])
    if not m_p14:
        raise RuntimeError(
            f"OCR failed to extract invoice date from {prep_rel} p.14"
        )
    p14_inv_date = _parse_mmddyy(m_p14.group(1))
    m_p15 = re.search(
        r"(\d{1,2}/\d{1,2}/20\d{2})\s+through\s+(\d{1,2}/\d{1,2}/20\d{2})",
        prep_ocr[15],
        re.I,
    )
    if m_p15:
        chamber_start = _parse_mmddyy(m_p15.group(1))
        chamber_end = _parse_mmddyy(m_p15.group(2))
    else:
        m_end15 = re.search(r"through\s+(\d{1,2}/\d{1,2}/20\d{2})", prep_ocr[15], re.I)
        m_due15 = re.search(r"Due\s+Date\s+(\d{1,2}/\d{1,2}/20\d{2})", prep_ocr[15], re.I)
        if not (m_end15 and m_due15):
            raise RuntimeError(
                f"OCR failed to extract coverage range from {prep_rel} p.15"
            )
        chamber_start = _parse_mmddyy(m_due15.group(1))
        chamber_end = _parse_mmddyy(m_end15.group(1))

    # Expired July monthly invoice (entered on Row 21 as September) & non-assumed Chamber row (Row 22)
    expired_inv_disallowed = 0.0
    chamber_disallowed = 0.0
    for rn in range(10, 25):
        rc = prep_tab.get(rn, {})
        vname = str(rc.get("A", ("",))[0] or "").strip()
        i_cell = rc.get("I", (None,))[0]
        d_cell = rc.get("D", (None,))[0]
        if not vname or not isinstance(i_cell, (int, float)) or not isinstance(d_cell, (int, float)):
            continue
        row_credit = round(float(i_cell), 2)
        d_start = _excel_serial_to_date(float(d_cell))
        if (
            "in10sity" in vname.lower()
            and d_start > closing_date
            and p14_inv_date < closing_date
        ):
            expired_inv_disallowed = row_credit
        elif "chamber" in vname.lower() and not any(
            "chamber" in a for a in assumed_names
        ):
            chamber_disallowed = row_credit

    membership_actual_post_days = (chamber_end - closing_date).days + 1
    audited_prepaids_total = round(
        prelim_prepaids - expired_inv_disallowed - chamber_disallowed, 2
    )
    prepaids_net_adj_seller = round(audited_prepaids_total - prelim_prepaids, 2)

    # 5. Inventories Audit (Linen, Gift Shop, Food, Beverage)
    prelim_inventories = float(summary[30]["F"][0])

    # Linen Storage Inventory.xlsx
    linen_rel = "Closing/Prorations/Linen Storage Inventory.xlsx"
    linen_sh = load_any_workbook_grid(deal / linen_rel)["Sheet1"]
    linen_prelim = round(float(linen_sh[26]["N"][0]), 2)
    linen_plug = 0.0
    for rn in range(6, 26):
        rc = linen_sh.get(rn, {})
        qty = float(rc["I"][0])
        unit_cost = float(rc["L"][0])
        ext_val = float(rc["M"][0])
        diff = round(ext_val - round(qty * unit_cost, 2), 2)
        if abs(diff) > 0.005:
            linen_plug = round(linen_plug + diff, 2)
    audited_linen = 0.0  # Circulating Operating Equipment (2.5 par), not unopened excess stock

    # Gift Shop Inventory.xls
    gift_sh = load_any_workbook_grid(deal / "Closing/Prorations/Gift Shop Inventory.xls")[
        "Gift Shop"
    ]
    audited_gift_shop = round(float(gift_sh[169]["H"][0]), 2)

    # Food Inventory.xlsx
    food_rel = "Closing/Prorations/Food Inventory.xlsx"
    food_sh = load_any_workbook_grid(deal / food_rel)["Sheet1"]
    food_prelim = round(float(food_sh[317]["J"][0]), 2)
    food_zero_case_plug = 0.0
    food_audited_sum = 0.0
    for rn in range(5, 316):
        rc = food_sh.get(rn, {})
        j_val = rc.get("J", (0.0, None, ""))[0]
        if not isinstance(j_val, (int, float)) or j_val == 0:
            continue
        e_val = rc.get("E", (0.0, None, ""))[0]
        f_val = rc.get("F", (0.0, None, ""))[0]
        g_val = rc.get("G", (0.0, None, ""))[0]
        h_val = rc.get("H", (1.0, None, ""))[0]
        f_num = float(f_val) if isinstance(f_val, (int, float)) else 0.0
        g_num = float(g_val) if isinstance(g_val, (int, float)) else 0.0
        if f_num == 0.0 and g_num == 0.0:
            food_zero_case_plug = round(food_zero_case_plug + float(j_val), 2)
        else:
            e_num = float(e_val) if isinstance(e_val, (int, float)) else 0.0
            h_num = (
                float(h_val) if isinstance(h_val, (int, float)) and h_val != 0 else 1.0
            )
            food_audited_sum += e_num * (f_num + g_num / h_num)
    audited_food = round(food_audited_sum, 2)
    assert round(food_prelim - food_zero_case_plug, 2) == audited_food

    # Beverage Inventory.xls — Store Room (Column D) * Cost (Column H) across all item rows
    bev_rel = "Closing/Prorations/Beverage Inventory.xls"
    bev_sh = load_any_workbook_grid(deal / bev_rel)["Sheet1"]
    bev_prelim = round(float(bev_sh[197]["I"][0]), 2)
    bev_storeroom_sum = 0.0
    bev_broken_ref_understatement = 0.0
    item_ranges = [(4, 113), (116, 134), (136, 143), (146, 178), (181, 188)]
    for r_start, r_end in item_ranges:
        for rn in range(r_start, r_end + 1):
            rc = bev_sh.get(rn, {})
            h_val = rc.get("H", (None, None, ""))[0]
            d_val = rc.get("D", (None, None, ""))[0]
            f_formula = rc.get("F", (None, None, ""))[1]
            if isinstance(h_val, (int, float)):
                d_num = float(d_val) if isinstance(d_val, (int, float)) else 0.0
                row_sr = d_num * float(h_val)
                bev_storeroom_sum += row_sr
                if (
                    f_formula
                    and re.fullmatch(r"D\d{4,}", f_formula.strip())
                    and row_sr > 0
                ):
                    bev_broken_ref_understatement = round(row_sr, 2)
    audited_beverage = round(bev_storeroom_sum, 2)

    audited_inventories_total = round(
        audited_linen + audited_gift_shop + audited_food + audited_beverage, 2
    )
    inv_net_adj_seller = round(audited_inventories_total - prelim_inventories, 2)

    # 6. Final True-Up Totals
    audited_due_purchaser = round(
        adv_deposits
        + half_room_rev
        + half_room_tax
        + audited_accrued_sum
        + audited_pp_remaining
        + audited_utilities_total,
        2,
    )
    audited_due_seller = round(
        guest_ledger
        + postage
        + prorata_monthly
        + audited_prepaids_total
        + house_banks
        + audited_inventories_total,
        2,
    )
    audited_net_credit_purchaser = round(audited_due_purchaser - audited_due_seller, 2)
    incremental_trueup_cash = round(
        audited_net_credit_purchaser - round(prelim_net_credit_buyer, 2), 2
    )

    flags = [
        {
            "flag_id": "personal_property_tax_transposition_and_double_credit",
            "category": "Personal Property Taxes",
            "dollar_impact": abs(pp_net_adj_buyer),
            "source_file": cs_rel,
            "explanation": (
                f"Proration summary entered ${pp_sched_entered:,.2f} (transposing supporting tab sum "
                f"${pp_tab_sum:,.2f} by {pp_sched_entered - pp_tab_sum:+,.2f}) and duplicated ${already_credited_cs:,.2f} of City/County "
                f"PP taxes already credited on the executed Closing Statement, leaving ${audited_pp_remaining:,.2f}."
            ),
        },
        {
            "flag_id": "kub_billing_cycle_and_cutoff_day_overaccrual",
            "category": "Utilities",
            "dollar_impact": abs(util_net_adj_buyer),
            "source_file": util_rel,
            "explanation": (
                f"KUB bill shows {water_cycle_days}-day cycles "
                f"({water_start.strftime('%m/%d')}-{water_end.strftime('%m/%d')} -> {water_seller_days} pre-cutoff Seller days) "
                f"for Water/Sewer and Gas and {elec_cycle_days}-day cycle "
                f"({elec_start.strftime('%m/%d')}-{elec_end.strftime('%m/%d')} -> {elec_seller_days} Seller days) "
                f"for Electric, reducing Buyer's utility credit by ${abs(util_net_adj_buyer):,.2f}."
            ),
        },
        {
            "flag_id": "accrued_invoice_full_month_formula_overwrite",
            "category": "Accrued Monthly Expenses",
            "dollar_impact": abs(accrued_net_adj_buyer),
            "source_file": pro_rel,
            "explanation": (
                f"Accrued Inv Row 11 (National Elevator) overwrote the pro-rata formula with +B11 "
                f"(${overwritten_prelim:,.2f} vs 9/31-day ${overwritten_audited:,.2f}), over-crediting Buyer by ${abs(accrued_net_adj_buyer):,.2f}."
            ),
        },
        {
            "flag_id": "prepaids_expired_invoice_and_nonassumed_membership",
            "category": "Prepaid Contracts",
            "dollar_impact": abs(prepaids_net_adj_seller),
            "source_file": prep_rel,
            "explanation": (
                f"Prepaids included expired In10sity invoice #18846 dated {p14_inv_date.isoformat()} (${expired_inv_disallowed:,.2f}, misentered as Sep) "
                f"and non-assumed Knoxville Chamber dues (${chamber_disallowed:,.2f}; actual coverage "
                f"{chamber_start.isoformat()} to {chamber_end.isoformat()} = {membership_actual_post_days} post-closing days)."
            ),
        },
        {
            "flag_id": "circulating_par_linen_and_open_fb_disallowance",
            "category": "Inventories",
            "dollar_impact": abs(inv_net_adj_seller),
            "source_file": linen_rel,
            "explanation": (
                f"Disallowed ${linen_prelim:,.2f} circulating Operating Equipment linen (incl. ${linen_plug:,.2f} M20 plug), "
                f"${food_zero_case_plug:,.2f} zero-case Food row J309, and open Bar beverage stock while restoring ${bev_broken_ref_understatement:,.2f} Amberbock Store Room."
            ),
        },
    ]

    result = {
        "preliminary_schedule_summary": {
            "preliminary_due_purchaser_total": round(prelim_due_purchaser, 2),
            "preliminary_due_seller_total": round(prelim_due_seller, 2),
        },
        "personal_property_tax_audit": {
            "schedule_entered_amount": round(pp_sched_entered, 2),
            "supporting_tab_sum_amount": round(pp_tab_sum, 2),
            "already_credited_on_closing_statement_amount": already_credited_cs,
            "audited_remaining_pp_tax_due_purchaser": audited_pp_remaining,
            "net_adjustment_to_purchaser_credit": pp_net_adj_buyer,
        },
        "utilities_accrual_audit": {
            "electric_billing_cycle_days": elec_cycle_days,
            "electric_seller_accrual_days": elec_seller_days,
            "audited_electric_credit_to_purchaser": round(elec_accrual, 2),
            "water_sewer_billing_cycle_days": water_cycle_days,
            "water_sewer_seller_accrual_days": water_seller_days,
            "audited_water_sewer_credit_to_purchaser": round(water_accrual, 2),
            "gas_billing_cycle_days": gas_cycle_days,
            "gas_seller_accrual_days": gas_seller_days,
            "audited_gas_credit_to_purchaser": round(gas_accrual, 2),
            "audited_total_utilities_credit_to_purchaser": round(
                audited_utilities_total, 2
            ),
            "net_adjustment_to_purchaser_credit": util_net_adj_buyer,
        },
        "accrued_expenses_audit": {
            "preliminary_accrued_expenses_due_purchaser": round(prelim_accrued, 2),
            "misprorated_row_count": misprorated_count,
            "misprorated_rows_preliminary_sum": overwritten_prelim,
            "misprorated_rows_audited_sum": overwritten_audited,
            "audited_total_accrued_expenses_due_purchaser": audited_accrued_sum,
            "net_adjustment_to_purchaser_credit": accrued_net_adj_buyer,
        },
        "prepaids_audit": {
            "preliminary_prepaids_credit_to_seller": round(prelim_prepaids, 2),
            "disallowed_prepaid_row_count": sum(
                1 for x in (expired_inv_disallowed, chamber_disallowed) if x > 0
            ),
            "disallowed_prepaid_smallest_schedule_amount": min(
                expired_inv_disallowed, chamber_disallowed
            ),
            "disallowed_prepaid_largest_schedule_amount": max(
                expired_inv_disallowed, chamber_disallowed
            ),
            "largest_disallowed_invoice_actual_post_closing_days": membership_actual_post_days,
            "audited_total_prepaids_credit_to_seller": audited_prepaids_total,
            "net_adjustment_to_seller_credit": prepaids_net_adj_seller,
        },
        "inventories_audit": {
            "preliminary_inventories_credit_to_seller": round(prelim_inventories, 2),
            "audited_linen_credit_to_seller": audited_linen,
            "linen_schedule_extension_discrepancy": linen_plug,
            "audited_gift_shop_credit_to_seller": audited_gift_shop,
            "audited_food_credit_to_seller": audited_food,
            "food_schedule_extension_discrepancy": food_zero_case_plug,
            "beverage_storeroom_formula_omission_amount": bev_broken_ref_understatement,
            "audited_beverage_storeroom_credit_to_seller": audited_beverage,
            "audited_total_inventories_credit_to_seller": audited_inventories_total,
            "net_adjustment_to_seller_credit": inv_net_adj_seller,
        },
        "final_trueup_settlement": {
            "audited_due_purchaser_total": audited_due_purchaser,
            "audited_due_seller_total": audited_due_seller,
            "audited_net_proration_credit_due_purchaser": audited_net_credit_purchaser,
            "incremental_trueup_cash_due_from_seller_to_purchaser": incremental_trueup_cash,
        },
        "audit_discrepancy_flags": flags,
    }

    out_file = out_dir / "proration_trueup_audit.json"
    out_file.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
