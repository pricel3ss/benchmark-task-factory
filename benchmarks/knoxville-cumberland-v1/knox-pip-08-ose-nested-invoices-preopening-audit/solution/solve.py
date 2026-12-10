#!/usr/bin/env python3
"""100% runtime-computing oracle for knox-pip-08-ose-nested-invoices-preopening-audit.

Parses staged workbooks and PDFs (including the nested Draw #14 invoice archive) under
`${WORKSPACE_DIR:-/workspace}/dataroom/` without hardcoded answer literals.
Uses openpyxl/PyMuPDF when installed (Docker container) and falls back to pure-stdlib
OOXML XML parsing + macOS PDFKit (/usr/bin/swift) or pypdf when run on a minimal host.
"""
from __future__ import annotations

import collections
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
import zlib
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
OUT_JSON = WORKSPACE / "output/ose_preopening_reconciliation.json"

NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
NS_DC = "http://purl.org/dc/terms/"


# ---------------------------------------------------------------------------
# Portable OOXML (.xlsx) reader (openpyxl if present, pure stdlib XML fallback)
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


class _StdlibWorkbook:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.zf = zipfile.ZipFile(path, "r")
        self.sheet_paths: dict[str, str] = {}
        self.sheetnames: list[str] = []
        self.shared_strings: list[str] = []
        self.modified: datetime.datetime = datetime.datetime(1970, 1, 1)
        self._load_meta()

    def _load_meta(self) -> None:
        if "docProps/core.xml" in self.zf.namelist():
            root = ET.fromstring(self.zf.read("docProps/core.xml"))
            mod_el = root.find(f"{{{NS_DC}}}modified")
            if mod_el is not None and mod_el.text:
                txt = mod_el.text.strip().rstrip("Z")
                try:
                    self.modified = datetime.datetime.fromisoformat(txt)
                except ValueError:
                    pass
        if "xl/sharedStrings.xml" in self.zf.namelist():
            root = ET.fromstring(self.zf.read("xl/sharedStrings.xml"))
            for si in root.findall(f"{{{NS_MAIN}}}si"):
                parts = [t.text or "" for t in si.iter(f"{{{NS_MAIN}}}t")]
                self.shared_strings.append("".join(parts))
        rels_map: dict[str, str] = {}
        rels_root = ET.fromstring(self.zf.read("xl/_rels/workbook.xml.rels"))
        for rel in rels_root.findall(f"{{{NS_PKG}}}Relationship"):
            rels_map[rel.attrib["Id"]] = rel.attrib["Target"]
        wb_root = ET.fromstring(self.zf.read("xl/workbook.xml"))
        for sh in wb_root.findall(f".//{{{NS_MAIN}}}sheet"):
            name = sh.attrib["name"]
            rid = sh.attrib.get(f"{{{NS_REL}}}id") or sh.attrib.get("r:id", "")
            tgt = rels_map.get(rid, "").lstrip("/")
            if not tgt.startswith("xl/"):
                tgt = "xl/" + tgt
            self.sheetnames.append(name)
            self.sheet_paths[name] = tgt

    def read_sheet_grid(self, sheet_name: str) -> dict[tuple[int, int], Any]:
        xml_bytes = self.zf.read(self.sheet_paths[sheet_name])
        root = ET.fromstring(xml_bytes)
        grid: dict[tuple[int, int], Any] = {}
        for row_el in root.findall(f".//{{{NS_MAIN}}}sheetData/{{{NS_MAIN}}}row"):
            r_num = int(row_el.attrib.get("r", "0"))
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


def read_xlsx_info(path: Path) -> tuple[datetime.datetime, list[str]]:
    if openpyxl is not None:
        wb = openpyxl.load_workbook(path, read_only=True)
        mod = wb.properties.modified or datetime.datetime(1970, 1, 1)
        names = list(wb.sheetnames)
        wb.close()
        return mod, names
    wb = _StdlibWorkbook(path)
    res = (wb.modified, list(wb.sheetnames))
    wb.close()
    return res


