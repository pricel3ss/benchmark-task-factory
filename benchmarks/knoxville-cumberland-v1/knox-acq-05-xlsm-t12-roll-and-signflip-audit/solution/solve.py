#!/usr/bin/env python3
"""100% runtime-computing oracle for knox-acq-05-xlsm-t12-roll-and-signflip-audit.

Parses raw P&Ls, STR STAR workbook, AST Defeasance letter, SBT Commitment Letter,
and Underwriting Transmittal from /workspace/deal/, updates /workspace/output/working_model.xlsm
via /opt/xl (xl.Book) with iterative headless LibreOffice recalculation, and writes
/workspace/output/t12_model_audit.json with deterministic byte-identical output.
"""
from __future__ import annotations

import calendar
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


def _find_xl_home() -> Path:
    env_xl = os.environ.get("XL_HOME")
    if env_xl and Path(env_xl).is_dir():
        return Path(env_xl)
    opt_xl = Path("/opt/xl")
    if opt_xl.is_dir():
        return opt_xl
    local_xl = Path(__file__).resolve().parents[1] / "environment/tools/xl"
    if local_xl.is_dir():
        return local_xl
    raise RuntimeError("Could not locate xl library directory")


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
        pages = [f"=== PAGE {i + 1} ===\n{pg.get_text('text')}" for i, pg in enumerate(doc)]
        doc.close()
        return "\n".join(pages)
    except ImportError:
        pass
    if shutil.which("pdftotext"):
        res = subprocess.run(
            ["pdftotext", "-layout", str(pdf_path), "-"],
            capture_output=True,
            text=True,
            check=True,
        )
        return res.stdout
    extractor = _get_macos_pdf_extractor()
    res = subprocess.run([extractor, str(pdf_path)], capture_output=True, text=True, check=True)
    return res.stdout


NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def _read_ooxml_sheets(xlsx_path: Path) -> dict[str, dict[int, dict[str, Any]]]:
    sheets: dict[str, dict[int, dict[str, Any]]] = {}
    with zipfile.ZipFile(xlsx_path, "r") as zf:
        ss: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            sroot = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sroot.findall("s:si", NS):
                ss.append("".join(t.text or "" for t in si.findall(".//s:t", NS)))
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rid_map = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels}
        for sh in wb.findall(".//s:sheet", NS):
            name = sh.attrib["name"]
            rid = sh.attrib[
                "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
            ]
            tgt = rid_map[rid].lstrip("/")
            if not tgt.startswith("xl/"):
                tgt = "xl/" + tgt
            root = ET.fromstring(zf.read(tgt))
            rows: dict[int, dict[str, Any]] = {}
            for row in root.findall(".//s:row", NS):
                rnum = int(row.attrib["r"])
                rdict: dict[str, Any] = {}
                for c in row.findall("s:c", NS):
                    ref = c.attrib["r"]
                    col = "".join(ch for ch in ref if ch.isalpha())
                    t = c.attrib.get("t", "")
                    v_el = c.find("s:v", NS)
                    if v_el is None or v_el.text is None:
                        continue
                    raw_v = v_el.text
                    if t == "s":
                        rdict[col] = ss[int(raw_v)]
                    elif t in ("str", "inlineStr"):
                        rdict[col] = raw_v
                    else:
                        try:
                            rdict[col] = float(raw_v)
                        except ValueError:
                            rdict[col] = raw_v
                if rdict:
                    rows[rnum] = rdict
            sheets[name] = rows
    return sheets


