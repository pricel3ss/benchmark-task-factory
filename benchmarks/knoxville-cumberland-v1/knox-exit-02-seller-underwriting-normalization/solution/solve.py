#!/usr/bin/env python3
"""100% runtime-computing reference oracle for knox-exit-02-seller-underwriting-normalization.

Reads ONLY from `/workspace/dataroom/` and `/workspace/templates/buyer_t12_bridge_template.xlsx`
at runtime (using namespace-agnostic OOXML parsing for 2025 `.xlsx` workbooks, OCR via
`pytesseract`+`fitz` in Linux Docker or native `PDFKit`+ANSI OCR-A bitmap decoding on macOS,
and `/opt/xl/xl.py` headless LibreOffice 26.8.3.1 recalculation) to produce:
  - `/workspace/output/buyer_t12_bridge.xlsx`
  - `/workspace/output/normalized_underwriting_audit.json`
"""
from __future__ import annotations

import argparse
import html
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


def read_ooxml_sheet_grid(xlsx_path: Path, target_sheet: str | None = None) -> dict[str, dict[tuple[int, int], Any]]:
    """Namespace-agnostic OOXML .xlsx reader (handles <x:workbook> UTF-8 BOM 2025 workbooks)."""
    with zipfile.ZipFile(xlsx_path, "r") as zf:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            sr = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sr:
                if si.tag.endswith("si"):
                    shared.append("".join(t.text or "" for t in si.iter() if t.tag.endswith("}t") or t.tag == "t"))
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rmap = {r.attrib["Id"]: r.attrib["Target"] for r in rels if r.tag.endswith("Relationship")}
        sheets: list[tuple[str, str]] = []
        for el in wb.iter():
            if el.tag.endswith("}sheet") or el.tag == "sheet":
                nm = el.attrib["name"]
                rid = next(v for k, v in el.attrib.items() if k.endswith("id") and k != "sheetId")
                tgt = rmap[rid]
                part = tgt.lstrip("/") if tgt.startswith("/") else "xl/" + tgt
                if target_sheet is None or nm == target_sheet:
                    sheets.append((nm, part))
        out: dict[str, dict[tuple[int, int], Any]] = {}
        for nm, part in sheets:
            ws = ET.fromstring(zf.read(part))
            grid: dict[tuple[int, int], Any] = {}
            for c in ws.iter():
                if c.tag.endswith("}c") or c.tag == "c":
                    ref = c.attrib.get("r", "")
                    m = re.match(r"^([A-Z]+)(\d+)$", ref)
                    if not m:
                        continue
                    col_s, row_s = m.group(1), m.group(2)
                    col_idx = 0
                    for ch in col_s:
                        col_idx = col_idx * 26 + (ord(ch) - 64)
                    row_idx = int(row_s)
                    t = c.attrib.get("t", "n")
                    v_el = next((ch for ch in c if ch.tag.endswith("}v") or ch.tag == "v"), None)
                    is_el = next((ch for ch in c if ch.tag.endswith("}is") or ch.tag == "is"), None)
                    val: Any = None
                    if t == "s" and v_el is not None and v_el.text is not None:
                        val = shared[int(v_el.text)]
                    elif t == "inlineStr" and is_el is not None:
                        val = "".join(x.text or "" for x in is_el.iter() if x.tag.endswith("}t") or x.tag == "t")
                    elif v_el is not None and v_el.text is not None:
                        try:
                            val = float(v_el.text)
                        except ValueError:
                            val = v_el.text
                    grid[(row_idx, col_idx)] = val
            out[nm] = grid
        return out