def read_xlsx_grid(path: Path, sheet_name: str | None = None) -> tuple[str, dict[tuple[int, int], Any], int, int]:
    if openpyxl is not None:
        wb = openpyxl.load_workbook(path, data_only=True)
        ws = wb[sheet_name] if sheet_name is not None else wb.worksheets[0]
        grid: dict[tuple[int, int], Any] = {}
        for r in range(1, ws.max_row + 1):
            for c in range(1, ws.max_column + 1):
                v = ws.cell(r, c).value
                if v is not None:
                    grid[(r, c)] = v
        res = (ws.title, grid, ws.max_row, ws.max_column)
        wb.close()
        return res
    wb = _StdlibWorkbook(path)
    sname = sheet_name if sheet_name is not None else wb.sheetnames[0]
    grid = wb.read_sheet_grid(sname)
    wb.close()
    max_r = max((r for r, _ in grid), default=0)
    max_c = max((c for _, c in grid), default=0)
    return (sname, grid, max_r, max_c)


# ---------------------------------------------------------------------------
# Portable PDF text extraction (PyMuPDF in Docker, pdftotext / Swift PDFKit on host)
# ---------------------------------------------------------------------------
def _extract_pdf_bytes_pdfkit(raw: bytes) -> str:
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


def extract_pdfs_batch(items: list[tuple[str, bytes]]) -> dict[str, str]:
    if not items:
        return {}
    if fitz is not None:
        out: dict[str, str] = {}
        for name, raw in items:
            doc = fitz.open(stream=raw, filetype="pdf")
            out[name] = "\n".join(pg.get_text() for pg in doc)
            doc.close()
        return out

    if shutil.which("pdftotext"):
        out = {}
        with tempfile.TemporaryDirectory() as td:
            for idx, (name, raw) in enumerate(items):
                p = Path(td) / f"f_{idx}.pdf"
                p.write_bytes(raw)
                res = subprocess.run(["pdftotext", str(p), "-"], capture_output=True, text=True, check=True)
                out[name] = res.stdout
        return out

    if sys.platform == "darwin":
        return {name: _extract_pdf_bytes_pdfkit(raw) for name, raw in items}

    raise RuntimeError("No PDF text extractor available (install PyMuPDF, poppler-utils, or macOS PDFKit)")


# ---------------------------------------------------------------------------
# Domain helpers
# ---------------------------------------------------------------------------
def norm_inv(val: Any) -> str:
    if val is None:
        return ""
    s = str(val).strip()
    if s.endswith(".0") and s[:-2].isdigit():
        s = s[:-2]
    return re.sub(r"[^0-9a-zA-Z]", "", s).lstrip("0").upper()


def parse_usd_from_text(text: str) -> list[float]:
    out: list[float] = []
    for m in re.finditer(r"(?<![0-9.])\$?\s*(\d{1,3}(?:,\d{3})*\.\d{2})(?![0-9])", text):
        out.append(round(float(m.group(1).replace(",", "")), 2))
    return out


def find_latest_preopening_tracker(ose_dir: Path) -> Path:
    cands = sorted(ose_dir.glob("*Preopening*invoice*list*.xlsx"))
    if not cands:
        raise FileNotFoundError(f"No pre-opening invoice tracker found under {ose_dir}")

    def score(p: Path) -> tuple[datetime.datetime, int, str]:
        mod, _ = read_xlsx_info(p)
        return (mod, 1 if "rev" in p.name.lower() else 0, p.name)

    return max(cands, key=score)


def find_submittal_tracker(ose_dir: Path) -> Path:
    cands = sorted(ose_dir.glob("*OS&E Invoice Tracking*.xlsx"))
    if not cands:
        raise FileNotFoundError(f"No OS&E Invoice Tracking workbook found under {ose_dir}")
    return cands[0]


def find_draft_draw_schedule(ose_dir: Path) -> Path:
    cands = sorted(ose_dir.glob("*Draw Schedule*.xlsx"))
    if not cands:
        raise FileNotFoundError(f"No draft draw schedule found under {ose_dir}")
    return cands[-1]


def find_latest_submitted_draw_schedule(archive_dir: Path) -> Path:
    rx = re.compile(r"\((\d{4}) (\d{2}) (\d{2})\)")
    scored: list[tuple[datetime.date, Path]] = []
    for p in sorted(archive_dir.glob("*Draw Schedule*.xlsx")):
        m = rx.search(p.name)
        if not m:
            continue
        _, names = read_xlsx_info(p)
        if any("os&e breakdown" in s.lower() for s in names):
            scored.append((datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))), p))
    if not scored:
        raise FileNotFoundError(f"No submitted draw schedule with OS&E BreakDown tab under {archive_dir}")
    return max(scored, key=lambda x: x[0])[1]