def load_workbook_grid(path: Path) -> dict[str, dict[int, dict[str, Any]]]:
    if path.suffix.lower() in (".xlsx", ".xlsm"):
        return _read_ooxml_sheets(path)
    try:
        import xlrd  # type: ignore

        wb = xlrd.open_workbook(str(path))
        col_letters = lambda idx: (  # noqa: E731
            (chr(64 + idx // 26) if idx >= 26 else "") + chr(65 + idx % 26)
        )
        out: dict[str, dict[int, dict[str, Any]]] = {}
        for sname in wb.sheet_names():
            sh = wb.sheet_by_name(sname)
            rows: dict[int, dict[str, Any]] = {}
            for r in range(sh.nrows):
                rd: dict[str, Any] = {}
                for c in range(sh.ncols):
                    ct = sh.cell_type(r, c)
                    if ct in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
                        continue
                    v = sh.cell_value(r, c)
                    if v != "":
                        rd[col_letters(c)] = float(v) if ct == xlrd.XL_CELL_NUMBER else str(v)
                if rd:
                    rows[r + 1] = rd
            out[sname] = rows
        return out
    except ImportError:
        pass

    soffice = _find_soffice()
    with tempfile.TemporaryDirectory(dir="/tmp", prefix="knox_xls_") as td:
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
                str(path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        conv = Path(td) / (path.stem + ".xlsx")
        return _read_ooxml_sheets(conv)


def _normalize_zip_timestamps(
    zip_path: Path, fixed_dt: tuple[int, int, int, int, int, int]
) -> None:
    tmp = zip_path.with_suffix(".norm.tmp")
    with zipfile.ZipFile(zip_path, "r") as zin, zipfile.ZipFile(
        tmp, "w", zipfile.ZIP_DEFLATED
    ) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            zinfo = zipfile.ZipInfo(filename=info.filename, date_time=fixed_dt)
            zinfo.compress_type = zipfile.ZIP_DEFLATED
            zinfo.external_attr = info.external_attr
            zinfo.create_system = info.create_system
            zout.writestr(zinfo, data)
    os.replace(tmp, zip_path)


def _parse_money(token: str) -> float:
    return float(token.replace("$", "").replace(",", "").strip())


def main() -> int:
    xl_home = _find_xl_home()
    sys.path.insert(0, str(xl_home))
    import xl  # type: ignore

    workspace = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
    deal = workspace / "deal"
    out_dir = workspace / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Read Underwriting Transmittal scratch GOP figure
    transmittal_rel = "Underwriting_Transmittal_2018_08_06.txt"
    transmittal_txt = (deal / transmittal_rel).read_text(encoding="utf-8")
    m_draft_gop = re.search(
        r"Gross\s+Operating\s+Profit\s+of\s+\$([\d,]+(?:\.\d+)?)",
        transmittal_txt,
        re.I,
    )
    if not m_draft_gop:
        raise RuntimeError("Could not parse draft GOP from transmittal note")
    transmittal_draft_gop = _parse_money(m_draft_gop.group(1))

    # 2. Parse restated 12/31/2017 Full Service P&L PDF
    pnl_2017_rel = (
        "Due Diligence/Financials/FP - Knoxville, TN - Full Service Profit and Loss Statement (2017 12).pdf"
    )
    pnl_2017_txt = extract_pdf_text(deal / pnl_2017_rel)
    m_other_rev_17 = re.search(
        r"Other\s+Revenue\s+([\d,]+)\s+\d+\.\d+%", pnl_2017_txt
    )
    m_op_leases_17 = re.search(
        r"Operating\s+Leases\s+([\d,]+)\s+\d+\.\d+%", pnl_2017_txt
    )
    if not (m_other_rev_17 and m_op_leases_17):
        raise RuntimeError("Could not parse restated 2017 Other Revenue / Operating Leases")
    ye2017_other_rev_restated = _parse_money(m_other_rev_17.group(1))
    ye2017_op_leases_restated = _parse_money(m_op_leases_17.group(1))

    # 3. Parse June 2018 T-12 Full Service P&L (Knoxville TT 0618.xls)
    tt_rel = "Due Diligence/Financials/FP - Knoxville, TN - Knoxville TT 0618.xls"
    tt_rows = load_workbook_grid(deal / tt_rel)["Sheet1"]
    tt_by_label: dict[str, float] = {}
    for _, rdict in sorted(tt_rows.items()):
        lbl = str(rdict.get("A", "") or "").strip()
        n_val = rdict.get("N")
        if lbl and isinstance(n_val, (int, float)) and lbl not in tt_by_label:
            tt_by_label[lbl] = float(n_val)

    avail_rooms = tt_by_label["Rooms Available"]
    occ_rooms = tt_by_label["Rooms Occupied"]
    room_rev = tt_by_label["Room Revenue"]
    food_rev = tt_by_label["Food Revenue"]
    bev_rev = tt_by_label["Beverage Revenue"]
    tel_rev = tt_by_label["Telephone Revenue"]
    other_rev = tt_by_label["Other Revenue"]

    rooms_exp = tt_by_label["Total Rooms Expenses"]
    food_exp = tt_by_label["Total Food Expense"]
    bev_exp = tt_by_label["Total Beverage Expense"]
    tel_cost = tt_by_label["Total Telephone Costs"]
    other_op_cost = tt_by_label["Total Other Operating Costs"]
    internet_cost = tt_by_label["Internet Cost"]

    ga_exp = tt_by_label["General and Administrative"]
    sm_exp = next(v for k, v in tt_by_label.items() if k.startswith("Sales & Marketing"))
    fran_exp = tt_by_label["Franchise Costs"]
    util_exp = tt_by_label["Utilities"]
    rm_exp = tt_by_label["Maintenance and Repairs"]

    ins_prop = tt_by_label["Insurance Property"]
    op_leases = tt_by_label["Operating Leases"]
    pp_taxes = tt_by_label["Personal Property Taxes"]
    re_taxes = tt_by_label["Real Estate Taxes"]

    # 4. Parse STR June 2018 STAR Report (Due Diligence/STR/June 2018.xls)
    str_rel = "Due Diligence/STR/June 2018.xls"
    str_sheets = load_workbook_grid(deal / str_rel)
    toc_sheet = str_sheets["Table of Contents"]
    toc_blob = " ".join(
        str(v) for rd in toc_sheet.values() for v in rd.values() if isinstance(v, str)
    )
    m_month = re.search(r"For\s+the\s+Month\s+of:\s+([A-Za-z]+)\s+(\d{4})", toc_blob)
    if not m_month:
        raise RuntimeError("Could not parse report month/year from STR June 2018.xls")
    month_num = list(calendar.month_name).index(m_month.group(1))
    year_num = int(m_month.group(2))
    last_day = calendar.monthrange(year_num, month_num)[1]
    str_end_date = dt.date(year_num, month_num, last_day)
    str_excel_serial = float((str_end_date - dt.date(1899, 12, 30)).days)

    comp_rows = str_sheets["Comp"]
    # Identify Running 12 Month columns for 2016, 2017, 2018 dynamically from row 20
    r12_cols: dict[int, str] = {}
    for col, val in comp_rows[20].items():
        if col >= "AC" and isinstance(val, (int, float)) and int(val) in (2016, 2017, 2018):
            r12_cols[int(val)] = col
    if set(r12_cols) != {2016, 2017, 2018}:
        raise RuntimeError(f"Unexpected STR Running 12M year columns: {r12_cols}")

    # 5. Parse Executed SBT Commitment Letter (2018-07-18) & June 19 Defeasance Fee Estimate Letter
    sbt_rel = "Lender/FP - Knoxville TN - SBT - Commitment Letter (2018 07 18) - Executed.pdf"
    sbt_txt = extract_pdf_text(deal / sbt_rel)
    m_dm = re.search(
        r"Deferred\s+Maintena[nc]+e\s+Costs.*?Total\s+Project\s+Cost\s+([\d,]+)",
        sbt_txt,
        re.I | re.S,
    )
    m_rate = re.search(r"FIXED\s+RATE\s+INTEREST\s+RATE:\s*(\d+(?:\.\d+)?)%", sbt_txt, re.I)
    m_amort = re.search(r"based\s+on\s+a\s+(\d+)\s+year\s+amortization", sbt_txt, re.I)
    m_orig = re.search(
        r"loan\s+origination\s+fee\s+in\s+the\s+amount\s+of\s+\$[\d,]+\s*\((\d+(?:\.\d+)?)%\)",
        sbt_txt,
        re.I | re.S,
    )
    if not (m_dm and m_rate and m_amort and m_orig):
        raise RuntimeError("Could not parse executed SBT commitment terms")
    sbt_dm_budget = _parse_money(m_dm.group(1))
    sbt_rate = float(m_rate.group(1)) / 100.0
    sbt_amort_years = float(m_amort.group(1))
    sbt_orig_fee_ratio = float(m_orig.group(1)) / 100.0

    def_rel = "Lender/CMBS Defeasance/FP - Knoxville, TN - Defeasance Fee Estimate Letter (2018 06 19).pdf"
    def_txt = extract_pdf_text(deal / def_rel)
    m_def_pen = re.search(
        r"Total\s+Estimated\s+Penalty\s+\$?\s*([\d,]+(?:\.\d+)?)", def_txt, re.I
    )
    if not m_def_pen:
        raise RuntimeError("Could not parse Total Estimated Penalty from 06-19 defeasance letter")
    defeasance_penalty_est = _parse_money(m_def_pen.group(1))

    # 6. Copy baseline working_model.xlsm -> /workspace/output/working_model.xlsm and inspect baselines
    base_xlsm = deal / "model/working_model.xlsm"
    out_xlsm = out_dir / "working_model.xlsm"
    shutil.copy2(base_xlsm, out_xlsm)

    book = xl.Book(out_xlsm)
    cf_cells = book.cells("CF Analysis - Input")
    prelim_ye2017_other_rev = float(xl.stored(cf_cells[(xl.col2n("P"), 22)]))
    prelim_ye2017_op_leases = float(xl.stored(cf_cells[(xl.col2n("P"), 57)]))

    reno_cells = book.cells("Renovation & AP")
    stale_dm_placeholder = float(xl.stored(reno_cells[(xl.col2n("C"), 12)]))

    amort_cells = book.cells("Amort")
    old_amort_years = float(xl.stored(amort_cells[(xl.col2n("M"), 8)]))

    # 7. Apply surgical edits via xl.Book
    # (a) CF Analysis - Input: Restated YE 2017 (Col P) & June 2018 T-12 (Col S)
    # Matches workbook's USALI convention on Cols M & P: Internet Cost reclassified with Telephone into IT/Telecom
    cf_edits = {
        (xl.col2n("P"), 22): ("n", ye2017_other_rev_restated),
        (xl.col2n("P"), 57): ("n", ye2017_op_leases_restated),
        (xl.col2n("S"), 5): ("s", "June 2018 T-12"),
        (xl.col2n("S"), 7): ("n", avail_rooms),
        (xl.col2n("S"), 8): ("n", occ_rooms),
        (xl.col2n("S"), 20): ("n", room_rev),
        (xl.col2n("S"), 21): ("n", food_rev + bev_rev),
        (xl.col2n("S"), 22): ("n", other_rev),
        (xl.col2n("S"), 23): ("n", tel_rev),
        (xl.col2n("S"), 26): ("n", rooms_exp),
        (xl.col2n("S"), 29): ("n", food_exp + bev_exp),
        (xl.col2n("S"), 32): ("n", other_op_cost - internet_cost),
        (xl.col2n("S"), 33): ("n", 0.0),
        (xl.col2n("S"), 38): ("n", ga_exp),
        (xl.col2n("S"), 41): ("n", sm_exp),
        (xl.col2n("S"), 44): ("n", fran_exp),
        (xl.col2n("S"), 45): ("n", tel_cost + internet_cost),
        (xl.col2n("S"), 46): ("n", util_exp),
        (xl.col2n("S"), 47): ("n", rm_exp),
        (xl.col2n("S"), 55): ("n", ins_prop),
        (xl.col2n("S"), 57): ("n", op_leases),
        (xl.col2n("S"), 63): ("n", pp_taxes + re_taxes),
    }
    book.set_cells("CF Analysis - Input", cf_edits)

    # (b) Market Performance - Input: T-12 End Date (F9) & Running 12M Comp Set block (C113:E145)
    mp_edits: dict[tuple[int, int], tuple[str, Any]] = {
        (xl.col2n("F"), 8): ("n", str_excel_serial),
    }
    str_to_mp_rows = {
        21: 113,
        22: 114,
        23: 115,
        24: 116,
        26: 118,
        27: 119,
        28: 120,
        29: 121,
        33: 125,
        34: 126,
        35: 127,
        36: 128,
        38: 130,
        39: 131,
        40: 132,
        41: 133,
        45: 137,
        46: 138,
        47: 139,
        48: 140,
        50: 142,
        51: 143,
        52: 144,
        53: 145,
    }
    yr_to_mp_col = {2016: "C", 2017: "D", 2018: "E"}
    for sr, mr in str_to_mp_rows.items():
        for yr, mp_col in yr_to_mp_col.items():
            sc = r12_cols[yr]
            val = comp_rows[sr][sc]
            kind = "s" if isinstance(val, str) else "n"
            mp_edits[(xl.col2n(mp_col), mr - 1)] = (kind, val)
    book.set_cells("Market Performance - Input", mp_edits)

    # (c) Renovation & AP: SBT Approved Deferred Maintenance & AST 06-19 Defeasance Penalty
    book.set_cells(
        "Renovation & AP",
        {
            (xl.col2n("C"), 12): ("n", sbt_dm_budget),
            (xl.col2n("C"), 33): ("n", defeasance_penalty_est),
        },
    )

    # (d) Scenarios & Amort: Executed SBT Financing Terms & Dynamic Amortization Link
    book.set_cells(
        "Scenarios",
        {
            (xl.col2n("E"), 22): ("n", sbt_rate),
            (xl.col2n("E"), 24): ("n", sbt_amort_years),
            (xl.col2n("E"), 26): ("n", sbt_orig_fee_ratio),
        },
    )
    book.set_cells(
        "Amort",
        {
            (xl.col2n("M"), 8): ("f", "Scenarios!E25"),
        },
    )

    book.mark_dirty()
    book.save(out_xlsm)
    res, _ = xl.recalculate(out_xlsm, iterate=True)
    book.store_results(res)
    book.save(out_xlsm)
    _normalize_zip_timestamps(out_xlsm, (2018, 8, 6, 12, 0, 0))

    # 8. Read fresh recalculated state from solved workbook to build t12_model_audit.json
    solved_book = xl.Book(out_xlsm)

    def cell_val(sheet: str, ref: str) -> Any:
        _, c0, r0, _, _ = xl.split_ref(f"'{sheet}'!{ref}")
        rec = solved_book.cells(sheet)[(c0, r0)]
        if rec["f"] is not None:
            return res.get(sheet, {}).get((c0, r0))
        return xl.stored(rec)

    ye2017_rev_restated_tot = float(cell_val("CF Analysis - Input", "P25"))
    ye2017_gop_restated = float(cell_val("CF Analysis - Input", "P53"))
    ye2017_rev_delta = ye2017_other_rev_restated - prelim_ye2017_other_rev
    ye2017_lease_delta = ye2017_op_leases_restated - prelim_ye2017_op_leases

    t12_total_rev = float(cell_val("CF Analysis - Input", "S25"))
    t12_pre_gop_exp = float(cell_val("CF Analysis - Input", "S52"))
    t12_gop = float(cell_val("CF Analysis - Input", "S53"))
    t12_gop_var_vs_draft = t12_gop - transmittal_draft_gop
    t12_fixed_exp = float(cell_val("CF Analysis - Input", "S60"))
    t12_prop_tax = float(cell_val("CF Analysis - Input", "S64"))
    t12_noi = float(cell_val("CF Analysis - Input", "S67"))
    pp_t12_cap = float(cell_val("Summary", "D23"))

    subj_occ = float(cell_val("Summary", "J19"))
    comp_occ = float(cell_val("Summary", "J18"))
    mpi = float(cell_val("Market Performance - Input", "E115"))
    subj_adr = float(cell_val("Summary", "J25"))
    comp_adr = float(cell_val("Summary", "J24"))
    ari = float(cell_val("Market Performance - Input", "E127"))
    subj_revpar = float(cell_val("Market Performance - Input", "E137"))
    comp_revpar = float(cell_val("Market Performance - Input", "E138"))
    rgi = float(cell_val("Market Performance - Input", "E139"))

    tot_reno = float(cell_val("Renovation & AP", "C39"))
    tot_pp_basis = float(cell_val("Assumptions", "D18"))
    loan_sized = float(cell_val("Assumptions", "E42"))
    dev_equity = float(cell_val("Assumptions", "E39"))
    orig_fee_usd = float(cell_val("Assumptions", "D16"))
    yr1_rev = float(cell_val("Summary", "J42"))
    yr1_noi = float(cell_val("Summary", "J51"))
    exit_loan_bal = float(cell_val("Amort", "AI8"))
    exit_ltv = float(cell_val("Summary", "D28"))
    unlev_irr = float(cell_val("Summary", "J11"))
    lev_irr = float(cell_val("Summary", "J12"))
    eq_mult = float(cell_val("Summary", "J13"))

    flags = [
        {
            "flag_id": "t12_telephone_profit_vs_expense_sign_flip",
            "category": "Historical T-12 P&L Mapping",
            "numeric_impact": round(abs(t12_gop_var_vs_draft), 2),
            "source_file": tt_rel,
            "explanation": (
                f"Knoxville TT 0618.xls prints Telephone Department Profit (-${abs(tel_rev - tel_cost):,.2f}) "
                f"rather than Total Telephone Costs (+${tel_cost:,.2f}); entering negative profit as an expense "
                f"overstated the transmittal's scratch T-12 GOP (${transmittal_draft_gop:,.2f} vs ${t12_gop:,.2f}) by ${abs(t12_gop_var_vs_draft):,.2f}."
            ),
        },
        {
            "flag_id": "ye2017_other_revenue_and_operating_leases_restatement",
            "category": "YE 2017 P&L Restatement",
            "numeric_impact": round(abs(ye2017_rev_delta), 2),
            "source_file": pnl_2017_rel,
            "explanation": (
                f"Restated 6/4/2018 YE 2017 Full Service P&L reduced Other Revenue (${prelim_ye2017_other_rev:,.2f} -> ${ye2017_other_rev_restated:,.2f}) "
                f"and Operating Leases (${prelim_ye2017_op_leases:,.2f} -> ${ye2017_op_leases_restated:,.2f}) by ${abs(ye2017_rev_delta):,.2f} each."
            ),
        },
        {
            "flag_id": "amort_tab_hardcoded_cmbs_30yr_reference",
            "category": "Workbook Formula Architecture",
            "numeric_impact": round(abs(old_amort_years - sbt_amort_years), 2),
            "source_file": "model/working_model.xlsm",
            "explanation": (
                f"Amort!M9 referenced 'CMBS Amort Table'!B2 ({old_amort_years:.0f} yrs) instead of Scenarios!E25 "
                f"({sbt_amort_years:.0f} yrs), disconnecting senior debt PMT amortization by {abs(old_amort_years - sbt_amort_years):.0f} years."
            ),
        },
        {
            "flag_id": "deferred_maintenance_and_defeasance_budget_refresh",
            "category": "Renovation & Defeasance Budget",
            "numeric_impact": round(abs(sbt_dm_budget - stale_dm_placeholder), 2),
            "source_file": sbt_rel,
            "explanation": (
                f"Updated Renovation & AP Deferred Maintenance from stale ${stale_dm_placeholder:,.2f} placeholder "
                f"to executed SBT schedule ${sbt_dm_budget:,.2f} (-${abs(sbt_dm_budget - stale_dm_placeholder):,.2f}) and Defeasance to ${defeasance_penalty_est:,.2f}."
            ),
        },
    ]

    report = {
        "historical_pnl_reconciliation": {
            "ye2017_restated_total_revenues_usd": round(ye2017_rev_restated_tot, 2),
            "ye2017_restated_gop_usd": round(ye2017_gop_restated, 2),
            "ye2017_revenue_restatement_delta_usd": round(ye2017_rev_delta, 2),
            "ye2017_fixed_other_restatement_delta_usd": round(ye2017_lease_delta, 2),
            "june2018_t12_room_nights_sold": int(round(occ_rooms)),
            "june2018_t12_rooms_revenue_usd": round(room_rev, 2),
            "june2018_t12_fb_revenue_usd": round(food_rev + bev_rev, 2),
            "june2018_t12_other_operated_revenue_usd": round(other_rev, 2),
            "june2018_t12_misc_revenue_usd": round(tel_rev, 2),
            "june2018_t12_total_revenues_usd": round(t12_total_rev, 2),
            "june2018_t12_total_operating_expenses_pre_gop_usd": round(t12_pre_gop_exp, 2),
            "june2018_t12_audited_gop_usd": round(t12_gop, 2),
            "june2018_t12_transmittal_draft_gop_variance_usd": round(
                t12_gop_var_vs_draft, 2
            ),
            "june2018_t12_total_fixed_expenses_usd": round(t12_fixed_exp, 2),
            "june2018_t12_property_tax_bill_usd": round(t12_prop_tax, 2),
            "june2018_t12_audited_noi_usd": round(t12_noi, 2),
            "purchase_price_t12_cap_rate_ratio": round(pp_t12_cap, 6),
        },
        "str_june2018_t12_benchmark": {
            "subject_t12_occupancy_ratio": round(subj_occ, 6),
            "compset_t12_occupancy_ratio": round(comp_occ, 6),
            "t12_mpi_index": round(mpi, 2),
            "subject_t12_adr_usd": round(subj_adr, 2),
            "compset_t12_adr_usd": round(comp_adr, 2),
            "t12_ari_index": round(ari, 2),
            "subject_t12_revpar_usd": round(subj_revpar, 2),
            "compset_t12_revpar_usd": round(comp_revpar, 2),
            "t12_rgi_index": round(rgi, 2),
        },
        "capitalization_and_return_outputs": {
            "updated_defeasance_penalty_estimate_usd": round(defeasance_penalty_est, 2),
            "updated_total_renovation_expense_usd": round(tot_reno, 2),
            "updated_total_purchase_price_basis_usd": round(tot_pp_basis, 2),
            "sized_senior_loan_facility_usd": round(loan_sized, 2),
            "required_developer_equity_usd": round(dev_equity, 2),
            "loan_origination_fee_usd": round(orig_fee_usd, 2),
            "year1_forecast_total_revenue_usd": round(yr1_rev, 2),
            "year1_forecast_noi_usd": round(yr1_noi, 2),
            "exit_loan_balance_usd": round(exit_loan_bal, 2),
            "exit_ltv_ratio": round(exit_ltv, 6),
            "unleveraged_irr_ratio": round(unlev_irr, 6),
            "leveraged_irr_ratio": round(lev_irr, 6),
            "equity_multiple_x": round(eq_mult, 6),
        },
        "audit_discrepancy_flags": flags,
    }

    (out_dir / "t12_model_audit.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
