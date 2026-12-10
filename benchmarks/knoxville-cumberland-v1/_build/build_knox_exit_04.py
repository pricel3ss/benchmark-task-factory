#!/usr/bin/env python3
"""Reproducible staging builder for knox-exit-04-early-closing-settlement-proration (T0 = 2025-10-01)."""
from __future__ import annotations

import datetime
import html
import io
import os
import re
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
UNPACKED_MAIN = REPO_ROOT / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/KNOXVILLE, TN - CUMBERLAND HOUSE"
RAW_ZIP = REPO_ROOT / "raw_data/private_investing_deals/KNOXVILLE, TN - CUMBERLAND HOUSE.zip"
SHARED_XL = REPO_ROOT / "benchmarks/lender-deals-v1/_shared/xl"

TASK_DIR = HERE.parent / "knox-exit-04-early-closing-settlement-proration"
ENV_DIR = TASK_DIR / "environment"
ENV_DATA = ENV_DIR / "dataroom"
ENV_TEMPLATES = ENV_DIR / "templates"
ENV_TOOLS = ENV_DIR / "tools"
T0 = "2025-10-01"

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402

# Broader <= 2025-10-01 dataroom directories so the agent must establish document hierarchy
HAYSTACK_DIRS = [
    "Asset Sale/01. Broker Related",
    "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials",
    "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/04. PIP",
    "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/05. Legal",
    "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/06. Taxes",
    "Asset Sale/03. PIP",
    "Asset Sale/04. LOI",
    "Asset Sale/05. PSA",
    "Asset Sale/11. Consent",
    "Lender/Loan Documents",
    "Lender/Corona",
    "Lender/Loan Mod",
    "Entity, Operating Agreement and Org Chart/Operating Agreement",
    "Entity, Operating Agreement and Org Chart/Org Chart",
]

EXTRA_EXACT_FILES = [
    "Asset Sale/08. Closing/PHVIF Knoxville - Payoff Quote eff. 10.02.2025.pdf",
]

SKIP_SUBSTRINGS = (
    "closing statement",
    "251123",
    "final sales analysis",
    "signature packet",
    "w9",
    "w-9",
    "ein",
    "loss run",
    "census",
    "thumbs.db",
    ".ds_store",
)