def load_preopening_rows(path: Path) -> list[dict[str, Any]]:
    _, grid, max_r, _ = read_xlsx_grid(path)
    rows: list[dict[str, Any]] = []
    for r in range(2, max_r + 1):
        vals = [grid.get((r, c)) for c in range(1, 10)]
        if all(v is None for v in vals):
            continue
        if not isinstance(vals[4], (int, float)) or isinstance(vals[4], bool):
            continue
        rows.append(
            {
                "row": r,
                "date": vals[0],
                "vendor": str(vals[1] or "").strip(),
                "description": str(vals[2] or "").strip(),
                "invoice": "" if vals[3] is None else str(vals[3]).strip(),
                "invoice_norm": norm_inv(vals[3]),
                "amount": float(vals[4]),
                "status": str(vals[5] or "").strip(),
                "approval": str(vals[6] or "").strip(),
                "project_code": str(vals[7] or "").strip(),
                "notes": str(vals[8] or "").strip(),
            }
        )
    return rows


def load_draw_detail(path: Path) -> list[dict[str, Any]]:
    _, grid, max_r, _ = read_xlsx_grid(path, "Draw Detail")
    out: list[dict[str, Any]] = []
    for r in range(7, max_r + 1):
        vals = [grid.get((r, c)) for c in range(1, 10)]
        if vals[1] is None and vals[6] is None:
            continue
        if not isinstance(vals[6], (int, float)) or isinstance(vals[6], bool):
            continue
        dnum = vals[3]
        if isinstance(dnum, float) and dnum.is_integer():
            dnum = int(dnum)
        out.append(
            {
                "row": r,
                "seq": vals[0],
                "payee": str(vals[1] or "").strip(),
                "line_item": str(vals[2] or "").strip(),
                "draw_num": dnum,
                "date": vals[4],
                "invoice": "" if vals[5] is None else str(vals[5]).strip(),
                "invoice_norm": norm_inv(vals[5]),
                "amount": float(vals[6]),
                "memo": str(vals[7] or "").strip(),
            }
        )
    return out


def load_ose_breakdown(path: Path) -> list[dict[str, Any]]:
    _, names = read_xlsx_info(path)
    sheet_name = next(s for s in names if "os&e breakdown" in s.lower())
    _, grid, max_r, _ = read_xlsx_grid(path, sheet_name)
    out: list[dict[str, Any]] = []
    for r in range(3, max_r + 1):
        vals = [grid.get((r, c)) for c in range(1, 8)]
        if vals[0] is None or not isinstance(vals[5], (int, float)) or isinstance(vals[5], bool):
            continue
        out.append(
            {
                "row": r,
                "payee": str(vals[0] or "").strip(),
                "line_item": str(vals[1] or "").strip(),
                "draw_num": vals[2],
                "date": vals[3],
                "invoice": "" if vals[4] is None else str(vals[4]).strip(),
                "invoice_norm": norm_inv(vals[4]),
                "amount": float(vals[5]),
                "memo": str(vals[6] or "").strip(),
            }
        )
    return out


def load_summary_ose(path: Path) -> dict[str, float]:
    _, grid, max_r, max_c = read_xlsx_grid(path, "Summary")
    header_row = None
    for r in range(1, 20):
        if str(grid.get((r, 2)) or "").strip().lower() == "uses":
            header_row = r
            break
    if header_row is None:
        raise ValueError("Summary header row not found")
    col_map: dict[Any, int] = {}
    for c in range(1, max_c + 1):
        v = grid.get((header_row, c))
        if v is not None:
            if isinstance(v, float) and v.is_integer():
                v = int(v)
            col_map[v] = c
    ose_row = None
    for r in range(header_row + 1, max_r + 1):
        lbl = str(grid.get((r, 2)) or "")
        if "operating equipment" in lbl.lower() and "ose" in lbl.lower():
            ose_row = r
            break
    if ose_row is None:
        raise ValueError("Operating Equipment (OSE) row not found on Summary")

    adj_budget = float(grid.get((ose_row, col_map["Adjusted Budget"])) or 0.0)
    by_draw: dict[int, float] = {}
    for k, c in col_map.items():
        if isinstance(k, int) and not isinstance(k, bool):
            by_draw[k] = float(grid.get((ose_row, c)) or 0.0)
    cum_d14 = sum(v for d, v in by_draw.items() if d <= 14)
    return {
        "adjusted_budget": round(adj_budget, 2),
        "draw14_total": round(by_draw.get(14, 0.0), 2),
        "cum_through_draw14": round(cum_d14, 2),
        "remaining_after_draw14": round(adj_budget - cum_d14, 2),
    }


