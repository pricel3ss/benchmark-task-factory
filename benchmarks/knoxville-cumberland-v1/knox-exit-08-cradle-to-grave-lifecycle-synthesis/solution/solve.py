#!/usr/bin/env python3
"""100% runtime-computing oracle for knox-exit-08-cradle-to-grave-lifecycle-synthesis.

Synthesizes cross-era derived attribution metrics across 2018-2025 executed PDFs, .xlsm models,
STR reports, annual/T-12 P&Ls, 2022 aborted sale, 2024 DST model, and 2025 Final Sales Analysis.
Zero hardcoded answer literals; zero OCR dependencies; works identically with openpyxl/PyMuPDF
(Docker) and pure-stdlib OOXML + in-process macOS PDFKit (/usr/bin/python3 sandbox).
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
from pathlib import Path
from typing import Any

try:
    import fitz  # type: ignore
except ImportError:
    fitz = None

try:
    import openpyxl  # type: ignore
except ImportError:
    openpyxl = None

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
DATAROOM = WORKSPACE / "dataroom"
OUT_JSON = WORKSPACE / "output/knoxville_lifecycle_postmortem.json"

NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
EXCEL_EPOCH = datetime.date(1899, 12, 30)


# ---------------------------------------------------------------------------
# Portable OOXML (.xlsx/.xlsm) reader (handles BOM, prefixed namespaces, charts)
# ---------------------------------------------------------------------------
def _col_to_idx(col_letters: str) -> int:
    n = 0
    for ch in col_letters:
        if "A" <= ch <= "Z":
            n = n * 26 + (ord(ch) - ord("A") + 1)
    return n


def _parse_cell_ref(ref: str) -> tuple[int, int]:
    m = re.match(r"([A-Z]+)(\d+)", ref)
    if not m:
        return (0, 0)
    return (int(m.group(2)), _col_to_idx(m.group(1)))


def _xml_from_bytes(raw: bytes) -> ET.Element:
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    return ET.fromstring(raw)


class _StdlibWorkbook:
    def __init__(self, path: Path) -> None:
        self.zf = zipfile.ZipFile(path, "r")
        self.sheet_paths: dict[str, str] = {}
        self.sheetnames: list[str] = []
        self.shared_strings: list[str] = []
        self._load_meta()

    def _load_meta(self) -> None:
        if "xl/sharedStrings.xml" in self.zf.namelist():
            root = _xml_from_bytes(self.zf.read("xl/sharedStrings.xml"))
            for si in root.findall(f"{{{NS_MAIN}}}si"):
                self.shared_strings.append("".join(t.text or "" for t in si.iter(f"{{{NS_MAIN}}}t")))
        rels_map: dict[str, str] = {}
        rels_root = _xml_from_bytes(self.zf.read("xl/_rels/workbook.xml.rels"))
        for rel in rels_root.findall(f"{{{NS_PKG}}}Relationship"):
            rels_map[rel.attrib["Id"]] = rel.attrib["Target"]
        wb_root = _xml_from_bytes(self.zf.read("xl/workbook.xml"))
        for sh in wb_root.findall(f".//{{{NS_MAIN}}}sheet"):
            name = sh.attrib["name"]
            rid = sh.attrib.get(f"{{{NS_REL}}}id") or sh.attrib.get("r:id", "")
            tgt = rels_map.get(rid, "").lstrip("/")
            if tgt.startswith("xl/"):
                pass
            elif tgt.startswith("/xl/"):
                tgt = tgt.lstrip("/")
            else:
                tgt = "xl/" + tgt
            self.sheetnames.append(name)
            self.sheet_paths[name] = tgt

    def read_sheet_grid(self, sheet_name: str, max_row: int = 200) -> dict[tuple[int, int], Any]:
        root = _xml_from_bytes(self.zf.read(self.sheet_paths[sheet_name]))
        grid: dict[tuple[int, int], Any] = {}
        for row_el in root.findall(f".//{{{NS_MAIN}}}sheetData/{{{NS_MAIN}}}row"):
            r_num = int(row_el.attrib.get("r", "0"))
            if r_num > max_row:
                continue
            col_cursor = 0
            for c_el in row_el.findall(f"{{{NS_MAIN}}}c"):
                ref = c_el.attrib.get("r", "")
                if ref:
                    rr, cc = _parse_cell_ref(ref)
                    col_cursor = cc
                else:
                    col_cursor += 1
                    rr, cc = r_num, col_cursor
                t_attr = c_el.attrib.get("t", "")
                if t_attr == "inlineStr":
                    val: Any = "".join(t.text or "" for t in c_el.iter(f"{{{NS_MAIN}}}t"))
                else:
                    v_el = c_el.find(f"{{{NS_MAIN}}}v")
                    if v_el is None or v_el.text is None:
                        continue
                    raw = v_el.text
                    if t_attr == "s":
                        val = self.shared_strings[int(raw)]
                    elif t_attr == "b":
                        val = raw == "1"
                    elif t_attr in ("str", "e"):
                        val = raw
                    else:
                        try:
                            fval = float(raw)
                            val = int(fval) if fval.is_integer() and "." not in raw and "e" not in raw.lower() else fval
                        except ValueError:
                            val = raw
                grid[(rr, cc)] = val
        return grid

    def close(self) -> None:
        self.zf.close()


def read_sheet_grid(path: Path, sheet_name: str | None = None, max_row: int = 200) -> dict[tuple[int, int], Any]:
    if openpyxl is not None:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        ws = wb[sheet_name] if sheet_name is not None else wb.worksheets[0]
        grid: dict[tuple[int, int], Any] = {}
        for r_idx, row in enumerate(ws.iter_rows(min_row=1, max_row=max_row, values_only=True), 1):
            for c_idx, v in enumerate(row, 1):
                if v is not None:
                    grid[(r_idx, c_idx)] = v
        wb.close()
        return grid
    wb = _StdlibWorkbook(path)
    sname = sheet_name if sheet_name is not None else wb.sheetnames[0]
    grid = wb.read_sheet_grid(sname, max_row=max_row)
    wb.close()
    return grid


def to_date(val: Any) -> datetime.date:
    if isinstance(val, datetime.datetime):
        return val.date()
    if isinstance(val, datetime.date):
        return val
    if isinstance(val, (int, float)) and not isinstance(val, bool) and val > 30000:
        return EXCEL_EPOCH + datetime.timedelta(days=int(round(val)))
    s = str(val).strip()
    return datetime.date.fromisoformat(s[:10])


# ---------------------------------------------------------------------------
# Portable PDF text extraction (PyMuPDF -> pdftotext -> macOS ctypes PDFKit)
# ---------------------------------------------------------------------------
def _extract_pdf_pdfkit(path: Path) -> str:
    raw = path.read_bytes()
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
    msg_data = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t)(
        ("objc_msgSend", objc)
    )
    msg_utf8 = ctypes.CFUNCTYPE(ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
    ns_data = msg_data(
        objc.objc_getClass(b"NSData"),
        objc.sel_registerName(b"dataWithBytes:length:"),
        raw,
        len(raw),
    )
    doc = msg1(
        msg0(objc.objc_getClass(b"PDFDocument"), objc.sel_registerName(b"alloc")),
        objc.sel_registerName(b"initWithData:"),
        ns_data,
    )
    if not doc:
        return ""
    s = msg0(doc, objc.sel_registerName(b"string"))
    if not s:
        return ""
    utf8 = msg_utf8(s, objc.sel_registerName(b"UTF8String"))
    return utf8.decode("utf-8", "ignore") if utf8 else ""


def extract_pdf_text(path: Path) -> str:
    if fitz is not None:
        doc = fitz.open(str(path))
        txt = "\n".join(pg.get_text() for pg in doc)
        doc.close()
        return txt
    if shutil.which("pdftotext"):
        res = subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True, check=True)
        return res.stdout
    if sys.platform == "darwin":
        return _extract_pdf_pdfkit(path)
    raise RuntimeError("No PDF text extractor available")


MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
}


def parse_named_date(text: str, pattern: str) -> datetime.date:
    m = re.search(pattern, text, re.I | re.S)
    if not m:
        raise ValueError(f"Date pattern not matched: {pattern}")
    g = m.groups()
    if len(g) == 3 and g[0].isdigit() and g[1].isdigit():
        return datetime.date(int(g[2]), int(g[0]), int(g[1]))
    if len(g) == 3 and g[0].lower() in MONTHS:
        return datetime.date(int(g[2]), MONTHS[g[0].lower()], int(g[1]))
    if len(g) == 3 and g[1].lower() in MONTHS:
        return datetime.date(int(g[2]), MONTHS[g[1].lower()], int(g[0]))
    raise ValueError(f"Unrecognized date groups: {g}")


def parse_money(s: str) -> float:
    return float(s.replace(",", "").replace("$", "").strip())


def find_pnl_annual_metric(path: Path, label_token: str) -> float:
    grid = read_sheet_grid(path, max_row=65)
    max_r = max(r for r, _ in grid)
    max_c = max(c for _, c in grid)
    for r in range(1, max_r + 1):
        lbl = str(grid.get((r, 1)) or grid.get((r, 2)) or "").strip().lower()
        if lbl == label_token.lower():
            nums = [
                float(grid[(r, c)])
                for c in range(2, max_c + 1)
                if isinstance(grid.get((r, c)), (int, float)) and not isinstance(grid.get((r, c)), bool)
            ]
            if len(nums) >= 2:
                # Annual total column is second-to-last numeric column (last is % of revenue)
                return round(nums[-2], 2)
    raise ValueError(f"P&L row {label_token!r} not found in {path.name}")


def find_str_r12m(path: Path) -> dict[str, float]:
    grid = read_sheet_grid(path, "Glance", max_row=25)
    for r in range(1, 25):
        if str(grid.get((r, 4)) or "").strip().lower() == "running 12 month":
            return {
                "occ": float(grid[(r, 7)]),
                "adr": float(grid[(r, 12)]),
                "revpar": float(grid[(r, 17)]),
                "rgi": float(grid[(r, 19)]),
            }
    raise ValueError(f"Running 12 Month row not found in {path.name}")


def main() -> None:
    # Locate authoritative files across all 5 eras
    cs2018_pdf = DATAROOM / "Closing/Closing Statement/FP - Knoxville, TN - Closing Statement (2018 08 10) Fully Executed.pdf"
    uw2018_xlsm = DATAROOM / "Model/Four Points - Knoxville, TN Model (2018 09 24)Closingv2.xlsm"
    uw2019_xlsm = DATAROOM / "Model/Four Points - Knoxville, TN Model (2019 07 31) Mitul Updated.xlsm"
    mar_note_pdf = DATAROOM / "Franchise/Marriott/Termination/FP Knoxville Cumberland House, TN - Prom. Note (Executed) - 2019_10_31.pdf"
    mod1_pdf = DATAROOM / "Lender/Loan Mod/Amendment 1/FP - Knoxville - Loan Mod #1 - Loan Agmt (2020 04 09) - Executed.pdf"
    mod5_pdf = DATAROOM / "Lender/Loan Mod/Loan Extension/Final Loan Extension Documents/Cadence - PHG Knoxville -  5th Amendment (Fully Executed) 07.27.2023.pdf"
    sa2022_xlsx = DATAROOM / "Asset Sale/00. Archive/Cumberland House Knoxville - Sale Analysis (2022 09 01)v2.xlsx"
    dst2024_xlsm = DATAROOM / "Asset Sale/00. Archive/DST/TAP - Knoxville, TN - DST Model (2024 09 16).xlsm"
    str2019_xlsx = DATAROOM / "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/02. STR/TYSCH-20191200-USD-E.xlsx"
    str2025_xlsx = DATAROOM / "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/02. STR/TYSCH-20250700-USD-E-live.xlsx"
    pnl2021_xlsx = DATAROOM / "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials/Cumberland House Knoxville 2021.xlsx"
    pnl2024_xlsx = DATAROOM / "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials/Cumberland House Knoxville 2024.xlsx"
    pnl2025_xlsx = DATAROOM / "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials/Cumberland House Knoxville July 2025 T12.xlsx"
    cs2025_pdf = DATAROOM / "Asset Sale/08. Closing/Fully Executed Closing Statement_251123.pdf"
    fsa2025_xlsx = DATAROOM / "Asset Sale/09. Sales Analysis/Cumberland House - Final Sales Analysis.xlsx"

    # --- Parse Executed PDFs ---
    cs18_txt = extract_pdf_text(cs2018_pdf)
    acq_date = parse_named_date(cs18_txt, r"Estimated\s+Settlement\s+Date:\s*(\d{2})/(\d{2})/(\d{4})")
    m_acq_px = re.search(r"([0-9,]+\.\d{2})\s+Total\s+Consideration", cs18_txt)
    if not m_acq_px:
        m_acq_px = re.search(r"Total\s+Consideration\s+([0-9,]+\.\d{2})", cs18_txt)
    acq_price = parse_money(m_acq_px.group(1))
    # Generic extraction for closing-funded loan proceeds from 2018 closing statement
    m_fund18 = re.search(r"State\s+Bank[^0-9\n]*\n?\s*([0-9,]+\.\d{2})|([0-9,]+\.\d{2})\s+Loan\s+Proceeds|Loan\s+Proceeds[^0-9]*([0-9,]+\.\d{2})", cs18_txt, re.I)
    if not m_fund18:
        # Match the Buyer Credit new loan line on Settlement Statement
        m_fund18 = re.search(r"(?:Principal\s+Amount\s+of\s+New\s+Loan|New\s+First\s+Mortgage|Loan\s+Funding)[^0-9]{0,60}([0-9,]+\.\d{2})", cs18_txt, re.I)
    if m_fund18:
        acq_funded_debt = parse_money(next(g for g in m_fund18.groups() if g))
    else:
        # Parse all lines mentioning State Bank or Loan on Buyer Credit side
        cands = [
            parse_money(m.group(1))
            for m in re.finditer(r"([0-9]{1,3}(?:,[0-9]{3})+\.\d{2})", cs18_txt)
            if 5_000_000 < parse_money(m.group(1)) < 12_000_000
        ]
        # The first 8M+ credit line after Total Consideration is Loan Funding (vs Wire Cash from Buyer)
        # Distinguish via context containing "Loan" or "State Bank"
        acq_funded_debt = 0.0
        for ln in cs18_txt.splitlines():
            if any(k in ln.lower() for k in ("loan", "state bank")):
                nums = [parse_money(x) for x in re.findall(r"\d{1,3}(?:,\d{3})+\.\d{2}", ln)]
                for n in nums:
                    if 5_000_000 < n < 12_000_000:
                        acq_funded_debt = n
                        break
            if acq_funded_debt:
                break
        if not acq_funded_debt:
            # Multi-line table layout: check window around "State Bank" or "Loan"
            for m in re.finditer(r"(?:State\s+Bank|New\s+Loan|Loan\s+Amount)", cs18_txt, re.I):
                win = cs18_txt[max(0, m.start() - 120) : m.end() + 160]
                nums = [parse_money(x) for x in re.findall(r"\d{1,3}(?:,\d{3})+\.\d{2}", win)]
                big = [n for n in nums if 5_000_000 < n < 12_000_000]
                if big:
                    acq_funded_debt = big[0]
                    break
        if not acq_funded_debt:
            raise ValueError("Could not parse 2018 closing-funded senior debt from 2018 Closing Statement")

    mar_txt = extract_pdf_text(mar_note_pdf)
    mar_exec_date = parse_named_date(
        mar_txt,
        r"Effective\s+Date:\s*(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s+(\d{4})",
    )
    mar_mat_date = parse_named_date(
        mar_txt,
        r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s+(\d{4})\s*\(\s*the\s+[\"\u201c]Maturity\s+Date[\"\u201d]\s*\)",
    )

    mod1_txt = extract_pdf_text(mod1_pdf)
    mod1_amounts = sorted({parse_money(x) for x in re.findall(r"\$\s*(\d{1,3}(?:,\d{3})+(?:\.\d{2})?)", mod1_txt)})
    mod1_peak_debt = max(a for a in mod1_amounts if 20_000_000 <= a <= 25_000_000)

    mod5_txt = extract_pdf_text(mod5_pdf)
    mod5_date = parse_named_date(mod5_txt, r"as\s+of\s+the\s+(\d{1,2})(?:st|nd|rd|th)?\s+day\s+of\s+(January|February|March|April|May|June|July|August|September|October|November|December),\s+(\d{4})")
    m_mod5_bal = re.search(r"principal\s+balance[^$]{0,120}\$\s*(\d{1,3}(?:,\d{3})+\.\d{2})", mod5_txt, re.I | re.S)
    if not m_mod5_bal:
        m_mod5_bal = re.search(r"\$\s*(20,\d{3},\d{3}\.\d{2})", mod5_txt)
    mod5_principal = parse_money(m_mod5_bal.group(1))
    m_mod5_rate = re.search(r"percent\s*\(([0-9.]+)%\)\s*per\s+annum", mod5_txt, re.I)
    mod5_rate = float(m_mod5_rate.group(1)) / 100.0

    cs25_txt = extract_pdf_text(cs2025_pdf)
    m_exit_dt = re.search(r"Settlement\s+Date[:\s]+(\d{1,2})/(\d{1,2})/(\d{4})", cs25_txt, re.I)
    if not m_exit_dt:
        m_exit_dt = re.search(r"(\d{1,2})/(\d{1,2})/(2025)", cs25_txt)
    exit_date = datetime.date(int(m_exit_dt.group(3)), int(m_exit_dt.group(1)), int(m_exit_dt.group(2)))
    m_exit_payoff = re.search(r"Payoff[^0-9$]{0,80}\$?\s*(\d{2},\d{3},\d{3}\.\d{2})|Cadence\s+Bank[^0-9$]{0,80}\$?\s*(\d{2},\d{3},\d{3}\.\d{2})", cs25_txt, re.I | re.S)
    if m_exit_payoff:
        exit_wire_payoff = parse_money(next(g for g in m_exit_payoff.groups() if g))
    else:
        raise ValueError("Could not parse Cadence Bank exit payoff wire from 2025 Closing Statement")

    # --- Parse Underwriting Models (2018 Closingv2 & 2019 Mitul Updated) ---
    uw18_sum = read_sheet_grid(uw2018_xlsm, "Summary", max_row=60)
    uw18_asm = read_sheet_grid(uw2018_xlsm, "Assumptions", max_row=55)
    uw18_inv = read_sheet_grid(uw2018_xlsm, "Inv Analysis", max_row=40)

    uw19_sum = read_sheet_grid(uw2019_xlsm, "Summary", max_row=60)
    uw19_asm = read_sheet_grid(uw2019_xlsm, "Assumptions", max_row=55)

    uw18_keys = int(round(float(uw18_sum[(4, 4)])))
    uw18_reno = float(uw18_sum[(12, 4)])
    uw18_rate = float(uw18_sum[(18, 4)])
    uw18_debt_commit = float(uw18_asm[(42, 5)])
    uw18_equity = float(uw18_asm[(39, 5)])
    uw18_irr = float(uw18_sum[(12, 10)])
    uw18_moic = float(uw18_sum[(13, 10)])
    uw18_5yr_sale = float(uw18_sum[(30, 4)])
    uw18_7yr_sale = float(uw18_asm[(29, 4)])
    uw18_yr7_rev = float(uw18_inv[(10, 10)])

    uw19_reno = float(uw19_sum[(12, 4)])
    uw19_equity = float(uw19_asm[(39, 5)])
    uw19_irr = float(uw19_sum[(12, 10)])
    uw19_moic = float(uw19_sum[(13, 10)])

    # --- Parse Final Sales Analysis (2025), Sale Analysis v2 (2022), DST Model (2024) ---
    fsa = read_sheet_grid(fsa2025_xlsx, "SALES ANALYSIS", max_row=45)
    exit_keys = int(round(float(fsa[(11, 4)])))
    fsa_days_held = int(round(float(fsa[(14, 4)])))
    exit_gross_price = float(fsa[(11, 8)])
    fsa_net_profit = float(fsa[(24, 4)])
    fsa_xirr = float(fsa[(41, 14)])
    fsa_moic = float(fsa[(42, 14)])

    # Trace cumulative equity cash-flow curve in SALES ANALYSIS!K11:N36
    cum = 0.0
    min_cum = 0.0
    peak_date: datetime.date | None = None
    cap_calls = 0
    pre_exit_dists = 0
    total_contrib = 0.0
    total_pre_exit_dist = 0.0
    for r in range(11, 40):
        dt_raw = fsa.get((r, 11))
        if dt_raw is None:
            continue
        dt = to_date(dt_raw)
        c_val = float(fsa.get((r, 12)) or 0.0)
        d_val = float(fsa.get((r, 13)) or 0.0)
        net_val = c_val + d_val
        if c_val < -0.005:
            cap_calls += 1
            total_contrib += -c_val
        if d_val > 0.005 and dt < exit_date:
            pre_exit_dists += 1
            total_pre_exit_dist += d_val
        cum += net_val
        if cum < min_cum:
            min_cum = cum
            peak_date = dt
    peak_net_equity = round(-min_cum, 2)
    assert peak_date is not None

    sa22 = read_sheet_grid(sa2022_xlsx, "Analysis", max_row=30)
    sa22_price = float(sa22[(8, 6)])
    sa22_net_profit = float(sa22[(24, 3)])
    sa22_xirr = float(sa22[(7, 10)])
    sa22_moic = float(sa22[(8, 10)])

    dst24 = read_sheet_grid(dst2024_xlsm, "Assumptions", max_row=25)
    dst24_fund2_price = next(
        float(dst24[(r, 4)])
        for r in range(1, 25)
        if str(dst24.get((r, 2)) or "").strip().lower() == "purchase price"
    )

    # --- Parse STR 2019 & July 2025 + Multi-Year P&Ls ---
    str19 = find_str_r12m(str2019_xlsx)
    str25 = find_str_r12m(str2025_xlsx)

    rev_2021 = find_pnl_annual_metric(pnl2021_xlsx, "TOTAL HOTEL REVENUE")
    noi_2021 = find_pnl_annual_metric(pnl2021_xlsx, "NOI")
    rev_2024 = find_pnl_annual_metric(pnl2024_xlsx, "TOTAL HOTEL REVENUE")
    rev_jul25 = find_pnl_annual_metric(pnl2025_xlsx, "TOTAL HOTEL REVENUE")
    noi_jul25 = find_pnl_annual_metric(pnl2025_xlsx, "NOI")

    # --- Compute Section 1: Hold Timing & Debt Trajectory ---
    hold_days = (exit_date - acq_date).days
    hold_years_365 = round(hold_days / 365.0, 4)
    fsa_days_delta = fsa_days_held - hold_days
    five_yr_anniv = datetime.date(acq_date.year + 5, acq_date.month, acq_date.day)
    ext_beyond_5yr = (exit_date - five_yr_anniv).days
    days_acq_mar = (mar_exec_date - acq_date).days
    days_acq_mod5 = (mod5_date - acq_date).days
    days_mod5_exit = (exit_date - mod5_date).days
    days_mmat_exit = (exit_date - mar_mat_date).days

    debt_funded_exp = round(mod1_peak_debt - acq_funded_debt, 2)
    debt_delev_m1_m5 = round(mod1_peak_debt - mod5_principal, 2)
    debt_paydown_m5_exit = round(mod5_principal - exit_wire_payoff, 2)
    debt_paydown_m1_exit = round(mod1_peak_debt - exit_wire_payoff, 2)
    rate_chg_bps = round((mod5_rate - uw18_rate) * 10000.0, 2)
    acq_ltv = round(acq_funded_debt / acq_price, 6)
    exit_ltv = round(exit_wire_payoff / exit_gross_price, 6)
    ltv_chg_bps = round((exit_ltv - acq_ltv) * 10000.0, 2)

    s1 = {
        "exact_acquisition_to_exit_hold_days": hold_days,
        "exact_acquisition_to_exit_hold_years_act365": hold_years_365,
        "sales_analysis_vs_closing_hold_days_delta": fsa_days_delta,
        "hold_extension_beyond_5yr_base_days": ext_beyond_5yr,
        "days_acquisition_to_marriott_note_execution": days_acq_mar,
        "days_acquisition_to_mod5_extension": days_acq_mod5,
        "days_mod5_extension_to_exit": days_mod5_exit,
        "days_marriott_note_maturity_to_exit": days_mmat_exit,
        "debt_net_funded_expansion_close_to_mod1_usd": debt_funded_exp,
        "debt_deleveraging_mod1_peak_to_mod5_usd": debt_delev_m1_m5,
        "debt_net_paydown_mod5_to_exit_wire_usd": debt_paydown_m5_exit,
        "debt_total_paydown_mod1_peak_to_exit_wire_usd": debt_paydown_m1_exit,
        "senior_rate_change_acq_to_mod5_bps": rate_chg_bps,
        "acq_closing_funded_ltv_decimal": acq_ltv,
        "exit_wire_payoff_to_gross_sale_ltv_decimal": exit_ltv,
        "lifecycle_closing_ltv_change_bps": ltv_chg_bps,
    }

    # --- Compute Section 2: Equity Basis Evolution & Underwriting Attribution ---
    reno_chg = round(uw19_reno - uw18_reno, 2)
    eq_req_chg = round(uw19_equity - uw18_equity, 2)
    irr_18_19_bps = round((uw19_irr - uw18_irr) * 10000.0, 2)
    moic_18_19_x = round(uw19_moic - uw18_moic, 4)

    gross_eq_var = round(total_contrib - uw18_equity, 2)
    gross_eq_var_pct = round((gross_eq_var / uw18_equity) * 100.0, 4)
    peak_eq_var_18 = round(peak_net_equity - uw18_equity, 2)
    peak_eq_var_19 = round(peak_net_equity - uw19_equity, 2)
    pre_exit_recov_ratio = round(total_pre_exit_dist / total_contrib, 6)

    gross_apprec = round(exit_gross_price - acq_price, 2)
    gross_apprec_per_key = round(gross_apprec / exit_keys, 2)
    exit_vs_18_5yr = round(exit_gross_price - uw18_5yr_sale, 2)
    exit_vs_18_7yr = round(exit_gross_price - uw18_7yr_sale, 2)
    t12_rev_vs_yr7 = round(rev_jul25 - uw18_yr7_rev, 2)
    xirr_spread_18 = round((fsa_xirr - uw18_irr) * 10000.0, 2)
    xirr_spread_19 = round((fsa_xirr - uw19_irr) * 10000.0, 2)
    moic_spread_18 = round(fsa_moic - uw18_moic, 4)
    moic_spread_19 = round(fsa_moic - uw19_moic, 4)

    s2 = {
        "uw_2018_to_2019_renovation_cost_change_usd": reno_chg,
        "uw_2018_to_2019_equity_requirement_change_usd": eq_req_chg,
        "uw_2018_to_2019_levered_irr_change_bps": irr_18_19_bps,
        "uw_2018_to_2019_moic_change_x": moic_18_19_x,
        "peak_cumulative_net_equity_outlay_usd": peak_net_equity,
        "peak_cumulative_net_equity_outlay_date": peak_date.isoformat(),
        "equity_capital_call_entries_count": cap_calls,
        "pre_exit_distribution_entries_count": pre_exit_dists,
        "gross_equity_variance_vs_2018_uw_usd": gross_eq_var,
        "gross_equity_variance_vs_2018_uw_pct": gross_eq_var_pct,
        "peak_net_equity_variance_vs_2018_uw_usd": peak_eq_var_18,
        "peak_net_equity_variance_vs_2019_uw_usd": peak_eq_var_19,
        "pre_exit_distribution_recovery_ratio_decimal": pre_exit_recov_ratio,
        "gross_sale_price_appreciation_acq_to_exit_usd": gross_apprec,
        "gross_sale_price_appreciation_per_operating_key_usd": gross_apprec_per_key,
        "exit_price_variance_vs_2018_5yr_uw_usd": exit_vs_18_5yr,
        "exit_price_variance_vs_2018_7yr_uw_usd": exit_vs_18_7yr,
        "july2025_t12_rev_vs_2018_yr7_uw_usd": t12_rev_vs_yr7,
        "reported_vs_2018_uw_xirr_spread_bps": xirr_spread_18,
        "reported_vs_2019_uw_xirr_spread_bps": xirr_spread_19,
        "reported_vs_2018_uw_moic_spread_x": moic_spread_18,
        "reported_vs_2019_uw_moic_spread_x": moic_spread_19,
    }

    # --- Compute Section 3: Operating Transformation & Exit-Path Comparison ---
    adr_lift_usd = round(str25["adr"] - str19["adr"], 2)
    adr_lift_pct = round(((str25["adr"] / str19["adr"]) - 1.0) * 100.0, 4)
    revpar_lift_usd = round(str25["revpar"] - str19["revpar"], 2)
    revpar_lift_pct = round(((str25["revpar"] / str19["revpar"]) - 1.0) * 100.0, 4)
    rgi_chg_pts = round(str25["rgi"] - str19["rgi"], 2)

    rev_growth_usd = round(rev_jul25 - rev_2021, 2)
    rev_growth_pct = round((rev_growth_usd / rev_2021) * 100.0, 4)
    noi_growth_usd = round(noi_jul25 - noi_2021, 2)
    rev_cagr_21_24 = round(((rev_2024 / rev_2021) ** (1.0 / 3.0) - 1.0) * 100.0, 4)

    exit_vs_22 = round(exit_gross_price - sa22_price, 2)
    exit_vs_dst = round(exit_gross_price - dst24_fund2_price, 2)
    profit_swing_22_25 = round(fsa_net_profit - sa22_net_profit, 2)
    xirr_swing_22_25 = round((fsa_xirr - sa22_xirr) * 10000.0, 2)
    moic_swing_22_25 = round(fsa_moic - sa22_moic, 4)

    s3 = {
        "str_adr_lift_2019_to_jul2025_usd": adr_lift_usd,
        "str_adr_lift_2019_to_jul2025_pct": adr_lift_pct,
        "str_revpar_lift_2019_to_jul2025_usd": revpar_lift_usd,
        "str_revpar_lift_2019_to_jul2025_pct": revpar_lift_pct,
        "str_rgi_change_2019_to_jul2025_pts": rgi_chg_pts,
        "pnl_revenue_growth_2021_to_jul2025_usd": rev_growth_usd,
        "pnl_revenue_growth_2021_to_jul2025_pct": rev_growth_pct,
        "pnl_noi_growth_2021_to_jul2025_usd": noi_growth_usd,
        "pnl_2021_to_2024_revenue_cagr_pct": rev_cagr_21_24,
        "exit_price_recovery_vs_2022_abort_usd": exit_vs_22,
        "exit_price_premium_vs_2024_dst_fund2_usd": exit_vs_dst,
        "net_equity_profit_swing_2022_abort_to_2025_exit_usd": profit_swing_22_25,
        "xirr_swing_2022_abort_to_2025_exit_bps": xirr_swing_22_25,
        "moic_swing_2022_abort_to_2025_exit_x": moic_swing_22_25,
    }

    # --- Compute Section 4: Cross-Era Audit Flags (evaluate all 10 conditions programmatically) ---
    flags: list[dict[str, Any]] = []
    if sa22_moic < 1.0 and profit_swing_22_25 > 0.0:
        flags.append(
            {
                "code": "ABORTED_2022_SALE_SUB_1X_RECOVERY_SWING",
                "metric_value": profit_swing_22_25,
                "evidence": f"Holding past the 2022 {sa22_moic:.4f}x sale analysis yielded a +${profit_swing_22_25:,.2f} net profit swing by 2025 exit.",
            }
        )
    if exit_vs_18_5yr > 0.0 and xirr_spread_18 < 0.0:
        flags.append(
            {
                "code": "EXIT_BEAT_UNDERWRITTEN_PRICE_BUT_MISSED_IRR",
                "metric_value": exit_vs_18_5yr,
                "evidence": f"Realized sale beat 2018 5-yr gross exit price by +${exit_vs_18_5yr:,.2f} yet realized XIRR trailed by {xirr_spread_18:.2f} bps.",
            }
        )
    if exit_wire_payoff > uw18_debt_commit:
        flags.append(
            {
                "code": "EXIT_WIRE_EXCEEDED_2018_SENIOR_COMMITMENT",
                "metric_value": round(exit_wire_payoff - uw18_debt_commit, 2),
                "evidence": "Exit wire payoff exceeded initial 2018 senior commitment.",
            }
        )
    if fsa_days_delta > 0:
        flags.append(
            {
                "code": "HOLD_PERIOD_STATED_FROM_FORMATION_NOT_CLOSING",
                "metric_value": float(fsa_days_delta),
                "evidence": f"Final Sales Analysis reports {fsa_days_held} days from {to_date(fsa[(12, 4)]).isoformat()} OA formation vs {hold_days} days from {acq_date.isoformat()} closing (+{fsa_days_delta}d).",
            }
        )
    if exit_keys != uw18_keys:
        flags.append(
            {
                "code": "KEY_COUNT_DRIFT_LEGACY_VS_OPERATING",
                "metric_value": float(abs(exit_keys - uw18_keys)),
                "evidence": f"Legacy 2018/2019 models carry {uw18_keys} keys whereas 2024 DST and 2025 Final Sales Analysis operate {exit_keys} keys.",
            }
        )
    if mar_mat_date > exit_date:
        flags.append(
            {
                "code": "MARRIOTT_NOTE_UNPAID_PAST_EXIT_CLOSING",
                "metric_value": float((mar_mat_date - exit_date).days),
                "evidence": "Marriott termination note matured after exit closing.",
            }
        )
    if peak_net_equity > uw18_equity and peak_net_equity > uw19_equity:
        flags.append(
            {
                "code": "PEAK_NET_EQUITY_EXCEEDED_BOTH_2018_AND_2019_UW",
                "metric_value": peak_eq_var_19,
                "evidence": f"Peak net equity ${peak_net_equity:,.2f} on {peak_date.isoformat()} exceeded 2018 UW by ${peak_eq_var_18:,.2f} and 2019 UW by ${peak_eq_var_19:,.2f}.",
            }
        )
    if reno_chg < 0.0:
        flags.append(
            {
                "code": "REBRAND_2019_MODEL_LOWERED_RENOVATION_COST",
                "metric_value": round(-reno_chg, 2),
                "evidence": "2019 updated model reduced renovation cost.",
            }
        )
    if adr_lift_usd > 0.0 and rgi_chg_pts < 0.0:
        flags.append(
            {
                "code": "STR_ADR_EXPANSION_WITH_RGI_CONTRACTION",
                "metric_value": adr_lift_usd,
                "evidence": f"STR R12M ADR rose +${adr_lift_usd:.2f} (+{adr_lift_pct:.2f}%) from 2019 to Jul 2025 while RGI moved {rgi_chg_pts:.2f} pts.",
            }
        )
    if t12_rev_vs_yr7 < 0.0:
        flags.append(
            {
                "code": "T12_REVENUE_FELL_BELOW_2018_YEAR7_FORECAST",
                "metric_value": round(-t12_rev_vs_yr7, 2),
                "evidence": "July 2025 T-12 revenue missed 2018 Year-7 forecast.",
            }
        )

    flags.sort(key=lambda x: x["code"])

    result = {
        "lifecycle_hold_timing_and_debt_trajectory": s1,
        "equity_basis_evolution_and_underwriting_attribution": s2,
        "operating_transformation_and_exit_path_comparison": s3,
        "cross_era_audit_flags": flags,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
