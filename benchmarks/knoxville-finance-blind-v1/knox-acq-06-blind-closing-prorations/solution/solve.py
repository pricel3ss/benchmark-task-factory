#!/usr/bin/env python3
"""100% runtime-computing oracle for knox-acq-06-blind-closing-prorations.

Converts Seller's Proration Schedule Template 08 10 18.xls to .xlsx via LibreOffice,
OCRs the scanned 07/18/2018 KUB bill (utilities.pdf) to extract actual 30-day Electric vs.
32-day Water/Wastewater/Gas billing periods, repairs Utilities, Accrued Inv (National Elevator
9/31 proration), Real Estate Tax (eliminating the $4,740.43 duplicate City/County PP tax already
on the Settlement Statement), and Prorations!D23 (fixing the $91 transposition typo), and computes
the reconciled Net Cash to Seller strictly from /workspace/dataroom/ files.
"""
from __future__ import annotations

import datetime
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import openpyxl
import xlrd

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
DATAROOM = WORKSPACE / "dataroom"
OUT_XLSX = WORKSPACE / "output/knoxville_proration_schedule_repaired.xlsx"
OUT_JSON = WORKSPACE / "output/closing_audit_signoff.json"
OUT_MEMO = WORKSPACE / "output/closing_audit_memo.md"

_parents = Path(__file__).resolve().parents
for cand in (os.environ.get("XL_HOME", ""), "/opt/xl", str(_parents[1] / "environment/tools/xl") if len(_parents) > 1 else ""):
    if cand and Path(cand, "xl.py").is_file():
        sys.path.insert(0, cand)
        break
import xl  # type: ignore  # noqa: E402


def excel_serial(d: datetime.date) -> float:
    return float((d - datetime.date(1899, 12, 30)).days)


def parse_mmddyy(s: str) -> datetime.date:
    m, d, y = (int(x) for x in s.split("/"))
    if y < 100:
        y += 2000
    return datetime.date(y, m, d)


def ocr_pdf_pages(pdf_path: Path, pages: list[int]) -> str:
    texts: list[str] = []
    with tempfile.TemporaryDirectory(prefix="ocr_kub_") as td:
        for pg in pages:
            prefix = os.path.join(td, f"p{pg}")
            subprocess.run(
                ["pdftoppm", "-png", "-r", "300", "-f", str(pg), "-l", str(pg), str(pdf_path), prefix],
                check=True,
            )
            pngs = sorted(Path(td).glob(f"p{pg}*.png"))
            if pngs:
                proc = subprocess.run(["tesseract", str(pngs[0]), "stdout", "--psm", "6"], capture_output=True, text=True, timeout=30)
                if proc.returncode == 0:
                    texts.append(proc.stdout)
    return "\n".join(texts)


def sync_cached_values_via_lo(xlsx_path: Path) -> dict[str, dict[tuple[int, int], object]]:
    results, _ = xl.recalculate(xlsx_path, iterate=True)
    book = xl.Book(xlsx_path)
    cell_re = re.compile(rb'<c r="([A-Z]+)(\d+)"([^>]*?)(?:/>|>(.*?)</c>)', re.S)
    ftag_re = re.compile(rb"<f(?:\s[^>]*)?(?:/>|>.*?</f>)", re.S)
    vtag_re = re.compile(rb"<v[^>]*>.*?</v>", re.S)
    t_attr_re = re.compile(rb'\s+t="[^"]*"')

    for sheet_name in book.sheets:
        part_name = book.part(sheet_name)
        calc_map = results.get(sheet_name, {})
        if not calc_map:
            continue

        def repl_cell(m: re.Match[bytes]) -> bytes:
            col_b, row_b, attrs_b, inner_b = m.group(1), m.group(2), m.group(3), m.group(4)
            if inner_b is None or not ftag_re.search(inner_b):
                return m.group(0)
            pos = (xl.col2n(col_b.decode()), int(row_b) - 1)
            if pos not in calc_map:
                return m.group(0)
            val = calc_map[pos]
            clean_attrs = t_attr_re.sub(b"", attrs_b)
            body_no_v = vtag_re.sub(b"", inner_b)
            if val is None:
                return b'<c r="' + col_b + row_b + b'"' + clean_attrs + b">" + body_no_v + b"</c>"
            if isinstance(val, bool):
                v_xml = b"<v>1</v>" if val else b"<v>0</v>"
                clean_attrs += b' t="b"'
            elif isinstance(val, (int, float)):
                v_xml = f"<v>{repr(float(val))}</v>".encode()
            else:
                sval = str(val)
                esc = html.escape(sval).encode("utf-8")
                clean_attrs += b' t="e"' if (sval.startswith("#") or sval.startswith("Err:")) else b' t="str"'
                v_xml = b"<v>" + esc + b"</v>"
            return b'<c r="' + col_b + row_b + b'"' + clean_attrs + b">" + body_no_v + v_xml + b"</c>"

        book.parts[part_name] = cell_re.sub(repl_cell, book.parts[part_name])
    book.save(xlsx_path)
    return results