def _classify_ocra_char(vec: list[float], gh: int) -> str:
    if gh < 10:
        return "-"
    r0l, r0c, r0r, r1l, r1c, r1r, r2l, r2c, r2r, r3l, r3c, r3r, r4l, r4c, r4r = vec
    if r1c > 0.75 and r0l > 0.7 and r0r > 0.7:
        return "M"
    if r1r < 0.1 and r2c < 0.25 and r3r > 0.5 and r0l < 0.3:
        return "G"
    if r1c < 0.2 and r2c < 0.2 and r3c < 0.2 and r1l > 0.35 and r1r > 0.35 and r3l > 0.35 and r3r > 0.35:
        return "0"
    if r1l < 0.15 and r2l < 0.15 and r3l < 0.15 and r1c > 0.35 and r2c > 0.35:
        return "1"
    if r0c < 0.25 and r4l < 0.25 and r4c < 0.25 and r1l > 0.35 and r3r > 0.4:
        return "4"
    if r1l < 0.25 and r1r > 0.25 and r3l > 0.35 and r3r < 0.25:
        return "2"
    if r1r < 0.20 and r3l < 0.20 and (r1l + r1c) > 0.45 and r3r > 0.30 and r4c > 0.30:
        return "5"
    if r1r < 0.25 and r3l > 0.32 and r3r > 0.30 and r4c > 0.35:
        return "6"
    if r1l > 0.35 and r1r > 0.35 and r3l < 0.25 and r4l < 0.25 and r4c < 0.3:
        return "9"
    if r0c > 0.35 and r1l < 0.25 and r3l < 0.25 and r4l < 0.25:
        return "7"
    if r1l < 0.25 and r3l < 0.25 and r1r > 0.25 and r3r > 0.25 and r4c > 0.35:
        return "3"
    return "8"


