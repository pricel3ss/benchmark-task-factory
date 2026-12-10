#!/usr/bin/env python3
"""100% runtime-computing reference oracle for knox-exit-06-strategic-hold-dst-sale-counterfactual.

Reconstructs all 4 LOI rounds from Word OOXML `<w:del>`/`<w:ins>` revision trees + Executed LOI PDF,
parses both Peachtree DST `.xlsm` models, `May 2025 Act-Fcst.xlsx`, `May 2025 T12.xlsx`,
HWE Exclusive Listing Agreement & Marketing Update, and Cadence 5th Amendment strictly at runtime
with ZERO hardcoded answer literals.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
EXCEL_EPOCH = datetime.date(1899, 12, 30)

MONTH_NUM = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}


def date_to_excel_serial(dt: datetime.date) -> float:
    return float((dt - EXCEL_EPOCH).days)


def parse_date_iso(txt: str) -> str:
    m = re.search(r"([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d{2})", txt)
    if m:
        mo = MONTH_NUM[m.group(1).lower()[:3]]
        return f"{int(m.group(3)):04d}-{mo:02d}-{int(m.group(2)):02d}"
    m = re.search(r"(20\d{2})-([A-Za-z]+)-(\d{1,2})", txt)
    if m:
        mo = MONTH_NUM[m.group(2).lower()[:3]]
        return f"{int(m.group(1)):04d}-{mo:02d}-{int(m.group(3)):02d}"
    raise ValueError(f"Cannot parse date from {txt!r}")


class PDFTextExtractor:
    def __init__(self, tmp_dir: Path) -> None:
        self.tmp_dir = tmp_dir
        self._has_fitz = False
        try:
            import fitz  # type: ignore  # noqa: F401
            self._has_fitz = True
        except ImportError:
            pass
        self._bin: Path | None = None

    def extract(self, pdf_path: Path) -> str:
        if self._has_fitz:
            import fitz  # type: ignore
            doc = fitz.open(str(pdf_path))
            return "\n".join(p.get_text("text") for p in doc)
        if shutil.which("pdftotext"):
            return subprocess.run(["pdftotext", str(pdf_path), "-"], capture_output=True, text=True, check=True).stdout
        if self._bin is None:
            self._bin = self.tmp_dir / "pdf_text_tool"
            objc = """
