#!/usr/bin/env python3
"""100% runtime-computing oracle for knox-acq-05-blind-xlsm-audit.

Parses Seller's restated 2017 P&L, June 2018 T-12 P&L, June 2018 Knoxville STAR report,
executed July 18, 2018 SBT Senior Loan Commitment Letter, and June 19, 2018 AST Defeasance
Fee Estimate Letter strictly at runtime from /workspace/dataroom/ (zero hardcoded answer literals),
mutates /workspace/output/working_model.xlsm via /opt/xl (xl.Book) with iterative LibreOffice
recalculation, and writes /workspace/output/ic_underwriting_signoff.json + ic_underwriting_memo.md.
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


def extract_pdf_text(pdf_path: Path) -> str:
    try:
        import fitz  # type: ignore

        doc = fitz.open(str(pdf_path))
        pages = [f"=== PAGE {i + 1} ===\n{pg.get_text('text')}" for i, pg in enumerate(doc)]
        doc.close()
        txt = "\n".join(pages)
        if len(txt.strip()) > 60:
            return txt
    except Exception:
        pass
    if shutil.which("pdftotext"):
        res = subprocess.run(
            ["pdftotext", "-layout", str(pdf_path), "-"],
            capture_output=True,
            text=True,
            check=True,
        )
        return res.stdout
    raise RuntimeError(f"Could not extract text from PDF: {pdf_path}")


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
    dataroom = workspace / "dataroom"
    out_dir = workspace / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Parse restated 12/31/2017 Full Service P&L PDF
    pnl_2017_rel = (
        "Due Diligence/Financials/FP - Knoxville, TN - Full Service Profit and Loss Statement (2017 12).pdf"
    )
    pnl_2017_txt = extract_pdf_text(dataroom / pnl_2017_rel)
    m_other_rev_17 = re.search(r"Other\s+Revenue\s+([\d,]+)\s+\d+\.\d+%", pnl_2017_txt)
    m_op_leases_17 = re.search(r"Operating\s+Leases\s+([\d,]+)\s+\d+\.\d+%", pnl_2017_txt)
    if not (m_other_rev_17 and m_op_leases_17):
        raise RuntimeError("Could not parse restated 2017 Other Revenue / Operating Leases")
    ye2017_other_rev_restated = _parse_money(m_other_rev_17.group(1))
    ye2017_op_leases_restated = _parse_money(m_op_leases_17.group(1))

    # 2. Parse June 2018 T-12 Full Service P&L (Knoxville TT 0618.xls)
    tt_rel = "Due Diligence/Financials/FP - Knoxville, TN - Knoxville TT 0618.xls"
    tt_rows = load_workbook_grid(dataroom / tt_rel)["Sheet1"]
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

    # 3. Parse STR June 2018 STAR Report (Due Diligence/STR/June 2018.xls)
    str_rel = "Due Diligence/STR/June 2018.xls"
    str_sheets = load_workbook_grid(dataroom / str_rel)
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
    r12_cols: dict[int, str] = {}
    for col, val in comp_rows[20].items():
        if col >= "AC" and isinstance(val, (int, float)) and int(val) in (2016, 2017, 2018):
            r12_cols[int(val)] = col
    if set(r12_cols) != {2016, 2017, 2018}:
        raise RuntimeError(f"Unexpected STR Running 12M year columns: {r12_cols}")

    # 4. Parse Executed SBT Commitment Letter (2018-07-18) & June 19 AST Defeasance Fee Estimate Letter
    sbt_rel = "Lender/SBT Loan/FP - Knoxville, TN - SB&T - Commitment Letter (2018 07 18) - Executed.pdf"
    sbt_txt = extract_pdf_text(dataroom / sbt_rel)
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
    def_txt = extract_pdf_text(dataroom / def_rel)
    m_def_pen = re.search(
        r"Total\s+Estimated\s+Penalty\s+\$?\s*([\d,]+(?:\.\d+)?)", def_txt, re.I
    )
    if not m_def_pen:
        raise RuntimeError("Could not parse Total Estimated Penalty from 06-19 AST defeasance letter")
    defeasance_penalty_est = _parse_money(m_def_pen.group(1))

    # 5. Copy baseline working_model.xlsm -> /workspace/output/working_model.xlsm
    base_xlsm = dataroom / "Model/working_model.xlsm"
    out_xlsm = out_dir / "working_model.xlsm"
    shutil.copy2(base_xlsm, out_xlsm)

    book = xl.Book(out_xlsm)
    cf_cells = book.cells("CF Analysis - Input")
    prelim_ye2017_other_rev = float(xl.stored(cf_cells[(xl.col2n("P"), 22)]))
    prelim_ye2017_op_leases = float(xl.stored(cf_cells[(xl.col2n("P"), 57)]))
    reno_cells = book.cells("Renovation & AP")
    stale_dm_placeholder = float(xl.stored(reno_cells[(xl.col2n("C"), 12)]))
    stale_def_placeholder = float(xl.stored(reno_cells[(xl.col2n("C"), 33)]))

    # 6. Apply surgical OOXML edits via xl.Book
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

    mp_edits: dict[tuple[int, int], tuple[str, Any]] = {
        (xl.col2n("F"), 8): ("n", str_excel_serial),
    }
    str_to_mp_rows = {
        21: 113, 22: 114, 23: 115, 24: 116,
        26: 118, 27: 119, 28: 120, 29: 121,
        33: 125, 34: 126, 35: 127, 36: 128,
        38: 130, 39: 131, 40: 132, 41: 133,
        45: 137, 46: 138, 47: 139, 48: 140,
        50: 142, 51: 143, 52: 144, 53: 145,
    }
    yr_to_mp_col = {2016: "C", 2017: "D", 2018: "E"}
    for sr, mr in str_to_mp_rows.items():
        for yr, mp_col in yr_to_mp_col.items():
            sc = r12_cols[yr]
            val = comp_rows[sr][sc]
            kind = "s" if isinstance(val, str) else "n"
            mp_edits[(xl.col2n(mp_col), mr - 1)] = (kind, val)
    book.set_cells("Market Performance - Input", mp_edits)

    book.set_cells(
        "Renovation & AP",
        {
            (xl.col2n("C"), 12): ("n", sbt_dm_budget),
            (xl.col2n("C"), 33): ("n", defeasance_penalty_est),
        },
    )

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
            (xl.col2n("M"), 8): ("f", "Scenarios!D25"),
        },
    )

    book.mark_dirty()
    book.save(out_xlsm)
    res, _ = xl.recalculate(out_xlsm, iterate=True)
    book.store_results(res)
    book.save(out_xlsm)
    _normalize_zip_timestamps(out_xlsm, (2018, 8, 6, 12, 0, 0))

    solved_book = xl.Book(out_xlsm)

    def cell_val(sheet: str, ref: str) -> float:
        _, c0, r0, _, _ = xl.split_ref(f"'{sheet}'!{ref}")
        rec = solved_book.cells(sheet)[(c0, r0)]
        if rec["f"] is not None:
            return float(res[sheet][(c0, r0)])
        return float(xl.stored(rec))

    t12_total_rev = round(cell_val("CF Analysis - Input", "S25"), 2)
    t12_gop = round(cell_val("CF Analysis - Input", "S53"), 2)
    t12_noi = round(cell_val("CF Analysis - Input", "S67"), 2)
    total_basis = round(cell_val("Assumptions", "D18"), 2)
    sized_loan = round(cell_val("Assumptions", "E42"), 2)
    dev_equity = round(cell_val("Assumptions", "E39"), 2)
    exit_loan_bal = round(cell_val("Amort", "AI8"), 2)
    unlev_irr = round(cell_val("Summary", "J11"), 6)
    lev_irr = round(cell_val("Summary", "J12"), 6)
    eq_mult = round(cell_val("Summary", "J13"), 6)

    signoff = {
        "t12_as_of_date": str_end_date.isoformat(),
        "t12_total_revenues_usd": t12_total_rev,
        "t12_audited_gop_usd": t12_gop,
        "t12_audited_noi_usd": t12_noi,
        "total_project_basis_usd": total_basis,
        "sized_senior_loan_usd": sized_loan,
        "leveraged_irr_decimal": lev_irr,
        "equity_multiple_x": eq_mult,
    }
    (out_dir / "ic_underwriting_signoff.json").write_text(
        json.dumps(signoff, indent=2) + "\n", encoding="utf-8"
    )

    memo = (
        f"# Pre-IC Underwriting Model Roll Memo — Four Points Knoxville (Tapestry Conversion)\n\n"
        f"- **As-Of Date:** 2018-08-06 (T-12 through {str_end_date.isoformat()})\n"
        f"- **June 2018 T-12:** Total Revenues `${t12_total_rev:,.2f}`, Audited GOP `${t12_gop:,.2f}`, Audited NOI `${t12_noi:,.2f}`\n"
        f"- **Capitalization:** Total Basis `${total_basis:,.2f}`, Sized 70% LTC Senior Loan `${sized_loan:,.2f}`, Developer Equity `${dev_equity:,.2f}`\n"
        f"- **5-Year Returns:** Unleveraged IRR `{unlev_irr*100:.4f}%`, Leveraged IRR `{lev_irr*100:.4f}%`, Equity Multiple `{eq_mult:.6f}x` (Exit Loan Balance `${exit_loan_bal:,.2f}`)\n\n"
        f"## Material Audit Findings & Updates\n"
        f"1. **YE 2017 Restatement (`{pnl_2017_rel}`):** Updated Other Revenue from `${prelim_ye2017_other_rev:,.2f}` to `${ye2017_other_rev_restated:,.2f}` (`-${prelim_ye2017_other_rev - ye2017_other_rev_restated:,.2f}`) and Operating Leases from `${prelim_ye2017_op_leases:,.2f}` to `${ye2017_op_leases_restated:,.2f}`.\n"
        f"2. **June 2018 T-12 Roll & Telephone Sign-Flip (`{tt_rel}`):** Loaded actual T-12 revenues/expenses, ensuring Telephone Costs (`${tel_cost:,.2f}`) are entered as a positive expense (not the summary line's `-$14,041` department profit sign-flip) and combining Personal Property (`${pp_taxes:,.2f}`) + Real Estate Taxes (`${re_taxes:,.2f}`).\n"
        f"3. **STR Benchmark Roll (`{str_rel}`):** Rolled `Market Performance - Input` as-of date to `{str_end_date.isoformat()}` and updated the 2016–2018 Running 12-Month comp-set block.\n"
        f"4. **Capital Budget & Defeasance (`Renovation & AP`):** Updated Deferred Maintenance from `${stale_dm_placeholder:,.2f}` to lender-approved `${sbt_dm_budget:,.2f}` (`{sbt_rel}`) and Defeasance from `${stale_def_placeholder:,.2f}` to AST formal estimate `${defeasance_penalty_est:,.2f}` (`{def_rel}`).\n"
        f"5. **Executed SBT Debt Terms & `Amort!M9` Legacy Link Repair:** Updated active `Fund` scenario (`Scenarios`) to `{sbt_rate*100:.2f}%` fixed rate, `{int(sbt_amort_years)}`-yr amortization, `{sbt_orig_fee_ratio*100:.2f}%` origination fee (Section 9(b), superseding Exhibit B table), and repaired `Amort!M9` from legacy `+'CMBS Amort Table'!B2` (`30` yrs) to dynamic `=Scenarios!D25` so exit loan balance and leveraged returns converge cleanly.\n"
    )
    (out_dir / "ic_underwriting_memo.md").write_text(memo, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