SKIP_EXTS = {".zip", ".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".mp4", ".psd", ".lnk"}


def _normalize_ooxml_bytes(raw: bytes, iso_ts: str) -> bytes:
    """Normalize backslash entry names (e.g. Written Consent .docx) and clamp docProps/core.xml > T0."""
    iso_date = iso_ts[:10]
    buf = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw), "r") as zin, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            clean_name = info.filename.replace("\\", "/")
            if clean_name == "docProps/core.xml":
                txt = data.decode("utf-8", "ignore")
                txt = re.sub(
                    r"(<(?:dcterms:created|dcterms:modified)[^>]*>)\s*(\d{4}-\d{2}-\d{2})[^<]*(</(?:dcterms:created|dcterms:modified)>)",
                    lambda m: m.group(0) if m.group(2) <= iso_date else f"{m.group(1)}{iso_ts}{m.group(3)}",
                    txt,
                )
                data = txt.encode("utf-8")
            zi = zipfile.ZipInfo(clean_name, date_time=(2025, 9, 29, 12, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, data)
    return buf.getvalue()


def _col_letter(c: int) -> str:
    s, n = "", c + 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def _build_settlement_template_xlsx(out_path: Path) -> None:
    """Create zero-spoiler Settlement_Workpaper_Template.xlsx with core.xml <= 2025-10-01."""
    rows_spec: dict[int, list[tuple[int, str, object]]] = {
        1: [(1, "s", "PHVIF II KNOXVILLE, LLC — PRE-CLOSING ESCROW SETTLEMENT & PAYOFF WORKPAPER")],
        2: [(1, "s", "Property: Cumberland House Knoxville, Tapestry Collection by Hilton (1109 White Ave, Knoxville, TN 37916)")],
        3: [(1, "s", "Line Item"), (2, "s", "Primary Amount / Basis"), (3, "s", "Prorated Amount"), (4, "s", "Entry Type")],
        4: [(1, "s", "SECTION 1 — SCHEDULE & TAX PARAMETERS")],
        5: [(1, "s", "Tax Year Start Date (Excel Serial)"), (2, "n", 45658), (4, "s", "Pre-populated driver")],
        6: [(1, "s", "Scheduled Closing Date (Excel Serial)"), (2, "n", 45932), (4, "s", "Pre-populated driver")],
        7: [(1, "s", "Proration Cut-Off Date (Excel Serial)"), (2, "n", 0), (4, "s", "Live formula")],
        8: [(1, "s", "Seller Tax Proration Days"), (2, "n", 0), (4, "s", "Live formula")],
        9: [(1, "s", "Calendar Days in Tax Year"), (2, "n", 365), (4, "s", "Pre-populated driver")],
        10: [(1, "s", "Additional Wire-Cutoff Per-Diem Days"), (2, "n", 1), (4, "s", "Pre-populated driver")],
        11: [(1, "s", "Tennessee Recordation Tax Rate (per $1.00)"), (2, "n", 0.0037), (4, "s", "Pre-populated driver")],
        12: [(1, "s", "SECTION 2 — CONSIDERATION ALLOCATION, RECORDATION TAX & DEPOSITS")],
        13: [(1, "s", "Gross Purchase Price ($)"), (2, "n", 0), (4, "s", "Input")],
        14: [(1, "s", "Real Property Consideration Allocation ($)"), (2, "n", 0), (4, "s", "Live formula")],
        15: [(1, "s", "Seller Proposed IRC Section 1060 FF&E / Personal Property Allocation ($)"), (2, "n", 1857000.00), (4, "s", "Pre-populated schedule")],
        16: [(1, "s", "Tennessee Recordation Transfer Tax ($)"), (2, "n", 0), (4, "s", "Live formula")],
        17: [(1, "s", "Initial Earnest Money Deposit Funded in Escrow ($)"), (2, "n", 0), (4, "s", "Input")],
        18: [(1, "s", "Post-Inspection Additional Earnest Money Deposit ($)"), (2, "n", 0), (4, "s", "Input")],
        19: [(1, "s", "SECTION 3 — 2025 PROPERTY TAX PRORATION SCHEDULE (Col C = 2024 Annual Basis, Col D = Seller Prorated Share)")],
        20: [(1, "s", "Knox County Real Estate Tax"), (2, "n", 0), (3, "n", 0), (4, "s", "Col C: Input | Col D: Live formula")],
        21: [(1, "s", "City of Knoxville Real Estate Tax (Early-Pay Discounted Basis)"), (2, "n", 0), (3, "n", 0), (4, "s", "Col C: Input | Col D: Live formula")],
        22: [(1, "s", "Knox County Personal Property Tax (2024 Roll Confirmation)"), (2, "n", 1221.00), (3, "n", 0), (4, "s", "Col C: Pre-populated roll | Col D: Live formula")],
        23: [(1, "s", "City of Knoxville Personal Property Tax (2024 Roll Confirmation)"), (2, "n", 1694.37), (3, "n", 0), (4, "s", "Col C: Pre-populated roll | Col D: Live formula")],
        24: [(1, "s", "Total Property Tax Basis & Seller Tax Proration Debit ($)"), (2, "n", 0), (3, "n", 0), (4, "s", "Col C & Col D: Live formulas")],
        25: [(1, "s", "Memo: City of Knoxville Real Estate Gross Base Levy Alternative"), (2, "n", 0), (3, "n", 0), (4, "s", "Col C: Input | Col D: Live formula")],
        26: [(1, "s", "SECTION 4 — BROKERAGE COMMISSION RECONCILIATION")],
        27: [(1, "s", "Authoritative Brokerage Commission Rate (Decimal)"), (2, "n", 0), (4, "s", "Input")],
        28: [(1, "s", "Authoritative Brokerage Commission ($)"), (2, "n", 0), (4, "s", "Live formula")],
        29: [(1, "s", "Internal Contract Request Memo Commission Rate (Decimal)"), (2, "n", 0), (4, "s", "Input")],
        30: [(1, "s", "Brokerage Commission Variance vs. Internal Memo ($)"), (2, "n", 0), (4, "s", "Live formula")],
        31: [(1, "s", "SECTION 5 — SENIOR MORTGAGE PAYOFF CONSTRUCT")],
        32: [(1, "s", "Senior Loan Principal Balance ($)"), (2, "n", 0), (4, "s", "Input")],
        33: [(1, "s", "Accrued Interest through Payoff Quote Effective Date ($)"), (2, "n", 0), (4, "s", "Input")],
        34: [(1, "s", "Quoted Payoff Total as of Quote Effective Date ($)"), (2, "n", 0), (4, "s", "Live formula")],
        35: [(1, "s", "Applicable Senior Loan Fixed Annual Interest Rate (Decimal)"), (2, "n", 0), (4, "s", "Input")],
        36: [(1, "s", "Daily Per-Diem Interest ($)"), (2, "n", 0), (4, "s", "Input or Live formula")],
        37: [(1, "s", "Applicable Prepayment Make-Whole Fee Rate (Decimal)"), (2, "n", 0), (4, "s", "Input")],
        38: [(1, "s", "Prepayment Make-Whole Fee ($)"), (2, "n", 0), (4, "s", "Live formula")],
        39: [(1, "s", "Total Senior Loan Payoff Wire ($)"), (2, "n", 0), (4, "s", "Live formula")],
        40: [(1, "s", "SECTION 6 — PRE-OPERATIONAL SELLER NET PROCEEDS")],
        41: [(1, "s", "Pre-Operational Net Seller Proceeds ($)"), (2, "n", 0), (4, "s", "Live formula")],
    }

    sheet_rows_xml = []
    for r_num in sorted(rows_spec):
        cells_xml = []
        for col_idx, kind, val in rows_spec[r_num]:
            ref = f"{_col_letter(col_idx)}{r_num}"
            if kind == "n":
                v_txt = str(int(val)) if isinstance(val, int) or (isinstance(val, float) and val == int(val)) else repr(float(val))
                cells_xml.append(f'<c r="{ref}"><v>{v_txt}</v></c>')
            else:
                esc = html.escape(str(val), quote=False)
                cells_xml.append(f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{esc}</t></is></c>')
        sheet_rows_xml.append(f'<row r="{r_num}">{"".join(cells_xml)}</row>')

    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>"""

    root_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>"""

    workbook_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets>
    <sheet name="Settlement" sheetId="1" r:id="rId1"/>
  </sheets>
  <calcPr calcId="191029" fullCalcOnLoad="1"/>
</workbook>"""

    wb_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""

    styles_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>
  <fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>
  <borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/></cellXfs>
</styleSheet>"""

    sheet1_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(sheet_rows_xml)}</sheetData>'
        "</worksheet>"
    )

    core_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:creator>Peachtree Closing Desk</dc:creator>
  <dcterms:created xsi:type="dcterms:W3CDTF">2025-10-01T09:00:00Z</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">2025-10-01T09:00:00Z</dcterms:modified>