def build_pdf_records(text_map: dict[str, str]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for name, text in sorted(text_map.items()):
        records.append(
            {
                "name": name,
                "text": text,
                "norm_text": re.sub(r"[^0-9a-zA-Z]", "", text).upper(),
                "amounts": parse_usd_from_text(text),
            }
        )
    return records


def verify_pdf_matches_row(pdf_records: list[dict[str, Any]], inv_norm: str, amt: float) -> bool:
    amt_r = round(amt, 2)
    for rec in pdf_records:
        if inv_norm and inv_norm in rec["norm_text"]:
            if any(abs(x - amt_r) <= 0.02 for x in rec["amounts"]):
                return True
    return False


def main() -> None:
    pip_root = DATAROOM / "PIP & Renovation"
    ose_dir = pip_root / "Additional Owner Buyout/OS&E"
    draws_dir = pip_root / "Draws"
    archive_dir = draws_dir / "Archive"
    d14_zip = draws_dir / "Draw #14/Draw #14 Invoices.zip"

    tracker_path = find_latest_preopening_tracker(ose_dir)
    submittal_path = find_submittal_tracker(ose_dir)
    draft_path = find_draft_draw_schedule(ose_dir)
    submitted_path = find_latest_submitted_draw_schedule(archive_dir)

    tracker_rows = load_preopening_rows(tracker_path)
    dd_rows = load_draw_detail(submitted_path)
    d14_bd_rows = load_ose_breakdown(submitted_path)
    draft_dd_rows = load_draw_detail(draft_path)
    summary_ose = load_summary_ose(submitted_path)

    # Extract all needed PDFs in a single batched pass (fast even under macOS PDFKit)
    zip_items: list[tuple[str, bytes]] = []
    with zipfile.ZipFile(d14_zip, "r") as zf:
        for info in sorted(zf.infolist(), key=lambda i: i.filename):
            if not info.is_dir() and info.filename.lower().endswith(".pdf"):
                zip_items.append((f"zip::{info.filename}", zf.read(info)))
    ose_items: list[tuple[str, bytes]] = []
    for p in sorted(ose_dir.iterdir()):
        if p.is_file() and p.suffix.lower() == ".pdf":
            ose_items.append((f"ose::{p.name}", p.read_bytes()))

    all_texts = extract_pdfs_batch(zip_items + ose_items)
    zip_pdfs = build_pdf_records({k: v for k, v in all_texts.items() if k.startswith("zip::")})
    ose_pdfs = build_pdf_records({k: v for k, v in all_texts.items() if k.startswith("ose::")})

    # 1. Pre-Opening Tracker Eligibility & Reclassification
    total_rows = len(tracker_rows)
    gross_total = round(sum(r["amount"] for r in tracker_rows), 2)

    ose_rows = [r for r in tracker_rows if r["project_code"] == "OS&E"]
    ops_upper = [r for r in tracker_rows if r["project_code"] == "OPS"]
    ops_mixed = [r for r in tracker_rows if r["project_code"] != "OPS" and r["project_code"].lower() == "ops"]
    other_pip = [
        r for r in tracker_rows if r["project_code"] != "OS&E" and r["project_code"].lower() != "ops"
    ]
    misc_constr = [r for r in other_pip if "misc. construction" in r["project_code"].lower()]

    unapproved_rows = [r for r in tracker_rows if r["approval"].upper() == "NO"]
    no_invoice_rows = [r for r in tracker_rows if "no invoice" in r["description"].lower()]

    s1 = {
        "tracker_total_row_count": total_rows,
        "tracker_gross_total_usd": gross_total,
        "ose_coded_row_count": len(ose_rows),
        "ose_coded_gross_total_usd": round(sum(r["amount"] for r in ose_rows), 2),
        "non_capex_ops_uppercase_row_count": len(ops_upper),
        "non_capex_ops_uppercase_total_usd": round(sum(r["amount"] for r in ops_upper), 2),
        "non_capex_ops_mixedcase_row_count": len(ops_mixed),
        "non_capex_ops_mixedcase_total_usd": round(sum(r["amount"] for r in ops_mixed), 2),
        "non_capex_ops_combined_total_usd": round(
            sum(r["amount"] for r in ops_upper) + sum(r["amount"] for r in ops_mixed), 2
        ),
        "other_pip_categories_row_count": len(other_pip),
        "other_pip_categories_total_usd": round(sum(r["amount"] for r in other_pip), 2),
        "misc_construction_consolidated_total_usd": round(sum(r["amount"] for r in misc_constr), 2),
        "unapproved_row_count": len(unapproved_rows),
        "unapproved_total_usd": round(sum(r["amount"] for r in unapproved_rows), 2),
        "statement_only_no_invoice_total_usd": round(sum(r["amount"] for r in no_invoice_rows), 2),
    }

    # 2. Multi-Channel Payment Routing & Prior-Draw Reconciliation
    by_status = collections.defaultdict(list)
    for r in tracker_rows:
        by_status[r["status"]].append(r)

    needs_paid_gross = round(sum(r["amount"] for r in by_status["Needs to be paid"]), 2)
    partner_amex_total = round(sum(r["amount"] for r in by_status["Paid - Partner AMEX"]), 2)

    d10_ose_rows = [r for r in dd_rows if r["draw_num"] == 10 and "ose" in r["line_item"].lower()]
    d10_prepay = round(sum(r["amount"] for r in d10_ose_rows), 2)
    amex_residual = round(d10_prepay - partner_amex_total, 2)

    _, sub_grid, sub_max_r, _ = read_xlsx_grid(submittal_path)
    sub_total = round(
        sum(
            float(sub_grid[(r, 5)])
            for r in range(4, sub_max_r + 1)
            if isinstance(sub_grid.get((r, 5)), (int, float)) and not isinstance(sub_grid.get((r, 5)), bool)
        ),
        2,
    )
    d11_ose_total = round(
        sum(r["amount"] for r in dd_rows if r["draw_num"] == 11 and "ose" in r["line_item"].lower()), 2
    )
    tracker_d11_channels = round(
        sum(r["amount"] for r in by_status["Already Paid"])
        + sum(r["amount"] for r in by_status["Paid Via Check"]),
        2,
    )
    d11_variance = round(abs(sub_total - d11_ose_total), 2)

    dp_visa_gross = round(sum(r["amount"] for r in by_status["DP Visa"]), 2)
    dp_visa_credit = round(sum(r["amount"] for r in by_status["Needs to be refunded to DP Visa"]), 2)
    dp_visa_net = round(dp_visa_gross + dp_visa_credit, 2)

    cnb_tedra_rows = by_status["CNB Visa-TeDra"]
    cnb_tedra_total = round(sum(r["amount"] for r in cnb_tedra_rows), 2)
    cnb_tedra_ose = round(sum(r["amount"] for r in cnb_tedra_rows if r["project_code"] == "OS&E"), 2)

    prior_dd_by_inv: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for r in dd_rows:
        if isinstance(r["draw_num"], int) and r["draw_num"] < 14 and r["invoice_norm"]:
            prior_dd_by_inv[r["invoice_norm"]].append(r)

    hotel_chk_rows = by_status["Paid via hotel check"]
    hotel_chk_total = round(sum(r["amount"] for r in hotel_chk_rows), 2)
    hotel_chk_prior_funded = round(
        sum(r["amount"] for r in hotel_chk_rows if r["invoice_norm"] in prior_dd_by_inv), 2
    )

    prior_sched_draws = round(
        sum(r["amount"] for r in by_status["In Dec. Draw"])
        + sum(r["amount"] for r in by_status["In Jan. Draw"]),
        2,
    )

    s2 = {
        "needs_to_be_paid_gross_total_usd": needs_paid_gross,
        "partner_amex_tracker_total_usd": partner_amex_total,
        "draw10_partner_amex_prepayment_total_usd": d10_prepay,
        "partner_amex_prepayment_vs_tracker_residual_usd": amex_residual,
        "prior_submittal_and_draw11_total_usd": d11_ose_total,
        "dp_visa_gross_charges_usd": dp_visa_gross,
        "dp_visa_credit_refund_usd": dp_visa_credit,
        "dp_visa_net_reimbursement_usd": dp_visa_net,
        "cnb_visa_tedra_total_usd": cnb_tedra_total,
        "cnb_visa_tedra_ose_eligible_usd": cnb_tedra_ose,
        "hotel_check_tracker_total_usd": hotel_chk_total,
        "hotel_check_already_funded_prior_draw_usd": hotel_chk_prior_funded,
        "prior_scheduled_draws_dec_and_jan_total_usd": prior_sched_draws,
    }

    # 3. Draw #14 Draft-to-Final Bridge, Revisions & Nested Zip Verification
    draft_d14_ose_rows = [
        r for r in draft_dd_rows if r["draw_num"] == 14 and "ose" in r["line_item"].lower()
    ]
    draft_d14_ose_total = round(sum(r["amount"] for r in draft_d14_ose_rows), 2)
    d14_bd_count = len(d14_bd_rows)
    d14_bd_total = round(sum(r["amount"] for r in d14_bd_rows), 2)
    draft_vs_sub_delta = round(draft_d14_ose_total - d14_bd_total, 2)

    d14_need_to_pay = round(
        sum(r["amount"] for r in d14_bd_rows if r["memo"].lower().startswith("need to pay")), 2
    )
    d14_reimb_ops = round(
        sum(r["amount"] for r in d14_bd_rows if r["memo"].lower().startswith("reimb ops")), 2
    )

    amex_invs = {r["invoice_norm"] for r in by_status["Paid - Partner AMEX"] if r["invoice_norm"]}
    draft_amex_double_count = round(
        sum(
            r["amount"]
            for r in draft_d14_ose_rows
            if r["invoice_norm"] in amex_invs and r["memo"].lower().startswith("cc ")
        ),
        2,
    )

    d14_bd_by_inv: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for r in d14_bd_rows:
        d14_bd_by_inv[r["invoice_norm"]].append(r)

    draft_invs = {r["invoice_norm"] for r in draft_d14_ose_rows if r["invoice_norm"]}
    needs_paid_ose = [r for r in ose_rows if r["status"] == "Needs to be paid"]

    prior_funded_left_open = 0.0
    omitted_unfunded = 0.0
    tracker_vs_d14_delta = 0.0
    reclass_to_reimb_ops = 0.0
    for r in needs_paid_ose:
        inv_n = r["invoice_norm"]
        matches = d14_bd_by_inv.get(inv_n, [])
        if not matches:
            if inv_n in prior_dd_by_inv:
                prior_funded_left_open += r["amount"]
            elif inv_n in draft_invs:
                omitted_unfunded += r["amount"]
        else:
            m0 = matches[0]
            if abs(m0["amount"] - r["amount"]) > 0.01:
                tracker_vs_d14_delta += abs(m0["amount"] - r["amount"])
            if m0["memo"].lower().startswith("reimb ops"):
                reclass_to_reimb_ops += r["amount"]

    rev_rows = [r for r in tracker_rows if "revised" in r["notes"].lower()]
    if len(rev_rows) != 1:
        raise ValueError(f"Expected 1 inline revision row, found {len(rev_rows)}")
    rev_row = rev_rows[0]
    rev_booked = round(rev_row["amount"], 2)
    rev_nums = parse_usd_from_text(rev_row["notes"])
    if not rev_nums:
        raise ValueError(f"Could not parse revised dollar amount from note: {rev_row['notes']}")
    rev_corrected = rev_nums[0]
    rev_overstatement = round(rev_booked - rev_corrected, 2)

    rev_in_d14 = d14_bd_by_inv.get(rev_row["invoice_norm"], [])
    rev_unapplied_in_d14 = round(rev_in_d14[0]["amount"] - rev_corrected, 2) if rev_in_d14 else 0.0

    tr_by_inv: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for r in tracker_rows:
        if r["invoice_norm"]:
            tr_by_inv[r["invoice_norm"]].append(r)
    dup_secondary_amt = 0.0
    for inv_n, grp in tr_by_inv.items():
        if len(grp) > 1 and len({g["status"] for g in grp}) > 1:
            secs = [g for g in grp if not g["notes"]]
            dup_secondary_amt = round(sum(g["amount"] for g in secs), 2)

    d14_bd_corrected = round(d14_bd_total - rev_unapplied_in_d14, 2)

    d14_standalone_ose = [
        r
        for r in dd_rows
        if r["draw_num"] == 14
        and "ose" in r["line_item"].lower()
        and "multiple" not in r["invoice"].lower()
    ]
    standalone_zip_verified_cnt = 0
    standalone_zip_verified_total = 0.0
    standalone_zip_mismatch = 0.0
    for r in d14_standalone_ose:
        if verify_pdf_matches_row(zip_pdfs, r["invoice_norm"], r["amount"]):
            standalone_zip_verified_cnt += 1
            standalone_zip_verified_total += r["amount"]
        else:
            standalone_zip_mismatch += r["amount"]

    other_pip_invs = {r["invoice_norm"] for r in other_pip if r["invoice_norm"]}
    d14_reclass_non_ose = [
        r
        for r in dd_rows
        if r["draw_num"] == 14
        and "ose" not in r["line_item"].lower()
        and r["invoice_norm"] in other_pip_invs
    ]
    d14_reclass_zip_total = round(
        sum(
            r["amount"]
            for r in d14_reclass_non_ose
            if verify_pdf_matches_row(zip_pdfs, r["invoice_norm"], r["amount"])
        ),
        2,
    )

    s3 = {
        "draft_draw14_ose_total_usd": draft_d14_ose_total,
        "draft_vs_submitted_ose_breakdown_delta_usd": draft_vs_sub_delta,
        "draw14_ose_breakdown_row_count": d14_bd_count,
        "draw14_ose_breakdown_submitted_total_usd": d14_bd_total,
        "draw14_ose_breakdown_need_to_pay_usd": d14_need_to_pay,
        "draw14_ose_breakdown_reimb_ops_usd": d14_reimb_ops,
        "prior_draw_funded_vendor_left_open_usd": round(prior_funded_left_open, 2),
        "omitted_unfunded_vendor_invoice_usd": round(omitted_unfunded, 2),
        "tracker_vs_draw14_invoice_amount_delta_usd": round(tracker_vs_d14_delta, 2),
        "reclassified_to_reimb_ops_invoice_usd": round(reclass_to_reimb_ops, 2),
        "inline_revised_invoice_booked_usd": rev_booked,
        "inline_revised_invoice_corrected_usd": rev_corrected,
        "inline_revised_invoice_overstatement_usd": rev_overstatement,
        "duplicate_invoice_number_secondary_row_usd": dup_secondary_amt,
        "draw14_ose_breakdown_corrected_net_of_revision_usd": d14_bd_corrected,
        "draw14_standalone_ose_zip_invoices_count": standalone_zip_verified_cnt,
        "draw14_standalone_ose_zip_invoices_total_usd": round(standalone_zip_verified_total, 2),
        "draw14_total_ose_submitted_usd": summary_ose["draw14_total"],
        "draw14_reclassified_non_ose_tracker_zip_invoices_total_usd": d14_reclass_zip_total,
        "cumulative_ose_funded_through_draw14_usd": summary_ose["cum_through_draw14"],
        "ose_adjusted_budget_usd": summary_ose["adjusted_budget"],
        "ose_remaining_budget_after_draw14_usd": summary_ose["remaining_after_draw14"],
    }

    # 4. Evaluate all 10 catalog conditions programmatically
    d12_fortessa = [r for r in dd_rows if r["draw_num"] == 12 and "fortessa" in r["payee"].lower()]
    fortessa_mismatch = sum(
        r["amount"] for r in d12_fortessa if not verify_pdf_matches_row(ose_pdfs, r["invoice_norm"], r["amount"])
    )
    d9_bikes = [r for r in dd_rows if r["draw_num"] == 9 and "ose" in r["line_item"].lower()]
    bikes_mismatch = sum(
        r["amount"] for r in d9_bikes if not verify_pdf_matches_row(ose_pdfs, r["invoice_norm"], r["amount"])
    )

    flags: list[dict[str, Any]] = []
    if s1["non_capex_ops_mixedcase_total_usd"] > 0.01:
        flags.append(
            {
                "code": "CASE_SENSITIVE_OPS_FILTER_OMISSION",
                "dollar_impact_usd": s1["non_capex_ops_mixedcase_total_usd"],
                "evidence": f"{s1['non_capex_ops_mixedcase_row_count']} mixed-case 'Ops' rows total ${s1['non_capex_ops_mixedcase_total_usd']:.2f} in {tracker_path.name}.",
            }
        )
    if draft_amex_double_count > 0.01:
        flags.append(
            {
                "code": "DRAFT_DRAW14_PARTNER_CARD_DOUBLE_COUNT",
                "dollar_impact_usd": draft_amex_double_count,
                "evidence": f"{draft_path.name} re-billed ${draft_amex_double_count:.2f} of Partner AMEX invoices already covered by Draw #10 prepayment (${d10_prepay:.2f}).",
            }
        )
    if d11_variance > 0.01 or abs(tracker_d11_channels - d11_ose_total) > 0.01:
        flags.append(
            {
                "code": "DRAW11_SUBMITTAL_CHECK_DISCREPANCY",
                "dollar_impact_usd": round(max(d11_variance, abs(tracker_d11_channels - d11_ose_total)), 2),
                "evidence": "Variance between OS&E submittal and Draw #11.",
            }
        )
    if fortessa_mismatch > 0.01:
        flags.append(
            {
                "code": "DRAW12_TABLEWARE_INVOICE_OVERBILLING",
                "dollar_impact_usd": round(fortessa_mismatch, 2),
                "evidence": "Unverified Draw #12 tableware invoice amount.",
            }
        )
    if bikes_mismatch > 0.01:
        flags.append(
            {
                "code": "DRAW9_AMENITY_EQUIPMENT_INVOICE_MISMATCH",
                "dollar_impact_usd": round(bikes_mismatch, 2),
                "evidence": "Unverified Draw #9 amenity equipment invoice amount.",
            }
        )
    if dup_secondary_amt > 0.01:
        flags.append(
            {
                "code": "DUPLICATE_INVOICE_NUMBER_ACROSS_CHANNELS",
                "dollar_impact_usd": dup_secondary_amt,
                "evidence": f"Invoice {rev_row['invoice']} appears on a secondary Paid - Partner AMEX row for ${dup_secondary_amt:.2f}.",
            }
        )
    if hotel_chk_prior_funded > 0.01:
        flags.append(
            {
                "code": "HOTEL_CHECK_ALREADY_FUNDED_PRIOR_DRAW",
                "dollar_impact_usd": hotel_chk_prior_funded,
                "evidence": f"Paid via hotel check row totaling ${hotel_chk_prior_funded:.2f} was already funded in Draw #10 Draw Detail.",
            }
        )
    if rev_unapplied_in_d14 > 0.01:
        flags.append(
            {
                "code": "INLINE_REVISION_NOTE_UNAPPLIED_IN_DRAW14",
                "dollar_impact_usd": rev_unapplied_in_d14,
                "evidence": f"Tracker row {rev_row['row']} note revises ${rev_booked:.2f} to ${rev_corrected:.2f}, but Draw #14 BreakDown booked unrevised amount (+${rev_unapplied_in_d14:.2f}).",
            }
        )
    if prior_funded_left_open > 0.01:
        flags.append(
            {
                "code": "PRIOR_DRAW_PAID_VENDOR_LEFT_OPEN_IN_TRACKER",
                "dollar_impact_usd": round(prior_funded_left_open, 2),
                "evidence": f"Tracker Needs to be paid row totaling ${prior_funded_left_open:.2f} was already funded in Draw #12.",
            }
        )
    if standalone_zip_mismatch > 0.01:
        flags.append(
            {
                "code": "STANDALONE_DRAW14_ZIP_INVOICE_MISMATCH",
                "dollar_impact_usd": round(standalone_zip_mismatch, 2),
                "evidence": "Standalone Draw #14 zip OS&E PDF mismatch.",
            }
        )

    flags.sort(key=lambda x: x["code"])

    result = {
        "preopening_tracker_eligibility_and_reclassification": s1,
        "payment_channel_and_prior_draw_reconciliation": s2,
        "draw14_draft_to_final_and_zip_reconciliation": s3,
        "audit_flags": flags,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