#import <Foundation/Foundation.h>
#import <PDFKit/PDFKit.h>
int main(int argc, const char * argv[]) {
    @autoreleasepool {
        if (argc < 2) return 1;
        PDFDocument *doc = [[PDFDocument alloc] initWithURL:[NSURL fileURLWithPath:[NSString stringWithUTF8String:argv[1]]]];
        if (!doc) return 2;
        for (NSUInteger i = 0; i < doc.pageCount; i++) {
            NSString *s = [[doc pageAtIndex:i] string];
            if (s) printf("%s\\n", [s UTF8String]);
        }
    }
    return 0;
}
"""
            subprocess.run(
                [
                    "clang", "-x", "objective-c", "-fmodules",
                    f"-fmodules-cache-path={self.tmp_dir / 'modcache'}",
                    "-framework", "Foundation", "-framework", "PDFKit",
                    "-o", str(self._bin), "-",
                ],
                input=objc,
                text=True,
                check=True,
            )
        return subprocess.run([str(self._bin), str(pdf_path.resolve())], capture_output=True, text=True, check=True).stdout


def read_ooxml_grid(xlsx_path: Path, target_sheets: set[str] | None = None) -> dict[str, dict[tuple[int, int], Any]]:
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
        out: dict[str, dict[tuple[int, int], Any]] = {}
        for el in wb.iter():
            if el.tag.endswith("}sheet") or el.tag == "sheet":
                nm = el.attrib["name"]
                if target_sheets is not None and nm not in target_sheets:
                    continue
                rid = next(v for k, v in el.attrib.items() if k.endswith("id") and k != "sheetId")
                tgt = rmap[rid].lstrip("/")
                part = tgt if tgt.startswith("xl/") else "xl/" + tgt
                ws = ET.fromstring(zf.read(part))
                grid: dict[tuple[int, int], Any] = {}
                for c in ws.iter():
                    if c.tag.endswith("}c") or c.tag == "c":
                        ref = c.attrib.get("r", "")
                        m = re.match(r"^([A-Z]+)(\d+)$", ref)
                        if not m:
                            continue
                        col_s, row_i = m.group(1), int(m.group(2))
                        col_i = 0
                        for ch in col_s:
                            col_i = col_i * 26 + (ord(ch) - 64)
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
                        grid[(row_i, col_i)] = val
                out[nm] = grid
        return out


def render_docx_state(docx_path: Path, accept_revisions: bool) -> str:
    """Reconstruct either the pre-redline original text (`accept_revisions=False`) or the
    post-redline accepted text (`accept_revisions=True`) from Word OOXML `<w:del>` / `<w:ins>` trees.
    """
    with zipfile.ZipFile(docx_path, "r") as zf:
        root = ET.fromstring(zf.read("word/document.xml"))

    def walk(node: ET.Element) -> str:
        tag = node.tag
        if accept_revisions:
            if tag == f"{W_NS}del":
                return ""
            if tag == f"{W_NS}t":
                return node.text or ""
        else:
            if tag == f"{W_NS}ins":
                return ""
            if tag in (f"{W_NS}t", f"{W_NS}delText"):
                return node.text or ""
        return "".join(walk(ch) for ch in node)

    paras: list[str] = []
    for p in root.iter(f"{W_NS}p"):
        s = walk(p).strip()
        if s:
            paras.append(s)
    return "\n".join(paras)


def parse_loi_terms(text: str) -> dict[str, Any]:
    m_price = re.search(r"Purchase\s+Price\s+shall\s+be\s*\$\s*([0-9,]+(?:\.\d{2})?)", text, re.I)
    m_dep = re.search(r"Buyer\s+shall\s+deposit\s*\$\s*([0-9,]+(?:\.\d{2})?)\s+as\s+an\s+earnest\s+money", text, re.I)
    m_dd = re.search(r"Buyer\s+shall\s+have\s*\(?(\d+)\)?\s*days\s+from\s+the\s+execution\s+of\s+the\s+PSA", text, re.I)
    m_add = re.search(r"end\s+of\s+Due\s+Diligence\s+Period,\s+the\s+Buyer\s+shall\s+deposit\s*\$\s*([0-9,]+(?:\.\d{2})?)", text, re.I)
    has_15yr_out = bool(re.search(r"contingent\s+upon\s+Hilton.{0,30}15-year", text, re.I | re.S))
    has_early_close = bool(re.search(r"earlier\s*\(any\s+date\s+after\s+September\s+1,\s+2025\)", text, re.I))
    return {
        "price": float(m_price.group(1).replace(",", "")) if m_price else 0.0,
        "initial_deposit": float(m_dep.group(1).replace(",", "")) if m_dep else 0.0,
        "dd_days": int(m_dd.group(1)) if m_dd else 0,
        "post_dd_deposit": float(m_add.group(1).replace(",", "")) if m_add else 0.0,
        "has_15yr_out": has_15yr_out,
        "has_early_close": has_early_close,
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


def normalize_zip_timestamps(xlsx_path: Path, dt_tuple: tuple[int, int, int, int, int, int] = (2025, 8, 14, 9, 0, 0)) -> None:
    tmp_p = xlsx_path.with_suffix(".det.xlsx")
    with zipfile.ZipFile(xlsx_path, "r") as zin, zipfile.ZipFile(tmp_p, "w", zipfile.ZIP_DEFLATED) as zout:
        for name in sorted(zin.namelist()):
            data = zin.read(name)
            zi = zipfile.ZipInfo(name, date_time=dt_tuple)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            zout.writestr(zi, data)
    tmp_p.replace(xlsx_path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", type=Path, default=Path("/workspace"))
    args = ap.parse_args()
    ws = args.workspace.resolve()
    dataroom = ws / "dataroom"
    tpl_xlsx = ws / "templates/hold_dst_sale_comparison_template.xlsx"
    out_dir = ws / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_xlsx = out_dir / "hold_dst_sale_comparison.xlsx"
    out_json = out_dir / "strategic_alternatives_memo.json"

    with tempfile.TemporaryDirectory(prefix="knox06_solve_") as td:
        pdf = PDFTextExtractor(Path(td))

        # 1. Read locked parameters from template
        tpl_alt = read_ooxml_grid(tpl_xlsx, {"Alternatives"})["Alternatives"]
        cfo_serial = int(round(float(tpl_alt[(5, 3)])))
        cfo_dt = EXCEL_EPOCH + datetime.timedelta(days=cfo_serial)
        keys_count = int(round(float(tpl_alt[(6, 3)])))

        # 2. Marketing Update & Broker ELA
        mkt_pdfs = sorted((dataroom / "Asset Sale/01. Broker Related/Marketing Updates").glob("*.pdf"))
        mkt_pdf = mkt_pdfs[-1]
        mkt_txt = pdf.extract(mkt_pdf)
        # Extract Active CAs / Tours / Declines from Page 2 Process Update chart
        m_bars = re.search(r"KEY\s+DATES:\s*(\d+)\s+(\d+)\s+(\d+)\s+0\s+20\s+40", mkt_txt, re.S)
        m_proc = re.search(r"PROCESS\s+UPDATE\s+(\d+)\s+Totals\s+(\d+)\s+(\d+)", mkt_txt, re.S)
        if m_bars:
            active_cas_count = int(m_bars.group(1))
            tours_count = int(m_bars.group(2))
        elif m_proc:
            tours_count = int(m_proc.group(2))
            active_cas_count = int(m_proc.group(3))
        else:
            nums_before = re.findall(r"\b(\d+)\b", mkt_txt.split("Active CAs")[0][-120:])
            tours_count, active_cas_count = int(nums_before[1]), int(nums_before[2])

        ela_pdf = next((dataroom / "Asset Sale/01. Broker Related/Listing Agreement").glob("*ELA*Executed*.pdf"))
        ela_txt = pdf.extract(ela_pdf)
        m_fee = re.search(r"(\d+\.\d+)\s*%\s+of\s+the\s+gross\s+purchase\s+price", ela_txt, re.I)
        broker_rate_dec = round(float(m_fee.group(1)) / 100.0, 6) if m_fee else 0.0

        # 3. Four-Round LOI Negotiation Trajectory
        loi_dir = dataroom / "Asset Sale/04. LOI"
        docx_r12 = next(p for p in loi_dir.glob("*.docx") if "2025 07 25" in p.name and not p.name.startswith("7-28"))
        docx_r3 = next(p for p in loi_dir.glob("*.docx") if p.name.startswith("7-28"))
        pdf_r4 = next(loi_dir.glob("*Fully Executed*.pdf"))

        r1 = parse_loi_terms(render_docx_state(docx_r12, accept_revisions=False))
        r2 = parse_loi_terms(render_docx_state(docx_r12, accept_revisions=True))
        r3 = parse_loi_terms(render_docx_state(docx_r3, accept_revisions=True))
        r4_txt = pdf.extract(pdf_r4)
        r4 = parse_loi_terms(r4_txt)
        exe_loi_iso = parse_date_iso(pdf_r4.name)
        exe_loi_dt = datetime.date.fromisoformat(exe_loi_iso)

        # 4. Operating Performance: FY 2025 Primary Forecast & Latest In-Period T-12
        fin_dir = dataroom / "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials"
        fcst_xlsx = next(fin_dir.glob("*Act-Fcst*.xlsx"))
        fcst_grid = read_ooxml_grid(fcst_xlsx)["Sheet1"]

        def find_row_total(grid: dict[tuple[int, int], Any], label_upper: str) -> float:
            for (r, c), v in grid.items():
                if c == 1 and isinstance(v, str) and v.strip().upper() == label_upper:
                    return float(grid.get((r, 14)) or 0.0)
            raise KeyError(f"Label {label_upper} not found")

        fy25_rev = find_row_total(fcst_grid, "TOTAL HOTEL REVENUE")
        fy25_gop = find_row_total(fcst_grid, "GROSS OPERATING PROFIT")
        fy25_ebitda = find_row_total(fcst_grid, "EBITDA")
        fy25_ffe = find_row_total(fcst_grid, "FF&E RESERVE")
        fy25_noi = fy25_ebitda - fy25_ffe

        # Latest T-12 workbook in fin_dir (choose latest month/year among *T12.xlsx)
        t12_candidates: list[tuple[tuple[int, int], Path]] = []
        for p in fin_dir.glob("*T12.xlsx"):
            m_my = re.search(r"([A-Za-z]+)\s+(20\d{2})\s+T12\.xlsx$", p.name)
            if m_my:
                t12_candidates.append(((int(m_my.group(2)), MONTH_NUM[m_my.group(1).lower()[:3]]), p))
        latest_t12_xlsx = sorted(t12_candidates, key=lambda x: x[0])[-1][1]
        t12_grid = read_ooxml_grid(latest_t12_xlsx)["Sheet1"]
        latest_t12_noi = find_row_total(t12_grid, "NOI")

        # 5. DST Counterfactual: Latest vs Superseded Archive DST .xlsm
        dst_files = sorted((dataroom / "Asset Sale/00. Archive/DST").glob("*.xlsm"))
        older_dst_xlsm, latest_dst_xlsm = dst_files[0], dst_files[-1]
        older_dst_assump = read_ooxml_grid(older_dst_xlsm, {"Assumptions"})["Assumptions"]
        superseded_dst_price = round(float(older_dst_assump[(9, 4)]), 2)  # D9

        dst_tabs = read_ooxml_grid(latest_dst_xlsm, {"Assumptions", "MT & AMF Inputs", "Inv Analysis"})
        assump = dst_tabs["Assumptions"]
        mt_amf = dst_tabs["MT & AMF Inputs"]
        inv_an = dst_tabs["Inv Analysis"]

        dst_transfer_price = round(float(assump[(9, 4)]), 2)       # Assumptions!D9
        dst_carry_costs = round(float(assump[(10, 4)]), 2)         # Assumptions!D10
        dst_acq_fee = round(float(assump[(16, 4)]), 2)             # Assumptions!D16
        dst_upfront_load = round(float(assump[(22, 4)]), 2)        # Assumptions!D22
        dst_equity_raised = round(float(assump[(24, 4)]), 2)       # Assumptions!D24
        dst_dispo_fee = round(float(inv_an[(44, 3)]), 2)           # Inv Analysis!C44
        dst_yr1_coc = round(float(inv_an[(37, 4)]), 6)             # Inv Analysis!D37
        dst_10yr_irr = round(float(inv_an[(39, 16)]), 6)           # Inv Analysis!P39

        # Sum Years 1..10 (Cols C..L -> cols 3..12) on MT & AMF Inputs rows 5 & 6
        dst_10yr_amf = round(sum(abs(float(mt_amf[(5, col)])) for col in range(3, 13)), 2)
        dst_10yr_mt = round(sum(abs(float(mt_amf[(6, col)])) for col in range(3, 13)), 2)

        # 6. Hold-Case Senior Debt Maturity & Prepayment Window + FRCM Check
        amend5_pdf = next((dataroom / "Lender/Loan Mod").rglob("*5th Amendment*Executed*.pdf"))
        amend5_txt = pdf.extract(amend5_pdf)

        m_mat = re.search(r"Maturity\s+Date\s+is\s+extended\s+to\s+([A-Za-z]+\s+\d{1,2},\s+20\d{2})", amend5_txt, re.I)
        maturity_iso = parse_date_iso(m_mat.group(1)) if m_mat else ""
        maturity_dt = datetime.date.fromisoformat(maturity_iso)

        m_mw_end = re.search(r"date\s+of\s+this\s+Amendment\s+and\s+([A-Za-z]+\s+\d{1,2},\s+20\d{2}),\s+inclusive", amend5_txt, re.I)
        mw_end_iso = parse_date_iso(m_mw_end.group(1)) if m_mw_end else ""
        mw_end_dt = datetime.date.fromisoformat(mw_end_iso)

        m_zero_start = re.search(r"from\s+and\s+after\s+([A-Za-z]+\s+\d{1,2},\s+20\d{2})", amend5_txt, re.I)
        zero_start_iso = parse_date_iso(m_zero_start.group(1)) if m_zero_start else ""
        has_third_party_waiver = bool(re.search(r"waive\s+the\s+Prepayment\s+Make-whole\s+Fee.{0,120}bona-fide\s+third\s+party", amend5_txt, re.I | re.S))

        pip_pdf = next((dataroom / "Asset Sale/03. PIP").glob("*.pdf"))
        pip_txt = pdf.extract(pip_pdf)
        has_frcm = "FRCM" in pip_txt

    # 7. Populate workbook `/workspace/output/hold_dst_sale_comparison.xlsx` with live formulas & recalc
    shutil.copy2(tpl_xlsx, out_xlsx)
    xl = find_xl_module(ws)
    book = xl.Book(out_xlsx)

    # 0-based (col, row) for Column C (col=2)
    edits: dict[tuple[int, int], tuple[str, Any]] = {
        (2, 6): ("n", date_to_excel_serial(exe_loi_dt)),   # C7
        (2, 7): ("f", "C5-C7"),                            # C8
        (2, 8): ("n", float(active_cas_count)),            # C9
        (2, 9): ("n", float(tours_count)),                 # C10
        (2, 11): ("n", r1["price"]),                       # C12
        (2, 12): ("n", r1["initial_deposit"]),             # C13
        (2, 13): ("n", float(r1["dd_days"])),              # C14
        (2, 14): ("n", r2["price"]),                       # C15
        (2, 15): ("n", r2["initial_deposit"]),             # C16
        (2, 16): ("n", r3["price"]),                       # C17
        (2, 17): ("n", r3["initial_deposit"]),             # C18
        (2, 18): ("n", r4["price"]),                       # C19
        (2, 19): ("n", r4["initial_deposit"]),             # C20
        (2, 20): ("n", r4["post_dd_deposit"]),             # C21
        (2, 21): ("n", float(r4["dd_days"])),              # C22
        (2, 22): ("f", "C19-C12"),                         # C23
        (2, 23): ("f", "ROUND(C19/C6,2)"),                 # C24
        (2, 25): ("n", fy25_rev),                          # C26
        (2, 26): ("n", fy25_gop),                          # C27
        (2, 27): ("n", fy25_ebitda),                       # C28
        (2, 28): ("n", fy25_ffe),                          # C29
        (2, 29): ("f", "C28-C29"),                         # C30
        (2, 30): ("n", latest_t12_noi),                    # C31
        (2, 31): ("f", "C30/C19"),                         # C32
        (2, 32): ("f", "C31/C19"),                         # C33
        (2, 33): ("n", broker_rate_dec),                   # C34
        (2, 34): ("f", "ROUND(C19*C34,2)"),                # C35
        (2, 35): ("f", "C19-C35"),                         # C36
        (2, 37): ("n", dst_transfer_price),                # C38
        (2, 38): ("n", dst_carry_costs),                   # C39
        (2, 39): ("n", dst_upfront_load),                  # C40
        (2, 40): ("n", dst_equity_raised),                 # C41
        (2, 41): ("f", "(C41-C38)/C41"),                   # C42
        (2, 42): ("n", dst_acq_fee),                       # C43
        (2, 43): ("n", dst_10yr_amf),                      # C44
        (2, 44): ("n", dst_10yr_mt),                       # C45
        (2, 45): ("n", dst_dispo_fee),                     # C46
        (2, 46): ("f", "SUM(C43:C46)"),                    # C47
        (2, 47): ("f", "C38-C36"),                         # C48
        (2, 48): ("f", "ROUND(C48/C6,2)"),                 # C49
        (2, 50): ("n", date_to_excel_serial(maturity_dt)), # C51
        (2, 51): ("f", "C51-C5"),                          # C52
        (2, 52): ("n", date_to_excel_serial(mw_end_dt)),   # C53
    }
    book.set_cells("Alternatives", edits)
    book.mark_dirty()
    book.save(out_xlsx)

    results, _info = xl.recalculate(out_xlsx, iterate=False)
    book = xl.Book(out_xlsx)
    book.store_results(results)
    book.save(out_xlsx)
    normalize_zip_timestamps(out_xlsx)

    # 8. Build JSON output strictly from computed quantities
    lead_days = (cfo_dt - exe_loi_dt).days
    price_gain_r1 = round(r4["price"] - r1["price"], 2)
    price_per_key = round(r4["price"] / keys_count, 2)
    cap_fy25 = round(fy25_noi / r4["price"], 6)
    cap_t12 = round(latest_t12_noi / r4["price"], 6)
    broker_fee_usd = round(r4["price"] * broker_rate_dec, 2)
    sale_net_of_broker = round(r4["price"] - broker_fee_usd, 2)
    dst_load_frac = round((dst_equity_raised - dst_transfer_price) / dst_equity_raised, 6)
    total_gp_fees = round(dst_acq_fee + dst_10yr_amf + dst_10yr_mt + dst_dispo_fee, 2)
    lp_delta = round(dst_transfer_price - sale_net_of_broker, 2)
    lp_delta_per_key = round(lp_delta / keys_count, 2)
    rem_days_maturity = (maturity_dt - cfo_dt).days

    flags: list[str] = []
    if lp_delta < 0 and total_gp_fees > 1_000_000:
        flags.append("AFFILIATE_DST_PROCEEDS_HAIRCUT_AND_FEE_CONFLICT")
    if r4["has_early_close"] and has_third_party_waiver:
        flags.append("BUYER_EARLY_CLOSING_ALIGNED_WITH_ZERO_PREPAY_WINDOW")
    if superseded_dst_price < dst_transfer_price:
        flags.append("DST_ARCHIVE_CONTAINS_SUPERSEDED_LOWER_VALUATION_DRAFT")
    if r4["has_15yr_out"]:
        flags.append("EXECUTED_LOI_CONTAINS_FRANCHISE_TERM_REFUNDABILITY_OUT")
    if len({r1["price"], r2["price"], r3["price"], r4["price"]}) == 4:
        flags.append("LOI_OOXML_REVISION_MARKUP_REVEALS_FOUR_ROUND_PRICE_DISCOVERY")
    if rem_days_maturity < 365 and has_frcm:
        flags.append("NEAR_TERM_SENIOR_DEBT_MATURITY_AND_UPCOMING_BRAND_CYCLE")
    if not has_third_party_waiver and cfo_dt <= mw_end_dt:
        flags.append("PREEMPTIVE_SALE_TRIGGERS_ONE_PERCENT_LOAN_MAKEWHOLE")
    if r4["price"] > r2["price"]:
        flags.append("THIRD_PARTY_LOI_EXCEEDS_SELLER_ROUND_TWO_COUNTEROFFER")

    if sale_net_of_broker > dst_transfer_price and rem_days_maturity < 365:
        recommendation = "APPROVE_PREEMPTIVE_THIRD_PARTY_LOI"
    elif dst_transfer_price >= sale_net_of_broker:
        recommendation = "DIRECT_AFFILIATE_DST_SYNDICATION"
    else:
        recommendation = "REJECT_OFFERS_AND_HOLD_THROUGH_MATURITY"

    memo = {
        "as_of_cfo_date": cfo_dt.isoformat(),
        "marketing_process_snapshot": {
            "executed_loi_date": exe_loi_iso,
            "preemptive_lead_days_before_cfo": lead_days,
            "active_confidentiality_agreements_count": active_cas_count,
            "completed_property_tours_count": tours_count,
        },
        "loi_negotiation_trajectory": {
            "round_1_initial_offer_price_usd": round(r1["price"], 2),
            "round_1_initial_deposit_usd": round(r1["initial_deposit"], 2),
            "round_1_due_diligence_days": r1["dd_days"],
            "round_2_seller_counter_price_usd": round(r2["price"], 2),
            "round_2_seller_counter_deposit_usd": round(r2["initial_deposit"], 2),
            "round_3_buyer_counter_price_usd": round(r3["price"], 2),
            "round_3_buyer_counter_deposit_usd": round(r3["initial_deposit"], 2),
            "round_4_executed_price_usd": round(r4["price"], 2),
            "round_4_executed_initial_deposit_usd": round(r4["initial_deposit"], 2),
            "round_4_post_dd_additional_deposit_usd": round(r4["post_dd_deposit"], 2),
            "round_4_due_diligence_days": r4["dd_days"],
            "executed_price_gain_over_round_1_usd": price_gain_r1,
            "executed_price_per_key_usd": price_per_key,
        },
        "preemptive_sale_valuation_and_proceeds": {
            "fy2025_forecast_total_revenue_usd": round(fy25_rev, 2),
            "fy2025_forecast_gop_usd": round(fy25_gop, 2),
            "fy2025_forecast_ebitda_usd": round(fy25_ebitda, 2),
            "fy2025_forecast_ffe_reserve_usd": round(fy25_ffe, 2),
            "fy2025_forecast_noi_usd": round(fy25_noi, 2),
            "latest_in_period_t12_noi_usd": round(latest_t12_noi, 2),
            "implied_cap_rate_on_fy2025_forecast_noi_decimal": cap_fy25,
            "implied_cap_rate_on_latest_t12_noi_decimal": cap_t12,
            "third_party_broker_fee_rate_decimal": broker_rate_dec,
            "third_party_sale_net_of_broker_proceeds_usd": sale_net_of_broker,
        },
        "affiliate_dst_counterfactual_and_conflict": {
            "superseded_archive_dst_transfer_price_usd": superseded_dst_price,
            "latest_dst_transfer_price_to_fund_ii_usd": dst_transfer_price,
            "latest_dst_interim_carry_costs_usd": dst_carry_costs,
            "latest_dst_upfront_selling_syndication_load_usd": dst_upfront_load,
            "latest_dst_total_investor_equity_raised_usd": dst_equity_raised,
            "implied_dst_upfront_load_fraction_decimal": dst_load_frac,
            "projected_dst_year1_cash_on_cash_yield_decimal": dst_yr1_coc,
            "projected_dst_10yr_investor_irr_decimal": dst_10yr_irr,
            "sponsor_dst_acquisition_fee_usd": dst_acq_fee,
            "sponsor_10yr_asset_management_fees_usd": dst_10yr_amf,
            "affiliate_10yr_master_tenant_profit_splits_usd": dst_10yr_mt,
            "sponsor_year10_disposition_fee_usd": dst_dispo_fee,
            "total_sponsor_and_affiliate_dst_fee_capture_usd": total_gp_fees,
            "fund_ii_lp_net_proceeds_delta_dst_minus_sale_usd": lp_delta,
            "fund_ii_lp_net_proceeds_delta_per_key_usd": lp_delta_per_key,
        },
        "hold_debt_maturity_and_prepayment": {
            "extended_senior_loan_maturity_date": maturity_iso,
            "remaining_calendar_days_to_maturity": rem_days_maturity,
            "makewhole_1pct_window_end_date": mw_end_iso,
            "zero_prepayment_fee_start_date": zero_start_iso,
        },
        "governance_and_conflict_flags": sorted(flags),
        "lpac_strategic_recommendation": recommendation,
    }
    out_json.write_text(json.dumps(memo, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