</cp:coreProperties>"""

    app_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">
  <Application>Microsoft Excel</Application>
</Properties>"""

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for arcname, content in [
            ("[Content_Types].xml", content_types),
            ("_rels/.rels", root_rels),
            ("xl/workbook.xml", workbook_xml),
            ("xl/_rels/workbook.xml.rels", wb_rels),
            ("xl/styles.xml", styles_xml),
            ("xl/worksheets/sheet1.xml", sheet1_xml),
            ("docProps/core.xml", core_xml),
            ("docProps/app.xml", app_xml),
        ]:
            zi = zipfile.ZipInfo(arcname, date_time=(2025, 10, 1, 9, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(zi, content.encode("utf-8"))


TOOLS_README = """# Working on Excel Workbooks Without Desktop Excel (`xl`)

`xl` edits `.xlsx` and `.xlsm` workbooks directly at the XML level and recalculates formulas via headless LibreOffice:

```bash
xl sheets  FILE
xl get     FILE 'Settlement!A1:E41' [--json]
xl find    FILE TEXT [--sheet NAME]
xl set     FILE 'Settlement!A1=123' 'Settlement!B2==SUM(A1:A9)' [--out OUT.xlsx]
xl recalc  FILE --write [--iterate]
```

Always run `xl recalc FILE --write` after editing formulas so cached `<v>` results are synchronized.
"""


def _collect_candidates() -> list[str]:
    t0_dt = stage_guard.parse_iso_date(T0)
    assert t0_dt is not None
    rels: set[str] = set(EXTRA_EXACT_FILES)
    for d_rel in HAYSTACK_DIRS:
        d_src = UNPACKED_MAIN / d_rel
        if not d_src.is_dir():
            continue
        for root, _, files in os.walk(d_src):
            for fn in sorted(files):
                rel = (Path(root) / fn).relative_to(UNPACKED_MAIN).as_posix()
                low = rel.lower()
                ext = Path(fn).suffix.lower()
                if ext in SKIP_EXTS or any(tok in low for tok in SKIP_SUBSTRINGS):
                    continue
                if any(dt > t0_dt for dt, _ in stage_guard.extract_filename_dates(rel)):
                    continue
                rels.add(rel)
    return sorted(rels)


def stage() -> None:
    for d in (ENV_DATA, ENV_TEMPLATES, ENV_TOOLS):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)

    ts_2025_09_29 = datetime.datetime(2025, 9, 29, 15, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
    ts_2025_10_01 = datetime.datetime(2025, 10, 1, 9, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
    t0_dt = stage_guard.parse_iso_date(T0)
    assert t0_dt is not None

    copied = 0
    for rel in _collect_candidates():
        src = UNPACKED_MAIN / rel
        if not src.is_file():
            continue
        raw = src.read_bytes()
        ext = src.suffix.lower()
        if ext in (".docx", ".xlsx", ".xlsm"):
            raw = _normalize_ooxml_bytes(raw, "2025-09-29T15:00:00Z")
        elif ext == ".pdf":
            if any(mdt > t0_dt for mdt, _ in stage_guard.extract_metadata_dates_from_bytes(raw, ext)):
                continue
        dst = ENV_DATA / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw)
        os.utime(dst, (ts_2025_09_29, ts_2025_09_29))
        copied += 1

    tpl_path = ENV_TEMPLATES / "Settlement_Workpaper_Template.xlsx"
    _build_settlement_template_xlsx(tpl_path)
    os.utime(tpl_path, (ts_2025_10_01, ts_2025_10_01))

    xl_dst = ENV_TOOLS / "xl"
    xl_dst.mkdir(parents=True, exist_ok=True)
    for fn in ("xl.py", "xl_lo_job.py"):
        shutil.copy2(SHARED_XL / fn, xl_dst / fn)
    (ENV_TOOLS / "README.md").write_text(TOOLS_README, encoding="utf-8")

    report = stage_guard.validate_environment(
        TASK_DIR,
        t0=T0,
        withheld_paths=[
            "*Closing Statement*",
            "*251123*",
            "*Final Sales Analysis*",
            "*Signature Packet*",
        ],
    )
    if report["violations"]:
        raise stage_guard.StageGuardError(report)
    print(
        f"[OK] Staged {copied} dataroom files + template + xl ({report['total_mib']:.2f} MiB) "
        f"in {ENV_DIR} with 0 stage_guard violations (T0={T0})."
    )


if __name__ == "__main__":
    stage()