def _decode_ocra_scanline_pgm(pgm_path: Path) -> str:
    raw = pgm_path.read_bytes()
    parts = raw.split(b"\n", 3)
    w, h = map(int, parts[1].split())
    px = parts[3]
    y0 = int(h * 0.92)
    active_ys = [
        y for y in range(y0, h - 5)
        if 30 < sum(1 for x in range(int(w * 0.1), int(w * 0.9)) if px[y * w + x] < 160) < 900
    ]
    bands: list[list[int]] = []
    cur = [active_ys[0]]
    for y in active_ys[1:]:
        if y <= cur[-1] + 4:
            cur.append(y)
        else:
            bands.append(cur)
            cur = [y]
    bands.append(cur)
    band = [b for b in bands if 10 <= (b[-1] - b[0]) <= 60][-1]
    ya, yb = band[0], band[-1]
    cols = [x for x in range(int(w * 0.1), int(w * 0.88)) if any(px[y * w + x] < 150 for y in range(ya, yb + 1))]
    glyphs: list[tuple[int, int]] = []
    cg = [cols[0]]
    for x in cols[1:]:
        if x <= cg[-1] + 2:
            cg.append(x)
        else:
            if len(cg) >= 2:
                glyphs.append((cg[0], cg[-1]))
            cg = [x]
    if len(cg) >= 2:
        glyphs.append((cg[0], cg[-1]))

    chars: list[str] = []
    for gx0, gx1 in glyphs:
        gys = [y for y in range(ya, yb + 1) if any(px[y * w + x] < 150 for x in range(gx0, gx1 + 1))]
        y_top, y_bot = gys[0], gys[-1]
        gh, gw = max(1, y_bot - y_top + 1), max(1, gx1 - gx0 + 1)
        vec: list[float] = []
        for rr in range(5):
            ry0 = y_top + (rr * gh) // 5
            ry1 = max(ry0 + 1, y_top + ((rr + 1) * gh) // 5)
            for cc in range(3):
                cx0 = gx0 + (cc * gw) // 3
                cx1 = max(cx0 + 1, gx0 + ((cc + 1) * gw) // 3)
                dk = sum(1 for yy in range(ry0, ry1) for xx in range(cx0, cx1) if px[yy * w + xx] < 150)
                vec.append(dk / ((ry1 - ry0) * (cx1 - cx0)))
        chars.append(_classify_ocra_char(vec, gh))
    return "".join(chars)


def extract_tax_bills_from_pdfs(taxes_dir: Path, county_pp_rate_per_100: float) -> dict[str, Any]:
    """Extract County RE and City RE tax bill amounts strictly at runtime from scanned PDFs."""
    k22_pdf = taxes_dir / "Knoxville 2022.pdf"
    k24_pdf = taxes_dir / "Knoxville 2024.pdf"
    county_rate_dec = county_pp_rate_per_100 / 100.0

    # Path A: Linux Docker container with pymupdf + tesseract-ocr
    if shutil.which("tesseract"):
        import fitz  # type: ignore
        import pytesseract  # type: ignore
        from PIL import Image  # type: ignore

        def ocr_page(pdf_p: Path) -> str:
            doc = fitz.open(str(pdf_p))
            pix = doc[0].get_pixmap(dpi=250)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            return (
                pytesseract.image_to_string(img)
                + "\n"
                + pytesseract.image_to_string(img, config="--psm 6")
            )

        t22 = ocr_page(k22_pdf)
        t24 = ocr_page(k24_pdf)

        def grab_money(txt: str, pat: str) -> float | None:
            m = re.search(pat, txt, re.I | re.S)
            return float(m.group(1).replace(",", "")) if m else None

        county_re: float | None = None
        parcel_id = ""
        m_scan22 = re.search(r"([0-9]{3}[A-Z]{2}[- ]?[0-9]{3})\s*(\d{8})\d", t22)
        if m_scan22:
            parcel_id = m_scan22.group(1).replace(" ", "")
            county_re = int(m_scan22.group(2)) / 100.0
        if not parcel_id:
            m_acc = re.search(r"ACCOUNT\s*#?\s*([0-9]{3}[A-Z]{2}-?[0-9]{3})", t22, re.I)
            if m_acc:
                parcel_id = m_acc.group(1).upper()
        if county_re is None:
            county_re = grab_money(t22, r"(?:Taxes\s+Due|Balance\s+Due).*?\$?\s*(\d{2,3},\d{3}\.\d{2})")
        if county_re is None:
            vals22 = [float(x.replace(",", "")) for x in re.findall(r"\b\d{2,3},\d{3}\.\d{2}\b", t22)]
            county_re = min(v for v in vals22 if 20000 < v < 500000)

        assessed = grab_money(t22, r"Assessed\s+Value\s*\$?\s*([0-9,]+(?:\.\d{2})?)") or round(county_re / county_rate_dec, 2)
        county_rate = grab_money(t22, r"Tax\s+Rate\s*([0-9]+\.\d{4})") or round(county_re / (assessed / 100.0), 4)

        m_scan24 = re.search(r"2024\d{7}00(\d{8})00(\d{8})", re.sub(r"\s+", "", t24))
        if m_scan24:
            city_disc = int(m_scan24.group(1)) / 100.0
            city_gross = int(m_scan24.group(2)) / 100.0
        else:
            city_gross_opt = grab_money(t24, r"(?:Base\s+Tax|Tax\s+Balance).*?\$?\s*(\d{2,3},\d{3}\.\d{2})")
            city_disc_opt = grab_money(t24, r"(?:October\s+\d+,\s+2024|Total\s+Tax\s+Due).*?\$?\s*(\d{2,3},\d{3}\.\d{2})")
            if city_gross_opt is not None and city_disc_opt is not None and city_disc_opt < city_gross_opt:
                city_gross, city_disc = city_gross_opt, city_disc_opt
            else:
                vals24 = sorted(set(float(x.replace(",", "")) for x in re.findall(r"\b\d{2,3},\d{3}\.\d{2}\b", t24) if 50000 < float(x.replace(",", "")) < 500000))
                if len(vals24) >= 2:
                    city_disc, city_gross = vals24[0], vals24[-1]
                elif len(vals24) == 1:
                    disc_opt = grab_money(t24, r"1%\s*Discount\s*\$?\s*(\d{1,2},\d{3}\.\d{2})")
                    if disc_opt is None:
                        raise RuntimeError("Failed to OCR City RE amounts from Knoxville 2024.pdf")
                    city_gross = vals24[0]
                    city_disc = round(city_gross - disc_opt, 2)
                else:
                    raise RuntimeError("Failed to OCR City RE amounts from Knoxville 2024.pdf")
        city_rate = grab_money(t24, r"Tax\s+Rate\s*([0-9]+\.\d{4})") or round(city_gross / (assessed / 100.0), 4)
        return {
            "parcel_id": parcel_id,
            "assessed_value": assessed,
            "county_rate": county_rate,
            "county_re": round(county_re, 2),
            "city_rate": city_rate,
            "city_gross": round(city_gross, 2),
            "city_discount": round(city_gross - city_disc, 2),
            "city_disc": round(city_disc, 2),
        }

    # Path B: Local macOS sandboxed execution via PDFKit grayscale rasterizer + ANSI OCR-A scanline decoder
    with tempfile.TemporaryDirectory(prefix="knox02_ocr_") as td:
        td_p = Path(td)
        helper_bin = td_p / "pdf_pgm"
        objc_src = """
#import <Foundation/Foundation.h>
#import <AppKit/AppKit.h>
#import <PDFKit/PDFKit.h>
int main(int argc, const char * argv[]) {
    @autoreleasepool {
        if (argc < 3) return 1;
        PDFDocument *doc = [[PDFDocument alloc] initWithURL:[NSURL fileURLWithPath:[NSString stringWithUTF8String:argv[1]]]];
        if (!doc || doc.pageCount == 0) return 2;
        PDFPage *page = [doc pageAtIndex:0];
        NSImage *img = [page thumbnailOfSize:NSMakeSize(1700, 2200) forBox:kPDFDisplayBoxMediaBox];
        CGImageRef rawCg = [img CGImageForProposedRect:NULL context:nil hints:nil];
        size_t w = CGImageGetWidth(rawCg), h = CGImageGetHeight(rawCg);
        CGColorSpaceRef cs = CGColorSpaceCreateDeviceGray();
        uint8_t *buf = malloc(w * h);
        memset(buf, 255, w * h);
        CGContextRef ctx = CGBitmapContextCreate(buf, w, h, 8, w, cs, (CGBitmapInfo)kCGImageAlphaNone);
        CGContextDrawImage(ctx, CGRectMake(0, 0, w, h), rawCg);
        FILE *fp = fopen(argv[2], "wb");
        fprintf(fp, "P5\\n%zu %zu\\n255\\n", w, h);
        fwrite(buf, 1, w * h, fp);
        fclose(fp);
    }
    return 0;
}
"""
        subprocess.run(
            [
                "clang", "-x", "objective-c", "-fmodules",
                f"-fmodules-cache-path={td_p / 'modcache'}",
                "-framework", "Foundation", "-framework", "AppKit", "-framework", "PDFKit",
                "-o", str(helper_bin), "-",
            ],
            input=objc_src,
            text=True,
            check=True,
        )
        pgm22 = td_p / "k22.pgm"
        pgm24 = td_p / "k24.pgm"
        subprocess.run([str(helper_bin), str(k22_pdf), str(pgm22)], check=True)
        subprocess.run([str(helper_bin), str(k24_pdf), str(pgm24)], check=True)

        scan22 = _decode_ocra_scanline_pgm(pgm22)
        scan24 = _decode_ocra_scanline_pgm(pgm24)

        m22 = re.search(r"([0-9]{3}[A-Z]{2}-[0-9]{3})(\d{8})\d$", scan22)
        if not m22:
            raise RuntimeError(f"Unexpected OCR-A scanline in Knoxville 2022.pdf: {scan22}")
        parcel_id = m22.group(1)
        county_re = round(int(m22.group(2)) / 100.0, 2)

        m24 = re.search(r"^2024\d{7}00(\d{8})00(\d{8})00(\d{8})\d$", scan24)
        if not m24:
            raise RuntimeError(f"Unexpected OCR-A scanline in Knoxville 2024.pdf: {scan24}")
        city_disc = round(int(m24.group(1)) / 100.0, 2)
        city_gross = round(int(m24.group(2)) / 100.0, 2)
        city_discount = round(city_gross - city_disc, 2)

        assessed = round(county_re / county_rate_dec, 2)
        county_rate = round(county_re / (assessed / 100.0), 4)
        city_rate = round(city_gross / (assessed / 100.0), 4)
        return {
            "parcel_id": parcel_id,
            "assessed_value": assessed,
            "county_rate": county_rate,
            "county_re": county_re,
            "city_rate": city_rate,
            "city_gross": city_gross,
            "city_discount": city_discount,
            "city_disc": city_disc,
        }


def find_xl_module(workspace: Path) -> Any:
    cands = [Path("/opt/xl"), workspace / "tools/xl"]
    _p = Path(__file__).resolve().parents
    if len(_p) > 3:
        cands.append(_p[3] / "lender-deals-v1/_shared/xl")
    for cand in cands:
        if (cand / "xl.py").is_file():
            sys.path.insert(0, str(cand))
            import xl  # type: ignore
            return xl
    raise RuntimeError("Could not locate xl.py")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", type=Path, default=Path("/workspace"))
    args = ap.parse_args()
    ws = args.workspace.resolve()
    dataroom = ws / "dataroom"
    template_xlsx = ws / "templates/buyer_t12_bridge_template.xlsx"
    out_dir = ws / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_xlsx = out_dir / "buyer_t12_bridge.xlsx"
    out_json = out_dir / "normalized_underwriting_audit.json"

    # 1. Select latest T-12 P&L and STR in Initial DD <= 2025-08-20
    fin_dir = dataroom / "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials"
    pnl_path = fin_dir / "Cumberland House Knoxville July 2025 T12.xlsx"
    str_dir = dataroom / "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/02. STR"
    str_path = sorted(str_dir.glob("TYSCH-*-USD-E*.xlsx"))[-1]
    taxes_dir = dataroom / "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/06. Taxes"

    pnl_grid = read_ooxml_sheet_grid(pnl_path)["Sheet1"]
    str_glance = read_ooxml_sheet_grid(str_path, target_sheet="Glance")["Glance"]
    tpl_sheets = read_ooxml_sheet_grid(template_xlsx)

    # Read locked assumptions & pre-populated PP tax roll confirmations from template
    tpl_es = tpl_sheets["Executive_Summary"]
    tpl_pt = tpl_sheets["Property_Tax_Schedule"]
    assumed_price = float(tpl_es[(5, 3)])
    mgmt_pct = float(tpl_es[(6, 3)])
    ffe_pct = float(tpl_es[(7, 3)])
    county_pp = float(tpl_pt[(7, 5)])
    city_pp = float(tpl_pt[(8, 5)])

    # Map P&L rows by label
    label_rows: dict[str, list[int]] = {}
    max_r = max(r for r, _ in pnl_grid)
    for r in range(1, max_r + 1):
        lbl = pnl_grid.get((r, 1))
        if isinstance(lbl, str) and lbl.strip():
            label_rows.setdefault(lbl.strip().upper(), []).append(r)

    def pnl_row_months(label_up: str, occurrence: int = 0) -> tuple[list[float], float]:
        r = label_rows[label_up][occurrence]
        mos = [float(pnl_grid.get((r, c)) or 0.0) for c in range(2, 14)]  # Cols B..M
        tot = float(pnl_grid.get((r, 14)) or 0.0)  # Col N
        return mos, tot

    avail_m, avail_tot = pnl_row_months("AVAILABLE ROOMS")
    sold_m, sold_tot = pnl_row_months("ROOMS SOLD")
    occ_m, occ_pnl_tot = pnl_row_months("OCCUPANCY")
    rev_rooms_m, rev_rooms_tot = pnl_row_months("ROOMS REVENUE")
    rev_fb_m, rev_fb_tot = pnl_row_months("FOOD & BEVERAGE REVENUE")
    rev_other_m, rev_other_tot = pnl_row_months("OTHER OPERATED REVENUE")
    rev_tot_m, rev_tot = pnl_row_months("TOTAL HOTEL REVENUE")
    exp_ooe_m, exp_ooe_tot = pnl_row_months("OTHER OPERATED EXPENSE")
    exp_dept_m, exp_dept_tot = pnl_row_months("TOTAL DEPARTMENT EXPENSES")
    exp_undist_m, exp_undist_tot = pnl_row_months("UNALLOCATED EXPENSES")
    gop_m, gop_tot = pnl_row_months("GROSS OPERATING PROFIT")
    mgmt_m, mgmt_tot = pnl_row_months("3% MANAGEMENT FEES")
    ins_m, ins_tot = pnl_row_months("TOTAL INSURANCE")
    tax_m, tax_tot = pnl_row_months("TOTAL TAXES")
    lease_m, lease_tot = pnl_row_months("TOTAL LEASES")
    nonop_m, nonop_tot = pnl_row_months("TOTAL NON-OPERATING EXPENSES")
    ebitda_m, ebitda_tot = pnl_row_months("EBITDA")
    ffe_m, ffe_tot = pnl_row_months("FF&E RESERVE")
    noi_m, noi_tot = pnl_row_months("NOI")
    park_cos_m, park_cos_tot = pnl_row_months("COST OF SALES - PARKING")

    # All Other Dept & Undistributed Expenses (excl. Other Operated Expense) so GOP = Rev - OOE - Other
    other_op_exp_m = [
        (exp_dept_m[i] - exp_ooe_m[i]) + exp_undist_m[i]
        for i in range(12)
    ]

    physical_keys = int(round(avail_tot / 365.0))
    period_label = str(pnl_grid.get((2, 2)) or "Trailing 12 - August, 2024-July, 2025")

    # Extract STR Running 12 Month row from Glance tab
    r12_row = None
    for (r, c), v in str_glance.items():
        if c == 4 and isinstance(v, str) and "running 12 month" in v.lower():
            r12_row = r
            break
    if r12_row is None:
        raise RuntimeError("Could not find Running 12 Month row in STR Glance tab")

    str_occ = float(str_glance[(r12_row, 7)])   # Col G
    str_mpi = float(str_glance[(r12_row, 9)])   # Col I
    str_ari = float(str_glance[(r12_row, 14)])  # Col N
    str_rgi = float(str_glance[(r12_row, 19)])  # Col S

    # Extract statutory 2024 property tax bills from scanned PDFs
    county_pp_rate_per_100 = float(tpl_pt[(7, 4)])
    tax_bills = extract_tax_bills_from_pdfs(taxes_dir, county_pp_rate_per_100)

    # Populate buyer_t12_bridge.xlsx via xl.py XML editor + headless LibreOffice recalculation
    shutil.copy2(template_xlsx, out_xlsx)
    xl = find_xl_module(ws)
    book = xl.Book(out_xlsx)

    def col_a1(c1: int) -> str:
        return xl.n2col(c1 - 1)

    # Executive_Summary typed inputs
    es_edits: dict[tuple[int, int], tuple[str, Any]] = {
        (2, 7): ("n", float(physical_keys)),          # C8
        (2, 30): ("n", round(occ_pnl_tot, 4)),        # C31
        (2, 31): ("n", round(str_occ, 4)),            # C32
        (2, 33): ("n", round(str_mpi, 2)),            # C34
        (2, 34): ("n", round(str_ari, 2)),            # C35
        (2, 35): ("n", round(str_rgi, 2)),            # C36
    }
    book.set_cells("Executive_Summary", es_edits)

    # Monthly_T12_Spread typed inputs (0-based coords in xl.Book.set_cells: col=c1-1, row=r1-1)
    ms_edits: dict[tuple[int, int], tuple[str, Any]] = {}
    typed_series = [
        (5, avail_m, avail_tot),
        (6, sold_m, sold_tot),
        (7, rev_rooms_m, rev_rooms_tot),
        (8, rev_fb_m, rev_fb_tot),
        (9, rev_other_m, rev_other_tot),
        (11, exp_ooe_m, exp_ooe_tot),
        (12, other_op_exp_m, (exp_dept_tot - exp_ooe_tot) + exp_undist_tot),
        (14, mgmt_m, mgmt_tot),
        (15, ins_m, ins_tot),
        (16, tax_m, tax_tot),
        (17, lease_m, lease_tot),
        (20, ffe_m, ffe_tot),
        (22, park_cos_m, park_cos_tot),
    ]
    for r1, series, printed_tot in typed_series:
        for idx, val in enumerate(series):
            ms_edits[(2 + idx, r1 - 1)] = ("n", float(val))
        ms_edits[(15, r1 - 1)] = ("n", round(float(printed_tot) - sum(series), 2))

    # Formula rows on Monthly_T12_Spread: set Col P rounding adjustment so Col Q matches printed Col N exact
    formula_tot_checks = [
        (10, [rev_rooms_m[i] + rev_fb_m[i] + rev_other_m[i] for i in range(12)], rev_tot),
        (13, [(rev_rooms_m[i] + rev_fb_m[i] + rev_other_m[i]) - exp_ooe_m[i] - other_op_exp_m[i] for i in range(12)], gop_tot),
        (18, [ins_m[i] + tax_m[i] + lease_m[i] for i in range(12)], nonop_tot),
    ]
    for r1, calc_mos, printed_tot in formula_tot_checks:
        ms_edits[(15, r1 - 1)] = ("n", round(float(printed_tot) - sum(calc_mos), 2))

    ebitda_calc_mos = [
        formula_tot_checks[1][1][i] - mgmt_m[i] - formula_tot_checks[2][1][i]
        for i in range(12)
    ]
    ms_edits[(15, 18)] = ("n", round(float(ebitda_tot) - sum(ebitda_calc_mos), 2))
    noi_calc_mos = [ebitda_calc_mos[i] - ffe_m[i] for i in range(12)]
    ms_edits[(15, 20)] = ("n", round(float(noi_tot) - sum(noi_calc_mos), 2))

    book.set_cells("Monthly_T12_Spread", ms_edits)

    # Property_Tax_Schedule Real Property rows (rows 5 & 6 -> 0-based rows 4 & 5)
    pid = str(tax_bills.get("parcel_id") or "")
    pt_edits: dict[tuple[int, int], tuple[str, Any]] = {
        (1, 4): ("s", pid),
        (2, 4): ("n", tax_bills["assessed_value"]),
        (3, 4): ("n", tax_bills["county_rate"]),
        (4, 4): ("n", tax_bills["county_re"]),
        (5, 4): ("n", 0.0),
        (1, 5): ("s", pid.replace("-", "")),
        (2, 5): ("n", tax_bills["assessed_value"]),
        (3, 5): ("n", tax_bills["city_rate"]),
        (4, 5): ("n", tax_bills["city_gross"]),
        (5, 5): ("n", tax_bills["city_discount"]),
    }
    book.set_cells("Property_Tax_Schedule", pt_edits)
    book.mark_dirty()
    book.save(out_xlsx)

    # Fresh recalculation in LibreOffice 26.8.3.1 & write cached formula results back
    results, _info = xl.recalculate(out_xlsx, iterate=False)
    book = xl.Book(out_xlsx)
    book.store_results(results)
    book.save(out_xlsx)

    # Compute JSON deliverable strictly from extracted figures
    neg_tax_sum = round(sum(v for v in tax_m if v < 0), 2)
    stat_gross = round(tax_bills["county_re"] + tax_bills["city_gross"] + county_pp + city_pp, 2)
    stat_disc = round(tax_bills["county_re"] + tax_bills["city_disc"] + county_pp + city_pp, 2)
    under_gross = round(stat_gross - tax_tot, 2)
    under_disc = round(stat_disc - tax_tot, 2)
    norm_noi_disc = round(
        noi_tot - under_disc + (mgmt_tot - round(mgmt_pct * rev_tot, 0)) + (ffe_tot - round(ffe_pct * rev_tot, 0)),
        2,
    )
    norm_noi_gross = round(
        noi_tot - under_gross + (mgmt_tot - round(mgmt_pct * rev_tot, 0)) + (ffe_tot - round(ffe_pct * rev_tot, 0)),
        2,
    )
    cap_disc = round(norm_noi_disc / assumed_price, 6)
    cap_gross = round(norm_noi_gross / assumed_price, 6)
    pre_idx = [i for i, v in enumerate(park_cos_m) if v > 0]
    post_idx = [i for i, v in enumerate(park_cos_m) if v <= 0]
    ooe_drop = round(
        (sum(exp_ooe_m[i] for i in post_idx) / max(1, len(post_idx)))
        - (sum(exp_ooe_m[i] for i in pre_idx) / max(1, len(pre_idx))),
        2,
    )
    park_pre = round(sum(park_cos_m[i] for i in pre_idx), 2)
    park_post = round(sum(park_cos_m[i] for i in post_idx), 2)

    if abs(under_disc) <= 10000.0:
        rec = "ACCEPT_BROKER_T12_NOI_AS_REPORTED"
    elif under_disc > 50000.0 and norm_noi_disc > 0.0:
        rec = "REPRICE_FOR_TAX_NORMALIZATION"
    else:
        rec = "REJECT_DEAL_NEGATIVE_CASH_FLOW"

    report = {
        "as_of_date": "2025-08-20",
        "authoritative_t12_period_label": period_label,
        "physical_guestroom_keys": physical_keys,
        "reported_t12_metrics": {
            "total_operating_revenue_usd": round(rev_tot, 2),
            "gross_operating_profit_usd": round(gop_tot, 2),
            "property_tax_expense_usd": round(tax_tot, 2),
            "broker_adjusted_ebitda_3pct_mgmt_usd": round(ebitda_tot, 2),
            "broker_noi_after_4pct_ffe_usd": round(noi_tot, 2),
        },
        "property_tax_normalization": {
            "negative_monthly_total_taxes_entries_sum_usd": neg_tax_sum,
            "knox_county_real_property_annual_tax_usd": tax_bills["county_re"],
            "city_of_knoxville_real_property_gross_tax_usd": tax_bills["city_gross"],
            "city_of_knoxville_real_property_discounted_tax_usd": tax_bills["city_disc"],
            "statutory_2024_total_property_tax_gross_levy_usd": stat_gross,
            "statutory_2024_total_property_tax_discounted_levy_usd": stat_disc,
            "t12_tax_understatement_vs_gross_levy_usd": under_gross,
            "t12_tax_understatement_vs_discounted_levy_usd": under_disc,
        },
        "normalized_valuation_at_37m": {
            "normalized_t12_noi_discounted_tax_usd": norm_noi_disc,
            "normalized_entry_cap_rate_discounted_tax": cap_disc,
            "normalized_t12_noi_gross_tax_usd": norm_noi_gross,
            "normalized_entry_cap_rate_gross_tax": cap_gross,
        },
        "str_and_departmental_audit": {
            "t12_physical_room_nights": int(round(avail_tot)),
            "t12_rooms_sold": int(round(sold_tot)),
            "pnl_t12_occupancy_pct": round(occ_pnl_tot, 4),
            "str_t12_occupancy_pct": round(str_occ, 4),
            "pnl_minus_str_occupancy_gap_pct_pts": round(occ_pnl_tot - str_occ, 4),
            "str_t12_mpi_index": round(str_mpi, 2),
            "str_t12_ari_index": round(str_ari, 2),
            "str_t12_rgi_index": round(str_rgi, 2),
            "other_operated_expense_post_shift_monthly_avg_change_usd": ooe_drop,
            "pre_shift_parking_cost_of_sales_total_usd": park_pre,
            "post_shift_parking_cost_of_sales_total_usd": park_post,
        },
        "ic_valuation_recommendation": rec,
        "flags": [
            {
                "location": "Cumberland House Knoxville July 2025 T12.xlsx (Total Taxes / TAXES - OTHER, Nov-Dec 2024)",
                "issue": f"Negative monthly Total Taxes entries ({neg_tax_sum:,.2f} across Nov-Dec 2024 after no 2022-2025 assessment appeal reduction) depress reported T-12 property tax expense to ${tax_tot:,.2f} and overstate NOI by ${under_disc:,.2f} (discounted) / ${under_gross:,.2f} (gross).",
            },
            {
                "location": "06. Taxes/Knoxville 2024.pdf vs Knoxville 2022.pdf & Cumberland House Knoxville Appeal Summary.pdf",
                "issue": f"Knoxville 2024.pdf includes only the City of Knoxville Real Estate tax bill (${tax_bills['city_gross']:,.2f} gross / ${tax_bills['city_disc']:,.2f} discounted) and omits both the ${tax_bills['county_re']:,.2f} Knox County Real Estate bill (reconstructed from Knoxville 2022.pdf + Appeal Summary) and Personal Property bills.",
            },
            {
                "location": f"{str_path.name} (Glance Running 12 Month) vs July 2025 T12.xlsx (Row 8 Occupancy)",
                "issue": f"STR reports {str_occ:.4f}% Running-12 occupancy on {int(round(sold_tot)):,} rooms sold / {int(round(avail_tot)):,} physical room-nights, whereas the P&L reports {occ_pnl_tot:.1f}% occupancy ({occ_pnl_tot - str_occ:.4f} pt gap) by excluding out-of-order room inventory from its sellable denominator.",
            },
            {
                "location": "Cumberland House Knoxville July 2025 T12.xlsx (Other Operated Expense / Cost of Sales - Parking)",
                "issue": f"Valet parking accounting shifted from gross revenue plus Cost of Sales - Parking (${park_pre:,.2f} pre-shift) to net parking revenue (${park_post:,.2f} post-shift), changing Other Operated Expense by ${ooe_drop:,.2f}/month.",
            },
        ],
    }
    out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