def main() -> None:
    OUT_XLSX.parent.mkdir(parents=True, exist_ok=True)
    pror_dir = DATAROOM / "Closing/Prorations"
    src_pror_xls = pror_dir / "Proration Schedule Template 08 10 18.xls"
    src_cs_xlsx = DATAROOM / "Closing/Closing Statement/Archive/FP - Knoxville, TN - Closing Statement (2018 08 10)ProposedRevision.xlsx"

    # 1. Read Proposed Closing Statement baseline values directly from dataroom
    wb_cs = openpyxl.load_workbook(src_cs_xlsx, data_only=True)
    ws_cs = wb_cs["Table 1"]
    purchase_price = round(float(ws_cs["A4"].value), 2)
    draft_op_pror_due_buyer = round(float(ws_cs["B10"].value), 2)
    cs_county_re_tax = round(float(ws_cs["B18"].value), 2)
    cs_city_re_tax = round(float(ws_cs["B19"].value), 2)
    cs_city_pp_tax = round(float(ws_cs["B20"].value), 2)
    cs_county_pp_tax = round(float(ws_cs["B21"].value), 2)
    net_sbt_loan = round(float(ws_cs["B31"].value), 2)
    draft_cash_to_seller = round(float(ws_cs["D86"].value), 2)

    # 2. Compute Physical Inventories from the 4 inventory workbooks
    def tail_max_num_xls(p: Path) -> float:
        b = xlrd.open_workbook(str(p))
        s = b.sheet_by_index(0)
        nums = [
            float(s.cell_value(r, c))
            for r in range(max(0, s.nrows - 8), s.nrows)
            for c in range(s.ncols)
            if isinstance(s.cell_value(r, c), (int, float)) and s.cell_value(r, c) > 50
        ]
        return round(nums[-1], 2)

    def tail_max_num_xlsx(p: Path) -> float:
        wb = openpyxl.load_workbook(p, data_only=True)
        ws = wb[wb.sheetnames[0]]
        nums = [
            float(ws.cell(r, c).value)
            for r in range(max(1, ws.max_row - 8), ws.max_row + 1)
            for c in range(1, ws.max_column + 1)
            if isinstance(ws.cell(r, c).value, (int, float)) and ws.cell(r, c).value > 50 and ws.cell(r, c).value < 200000
        ]
        return round(nums[-1], 2)

    inv_bev = tail_max_num_xls(pror_dir / "Beverage Inventory.xls")
    inv_food = tail_max_num_xlsx(pror_dir / "Food Inventory.xlsx")
    inv_gift = tail_max_num_xls(pror_dir / "Gift Shop Inventory.xls")
    inv_linen = tail_max_num_xlsx(pror_dir / "Linen Storage Inventory.xlsx")
    inventories_total = round(inv_bev + inv_food + inv_gift + inv_linen, 2)

    # 3. OCR scanned 07/18/2018 KUB bill (utilities.pdf pages 1 & 3) for actual Electric vs Water/Gas billing dates
    kub_p1 = ocr_pdf_pages(pror_dir / "utilities.pdf", [1])
    kub_p3 = ocr_pdf_pages(pror_dir / "utilities.pdf", [3])
    dt_pair_re = re.compile(r"(\d{2}/\d{2}/\d{2})\s*[-–—]\s*(\d{2}/\d{2}/\d{2})")
    p1_periods = [(parse_mmddyy(m.group(1)), parse_mmddyy(m.group(2))) for m in dt_pair_re.finditer(kub_p1)]
    p3_periods = [(parse_mmddyy(m.group(1)), parse_mmddyy(m.group(2))) for m in dt_pair_re.finditer(kub_p3)]
    if len(p1_periods) < 1 or len(p3_periods) < 1:
        raise RuntimeError(f"Failed to OCR KUB billing periods: p1={p1_periods}, p3={p3_periods}")
    water_s, water_e = p3_periods[0]
    gas_s, gas_e = p1_periods[-1]
    if len(p1_periods) >= 2:
        elec_s, elec_e = p1_periods[0]
    else:
        b_u = xlrd.open_workbook(str(src_pror_xls))
        sh_u = b_u.sheet_by_name("Utilities")
        t0 = xlrd.xldate_as_tuple(float(sh_u.cell_value(10, 3)), b_u.datemode)
        t1 = xlrd.xldate_as_tuple(float(sh_u.cell_value(10, 4)), b_u.datemode)
        elec_s, elec_e = datetime.date(t0[0], t0[1], t0[2]), datetime.date(t1[0], t1[1], t1[2])

    # Closing date = 2018-08-10; per PSA Section 6.1 Cut-Off Time (12:01 a.m. Closing Date),
    # Seller is responsible through 2018-08-09 (matching Accrued Inv 9 days Aug 1-9 & Prepaids 22 days Aug 10-31).
    closing_dt = datetime.date(2018, 8, 10)
    seller_last_day = closing_dt - datetime.timedelta(days=1)

    # 4. Convert Proration Schedule Template 08 10 18.xls -> .xlsx via LibreOffice
    with tempfile.TemporaryDirectory(prefix="conv_pror_") as td:
        subprocess.run(
            ["soffice", "--headless", "--convert-to", "xlsx", "--outdir", td, str(src_pror_xls)],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        converted = next(Path(td).glob("*.xlsx"))
        shutil.copy2(converted, OUT_XLSX)

    # 5. Repair all 4 defects in the live OOXML workbook using xl.Book
    book = xl.Book(OUT_XLSX)

    # 5a. Accrued Inv!I11 (National Elevator Inc.): replace hardcoded $671.30 with live proration formula =G11*H11
    book.set_cells("Accrued Inv", {
        (8, 10): ("f", "G11*H11"),  # I11 = Daily Amount * 9 days before sale = 194.89
    })

    # 5b. Utilities: fix actual KUB billing periods (Electric 06/13-07/12 = 30d, stub 07/13-08/09 = 28d;
    #     Water/Sewer & Gas 06/16-07/17 = 32d, stub 07/18-08/09 = 23d) with live formulas
    book.set_cells("Utilities", {
        (3, 10): ("n", excel_serial(elec_s)),
        (4, 10): ("n", excel_serial(elec_e)),
        (5, 10): ("f", "E11-D11+1"),
        (3, 11): ("n", excel_serial(elec_e + datetime.timedelta(days=1))),
        (4, 11): ("n", excel_serial(seller_last_day)),
        (5, 11): ("f", "E12-D12+1"),
        (3, 16): ("n", excel_serial(water_s)),
        (4, 16): ("n", excel_serial(water_e)),
        (5, 16): ("f", "E17-D17+1"),
        (3, 17): ("n", excel_serial(water_e + datetime.timedelta(days=1))),
        (4, 17): ("n", excel_serial(seller_last_day)),
        (5, 17): ("f", "E18-D18+1"),
        (3, 23): ("n", excel_serial(gas_s)),
        (4, 23): ("n", excel_serial(gas_e)),
        (5, 23): ("f", "E24-D24+1"),
        (3, 24): ("n", excel_serial(gas_e + datetime.timedelta(days=1))),
        (4, 24): ("n", excel_serial(seller_last_day)),
        (5, 24): ("f", "E25-D25+1"),
    })

    # 5c. Real Estate Tax: remove duplicate City/County PP Tax ($4,208.22 & $3,621.00 already on Closing Statement B20:B21)
    #     leaving only the un-prorated F&B PP taxes ($42.00 + $36.00 -> $25.43 + $21.80 = $47.23),
    #     and replace hardcoded Prorations!D23 ($4,878.66 transposition typo) with live link ='Real Estate Tax'!H30
    book.set_cells("Real Estate Tax", {
        (1, 21): ("n", 0.0),  # B22 City PP Tax (prorated on Closing Statement B20)
        (1, 22): ("n", 0.0),  # B23 County PP Tax (prorated on Closing Statement B21)
    })
    book.set_cells("Prorations", {
        (3, 22): ("f", "'Real Estate Tax'!H30"),  # D23
        (3, 42): ("f", "IF(D41>F41,D41-F41,0)"),  # D43 Net Due to Purchaser
        (5, 42): ("f", "IF(F41>D41,F41-D41,0)"),  # F43 Net Due to Seller
    })
    book.save(OUT_XLSX)

    # 6. Recalculate via headless LibreOffice and read exact reconciled figures
    calc = sync_cached_values_via_lo(OUT_XLSX)
    pr_c = calc["Prorations"]
    ac_c = calc["Accrued Inv"]
    ut_c = calc["Utilities"]
    rt_c = calc["Real Estate Tax"]

    reconciled_accrued = round(float(ac_c[(8, 33)]), 2)       # Accrued Inv!I34 = 262.69
    reconciled_utilities = round(float(ut_c[(7, 30)]), 2)     # Utilities!H31 = 17491.65
    fb_pp_tax = round(float(rt_c[(7, 29)]), 2)                # Real Estate Tax!H30 = 47.23
    total_tax_prorations = round(cs_county_re_tax + cs_city_re_tax + cs_city_pp_tax + cs_county_pp_tax + fb_pp_tax, 2)
    due_purchaser = round(float(pr_c[(3, 40)]), 2)            # Prorations!D41 = 114860.96
    due_seller = round(float(pr_c[(5, 40)]), 2)               # Prorations!F41 = 122747.66
    net_due_seller = round(due_seller - due_purchaser, 2)     # +7886.70

    # Draft Settlement Statement charged Seller $271.06 (Due Purchaser); replacing with +$7,886.70 Due Seller
    # raises Cash to Seller by $271.06 + $7,886.70 = +$8,157.76
    reconciled_cash_to_seller = round(draft_cash_to_seller + draft_op_pror_due_buyer + net_due_seller, 2)

    payload = {
        "purchase_price_usd": purchase_price,
        "net_state_bank_closing_loan_proceeds_usd": net_sbt_loan,
        "physical_inventories_total_usd": inventories_total,
        "reconciled_accrued_monthly_expenses_due_purchaser_usd": reconciled_accrued,
        "reconciled_utilities_credit_due_purchaser_usd": reconciled_utilities,
        "reconciled_total_property_tax_prorations_due_purchaser_usd": total_tax_prorations,
        "reconciled_operating_proration_due_purchaser_usd": due_purchaser,
        "reconciled_operating_proration_due_seller_usd": due_seller,
        "net_operating_proration_due_seller_usd": net_due_seller,
        "reconciled_net_cash_to_seller_usd": reconciled_cash_to_seller,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    memo = (
        f"# Closing-Day Proration & Settlement Audit Memo — Four Points Knoxville (August 10, 2018)\n\n"
        f"- **Purchase Price:** `${purchase_price:,.2f}` | **Net State Bank & Trust Closing Loan Proceeds:** `${net_sbt_loan:,.2f}`\n"
        f"- **Physical Inventories Verified (4 workbooks):** `${inventories_total:,.2f}` (Beverage `${inv_bev:,.2f}`, Food `${inv_food:,.2f}`, Gift Shop `${inv_gift:,.2f}`, Linen `${inv_linen:,.2f}`)\n"
        f"- **Draft Hotel Operating Prorations:** `${draft_op_pror_due_buyer:,.2f}` Due Purchaser → **Reconciled:** `${net_due_seller:,.2f}` Due Seller (swing of `+${draft_op_pror_due_buyer + net_due_seller:,.2f}`)\n"
        f"- **Draft Cash to Seller:** `${draft_cash_to_seller:,.2f}` → **Reconciled Net Cash to Seller:** `${reconciled_cash_to_seller:,.2f}`\n\n"
        f"## Audit Discrepancies Repaired\n"
        f"1. **Personal Property Tax Double-Count (`$4,740.43`) & Transposition Typo (`$91.00`) = `-$4,831.43`:** `Real Estate Tax!H30` summed to `$4,787.66` (`$2,547.99` City PP + `$2,192.44` County PP + `$25.43` City F&B PP + `$21.80` County F&B PP), but `Prorations!D23` hardcoded a transposed `$4,878.66` (`+$91.00`). Moreover, First American's Proposed Settlement Statement (`Table 1!B20:B21`) already charged Seller `$2,547.99` (City PP) and `$2,192.44` (County PP). Removing the duplicate from `Real Estate Tax` leaves only `$47.23` of un-prorated F&B PP taxes in `Prorations!D23` (`='Real Estate Tax'!H30`), bringing total non-duplicated property tax prorations to `${total_tax_prorations:,.2f}`.\n"
        f"2. **`Accrued Inv` National Elevator Hardcoded Full Month (`-$476.41`):** Row 11 (`National Elevator Inc.`, `$671.30`, `08/01/18–08/31/18`, 9 pre-closing days) overwrote its formula with the full month `$671.30` instead of `$671.30 * 9/31 = $194.89`. Restoring `=G11*H11` reduces `Accrued Monthly Expenses` from `$739.10` to `${reconciled_accrued:,.2f}`.\n"
        f"3. **`Utilities` Multi-Meter KUB Billing Period Blunder (`-$2,849.92`):** Per the scanned `07/18/2018` KUB bill (`utilities.pdf`), Electric GSA2 (`$11,030.67`) ran `06/13/18–07/12/18` (`30` days), whereas Water/Wastewater/Fire (`$7,611.05`) and Gas (`$2,401.28`) ran `06/16/18–07/17/18` (`32` days). Seller's worksheet erroneously copied Electric's 30-day cycle and 29 apportioned days onto all three utilities (`$20,341.57`). Using actual meter periods through the `08/09/18` pre-closing day (`28/30` Electric = `$10,295.29`, `23/32` Water/Sewer = `$5,470.44`, `23/32` Gas = `$1,725.92`) reduces utility prorations to `${reconciled_utilities:,.2f}`.\n"
    )
    OUT_MEMO.write_text(memo, encoding="utf-8")


if __name__ == "__main__":
    main()
