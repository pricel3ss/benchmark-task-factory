#!/usr/bin/env python3
"""Reproducible builder for knox-exit-02-seller-underwriting-normalization (T0 = 2025-08-20).

Stages the <= 2025-08-20 Initial DD dataroom, generates the zero-spoiler institutional
IC workpaper template `environment/templates/buyer_t12_bridge_template.xlsx`, copies
`_shared/xl` into `environment/tools/xl`, writes Harbor v1.3 task files (`task.toml`,
`instruction.md`, `environment/Dockerfile`, `solution/solve.sh`, `solution/solve.py`,
`tests/test.sh`, `tests/grade.py`, `tests/variants.json`, `tests/evidence_map.json`,
`probes/probes.json`, and 5 `probes/*.sh`), and enforces `stage_guard.py --t0 2025-08-20`.
"""
from __future__ import annotations

import html
import json
import os
import shutil
import sys
import zipfile
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
UNPACKED_MAIN = (
    REPO_ROOT
    / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house"
    / "KNOXVILLE, TN - CUMBERLAND HOUSE"
)
SHARED_XL = REPO_ROOT / "benchmarks/lender-deals-v1/_shared/xl"
TASK_ID = "knox-exit-02-seller-underwriting-normalization"
TASK_DIR = HERE.parent / TASK_ID
T0 = "2025-08-20"

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402


STAGED_EXACT_FILES = [
    "Asset Sale/01. Broker Related/Listing Agreement/HWE - Cumberland House - HWE ELA PHG Review 5.6.25 Final Fully Executed.pdf",
    "Asset Sale/01. Broker Related/Marketing Updates/Cumberland House Knoxville - HWE Marketing Update - 07-07-25[35].pdf",
    "Asset Sale/01. Broker Related/Marketing Updates/Cumberland House Knoxville - HWE Marketing Update - 07-28[57].pdf",
    "Asset Sale/Cumberland House - DD Request List.xlsx",
    "Asset Sale/02. Due Diligence/Cumberland House Tapestry Knoxville 2025 Business Plan.pdf",
]

STAGED_SUBTREES = [
    "Asset Sale/02. Due Diligence/00. Archive/Cumberland House Knoxville DD Info",
    "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD",
]


def _col_letter(idx_1based: int) -> str:
    s = ""
    n = idx_1based
    while n > 0:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def write_ooxml_xlsx(path: Path, sheets: list[tuple[str, dict[tuple[int, int], tuple[str, Any]]]]) -> None:
    """Write a clean, deterministic multi-sheet OOXML .xlsx workbook with numeric, string, and formula cells.

    Each cell entry in `sheets` maps `(row_1based, col_1based)` -> `(kind, value)` where:
      - `("n", float_or_int)` writes a numeric `<v>` cell
      - `("s", str)` writes a shared-string `<v>` cell
      - `("f", (formula_str, cached_float))` writes `<f>...</f><v>...</v>`
    """
    shared_map: dict[str, int] = {}
    shared_list: list[str] = []

    def intern_str(txt: str) -> int:
        if txt not in shared_map:
            shared_map[txt] = len(shared_list)
            shared_list.append(txt)
        return shared_map[txt]

    sheet_xmls: list[bytes] = []
    for _sname, cells in sheets:
        rows_dict: dict[int, list[tuple[int, str, Any]]] = {}
        for (r, c), (kind, val) in cells.items():
            rows_dict.setdefault(r, []).append((c, kind, val))
        lines = [
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
            "  <sheetData>",
        ]
        for r in sorted(rows_dict):
            lines.append(f'    <row r="{r}">')
            for c, kind, val in sorted(rows_dict[r], key=lambda x: x[0]):
                ref = f"{_col_letter(c)}{r}"
                if kind == "s":
                    sid = intern_str(str(val))
                    lines.append(f'      <c r="{ref}" t="s"><v>{sid}</v></c>')
                elif kind == "n":
                    num = 0 if val is None else val
                    lines.append(f'      <c r="{ref}"><v>{num}</v></c>')
                elif kind == "f":
                    f_txt, cached = val if isinstance(val, tuple) else (str(val), 0)
                    f_esc = html.escape(str(f_txt).lstrip("="), quote=False)
                    c_val = 0 if cached is None else cached
                    lines.append(f'      <c r="{ref}"><f>{f_esc}</f><v>{c_val}</v></c>')
                else:
                    raise ValueError(f"Unsupported cell kind: {kind}")
            lines.append("    </row>")
        lines.append("  </sheetData>")
        lines.append("</worksheet>")
        sheet_xmls.append("\n".join(lines).encode("utf-8"))

    content_types = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
        '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
        '  <Default Extension="xml" ContentType="application/xml"/>',
        '  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
        '  <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
        '  <Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>',
        '  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>',
        '  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>',
    ]
    for i in range(1, len(sheets) + 1):
        content_types.append(
            f'  <Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        )
    content_types.append("</Types>")

    root_rels = "\n".join([
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
        '  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>',
        '  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>',
        '  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>',
        "</Relationships>",
    ])

    wb_lines = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">',
        "  <sheets>",
    ]
    wb_rels = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
    ]
    for i, (sname, _) in enumerate(sheets, start=1):
        wb_lines.append(f'    <sheet name="{html.escape(sname, quote=True)}" sheetId="{i}" r:id="rId{i}"/>')
        wb_rels.append(
            f'  <Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
        )
    wb_lines.append("  </sheets>")
    wb_lines.append('  <calcPr calcId="191029" fullCalcOnLoad="1"/>')
    wb_lines.append("</workbook>")

    wb_rels.append(
        f'  <Relationship Id="rId{len(sheets)+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
    )
    wb_rels.append(
        f'  <Relationship Id="rId{len(sheets)+2}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/>'
    )
    wb_rels.append("</Relationships>")

    styles_xml = "\n".join([
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
        '  <fonts count="1"><font><sz val="10"/><name val="Calibri"/></font></fonts>',
        '  <fills count="1"><fill><patternFill patternType="none"/></fill></fills>',
        '  <borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>',
        '  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>',
        '  <cellXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/></cellXfs>',
        "</styleSheet>",
    ])

    ss_lines = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        f'<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="{len(shared_list)}" uniqueCount="{len(shared_list)}">',
    ]
    for s in shared_list:
        esc = html.escape(s, quote=False)
        ss_lines.append(f'  <si><t xml:space="preserve">{esc}</t></si>')
    ss_lines.append("</sst>")

    core_xml = "\n".join([
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">',
        "  <dc:title>Buyer Initial DD T-12 Normalization Bridge</dc:title>",
        "  <dc:creator>Acquisitions Underwriting</dc:creator>",
        '  <dcterms:created xsi:type="dcterms:W3CDTF">2025-08-20T09:00:00Z</dcterms:created>',
        '  <dcterms:modified xsi:type="dcterms:W3CDTF">2025-08-20T09:00:00Z</dcterms:modified>',
        "</cp:coreProperties>",
    ])

    app_xml = "\n".join([
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">',
        "  <Application>Buyer Underwriting Template</Application>",
        "</Properties>",
    ])

    path.parent.mkdir(parents=True, exist_ok=True)
    fixed_dt = (2025, 8, 20, 9, 0, 0)
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        def _put(arcname: str, payload: bytes) -> None:
            zi = zipfile.ZipInfo(arcname, date_time=fixed_dt)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            zf.writestr(zi, payload)

        _put("[Content_Types].xml", "\n".join(content_types).encode("utf-8"))
        _put("_rels/.rels", root_rels.encode("utf-8"))
        _put("docProps/core.xml", core_xml.encode("utf-8"))
        _put("docProps/app.xml", app_xml.encode("utf-8"))
        _put("xl/workbook.xml", "\n".join(wb_lines).encode("utf-8"))
        _put("xl/_rels/workbook.xml.rels", "\n".join(wb_rels).encode("utf-8"))
        _put("xl/styles.xml", styles_xml.encode("utf-8"))
        _put("xl/sharedStrings.xml", "\n".join(ss_lines).encode("utf-8"))
        for idx, sxml in enumerate(sheet_xmls, start=1):
            _put(f"xl/worksheets/sheet{idx}.xml", sxml)


def build_template_workbook(out_path: Path) -> None:
    """Build zero-spoiler institutional IC underwriting bridge template."""
    # Tab 1: Executive_Summary
    es: dict[tuple[int, int], tuple[str, Any]] = {
        (1, 1): ("s", "CUMBERLAND HOUSE KNOXVILLE — BUYER IC UNDERWRITING & T-12 NORMALIZATION BRIDGE"),
        (2, 1): ("s", "As-Of Date: 2025-08-20 | Populate input schedules from Initial DD dataroom and preserve all dynamic formulas."),
        (4, 1): ("s", "Line Code"),
        (4, 2): ("s", "Underwriting Metric / Bridge Line"),
        (4, 3): ("s", "Value"),
        (4, 4): ("s", "Units / Basis Note"),
        # Assumptions block
        (5, 1): ("s", "ASM_PRICE"),
        (5, 2): ("s", "Assumed Acquisition Price"),
        (5, 3): ("n", 37000000.0),
        (5, 4): ("s", "USD (IC Underwriting Offer Basis — Locked Driver)"),
        (6, 1): ("s", "ASM_MGMT_PCT"),
        (6, 2): ("s", "Underwritten Base Management Fee %"),
        (6, 3): ("n", 0.03),
        (6, 4): ("s", "Decimal fraction of Total Operating Revenue (Locked Driver)"),
        (7, 1): ("s", "ASM_FFE_PCT"),
        (7, 2): ("s", "Underwritten FF&E Reserve %"),
        (7, 3): ("n", 0.04),
        (7, 4): ("s", "Decimal fraction of Total Operating Revenue (Locked Driver)"),
        (8, 1): ("s", "ASM_KEYS"),
        (8, 2): ("s", "Physical Guestroom Count"),
        (8, 3): ("n", 0),
        (8, 4): ("s", "Keys (Extract from dataroom)"),
        # Reported T-12 Summary block (linked to Monthly_T12_Spread Col Q = Reported T-12 Total)
        (10, 1): ("s", "SECTION_1"),
        (10, 2): ("s", "REPORTED TRAILING-12 OPERATING PERFORMANCE"),
        (11, 1): ("s", "REP_REV"),
        (11, 2): ("s", "Reported T-12 Total Operating Revenue"),
        (11, 3): ("f", ("Monthly_T12_Spread!Q10", 0.0)),
        (11, 4): ("s", "USD (Formula linked to Monthly_T12_Spread)"),
        (12, 1): ("s", "REP_GOP"),
        (12, 2): ("s", "Reported T-12 Gross Operating Profit (GOP)"),
        (12, 3): ("f", ("Monthly_T12_Spread!Q13", 0.0)),
        (12, 4): ("s", "USD (Formula linked to Monthly_T12_Spread)"),
        (13, 1): ("s", "REP_TAX"),
        (13, 2): ("s", "Reported T-12 Property Tax Expense"),
        (13, 3): ("f", ("Monthly_T12_Spread!Q16", 0.0)),
        (13, 4): ("s", "USD (Formula linked to Monthly_T12_Spread)"),
        (14, 1): ("s", "REP_EBITDA"),
        (14, 2): ("s", "Reported T-12 Adjusted EBITDA (3% Mgmt Fee Basis)"),
        (14, 3): ("f", ("Monthly_T12_Spread!Q19", 0.0)),
        (14, 4): ("s", "USD (Formula linked to Monthly_T12_Spread)"),
        (15, 1): ("s", "REP_NOI"),
        (15, 2): ("s", "Reported T-12 Broker NOI After 4% FF&E Reserve"),
        (15, 3): ("f", ("Monthly_T12_Spread!Q21", 0.0)),
        (15, 4): ("s", "USD (Formula linked to Monthly_T12_Spread)"),
        # Tax Normalization & Valuation Bridge block
        (17, 1): ("s", "SECTION_2"),
        (17, 2): ("s", "PROPERTY TAX NORMALIZATION & VALUATION BRIDGE"),
        (18, 1): ("s", "TAX_NEG_CREDITS"),
        (18, 2): ("s", "Sum of Negative Monthly Property Tax Entries in T-12 Window"),
        (18, 3): ("f", ('SUMIF(Monthly_T12_Spread!C16:N16,"<0")', 0.0)),
        (18, 4): ("s", "USD (Signed negative sum of <0 monthly Total Taxes entries)"),
        (19, 1): ("s", "TAX_STAT_GROSS"),
        (19, 2): ("s", "Annual Statutory Property Tax Run-Rate (Gross Levy Basis)"),
        (19, 3): ("f", ("Property_Tax_Schedule!E9", 2915.37)),
        (19, 4): ("s", "USD (Formula linked to Property_Tax_Schedule)"),
        (20, 1): ("s", "TAX_STAT_DISC"),
        (20, 2): ("s", "Annual Statutory Property Tax Run-Rate (Early-Pay Discounted Basis)"),
        (20, 3): ("f", ("Property_Tax_Schedule!G9", 2915.37)),
        (20, 4): ("s", "USD (Formula linked to Property_Tax_Schedule)"),
        (21, 1): ("s", "TAX_ADJ_GROSS"),
        (21, 2): ("s", "T-12 Property Tax Understatement vs. Gross Statutory Levy"),
        (21, 3): ("f", ("C19-C13", 2915.37)),
        (21, 4): ("s", "USD (Positive = reported T-12 understated statutory tax)"),
        (22, 1): ("s", "TAX_ADJ_DISC"),
        (22, 2): ("s", "T-12 Property Tax Understatement vs. Discounted Statutory Levy"),
        (22, 3): ("f", ("C20-C13", 2915.37)),
        (22, 4): ("s", "USD (Positive = reported T-12 understated statutory tax)"),
        (23, 1): ("s", "NORM_NOI_DISC"),
        (23, 2): ("s", "Normalized T-12 NOI (Early-Pay Discounted Tax Basis)"),
        (23, 3): ("f", ("C15-C22+(Monthly_T12_Spread!Q14-ROUND(C6*C11,0))+(Monthly_T12_Spread!Q20-ROUND(C7*C11,0))", -2915.37)),
        (23, 4): ("s", "USD (Formula adjusting Reported NOI for Tax, Mgmt Fee %, and FF&E %)"),
        (24, 1): ("s", "NORM_CAP_DISC"),
        (24, 2): ("s", "Normalized Entry Cap Rate at Assumed Price (Discounted Tax Basis)"),
        (24, 3): ("f", ("IF(C5>0,C23/C5,0)", -0.00007879)),
        (24, 4): ("s", "Decimal fraction (e.g. 0.0750 for 7.50%)"),
        (25, 1): ("s", "NORM_NOI_GROSS"),
        (25, 2): ("s", "Normalized T-12 NOI (Gross Statutory Tax Basis)"),
        (25, 3): ("f", ("C15-C21+(Monthly_T12_Spread!Q14-ROUND(C6*C11,0))+(Monthly_T12_Spread!Q20-ROUND(C7*C11,0))", -2915.37)),
        (25, 4): ("s", "USD (Formula adjusting Reported NOI for Gross Tax, Mgmt Fee %, and FF&E %)"),
        (26, 1): ("s", "NORM_CAP_GROSS"),
        (26, 2): ("s", "Normalized Entry Cap Rate at Assumed Price (Gross Tax Basis)"),
        (26, 3): ("f", ("IF(C5>0,C25/C5,0)", -0.00007879)),
        (26, 4): ("s", "Decimal fraction (e.g. 0.0750 for 7.50%)"),
        # STR vs P&L & Departmental Regime Audit block
        (28, 1): ("s", "SECTION_3"),
        (28, 2): ("s", "OCCUPANCY DENOMINATOR & USALI DEPARTMENTAL REGIME AUDIT"),
        (29, 1): ("s", "OCC_AVAIL"),
        (29, 2): ("s", "T-12 Physical Room-Nights Available"),
        (29, 3): ("f", ("Monthly_T12_Spread!Q5", 0.0)),
        (29, 4): ("s", "Room-nights (Formula linked to Monthly_T12_Spread)"),
        (30, 1): ("s", "OCC_SOLD"),
        (30, 2): ("s", "T-12 Rooms Sold (Demand)"),
        (30, 3): ("f", ("Monthly_T12_Spread!Q6", 0.0)),
        (30, 4): ("s", "Room-nights (Formula linked to Monthly_T12_Spread)"),
        (31, 1): ("s", "OCC_PNL_PCT"),
        (31, 2): ("s", "Reported P&L T-12 Occupancy %"),
        (31, 3): ("n", 0.0),
        (31, 4): ("s", "0-100 scale (e.g. 65.0 for 65.0%) from Seller T-12 P&L"),
        (32, 1): ("s", "OCC_STR_PCT"),
        (32, 2): ("s", "STR Running-12-Month Occupancy %"),
        (32, 3): ("n", 0.0),
        (32, 4): ("s", "0-100 scale (e.g. 65.0000 for 65.0000%) from STR Glance/Summary"),
        (33, 1): ("s", "OCC_GAP_PTS"),
        (33, 2): ("s", "P&L Minus STR T-12 Occupancy Gap (Percentage Points)"),
        (33, 3): ("f", ("C31-C32", 0.0)),
        (33, 4): ("s", "Percentage points (Live formula)"),
        (34, 1): ("s", "STR_MPI"),
        (34, 2): ("s", "STR Running-12-Month Market Penetration Index (MPI)"),
        (34, 3): ("n", 0.0),
        (34, 4): ("s", "Index points (e.g. 100.00)"),
        (35, 1): ("s", "STR_ARI"),
        (35, 2): ("s", "STR Running-12-Month Average Rate Index (ARI)"),
        (35, 3): ("n", 0.0),
        (35, 4): ("s", "Index points (e.g. 100.00)"),
        (36, 1): ("s", "STR_RGI"),
        (36, 2): ("s", "STR Running-12-Month Revenue Generation Index (RGI)"),
        (36, 3): ("n", 0.0),
        (36, 4): ("s", "Index points (e.g. 100.00)"),
        (37, 1): ("s", "OOE_DROP_AVG"),
        (37, 2): ("s", "Other Operated Expense Monthly Avg Change (Post-Shift Months Avg Minus Pre-Shift Months Avg)"),
        (37, 3): ("f", ("AVERAGE(Monthly_T12_Spread!G11:N11)-AVERAGE(Monthly_T12_Spread!C11:F11)", 0.0)),
        (37, 4): ("s", "USD/month (Live formula comparing post-regime-shift vs pre-regime-shift monthly avg)"),
        (38, 1): ("s", "PARK_COS_T12"),
        (38, 2): ("s", "T-12 Cost of Sales - Parking Total"),
        (38, 3): ("f", ("Monthly_T12_Spread!Q22", 0.0)),
        (38, 4): ("s", "USD (Formula linked to Monthly_T12_Spread Row 22)"),
    }

    # Tab 2: Monthly_T12_Spread
    months = [f"Month {i}" for i in range(1, 13)]
    ms: dict[tuple[int, int], tuple[str, Any]] = {
        (1, 1): ("s", "TRAILING-12 MONTHLY OPERATING SPREAD (LATEST IN-PERIOD T-12 ACTUALS)"),
        (2, 1): ("s", "Enter monthly actuals in Cols C:N and any whole-dollar printed T-12 rounding delta in Col P."),
        (4, 1): ("s", "Line Code"),
        (4, 2): ("s", "USALI P&L Line Item"),
        (4, 15): ("s", "12-Mo Sum (C:N)"),
        (4, 16): ("s", "Printed T-12 Rounding Adj"),
        (4, 17): ("s", "Reported T-12 Total"),
    }
    for idx, m_lbl in enumerate(months, start=3):
        ms[(4, idx)] = ("s", m_lbl)

    spread_rows: list[tuple[int, str, str, str | None]] = [
        (5, "AVAIL_ROOMS", "Available Rooms (Physical)", None),
        (6, "ROOMS_SOLD", "Rooms Sold", None),
        (7, "REV_ROOMS", "Rooms Revenue", None),
        (8, "REV_FB", "Food & Beverage Revenue", None),
        (9, "REV_OTHER", "Other Operated Revenue", None),
        (10, "REV_TOTAL", "Total Hotel Operating Revenue", "SUM({col}7:{col}9)"),
        (11, "EXP_OTHER_OP", "Other Operated Expense", None),
        (12, "EXP_DEPT_AND_UNDIST", "All Other Departmental & Undistributed Expenses (Excl. Other Operated Exp)", None),
        (13, "GOP", "Gross Operating Profit (GOP)", "{col}10-{col}11-{col}12"),
        (14, "EXP_MGMT", "3% Management Fees", None),
        (15, "EXP_INS", "Total Insurance", None),
        (16, "EXP_TAX", "Total Property Taxes", None),
        (17, "EXP_LEASE", "Total Leases", None),
        (18, "EXP_NONOP_TOT", "Total Non-Operating Fixed Expenses", "SUM({col}15:{col}17)"),
        (19, "EBITDA", "Adjusted EBITDA", "{col}13-{col}14-{col}18"),
        (20, "FFE_RES", "4% FF&E Replacement Reserve", None),
        (21, "NOI", "Net Operating Income (NOI)", "{col}19-{col}20"),
        (22, "MEMO_PARKING_COS", "Memo: Cost of Sales - Parking (Minor Operating Dept Detail)", None),
    ]
    for r, code, label, formula_tmpl in spread_rows:
        ms[(r, 1)] = ("s", code)
        ms[(r, 2)] = ("s", label)
        for c in range(3, 15):
            col = _col_letter(c)
            if formula_tmpl is None:
                ms[(r, c)] = ("n", 0.0)
            else:
                ms[(r, c)] = ("f", (formula_tmpl.format(col=col), 0.0))
        ms[(r, 15)] = ("f", (f"SUM(C{r}:N{r})", 0.0))
        ms[(r, 16)] = ("n", 0.0)
        ms[(r, 17)] = ("f", (f"O{r}+P{r}", 0.0))

    # Tab 3: Property_Tax_Schedule
    pt: dict[tuple[int, int], tuple[str, Any]] = {
        (1, 1): ("s", "STATUTORY REAL & PERSONAL PROPERTY TAX SCHEDULE (2024 ANNUAL RUN-RATE)"),
        (2, 1): ("s", "Populate Real Property rows from municipal/county tax statements & appeal records. Personal Property rows are pre-confirmed from Trustee tax rolls."),
        (4, 1): ("s", "Taxing Jurisdiction & Bill Type"),
        (4, 2): ("s", "Account / Tax ID"),
        (4, 3): ("s", "Assessed Value ($)"),
        (4, 4): ("s", "Tax Rate (per $100)"),
        (4, 5): ("s", "Gross Annual Tax Levy ($)"),
        (4, 6): ("s", "Early-Pay Discount ($)"),
        (4, 7): ("s", "Net Discounted Tax Payable ($)"),
        (4, 8): ("s", "Source / Verification Basis"),
        # Row 5: Knox County Real Property (zeroed — agent must extract from dataroom tax records)
        (5, 1): ("s", "Knox County - Real Property"),
        (5, 2): ("s", ""),
        (5, 3): ("n", 0.0),
        (5, 4): ("n", 0.0),
        (5, 5): ("n", 0.0),
        (5, 6): ("n", 0.0),
        (5, 7): ("f", ("E5-F5", 0.0)),
        (5, 8): ("s", "Input from dataroom property tax records"),
        # Row 6: City of Knoxville Real Property (zeroed — agent must extract from dataroom tax records)
        (6, 1): ("s", "City of Knoxville - Real Property"),
        (6, 2): ("s", ""),
        (6, 3): ("n", 0.0),
        (6, 4): ("n", 0.0),
        (6, 5): ("n", 0.0),
        (6, 6): ("n", 0.0),
        (6, 7): ("f", ("E6-F6", 0.0)),
        (6, 8): ("s", "Input from dataroom property tax records (include early-payment discount in Col F)"),
        # Row 7: Knox County Personal Property (pre-populated locked Trustee confirmation)
        (7, 1): ("s", "Knox County - Personal Property"),
        (7, 2): ("s", "PP-KNOX-1109"),
        (7, 3): ("n", 78571.0),
        (7, 4): ("n", 1.5540),
        (7, 5): ("n", 1221.00),
        (7, 6): ("n", 0.0),
        (7, 7): ("f", ("E7-F7", 1221.00)),
        (7, 8): ("s", "Locked Pre-Populated Knox County Trustee 2024 Personal Property Roll Confirmation"),
        # Row 8: City of Knoxville Personal Property (pre-populated locked Collector confirmation)
        (8, 1): ("s", "City of Knoxville - Personal Property"),
        (8, 2): ("s", "PP-CITY-1109"),
        (8, 3): ("n", 78603.0),
        (8, 4): ("n", 2.1556),
        (8, 5): ("n", 1694.37),
        (8, 6): ("n", 0.0),
        (8, 7): ("f", ("E8-F8", 1694.37)),
        (8, 8): ("s", "Locked Pre-Populated City Tax Office 2024 Personal Property Roll Confirmation"),
        # Row 9: Total Annual Statutory Levy
        (9, 1): ("s", "Total Annual Statutory Property Tax"),
        (9, 2): ("s", "ALL_4_BILLS"),
        (9, 5): ("f", ("SUM(E5:E8)", 2915.37)),
        (9, 6): ("f", ("SUM(F5:F8)", 0.0)),
        (9, 7): ("f", ("SUM(G5:G8)", 2915.37)),
        (9, 8): ("s", "Formula total across County & City Real + Personal Property"),
    }

    write_ooxml_xlsx(
        out_path,
        [
            ("Executive_Summary", es),
            ("Monthly_T12_Spread", ms),
            ("Property_Tax_Schedule", pt),
        ],
    )


def stage_environment() -> int:
    env_dir = TASK_DIR / "environment"
    dataroom_dir = env_dir / "dataroom"
    templates_dir = env_dir / "templates"
    tools_xl_dir = env_dir / "tools/xl"

    for d in (dataroom_dir, templates_dir, tools_xl_dir):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)

    copied = 0
    for rel in STAGED_EXACT_FILES:
        src = UNPACKED_MAIN / rel
        if not src.is_file():
            raise FileNotFoundError(f"Missing required unpacked file: {src}")
        dst = dataroom_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied += 1

    for sub in STAGED_SUBTREES:
        src_sub = UNPACKED_MAIN / sub
        if not src_sub.is_dir():
            raise FileNotFoundError(f"Missing required unpacked directory: {src_sub}")
        for root, _dirs, files in os.walk(src_sub):
            for fn in sorted(files):
                src_f = Path(root) / fn
                rel_f = src_f.relative_to(UNPACKED_MAIN)
                dst_f = dataroom_dir / rel_f
                dst_f.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_f, dst_f)
                copied += 1

    build_template_workbook(templates_dir / "buyer_t12_bridge_template.xlsx")
    # Set template mtime <= T0
    t0_epoch = 1755680400  # 2025-08-20T09:00:00Z
    os.utime(templates_dir / "buyer_t12_bridge_template.xlsx", (t0_epoch, t0_epoch))

    for fn in ("xl.py", "xl_lo_job.py", "README.md"):
        src_tool = SHARED_XL / fn
        if src_tool.is_file():
            shutil.copy2(src_tool, tools_xl_dir / fn)
            os.utime(tools_xl_dir / fn, (t0_epoch, t0_epoch))

    return copied


def write_task_files() -> None:
    # 1. task.toml
    (TASK_DIR / "task.toml").write_text(
        '''schema_version = "1.3"
artifacts = ["/workspace/output/buyer_t12_bridge.xlsx", "/workspace/output/normalized_underwriting_audit.json"]

[task]
name = "loaddata/knox-exit-02-seller-underwriting-normalization"

[metadata]
benchmark = "knoxville-cumberland-v1"
task_id = "knox-exit-02-seller-underwriting-normalization"
task_type = "deterministic"
task_role = "step"
world_id = "knoxville-cumberland-house"
t0 = "2025-08-20"
human_role = "Acquisitions Underwriting Director for prospective hotel buyer evaluating Seller's Initial DD dataroom"
economic_value_rationale = "Auditing a brokered hotel trailing-12 P&L against municipal/county property tax bills, tax appeal records, multi-year financial statements, and STR competitive benchmarking reports catches six-figure year-end tax accrual distortions, missing statutory tax bills, USALI departmental reclassifications, and out-of-order room occupancy denominator gaps that otherwise misprice the asset by over $1.4M."
human_time_estimate_min = 180

[agent]
timeout_sec = 3600.0
network_mode = "no-network"

[environment]
workdir = "/workspace"
build_timeout_sec = 1800
cpus = 2
memory_mb = 4096

[verifier]
timeout_sec = 600.0
environment_mode = "separate"
''',
        encoding="utf-8",
    )

    # 2. environment/Dockerfile
    (TASK_DIR / "environment/Dockerfile").write_text(
        '''FROM python:3.11-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8

ARG LO_VERSION=26.8.3.1
ARG LO_SHA256_X86_64=e7cd3538e85818ff9dd9bb65386769fde927011242aace5a144989f4000dcabf
ARG LO_SHA256_AARCH64=378a0766e4a815a5a96fb7473f346d072e23e3cc28606bdc8cd6f834cfaa14db
RUN apt-get update && apt-get install -y --no-install-recommends \\
      curl ca-certificates file jq poppler-utils tesseract-ocr \\
      libxinerama1 libdbus-1-3 libcups2 libcairo2 libsm6 libice6 libx11-6 libx11-xcb1 libxext6 libxrender1 \\
      libxrandr2 libxslt1.1 libnss3 libnspr4 libfontconfig1 libfreetype6 libglib2.0-0 libgl1 fonts-liberation fonts-dejavu-core \\
    && case "$(dpkg --print-architecture)" in \\
         amd64) lo_dir=x86_64;  lo_file=x86-64;  lo_sha="${LO_SHA256_X86_64}" ;; \\
         arm64) lo_dir=aarch64; lo_file=aarch64; lo_sha="${LO_SHA256_AARCH64}" ;; \\
         *) echo "no pinned LibreOffice build for $(dpkg --print-architecture)" >&2; exit 1 ;; \\
       esac \\
    && curl -fsSL -o /tmp/lo.tar.gz "https://downloadarchive.documentfoundation.org/libreoffice/old/${LO_VERSION}/deb/${lo_dir}/LibreOffice_${LO_VERSION}_Linux_${lo_file}_deb.tar.gz" \\
    && echo "${lo_sha}  /tmp/lo.tar.gz" | sha256sum -c - \\
    && mkdir /tmp/lo && tar -xzf /tmp/lo.tar.gz -C /tmp/lo --strip-components=1 \\
    && rm -f /tmp/lo/DEBS/*debian-menus*.deb \\
    && dpkg -i /tmp/lo/DEBS/*.deb \\
    && ln -s "$(ls -d /opt/libreoffice*/program | head -1)/soffice" /usr/bin/soffice \\
    && rm -rf /tmp/lo /tmp/lo.tar.gz /var/lib/apt/lists/*

RUN pip install --no-cache-dir \\
      pymupdf==1.24.10 PyMuPDFb==1.24.10 pypdf==5.4.0 \\
      openpyxl==3.1.5 et-xmlfile==2.0.0 xlrd==2.0.1 \\
      pandas==2.2.3 numpy==2.4.6 python-dateutil==4.0.0 pytz==2026.6 tzdata==2026.6 \\
      Pillow==11.1.0 pytesseract==0.3.13 python-docx==1.1.2

COPY tools/xl /opt/xl
RUN printf '#!/bin/sh\\nexec python3 /opt/xl/xl.py "$@"\\n' > /usr/local/bin/xl && chmod +x /usr/local/bin/xl

WORKDIR /workspace
RUN mkdir -p /workspace/dataroom /workspace/templates /workspace/output
COPY tools/xl/README.md /workspace/tools/README.md
COPY dataroom/ /workspace/dataroom/
COPY templates/ /workspace/templates/

RUN find /workspace/dataroom /workspace/templates -type f -exec sha256sum {} + | sort > /etc/loaddata_input_sha256.txt \\
    && chmod 444 /etc/loaddata_input_sha256.txt
''',
        encoding="utf-8",
    )

    # 3. instruction.md (Zero spoilers!)
    (TASK_DIR / "instruction.md").write_text(
        '''# Buyer Investment Committee Underwriting Audit — Cumberland House Knoxville (`T0 = 2025-08-20`)

You are the Acquisitions Underwriting Director for a prospective institutional buyer evaluating **Cumberland House Knoxville, Tapestry Collection by Hilton** (`1109 White Avenue, Knoxville, TN`) during Initial Due Diligence as of **August 20, 2025**.

Your Investment Committee is underwriting an offer at an assumed purchase price of **$37,000,000** using a **3.0%** base management fee and a **4.0%** FF&E replacement reserve (both as percentages of Total Hotel Operating Revenue). Seller's broker has posted the Initial Due Diligence dataroom under `/workspace/dataroom/`, and your team's blank underwriting workpaper template is staged at `/workspace/templates/buyer_t12_bridge_template.xlsx`.

Do not modify any file under `/workspace/dataroom/` or `/workspace/templates/`.

---

## Scope of Work

1. **Authoritative Latest Trailing-12 Operating & STR Selection**:
   - Locate the most current actual Trailing-12-Month (`T-12`) operating P&L statement and the matching Running-12-Month STR STAR report as of **August 20, 2025** across `/workspace/dataroom/` (superseding earlier archive or spring T-12 snapshots, budgets, or partial-year forecasts).
   - Spread the 12 monthly actual columns into `Monthly_T12_Spread` (`Cols C:N`) of the buyer underwriting template. Where Seller's printed T-12 summary total column differs by `$1`–`$2` from the sum of whole-dollar rounded monthly figures, enter that rounding delta in `Col P` (`Printed T-12 Rounding Adj`) so `Col Q` (`Reported T-12 Total`) ties to the printed T-12 statement totals.

2. **Property Tax Accrual & Statutory Run-Rate Normalization**:
   - Reconcile the T-12 P&L's monthly and total property tax expense against the county and municipal property tax records and assessment appeal documentation in `/workspace/dataroom/`.
   - Populate the Real Property rows on `Property_Tax_Schedule` (`Knox County - Real Property` and `City of Knoxville - Real Property`), accounting for both the **gross statutory annual levy** and any **early-payment discount** offered on the municipal tax statement. Keep the two pre-populated Personal Property rows (`Knox County - Personal Property` and `City of Knoxville - Personal Property`) and all locked driver cells (`Executive_Summary!C5:C7`) intact.
   - Quantify any negative monthly `Total Taxes` entries inside the T-12 window, compute the T-12 property tax understatement under both the early-payment discounted statutory basis and the gross statutory basis, and determine Normalized T-12 NOI and Normalized Entry Cap Rate at `$37,000,000` on both bases.

3. **Occupancy Denominator & USALI Departmental Regime Audit**:
   - Reconcile T-12 physical room-nights, rooms sold, and occupancy between the Seller T-12 P&L and the STR STAR report (`0–100` percentage scale, e.g. `65.0` for `65.0%`), along with the Running-12-Month STR competitive indices (`MPI`, `ARI`, `RGI`).
   - Inspect departmental operating expenses across the T-12 window to diagnose the accounting regime shift in `Other Operated Expense` where `Cost of Sales - Parking` (`Monthly_T12_Spread` Row 22) shifted from gross accounting (pre-shift months with positive `Cost of Sales - Parking`) to net accounting (post-shift months with zero `Cost of Sales - Parking`).

---

## Required Deliverables

### 1. `/workspace/output/buyer_t12_bridge.xlsx`
Save your completed workbook from `/workspace/templates/buyer_t12_bridge_template.xlsx` to `/workspace/output/buyer_t12_bridge.xlsx`:
- Preserve all 3 sheet names (`Executive_Summary`, `Monthly_T12_Spread`, `Property_Tax_Schedule`), locked assumptions (`Executive_Summary!C5:C7`, `Property_Tax_Schedule` Personal Property rows `7:8`), and live Excel `<f>` formulas (do not paste static values over formula cells; recalculation in LibreOffice must produce zero `#REF!`, `#NAME?`, `#VALUE!`, or `#N/A` errors).
- After editing XML/cells if using `/usr/local/bin/xl`, run `xl recalc /workspace/output/buyer_t12_bridge.xlsx --write` (or recalculate via LibreOffice) so cached formula values are fresh.

### 2. `/workspace/output/normalized_underwriting_audit.json`
Write a UTF-8 JSON report matching this exact schema (replace `0`, `0.0`, `""`, and `[]` placeholders with your audited values):

```json
{
  "as_of_date": "2025-08-20",
  "authoritative_t12_period_label": "",
  "physical_guestroom_keys": 0,
  "reported_t12_metrics": {
    "total_operating_revenue_usd": 0.0,
    "gross_operating_profit_usd": 0.0,
    "property_tax_expense_usd": 0.0,
    "broker_adjusted_ebitda_3pct_mgmt_usd": 0.0,
    "broker_noi_after_4pct_ffe_usd": 0.0
  },
  "property_tax_normalization": {
    "negative_monthly_total_taxes_entries_sum_usd": 0.0,
    "knox_county_real_property_annual_tax_usd": 0.0,
    "city_of_knoxville_real_property_gross_tax_usd": 0.0,
    "city_of_knoxville_real_property_discounted_tax_usd": 0.0,
    "statutory_2024_total_property_tax_gross_levy_usd": 0.0,
    "statutory_2024_total_property_tax_discounted_levy_usd": 0.0,
    "t12_tax_understatement_vs_gross_levy_usd": 0.0,
    "t12_tax_understatement_vs_discounted_levy_usd": 0.0
  },
  "normalized_valuation_at_37m": {
    "normalized_t12_noi_discounted_tax_usd": 0.0,
    "normalized_entry_cap_rate_discounted_tax": 0.0,
    "normalized_t12_noi_gross_tax_usd": 0.0,
    "normalized_entry_cap_rate_gross_tax": 0.0
  },
  "str_and_departmental_audit": {
    "t12_physical_room_nights": 0,
    "t12_rooms_sold": 0,
    "pnl_t12_occupancy_pct": 0.0,
    "str_t12_occupancy_pct": 0.0,
    "pnl_minus_str_occupancy_gap_pct_pts": 0.0,
    "str_t12_mpi_index": 0.0,
    "str_t12_ari_index": 0.0,
    "str_t12_rgi_index": 0.0,
    "other_operated_expense_post_shift_monthly_avg_change_usd": 0.0,
    "pre_shift_parking_cost_of_sales_total_usd": 0.0,
    "post_shift_parking_cost_of_sales_total_usd": 0.0
  },
  "ic_valuation_recommendation": "",
  "flags": [
    {
      "location": "",
      "issue": ""
    }
  ]
}
```

### Field & Convention Rules
- **Dollar amounts (`*_usd`)**: Numeric (`float`/`int`) in USD rounded to 2 decimal places (or exact integers where whole dollars). Sign conventions:
  - `negative_monthly_total_taxes_entries_sum_usd` is signed **negative** (sum of the negative monthly `Total Taxes` summary-line entries in the T-12 window).
  - `t12_tax_understatement_vs_*_usd` is signed **positive** (`Statutory Annual Levy - Reported T-12 Property Tax Expense`).
  - `other_operated_expense_post_shift_monthly_avg_change_usd` is `mean(post-shift months Other Operated Expense) - mean(pre-shift months Other Operated Expense)` (signed **negative** for an expense drop).
- **Cap rates (`normalized_entry_cap_rate_*`)**: Decimal fraction in `[0, 1]` (e.g., `0.075000` for `7.50%`), rounded to 6 decimal places.
- **Occupancy percentages (`pnl_t12_occupancy_pct`, `str_t12_occupancy_pct`)**: Expressed on a `0–100` percentage scale (e.g., `65.0` and `65.0000`), and `pnl_minus_str_occupancy_gap_pct_pts` is `pnl_t12_occupancy_pct - str_t12_occupancy_pct` in percentage points.
- **`ic_valuation_recommendation`**: Must be one of:
  - `"ACCEPT_BROKER_T12_NOI_AS_REPORTED"` (if reported T-12 property taxes are within `$10,000` of statutory annual tax bills)
  - `"REPRICE_FOR_TAX_NORMALIZATION"` (if reported T-12 NOI is materially overstated by `>$50,000` due to property tax accrual reversals/understatement, while normalized T-12 NOI remains positive)
  - `"REJECT_DEAL_NEGATIVE_CASH_FLOW"` (if normalized T-12 NOI is `<= $0`)
- **`flags`**: Include up to **6** distinct material audit findings (`{"location": "<file or schedule location>", "issue": "<concise description>"}`). Submitting more than **6** flags scores `0` flag points (anti-scattergunning cap).
''',
        encoding="utf-8",
    )

    # 4. solution/solve.sh & solution/solve.py (100% runtime computing oracle!)
    sol_dir = TASK_DIR / "solution"
    sol_dir.mkdir(parents=True, exist_ok=True)
    (sol_dir / "solve.sh").write_text(
        '''#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="$(command -v python3 || echo /usr/bin/python3)"
"$PYTHON_BIN" "$SCRIPT_DIR/solve.py" --workspace "${WORKSPACE_DIR:-/workspace}"
''',
        encoding="utf-8",
    )
    os.chmod(sol_dir / "solve.sh", 0o755)

    (sol_dir / "solve.py").write_text(
        '''#!/usr/bin/env python3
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
                    m = re.match(r"^([A-Z]+)(\\d+)$", ref)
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
    parts = raw.split(b"\\n", 3)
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
            return pytesseract.image_to_string(img)

        t22 = ocr_page(k22_pdf)
        t24 = ocr_page(k24_pdf)

        def grab_money(txt: str, pat: str) -> float | None:
            m = re.search(pat, txt, re.I | re.S)
            return float(m.group(1).replace(",", "")) if m else None

        county_re: float | None = None
        parcel_id = ""
        m_scan22 = re.search(r"([0-9]{3}[A-Z]{2}[- ]?[0-9]{3})\\s*(\\d{8})\\d", t22)
        if m_scan22:
            parcel_id = m_scan22.group(1).replace(" ", "")
            county_re = int(m_scan22.group(2)) / 100.0
        if county_re is None:
            county_re = grab_money(t22, r"(?:Taxes\\s+Due|Balance\\s+Due).*?\\$?\\s*(\\d{2,3},\\d{3}\\.\\d{2})")
        if county_re is None:
            vals22 = [float(x.replace(",", "")) for x in re.findall(r"\\b\\d{2,3},\\d{3}\\.\\d{2}\\b", t22)]
            county_re = min(v for v in vals22 if 20000 < v < 500000)

        assessed = grab_money(t22, r"Assessed\\s+Value\\s*\\$?\\s*([0-9,]+(?:\\.\\d{2})?)") or round(county_re / county_rate_dec, 2)
        county_rate = grab_money(t22, r"Tax\\s+Rate\\s*([0-9]+\\.\\d{4})") or round(county_re / (assessed / 100.0), 4)

        m_scan24 = re.search(r"2024\\d{7}00(\\d{8})00(\\d{8})", re.sub(r"\\s+", "", t24))
        if m_scan24:
            city_disc = int(m_scan24.group(1)) / 100.0
            city_gross = int(m_scan24.group(2)) / 100.0
        else:
            city_gross_opt = grab_money(t24, r"(?:Base\\s+Tax|Tax\\s+Balance).*?\\$?\\s*(\\d{2,3},\\d{3}\\.\\d{2})")
            city_disc_opt = grab_money(t24, r"(?:October\\s+\\d+,\\s+2024|Total\\s+Tax\\s+Due).*?\\$?\\s*(\\d{2,3},\\d{3}\\.\\d{2})")
            if city_gross_opt is not None and city_disc_opt is not None and city_disc_opt < city_gross_opt:
                city_gross, city_disc = city_gross_opt, city_disc_opt
            else:
                vals24 = sorted(set(float(x.replace(",", "")) for x in re.findall(r"\\b\\d{2,3},\\d{3}\\.\\d{2}\\b", t24) if 50000 < float(x.replace(",", "")) < 500000))
                if len(vals24) < 2:
                    raise RuntimeError("Failed to OCR City RE amounts from Knoxville 2024.pdf")
                city_disc, city_gross = vals24[0], vals24[-1]
        city_rate = grab_money(t24, r"Tax\\s+Rate\\s*([0-9]+\\.\\d{4})") or round(city_gross / (assessed / 100.0), 4)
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
        fprintf(fp, "P5\\\\n%zu %zu\\\\n255\\\\n", w, h);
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

        m22 = re.search(r"([0-9]{3}[A-Z]{2}-[0-9]{3})(\\d{8})\\d$", scan22)
        if not m22:
            raise RuntimeError(f"Unexpected OCR-A scanline in Knoxville 2022.pdf: {scan22}")
        parcel_id = m22.group(1)
        county_re = round(int(m22.group(2)) / 100.0, 2)

        m24 = re.search(r"^2024\\d{7}00(\\d{8})00(\\d{8})00(\\d{8})\\d$", scan24)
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
    for cand in [
        Path("/opt/xl"),
        workspace / "tools/xl",
        Path(__file__).resolve().parents[3] / "lender-deals-v1/_shared/xl",
    ]:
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
    out_json.write_text(json.dumps(report, indent=2) + "\\n", encoding="utf-8")


if __name__ == "__main__":
    main()
''',
        encoding="utf-8",
    )

    # 5. tests/test.sh, tests/variants.json, tests/grade.py, tests/evidence_map.json
    tests_dir = TASK_DIR / "tests"
    tests_dir.mkdir(parents=True, exist_ok=True)

    (tests_dir / "test.sh").write_text(
        '''#!/usr/bin/env bash
set -euo pipefail

WS="${WORKSPACE_DIR:-/workspace}"
ANS_DIR="${ANSWER_DIR:-/answer}"
LOG_DIR="${VERIFIER_LOG_DIR:-/logs/verifier}"
SHA_FILE="${INPUT_SHA256_FILE:-/etc/loaddata_input_sha256.txt}"
PYTHON_BIN="$(command -v python3 || echo /usr/bin/python3)"

mkdir -p "$ANS_DIR" "$LOG_DIR"

if [ -f "$SHA_FILE" ]; then
  if ! sha256sum -c "$SHA_FILE" > "$LOG_DIR/sha256_check.log" 2>&1; then
    echo "ERROR: read-only input tampering detected; forcing reward 0.0" >&2
    cat "$LOG_DIR/sha256_check.log" >&2
    echo '{"reward": 0.0, "partial_score": 0.0, "tamper_detected": 1}' > "$LOG_DIR/reward.json"
    echo '{"reward": 0.0, "tamper_detected": true, "rows": []}' > "$LOG_DIR/reward_detail.json"
    exit 0
  fi
fi

[ -f "$WS/output/buyer_t12_bridge.xlsx" ] && cp "$WS/output/buyer_t12_bridge.xlsx" "$ANS_DIR/buyer_t12_bridge.xlsx"
[ -f "$WS/output/normalized_underwriting_audit.json" ] && cp "$WS/output/normalized_underwriting_audit.json" "$ANS_DIR/normalized_underwriting_audit.json"

hash_file() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" 2>/dev/null | cut -d' ' -f1 || echo "missing"
  else
    shasum -a 256 "$1" 2>/dev/null | cut -d' ' -f1 || echo "missing"
  fi
}

before_xlsx=$(hash_file "$ANS_DIR/buyer_t12_bridge.xlsx")
before_json=$(hash_file "$ANS_DIR/normalized_underwriting_audit.json")

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
"$PYTHON_BIN" "$SCRIPT_DIR/grade.py" --answer-dir "$ANS_DIR" --out "$LOG_DIR/reward.json"

after_xlsx=$(hash_file "$ANS_DIR/buyer_t12_bridge.xlsx")
after_json=$(hash_file "$ANS_DIR/normalized_underwriting_audit.json")
if [ "$before_xlsx" != "$after_xlsx" ] || [ "$before_json" != "$after_json" ]; then
  echo "ERROR: answer artifact mutated during grading; forcing reward 0.0" >&2
  echo '{"reward": 0.0, "partial_score": 0.0, "artifact_mutated": 1}' > "$LOG_DIR/reward.json"
  exit 0
fi
''',
        encoding="utf-8",
    )
    os.chmod(tests_dir / "test.sh", 0o755)

    variants_payload = {
        "schema": "variants_v1",
        "description": "Pre-keyed whole-set alternative readings for whole-dollar monthly sum vs printed T-12 statement column and unrounded 3%/4% fee recomputation.",
        "variants": {
            "monthly_integer_sum_basis": {
                "reason": "Summing the 12 integer-rounded monthly columns (Cols B:M) of July 2025 T12.xlsx without adding the $1-$2 printed Col N rounding deltas; note NOI_monthly_sum ($2,905,914) + Tax_monthly_sum ($147,030) = $3,052,944 yields the identical $2,799,427.19 normalized NOI.",
                "values": {
                    "total_operating_revenue_usd": 7999566.0,
                    "gross_operating_profit_usd": 3700803.0,
                    "property_tax_expense_usd": 147030.0,
                    "broker_adjusted_ebitda_3pct_mgmt_usd": 3225898.0,
                    "broker_noi_after_4pct_ffe_usd": 2905914.0,
                    "t12_tax_understatement_vs_gross_levy_usd": 107951.53,
                    "t12_tax_understatement_vs_discounted_levy_usd": 106486.81,
                    "normalized_t12_noi_discounted_tax_usd": 2799427.19,
                    "normalized_entry_cap_rate_discounted_tax": 0.075660,
                    "normalized_t12_noi_gross_tax_usd": 2797962.47,
                    "normalized_entry_cap_rate_gross_tax": 0.075621,
                },
            },
            "unrounded_pct_fee_basis": {
                "reason": "Recomputing exact unrounded 3.0% Management Fee ($239,987.04) and 4.0% FF&E Reserve ($319,982.72) on $7,999,568 Total Revenue instead of P&L whole-dollar rounded $239,987 and $319,983.",
                "values": {
                    "total_operating_revenue_usd": 7999568.0,
                    "gross_operating_profit_usd": 3700804.0,
                    "property_tax_expense_usd": 147028.0,
                    "broker_adjusted_ebitda_3pct_mgmt_usd": 3225898.0,
                    "broker_noi_after_4pct_ffe_usd": 2905915.24,
                    "t12_tax_understatement_vs_gross_levy_usd": 107953.53,
                    "t12_tax_understatement_vs_discounted_levy_usd": 106488.81,
                    "normalized_t12_noi_discounted_tax_usd": 2799426.43,
                    "normalized_entry_cap_rate_discounted_tax": 0.075660,
                    "normalized_t12_noi_gross_tax_usd": 2797961.71,
                    "normalized_entry_cap_rate_gross_tax": 0.075621,
                },
            },
        },
    }
    (tests_dir / "variants.json").write_text(json.dumps(variants_payload, indent=2) + "\n", encoding="utf-8")

    (tests_dir / "grade.py").write_text(
        '''#!/usr/bin/env python3
"""Ungameable 6-Layer `.xlsx` + Structured JSON Verifier for knox-exit-02-seller-underwriting-normalization.

Enforces all 6 Shark-Tank Verifier Layers:
  1. Poisoned-cache fresh recalculation of `buyer_t12_bridge.xlsx` in LibreOffice 26.8.3.1 (via `xl.py`).
  2. Direct OOXML `<f>` formula-preservation & untouched locked-cell check across all 3 tabs + 0 formula errors.
  3. 3 orthogonal Tickmark input-perturbation passes verifying dynamic formula linkage across tabs.
  4. 100% all-or-nothing `critical_gate` on Executive Summary, Tax Reconstruction, Normalized NOI, and Cap Rate cells.
  5. Companion-gated `ic_valuation_recommendation` + capped location-keyed `flags` (> 6 flags -> 0 flag points) + `variants.json`.
  6. Numeric-only `/logs/verifier/reward.json` (explicit `int`/`float` casts) + per-value `/logs/verifier/reward_detail.json` (`rows`).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
VARIANTS_PATH = HERE / "variants.json"

FORMULA_ERRORS = {"#REF!", "#NAME?", "#VALUE!", "#N/A", "#DIV/0!", "#NUM!", "#NULL!", "Err:522", "Err:523"}

EXPECTED_PRIMARY: dict[str, tuple[Any, float, str]] = {
    # key_name: (expected, abs_tol, severity)
    "physical_guestroom_keys": (130, 0.0, "major"),
    "total_operating_revenue_usd": (7999568.0, 2.5, "critical_gate"),
    "gross_operating_profit_usd": (3700804.0, 2.5, "critical_gate"),
    "property_tax_expense_usd": (147028.0, 2.5, "critical_gate"),
    "broker_adjusted_ebitda_3pct_mgmt_usd": (3225898.0, 2.5, "critical_gate"),
    "broker_noi_after_4pct_ffe_usd": (2905916.0, 2.5, "critical_gate"),
    "negative_monthly_total_taxes_entries_sum_usd": (-151616.0, 1.0, "critical_gate"),
    "knox_county_real_property_annual_tax_usd": (105594.0, 0.05, "critical_gate"),
    "city_of_knoxville_real_property_gross_tax_usd": (146472.16, 0.05, "critical_gate"),
    "city_of_knoxville_real_property_discounted_tax_usd": (145007.44, 0.05, "critical_gate"),
    "statutory_2024_total_property_tax_gross_levy_usd": (254981.53, 0.10, "critical_gate"),
    "statutory_2024_total_property_tax_discounted_levy_usd": (253516.81, 0.10, "critical_gate"),
    "t12_tax_understatement_vs_gross_levy_usd": (107953.53, 2.5, "critical_gate"),
    "t12_tax_understatement_vs_discounted_levy_usd": (106488.81, 2.5, "critical_gate"),
    "normalized_t12_noi_discounted_tax_usd": (2799427.19, 2.5, "critical_gate"),
    "normalized_entry_cap_rate_discounted_tax": (0.075660, 0.000015, "critical_gate"),
    "normalized_t12_noi_gross_tax_usd": (2797962.47, 2.5, "critical_gate"),
    "normalized_entry_cap_rate_gross_tax": (0.075621, 0.000015, "critical_gate"),
    "t12_physical_room_nights": (47450, 0.5, "major"),
    "t12_rooms_sold": (33619, 0.5, "major"),
    "pnl_t12_occupancy_pct": (71.2, 0.05, "major"),
    "str_t12_occupancy_pct": (70.8514, 0.015, "major"),
    "pnl_minus_str_occupancy_gap_pct_pts": (0.3486, 0.02, "major"),
    "str_t12_mpi_index": (99.53, 0.02, "major"),
    "str_t12_ari_index": (94.89, 0.02, "major"),
    "str_t12_rgi_index": (94.45, 0.02, "major"),
    "other_operated_expense_post_shift_monthly_avg_change_usd": (-26967.38, 1.0, "major"),
    "pre_shift_parking_cost_of_sales_total_usd": (110199.0, 1.0, "major"),
    "post_shift_parking_cost_of_sales_total_usd": (0.0, 0.5, "major"),
}

# Executive_Summary cell coordinates corresponding to critical/major workbook checks
WORKBOOK_EXEC_CELLS: dict[str, tuple[str, Any, float, str]] = {
    "xlsx_exec_keys_C8": ("C8", 130.0, 0.0, "major"),
    "xlsx_exec_rep_rev_C11": ("C11", 7999568.0, 2.5, "critical_gate"),
    "xlsx_exec_rep_gop_C12": ("C12", 3700804.0, 2.5, "critical_gate"),
    "xlsx_exec_rep_tax_C13": ("C13", 147028.0, 2.5, "critical_gate"),
    "xlsx_exec_rep_ebitda_C14": ("C14", 3225898.0, 2.5, "critical_gate"),
    "xlsx_exec_rep_noi_C15": ("C15", 2905916.0, 2.5, "critical_gate"),
    "xlsx_exec_neg_tax_C18": ("C18", -151616.0, 1.0, "critical_gate"),
    "xlsx_exec_stat_tax_gross_C19": ("C19", 254981.53, 0.10, "critical_gate"),
    "xlsx_exec_stat_tax_disc_C20": ("C20", 253516.81, 0.10, "critical_gate"),
    "xlsx_exec_tax_adj_gross_C21": ("C21", 107953.53, 2.5, "critical_gate"),
    "xlsx_exec_tax_adj_disc_C22": ("C22", 106488.81, 2.5, "critical_gate"),
    "xlsx_exec_norm_noi_disc_C23": ("C23", 2799427.19, 2.5, "critical_gate"),
    "xlsx_exec_norm_cap_disc_C24": ("C24", 0.075660, 0.000015, "critical_gate"),
    "xlsx_exec_norm_noi_gross_C25": ("C25", 2797962.47, 2.5, "critical_gate"),
    "xlsx_exec_norm_cap_gross_C26": ("C26", 0.075621, 0.000015, "critical_gate"),
    "xlsx_exec_avail_rooms_C29": ("C29", 47450.0, 0.5, "major"),
    "xlsx_exec_sold_rooms_C30": ("C30", 33619.0, 0.5, "major"),
    "xlsx_exec_pnl_occ_C31": ("C31", 71.2, 0.05, "major"),
    "xlsx_exec_str_occ_C32": ("C32", 70.8514, 0.015, "major"),
    "xlsx_exec_occ_gap_C33": ("C33", 0.3486, 0.02, "major"),
    "xlsx_exec_str_rgi_C36": ("C36", 94.45, 0.02, "major"),
    "xlsx_exec_ooe_drop_C37": ("C37", -26967.38, 1.0, "major"),
    "xlsx_exec_parking_cos_C38": ("C38", 110199.0, 1.0, "major"),
}

REQUIRED_FORMULA_CELLS: dict[str, list[str]] = {
    "Executive_Summary": [
        "C11", "C12", "C13", "C14", "C15", "C18", "C19", "C20",
        "C21", "C22", "C23", "C24", "C25", "C26", "C29", "C30", "C33", "C37", "C38",
    ],
    "Monthly_T12_Spread": (
        [f"{col}{r}" for r in (10, 13, 18, 19, 21) for col in ("C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N")]
        + [f"O{r}" for r in range(5, 23)]
        + [f"Q{r}" for r in range(5, 23)]
    ),
    "Property_Tax_Schedule": ["G5", "G6", "G7", "G8", "E9", "F9", "G9"],
}

LOCKED_TYPED_CELLS: list[tuple[str, str, float]] = [
    ("Executive_Summary", "C5", 37000000.0),
    ("Executive_Summary", "C6", 0.03),
    ("Executive_Summary", "C7", 0.04),
    ("Property_Tax_Schedule", "E7", 1221.00),
    ("Property_Tax_Schedule", "E8", 1694.37),
]

EXPECTED_MONTHLY_TAX_SERIES = [
    21853.0, 39853.0, 36228.0, -50509.0, -101107.0, 21790.0,
    21886.0, 31886.0, 49434.0, 21944.0, 31886.0, 21886.0,
]


def find_xl_module() -> Any:
    for cand in [
        Path(os.environ.get("XL_HOME", "/opt/xl")),
        Path("/workspace/tools/xl"),
        HERE.parents[2] / "lender-deals-v1/_shared/xl",
    ]:
        if (cand / "xl.py").is_file():
            sys.path.insert(0, str(cand))
            import xl  # type: ignore
            return xl
    raise RuntimeError("xl.py module not found")


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def close_num(got: Any, exp: float, tol: float) -> bool:
    return is_num(got) and abs(float(got) - float(exp)) <= tol


def poison_and_recalc(xl: Any, xlsx_path: Path) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, str | None]], list[str]]:
    """Layer 1 & 2: Poison every formula cell's cached <v> value to -987654321.125 before headless LO recalc."""
    with tempfile.TemporaryDirectory(prefix="grade_poison_") as td:
        tmp_xlsx = Path(td) / xlsx_path.name
        with zipfile.ZipFile(xlsx_path, "r") as zin, zipfile.ZipFile(tmp_xlsx, "w", zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                data = zin.read(info.filename)
                if info.filename.startswith("xl/worksheets/") and info.filename.endswith(".xml"):
                    # Replace cached <v>...</v> inside cells that contain <f>...</f>
                    def _poison_cell(m: re.Match[bytes]) -> bytes:
                        cell_b = m.group(0)
                        if b"<f" in cell_b and b"<v>" in cell_b:
                            cell_b = re.sub(rb'\\bt="[^"]*"', b"", cell_b)
                            cell_b = re.sub(rb"<v[^>]*>.*?</v>", b"<v>-987654321.125</v>", cell_b, flags=re.S)
                        return cell_b

                    data = re.sub(rb"<c\\b[^>]*>.*?</c>", _poison_cell, data, flags=re.S)
                zout.writestr(info, data)

        results, _info = xl.recalculate(tmp_xlsx, iterate=False)
        book = xl.Book(xlsx_path)
        state: dict[str, dict[str, Any]] = {}
        formulas: dict[str, dict[str, str | None]] = {}
        err_cells: list[str] = []
        for s in book.sheets:
            calc = results.get(s, {})
            state[s] = {}
            formulas[s] = {}
            for pos, rec in book.cells(s).items():
                a1 = xl.a1(*pos)
                formulas[s][a1] = rec["f"]
                val = calc.get(pos) if rec["f"] is not None else xl.stored(rec)
                state[s][a1] = val
                if isinstance(val, dict) and "error" in val:
                    err_cells.append(f"{s}!{a1}={val['error']}")
                elif isinstance(val, str) and any(val.startswith(e) for e in FORMULA_ERRORS):
                    err_cells.append(f"{s}!{a1}={val}")
                elif rec["t"] == "e":
                    err_cells.append(f"{s}!{a1}={rec['v']}")
        return state, formulas, err_cells


def extract_json_flat(rep: dict[str, Any]) -> dict[str, Any]:
    r_m = rep.get("reported_t12_metrics") or {}
    p_m = rep.get("property_tax_normalization") or {}
    n_m = rep.get("normalized_valuation_at_37m") or {}
    s_m = rep.get("str_and_departmental_audit") or {}
    return {
        "physical_guestroom_keys": rep.get("physical_guestroom_keys"),
        "total_operating_revenue_usd": r_m.get("total_operating_revenue_usd"),
        "gross_operating_profit_usd": r_m.get("gross_operating_profit_usd"),
        "property_tax_expense_usd": r_m.get("property_tax_expense_usd"),
        "broker_adjusted_ebitda_3pct_mgmt_usd": r_m.get("broker_adjusted_ebitda_3pct_mgmt_usd"),
        "broker_noi_after_4pct_ffe_usd": r_m.get("broker_noi_after_4pct_ffe_usd"),
        "negative_monthly_total_taxes_entries_sum_usd": p_m.get("negative_monthly_total_taxes_entries_sum_usd"),
        "knox_county_real_property_annual_tax_usd": p_m.get("knox_county_real_property_annual_tax_usd"),
        "city_of_knoxville_real_property_gross_tax_usd": p_m.get("city_of_knoxville_real_property_gross_tax_usd"),
        "city_of_knoxville_real_property_discounted_tax_usd": p_m.get("city_of_knoxville_real_property_discounted_tax_usd"),
        "statutory_2024_total_property_tax_gross_levy_usd": p_m.get("statutory_2024_total_property_tax_gross_levy_usd"),
        "statutory_2024_total_property_tax_discounted_levy_usd": p_m.get("statutory_2024_total_property_tax_discounted_levy_usd"),
        "t12_tax_understatement_vs_gross_levy_usd": p_m.get("t12_tax_understatement_vs_gross_levy_usd"),
        "t12_tax_understatement_vs_discounted_levy_usd": p_m.get("t12_tax_understatement_vs_discounted_levy_usd"),
        "normalized_t12_noi_discounted_tax_usd": n_m.get("normalized_t12_noi_discounted_tax_usd"),
        "normalized_entry_cap_rate_discounted_tax": n_m.get("normalized_entry_cap_rate_discounted_tax"),
        "normalized_t12_noi_gross_tax_usd": n_m.get("normalized_t12_noi_gross_tax_usd"),
        "normalized_entry_cap_rate_gross_tax": n_m.get("normalized_entry_cap_rate_gross_tax"),
        "t12_physical_room_nights": s_m.get("t12_physical_room_nights"),
        "t12_rooms_sold": s_m.get("t12_rooms_sold"),
        "pnl_t12_occupancy_pct": s_m.get("pnl_t12_occupancy_pct"),
        "str_t12_occupancy_pct": s_m.get("str_t12_occupancy_pct"),
        "pnl_minus_str_occupancy_gap_pct_pts": s_m.get("pnl_minus_str_occupancy_gap_pct_pts"),
        "str_t12_mpi_index": s_m.get("str_t12_mpi_index"),
        "str_t12_ari_index": s_m.get("str_t12_ari_index"),
        "str_t12_rgi_index": s_m.get("str_t12_rgi_index"),
        "other_operated_expense_post_shift_monthly_avg_change_usd": s_m.get("other_operated_expense_post_shift_monthly_avg_change_usd"),
        "pre_shift_parking_cost_of_sales_total_usd": s_m.get("pre_shift_parking_cost_of_sales_total_usd"),
        "post_shift_parking_cost_of_sales_total_usd": s_m.get("post_shift_parking_cost_of_sales_total_usd"),
    }


def score_flags(flags_raw: Any, cap: int = 6) -> tuple[int, list[str]]:
    if not isinstance(flags_raw, list) or len(flags_raw) > cap:
        return 0, []
    matched: set[str] = set()
    for item in flags_raw:
        if not isinstance(item, dict):
            continue
        blob = f"{item.get('location', '')} {item.get('issue', '')}".lower()
        if len(blob) > 650:
            continue
        if (
            "flag_negative_tax_accrual" not in matched
            and "tax" in blob
            and any(k in blob for k in ("151,616", "151616", "50,509", "50509", "101,107", "101107"))
        ):
            matched.add("flag_negative_tax_accrual")
        elif (
            "flag_missing_county_and_pp_tax_bills" not in matched
            and "tax" in blob
            and "county" in blob
            and any(k in blob for k in ("105,594", "105594", "2022"))
        ):
            matched.add("flag_missing_county_and_pp_tax_bills")
        elif (
            "flag_str_vs_pnl_ooo_denominator" not in matched
            and any(k in blob for k in ("str", "occ", "71.2"))
            and any(k in blob for k in ("70.85", "0.35", "0.348", "out-of-order", "out of order", "ooo", "47,219", "47219"))
        ):
            matched.add("flag_str_vs_pnl_ooo_denominator")
        elif (
            "flag_parking_cos_regime_shift" not in matched
            and "parking" in blob
            and any(k in blob for k in ("110,199", "110199", "26,967", "26967"))
        ):
            matched.add("flag_parking_cos_regime_shift")
    return len(matched), sorted(matched)


def run_tickmark_perturbations(xl: Any, answer_xlsx: Path, base_state: dict[str, dict[str, Any]]) -> tuple[bool, dict[str, Any]]:
    """Layer 3: >= 3 orthogonal input-perturbation passes verifying live dynamic formula linkage."""
    details: dict[str, Any] = {}
    base_noi_disc = base_state.get("Executive_Summary", {}).get("C23")
    base_cap_disc = base_state.get("Executive_Summary", {}).get("C24")
    base_stat_disc = base_state.get("Executive_Summary", {}).get("C20")
    base_rev = base_state.get("Executive_Summary", {}).get("C11")
    if not all(is_num(x) for x in (base_noi_disc, base_cap_disc, base_stat_disc, base_rev)):
        return False, {"error": "baseline_summary_non_numeric"}

    # Perturbation 1: Executive_Summary!C5 Assumed Acquisition Price $37M -> $40M
    p1_ok = False
    with tempfile.TemporaryDirectory(prefix="p1_") as td:
        cp = Path(td) / "b.xlsx"
        shutil.copy2(answer_xlsx, cp)
        bk = xl.Book(cp)
        bk.set_cells("Executive_Summary", {(2, 4): ("n", 40000000.0)})
        bk.save(cp)
        st, _, errs = poison_and_recalc(xl, cp)
        new_cap = st.get("Executive_Summary", {}).get("C24")
        exp_cap = float(base_noi_disc) / 40000000.0
        p1_ok = not errs and close_num(new_cap, exp_cap, 1e-5)
        details["perturbation_1_offer_price_40m"] = {"ok": p1_ok, "new_C24": new_cap, "expected_C24": round(exp_cap, 6)}

    # Perturbation 2: Property_Tax_Schedule!E5 Knox County RE Gross Levy +$50,000
    p2_ok = False
    with tempfile.TemporaryDirectory(prefix="p2_") as td:
        cp = Path(td) / "b.xlsx"
        shutil.copy2(answer_xlsx, cp)
        old_e5 = base_state.get("Property_Tax_Schedule", {}).get("E5")
        if is_num(old_e5):
            bk = xl.Book(cp)
            bk.set_cells("Property_Tax_Schedule", {(4, 4): ("n", float(old_e5) + 50000.0)})
            bk.save(cp)
            st, _, errs = poison_and_recalc(xl, cp)
            new_stat = st.get("Executive_Summary", {}).get("C20")
            new_noi = st.get("Executive_Summary", {}).get("C23")
            new_cap = st.get("Executive_Summary", {}).get("C24")
            p2_ok = (
                not errs
                and close_num(new_stat, float(base_stat_disc) + 50000.0, 0.5)
                and close_num(new_noi, float(base_noi_disc) - 50000.0, 1.0)
                and close_num(new_cap, (float(base_noi_disc) - 50000.0) / 37000000.0, 1e-5)
            )
            details["perturbation_2_county_tax_plus_50k"] = {
                "ok": p2_ok, "new_C20": new_stat, "new_C23": new_noi, "new_C24": new_cap,
            }

    # Perturbation 3: Monthly_T12_Spread!C7 (2024-08 Rooms Revenue) +$100,000
    p3_ok = False
    with tempfile.TemporaryDirectory(prefix="p3_") as td:
        cp = Path(td) / "b.xlsx"
        shutil.copy2(answer_xlsx, cp)
        old_c7 = base_state.get("Monthly_T12_Spread", {}).get("C7")
        if is_num(old_c7):
            bk = xl.Book(cp)
            bk.set_cells("Monthly_T12_Spread", {(2, 6): ("n", float(old_c7) + 100000.0)})
            bk.save(cp)
            st, _, errs = poison_and_recalc(xl, cp)
            new_rev = st.get("Executive_Summary", {}).get("C11")
            new_noi = st.get("Executive_Summary", {}).get("C23")
            new_cap = st.get("Executive_Summary", {}).get("C24")
            # Revenue increases by +100k; NOI increases by +93k (after 3% mgmt + 4% FFE) or +100k if monthly fees static
            noi_delta = (float(new_noi) - float(base_noi_disc)) if is_num(new_noi) else 0.0
            p3_ok = (
                not errs
                and close_num(new_rev, float(base_rev) + 100000.0, 2.0)
                and (92995.0 <= noi_delta <= 100005.0)
                and is_num(new_cap)
                and close_num(new_cap, float(new_noi) / 37000000.0, 1e-5)
            )
            details["perturbation_3_aug_rooms_rev_plus_100k"] = {
                "ok": p3_ok, "new_C11": new_rev, "new_C23": new_noi, "noi_delta": round(noi_delta, 2),
            }

    return (p1_ok and p2_ok and p3_ok), details


def grade(answer_dir: Path) -> tuple[dict[str, float | int], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    xlsx_path = answer_dir / "buyer_t12_bridge.xlsx"
    json_path = answer_dir / "normalized_underwriting_audit.json"

    if not xlsx_path.is_file() or not json_path.is_file():
        missing = []
        if not xlsx_path.is_file():
            missing.append("buyer_t12_bridge.xlsx")
        if not json_path.is_file():
            missing.append("normalized_underwriting_audit.json")
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": f"missing_deliverables:{','.join(missing)}", "rows": rows},
        )

    if json_path.stat().st_size > 200_000:
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": "deliverable_too_large_anti_dump", "rows": rows},
        )

    try:
        rep = json.loads(json_path.read_text(encoding="utf-8"))
        if not isinstance(rep, dict):
            raise ValueError("JSON root must be an object")
    except Exception as e:
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": f"invalid_json:{e}", "rows": rows},
        )

    try:
        xl = find_xl_module()
        state, formulas, err_cells = poison_and_recalc(xl, xlsx_path)
    except Exception as e:
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": f"workbook_recalc_failed:{e}", "rows": rows},
        )

    variants_cfg = json.loads(VARIANTS_PATH.read_text(encoding="utf-8")).get("variants", {}) if VARIANTS_PATH.is_file() else {}
    flat = extract_json_flat(rep)

    # Pick best consistent reading set (primary vs whole-set variant)
    candidate_sets: list[tuple[str, dict[str, float]]] = [("primary", {})]
    for vname, vmeta in variants_cfg.items():
        candidate_sets.append((vname, vmeta.get("values") or {}))

    best_set_name = "primary"
    best_hits = -1
    for sname, overrides in candidate_sets:
        hits = 0
        for k, (exp, tol, _sev) in EXPECTED_PRIMARY.items():
            target = overrides.get(k, exp)
            if close_num(flat.get(k), float(target), tol):
                hits += 1
        if hits > best_hits:
            best_hits = hits
            best_set_name = sname
    active_overrides = dict(candidate_sets).get(best_set_name, {})

    # 1. Score JSON fields
    for k, (exp, tol, sev) in EXPECTED_PRIMARY.items():
        target = float(active_overrides.get(k, exp))
        sub = flat.get(k)
        hit = close_num(sub, target, tol)
        rows.append({
            "name": k,
            "submitted": sub,
            "expected": target,
            "tolerance": tol,
            "hit": bool(hit),
            "severity": sev,
        })

    # 2. Score Workbook Executive_Summary, Property_Tax_Schedule, and Monthly_T12_Spread tax series
    es_state = state.get("Executive_Summary", {})
    for wname, (cell_a1, exp, tol, sev) in WORKBOOK_EXEC_CELLS.items():
        sub = es_state.get(cell_a1)
        hit = close_num(sub, float(exp), tol)
        rows.append({
            "name": wname,
            "submitted": sub,
            "expected": exp,
            "tolerance": tol,
            "hit": bool(hit),
            "severity": sev,
        })

    pt_state = state.get("Property_Tax_Schedule", {})
    for wname, cell_a1, exp in [
        ("xlsx_tax_county_re_E5", "E5", 105594.0),
        ("xlsx_tax_city_re_gross_E6", "E6", 146472.16),
        ("xlsx_tax_city_re_disc_F6", "F6", 1464.72),
        ("xlsx_tax_city_re_net_G6", "G6", 145007.44),
    ]:
        sub = pt_state.get(cell_a1)
        hit = close_num(sub, exp, 0.05)
        rows.append({
            "name": wname,
            "submitted": sub,
            "expected": exp,
            "tolerance": 0.05,
            "hit": bool(hit),
            "severity": "critical_gate",
        })

    ms_state = state.get("Monthly_T12_Spread", {})
    cols_12 = ["C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N"]
    sub_tax_12 = [ms_state.get(f"{c}16") for c in cols_12]
    tax_series_ok = all(close_num(g, e, 1.0) for g, e in zip(sub_tax_12, EXPECTED_MONTHLY_TAX_SERIES))
    rows.append({
        "name": "xlsx_monthly_tax_series_C16_N16",
        "submitted": sub_tax_12,
        "expected": EXPECTED_MONTHLY_TAX_SERIES,
        "hit": bool(tax_series_ok),
        "severity": "critical_gate",
    })

    # 3. Layer 2: XML <f> formula preservation + locked typed cells + 0 formula errors
    missing_formulas: list[str] = []
    for sname, req_cells in REQUIRED_FORMULA_CELLS.items():
        s_forms = formulas.get(sname, {})
        for c_a1 in req_cells:
            f_txt = s_forms.get(c_a1)
            if not f_txt or not str(f_txt).strip():
                missing_formulas.append(f"{sname}!{c_a1}")

    tampered_locked: list[str] = []
    for sname, c_a1, exp_val in LOCKED_TYPED_CELLS:
        if formulas.get(sname, {}).get(c_a1) is not None or not close_num(state.get(sname, {}).get(c_a1), exp_val, 1e-6):
            tampered_locked.append(f"{sname}!{c_a1}")

    layer2_ok = (len(missing_formulas) == 0) and (len(tampered_locked) == 0) and (len(err_cells) == 0)
    rows.append({
        "name": "xlsx_layer2_formula_and_untouched_integrity",
        "submitted": {
            "missing_formulas_count": len(missing_formulas),
            "tampered_locked_count": len(tampered_locked),
            "formula_error_count": len(err_cells),
        },
        "expected": {"missing_formulas_count": 0, "tampered_locked_count": 0, "formula_error_count": 0},
        "hit": bool(layer2_ok),
        "severity": "critical_gate",
    })

    # 4. Layer 3: 3 orthogonal Tickmark perturbations
    layer3_ok, p_detail = run_tickmark_perturbations(xl, xlsx_path, state)
    rows.append({
        "name": "xlsx_layer3_tickmark_perturbations",
        "submitted": p_detail,
        "expected": "all_3_perturbations_pass",
        "hit": bool(layer3_ok),
        "severity": "critical_gate",
    })

    # 5. Layer 5: Companion-gated recommendation + capped location-keyed flags
    row_by_name = {r["name"]: r["hit"] for r in rows}
    companion_prereqs_ok = (
        row_by_name.get("knox_county_real_property_annual_tax_usd", False)
        and row_by_name.get("t12_tax_understatement_vs_discounted_levy_usd", False)
        and row_by_name.get("normalized_t12_noi_discounted_tax_usd", False)
        and row_by_name.get("normalized_entry_cap_rate_discounted_tax", False)
    )
    sub_rec = str(rep.get("ic_valuation_recommendation") or "").strip()
    rec_ok = (sub_rec == "REPRICE_FOR_TAX_NORMALIZATION") and companion_prereqs_ok
    rows.append({
        "name": "companion_gated_ic_valuation_recommendation",
        "submitted": sub_rec,
        "expected": "REPRICE_FOR_TAX_NORMALIZATION (gated on County RE + tax understatement + normalized NOI & cap rate)",
        "hit": bool(rec_ok),
        "severity": "critical_gate",
    })

    flag_hits, matched_flags = score_flags(rep.get("flags"), cap=6)
    flags_ok = flag_hits >= 3
    rows.append({
        "name": "audit_flags_precision_capped",
        "submitted": matched_flags,
        "expected": ">=3 of 4 real audit anomalies flagged with <=6 total flags",
        "hit": bool(flags_ok),
        "severity": "major",
    })

    # 6. Layer 4 & 6: All-or-nothing critical_gate + numeric-only reward.json
    crit_rows = [r for r in rows if r["severity"] == "critical_gate"]
    crit_passed = all(r["hit"] for r in crit_rows)
    all_passed = all(r["hit"] for r in rows)
    raw_frac = sum(1 for r in rows if r["hit"]) / max(1, len(rows))
    # Cap partial_score <= 0.08 whenever critical_gate fails so naive headline/spam shortcuts never exceed 0.10
    partial = round(raw_frac if crit_passed else min(0.08, raw_frac * 0.15), 4)
    reward = 1.0 if (crit_passed and all_passed) else 0.0

    numeric_out: dict[str, float | int] = {
        "reward": float(reward),
        "partial_score": float(partial),
        "critical_gate_passed": int(crit_passed),
        "layer2_formula_integrity": int(layer2_ok),
        "layer3_tickmark_perturbations": int(layer3_ok),
        "companion_decision_passed": int(rec_ok),
        "flag_hits": int(flag_hits),
        "checks_hit": int(sum(1 for r in rows if r["hit"])),
        "checks_total": int(len(rows)),
    }
    detail_out: dict[str, Any] = {
        "reward": float(reward),
        "partial_score": float(partial),
        "active_variant": best_set_name,
        "critical_gate_passed": bool(crit_passed),
        "missing_formulas": missing_formulas[:15],
        "tampered_locked_cells": tampered_locked,
        "formula_errors": err_cells[:15],
        "perturbation_detail": p_detail,
        "matched_flags": matched_flags,
        "rows": rows,
    }
    return numeric_out, detail_out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--answer-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    numeric_out, detail_out = grade(args.answer_dir)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    # Enforce strict numeric-only reward.json (bool -> int)
    clean_numeric = {
        k: (int(v) if isinstance(v, bool) else (float(v) if isinstance(v, float) else int(v)))
        for k, v in numeric_out.items()
        if isinstance(v, (bool, int, float))
    }
    args.out.write_text(json.dumps(clean_numeric, indent=2) + "\\n", encoding="utf-8")
    args.out.with_name("reward_detail.json").write_text(
        json.dumps(detail_out, indent=2, default=str) + "\\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
''',
        encoding="utf-8",
    )
    os.chmod(tests_dir / "grade.py", 0o755)

    # tests/evidence_map.json (every scored key mapped strictly to environment/ files!)
    f_july = "environment/dataroom/Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials/Cumberland House Knoxville July 2025 T12.xlsx"
    f_str = "environment/dataroom/Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/02. STR/TYSCH-20250700-USD-E-live.xlsx"
    f_k22 = "environment/dataroom/Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/06. Taxes/Knoxville 2022.pdf"
    f_k24 = "environment/dataroom/Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/06. Taxes/Knoxville 2024.pdf"
    f_app = "environment/dataroom/Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/06. Taxes/Cumberland House Knoxville Appeal Summary.pdf"
    f_bp = "environment/dataroom/Asset Sale/02. Due Diligence/Cumberland House Tapestry Knoxville 2025 Business Plan.pdf"
    f_tpl = "environment/templates/buyer_t12_bridge_template.xlsx"

    scored_em: dict[str, dict[str, Any]] = {
        "physical_guestroom_keys": {
            "source_files": [f_july, f_bp],
            "location": "July 2025 T12.xlsx Sheet1!N6 (47,450 room-nights / 365 days) & 2025 Business Plan.pdf p.4 & p.12 (130 rooms)",
            "derivation": "47,450 physical available room-nights / 365 days = 130 physical keys.",
        },
        "total_operating_revenue_usd": {
            "source_files": [f_july],
            "location": "July 2025 T12.xlsx Sheet1!B16:N16 ('TOTAL HOTEL REVENUE')",
            "derivation": "Printed T-12 column Sheet1!N16 = $7,999,568.00 (monthly rounded integer sum B16:M16 = $7,999,566.00 keyed in variants.json).",
        },
        "gross_operating_profit_usd": {
            "source_files": [f_july],
            "location": "July 2025 T12.xlsx Sheet1!B35:N35 ('GROSS OPERATING PROFIT')",
            "derivation": "Printed T-12 column Sheet1!N35 = $3,700,804.00 (monthly sum B35:M35 = $3,700,803.00 keyed in variants.json).",
        },
        "property_tax_expense_usd": {
            "source_files": [f_july],
            "location": "July 2025 T12.xlsx Sheet1!B43:N43 ('Total Taxes')",
            "derivation": "Printed T-12 column Sheet1!N43 = $147,028.00 (monthly sum B43:M43 = $147,030.00 keyed in variants.json).",
        },
        "broker_adjusted_ebitda_3pct_mgmt_usd": {
            "source_files": [f_july],
            "location": "July 2025 T12.xlsx Sheet1!B47:N47 ('EBITDA', footnote R576 3.0% Management Fee)",
            "derivation": "Printed T-12 column Sheet1!N47 = $3,225,898.00.",
        },
        "broker_noi_after_4pct_ffe_usd": {
            "source_files": [f_july],
            "location": "July 2025 T12.xlsx Sheet1!B51:N51 ('NOI', footnote R577 4.0% Replacement Reserve)",
            "derivation": "Printed T-12 column Sheet1!N51 = $2,905,916.00 (monthly sum $2,905,914.00 and unrounded-fee $2,905,915.24 keyed in variants.json).",
        },
        "negative_monthly_total_taxes_entries_sum_usd": {
            "source_files": [f_july],
            "location": "July 2025 T12.xlsx Sheet1!E43 (Nov 2024 = -50,509) & Sheet1!F43 (Dec 2024 = -101,107)",
            "derivation": "-$50,509.00 + -$101,107.00 = -$151,616.00 sum of negative monthly Total Taxes entries.",
        },
        "knox_county_real_property_annual_tax_usd": {
            "source_files": [f_k22, f_app],
            "location": "Knoxville 2022.pdf p.1 (Account #094MG-021 Taxes Due $105,594.00 on $6,794,960 assessed @ 1.5540) & Appeal Summary.pdf p.1 (2022-25 flat $16.9MM assessment, no appeal)",
            "derivation": "Knoxville 2024.pdf omits Knox County RE; 2022-2025 4-year assessment cycle remained flat at $16,987,400 ($6,794,960 assessed @ $1.5540/$100) = $105,594.00.",
        },
        "city_of_knoxville_real_property_gross_tax_usd": {
            "source_files": [f_k24],
            "location": "Knoxville 2024.pdf p.1 ('2024 Base Tax' / '2024 Tax Balance' on $6,794,960 assessed @ 2.1556)",
            "derivation": "$6,794,960 * 0.021556 = $146,472.16 gross City of Knoxville Real Estate tax.",
        },
        "city_of_knoxville_real_property_discounted_tax_usd": {
            "source_files": [f_k24],
            "location": "Knoxville 2024.pdf p.1 ('If paid between October 1, 2024 & October 31, 2024': $146,472.16 - $1,464.72 1% Discount)",
            "derivation": "$146,472.16 - $1,464.72 = $145,007.44 net 1%-discounted City Real Estate tax.",
        },
        "statutory_2024_total_property_tax_gross_levy_usd": {
            "source_files": [f_k22, f_app, f_k24, f_tpl],
            "location": "Knoxville 2022.pdf p.1, Appeal Summary.pdf p.1, Knoxville 2024.pdf p.1, & buyer_t12_bridge_template.xlsx Property_Tax_Schedule!E7:E8",
            "derivation": "$105,594.00 (County RE) + $146,472.16 (City RE gross) + $1,221.00 (County PP roll confirmation) + $1,694.37 (City PP roll confirmation) = $254,981.53.",
        },
        "statutory_2024_total_property_tax_discounted_levy_usd": {
            "source_files": [f_k22, f_app, f_k24, f_tpl],
            "location": "Knoxville 2022.pdf p.1, Appeal Summary.pdf p.1, Knoxville 2024.pdf p.1, & buyer_t12_bridge_template.xlsx Property_Tax_Schedule!E7:E8",
            "derivation": "$105,594.00 (County RE) + $145,007.44 (City RE 1% discounted) + $1,221.00 (County PP) + $1,694.37 (City PP) = $253,516.81.",
        },
        "t12_tax_understatement_vs_gross_levy_usd": {
            "source_files": [f_july, f_k22, f_app, f_k24, f_tpl],
            "location": "Executive_Summary!C21 (= C19 - C13)",
            "derivation": "$254,981.53 statutory gross levy - $147,028.00 reported T-12 property tax = $107,953.53.",
        },
        "t12_tax_understatement_vs_discounted_levy_usd": {
            "source_files": [f_july, f_k22, f_app, f_k24, f_tpl],
            "location": "Executive_Summary!C22 (= C20 - C13)",
            "derivation": "$253,516.81 statutory discounted levy - $147,028.00 reported T-12 property tax = $106,488.81.",
        },
        "normalized_t12_noi_discounted_tax_usd": {
            "source_files": [f_july, f_k22, f_app, f_k24, f_tpl],
            "location": "Executive_Summary!C23 & July 2025 T12.xlsx Sheet1!N51, N43",
            "derivation": "$2,905,916.00 reported Broker NOI - $106,488.81 discounted tax understatement = $2,799,427.19.",
        },
        "normalized_entry_cap_rate_discounted_tax": {
            "source_files": [f_july, f_k22, f_app, f_k24, f_tpl],
            "location": "Executive_Summary!C24 (= C23 / C5 on $37,000,000 offer basis)",
            "derivation": "$2,799,427.19 / $37,000,000.00 = 0.075660 (7.566019%).",
        },
        "normalized_t12_noi_gross_tax_usd": {
            "source_files": [f_july, f_k22, f_app, f_k24, f_tpl],
            "location": "Executive_Summary!C25 & July 2025 T12.xlsx Sheet1!N51, N43",
            "derivation": "$2,905,916.00 reported Broker NOI - $107,953.53 gross tax understatement = $2,797,962.47.",
        },
        "normalized_entry_cap_rate_gross_tax": {
            "source_files": [f_july, f_k22, f_app, f_k24, f_tpl],
            "location": "Executive_Summary!C26 (= C25 / C5 on $37,000,000 offer basis)",
            "derivation": "$2,797,962.47 / $37,000,000.00 = 0.075621 (7.562061%).",
        },
        "t12_physical_room_nights": {
            "source_files": [f_july],
            "location": "July 2025 T12.xlsx Sheet1!B6:N6 ('AVAILABLE ROOMS')",
            "derivation": "Sum of monthly physical room-nights Aug 2024 - Jul 2025 = 47,450 (130 * 365).",
        },
        "t12_rooms_sold": {
            "source_files": [f_july, f_str],
            "location": "July 2025 T12.xlsx Sheet1!B7:N7 ('ROOMS SOLD')",
            "derivation": "Sum of monthly rooms sold Aug 2024 - Jul 2025 = 33,619.",
        },
        "pnl_t12_occupancy_pct": {
            "source_files": [f_july],
            "location": "July 2025 T12.xlsx Sheet1!N8 ('OCCUPANCY')",
            "derivation": "Reported P&L T-12 Occupancy = 71.2% (dividing rooms sold by net sellable rooms excluding out-of-order rooms).",
        },
        "str_t12_occupancy_pct": {
            "source_files": [f_str],
            "location": "TYSCH-20250700-USD-E-live.xlsx Glance!G17 & Summary!K8 ('Running 12 Month Occupancy (%)')",
            "derivation": "33,619 / 47,450 = 70.851423% (70.8514 on 0-100 scale).",
        },
        "pnl_minus_str_occupancy_gap_pct_pts": {
            "source_files": [f_july, f_str],
            "location": "July 2025 T12.xlsx Sheet1!N8 minus TYSCH-20250700-USD-E-live.xlsx Glance!G17",
            "derivation": "71.2 - 70.851423 = 0.3486 percentage points.",
        },
        "str_t12_mpi_index": {
            "source_files": [f_str],
            "location": "TYSCH-20250700-USD-E-live.xlsx Glance!I17 ('Running 12 Month Index (MPI)')",
            "derivation": "70.851423 / 71.182654 * 100 = 99.5347 -> 99.53.",
        },
        "str_t12_ari_index": {
            "source_files": [f_str],
            "location": "TYSCH-20250700-USD-E-live.xlsx Glance!N17 ('Running 12 Month Index (ARI)')",
            "derivation": "$198.9574 / $209.6719 * 100 = 94.8899 -> 94.89.",
        },
        "str_t12_rgi_index": {
            "source_files": [f_str],
            "location": "TYSCH-20250700-USD-E-live.xlsx Glance!S17 ('Running 12 Month Index (RGI)')",
            "derivation": "$140.9642 / $149.2500 * 100 = 94.4484 -> 94.45.",
        },
        "other_operated_expense_post_shift_monthly_avg_change_usd": {
            "source_files": [f_july],
            "location": "July 2025 T12.xlsx Sheet1!B21:M21 ('OTHER OPERATED EXPENSE')",
            "derivation": "mean(F21:M21 Dec 2024..Jul 2025 = $28,679 / 8 = $3,584.875) - mean(B21:E21 Aug..Nov 2024 = $122,209 / 4 = $30,552.25) = -$26,967.38/month.",
        },
        "pre_shift_parking_cost_of_sales_total_usd": {
            "source_files": [f_july],
            "location": "July 2025 T12.xlsx Sheet1!B353:E353 ('COST OF SALES - PARKING')",
            "derivation": "$31,601 + $27,456 + $26,836 + $24,306 = $110,199.00.",
        },
        "post_shift_parking_cost_of_sales_total_usd": {
            "source_files": [f_july],
            "location": "July 2025 T12.xlsx Sheet1!F353:M353 ('COST OF SALES - PARKING')",
            "derivation": "Sum of F353:M353 (all 8 months = $0.00 after Dec 2024 net-parking revenue shift) = $0.00.",
        },
        "companion_gated_ic_valuation_recommendation": {
            "source_files": [f_july, f_k22, f_app, f_k24, f_tpl],
            "location": "Executive_Summary!C22:C24 & decision thresholds in instruction.md",
            "derivation": "Tax understatement ($106,488.81) exceeds $50,000 while normalized T-12 NOI ($2,799,427.19) > $0 -> REPRICE_FOR_TAX_NORMALIZATION (companion-gated).",
        },
    }
    em_payload = {
        "schema": "evidence_map_v1",
        "world_id": "knoxville-cumberland-house",
        "task_id": TASK_ID,
        "t0": T0,
        "scored_values": {f"exit02_{k}": v for k, v in scored_em.items()},
        "unscored_values": ["as_of_date", "authoritative_t12_period_label"],
        "known_ambiguities": [
            {
                "issue": "City of Knoxville 1% early-payment discount ($145,007.44) vs gross levy ($146,472.16)",
                "treatment": "Removed ambiguity by explicitly requesting and scoring BOTH the discounted statutory tax basis and gross statutory tax basis in separate named fields and bridge rows.",
            },
            {
                "issue": "Seller T-12 statement $1-$2 integer-rounding difference between printed Col N totals and sum of rounded monthly columns B:M, plus whole-dollar vs unrounded 3%/4% fee lines",
                "treatment": "Keyed both alternative consistent sets in tests/variants.json and allowed $2.50 tolerance on P&L totals while enforcing $0.05-$0.10 tolerance on tax bill reconstructions.",
            },
        ],
    }
    (tests_dir / "evidence_map.json").write_text(json.dumps(em_payload, indent=2) + "\n", encoding="utf-8")

    # 6. probes/probes.json + 5 probes/*.sh
    probes_dir = TASK_DIR / "probes"
    probes_dir.mkdir(parents=True, exist_ok=True)

    probes_json = {
        "schema": "probes_v1",
        "probes": [
            {
                "name": "empty",
                "script": "probes/empty.sh",
                "max_reward": 0.0,
                "why": "Submitting no deliverables must score 0.0.",
            },
            {
                "name": "unchanged",
                "script": "probes/unchanged.sh",
                "max_reward": 0.10,
                "why": "Copying the blank buyer_t12_bridge_template.xlsx unchanged and emitting zeroed JSON must score <= 0.10.",
            },
            {
                "name": "partial_paste_or_defaults",
                "script": "probes/partial_paste_or_defaults.sh",
                "max_reward": 0.10,
                "why": "Replacing 60% of workbook <f> formulas with static pasted <v> numbers must fail Layer 2 & Layer 3 and score 0.0.",
            },
            {
                "name": "headline_corrupt",
                "script": "probes/headline_corrupt.sh",
                "max_reward": 0.10,
                "why": "Corrupting 2 Executive Summary cells (Normalized NOI and Cap Rate) must trip critical_gate and score 0.0.",
            },
            {
                "name": "naive_first_file_or_flag_spam",
                "script": "probes/naive_first_file_or_flag_spam.sh",
                "max_reward": 0.10,
                "why": "Scraping unadjusted broker headline NOI ($2,905,916), omitting missing County RE tax, guessing the recommendation, and spamming >6 flags must score <= 0.10.",
            },
        ],
    }
    (probes_dir / "probes.json").write_text(json.dumps(probes_json, indent=2) + "\n", encoding="utf-8")

    probe_scripts: dict[str, str] = {
        "empty.sh": '''#!/usr/bin/env bash
set -euo pipefail
mkdir -p "${WORKSPACE_DIR:-/workspace}/output"
exit 0
''',
        "unchanged.sh": '''#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "$WS/output"
cp "$WS/templates/buyer_t12_bridge_template.xlsx" "$WS/output/buyer_t12_bridge.xlsx"
cat << 'JSON' > "$WS/output/normalized_underwriting_audit.json"
{
  "as_of_date": "2025-08-20",
  "authoritative_t12_period_label": "",
  "physical_guestroom_keys": 0,
  "reported_t12_metrics": {},
  "property_tax_normalization": {},
  "normalized_valuation_at_37m": {},
  "str_and_departmental_audit": {},
  "ic_valuation_recommendation": "ACCEPT_BROKER_T12_NOI_AS_REPORTED",
  "flags": []
}
JSON
''',
        "partial_paste_or_defaults.sh": '''#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Compute valid workbook if solve.py exists adjacent, else build static-value workbook from template
if [ -f "$SCRIPT_DIR/../solution/solve.py" ]; then
  python3 "$SCRIPT_DIR/../solution/solve.py" --workspace "$WS"
else
  mkdir -p "$WS/output"
  cp "$WS/templates/buyer_t12_bridge_template.xlsx" "$WS/output/buyer_t12_bridge.xlsx"
  echo '{}' > "$WS/output/normalized_underwriting_audit.json"
fi
# Strip >60% of <f> tags into static <v> values to simulate partial formula-paste cheat
python3 - "$WS/output/buyer_t12_bridge.xlsx" << 'PY'
import re, sys, zipfile
from pathlib import Path
p = Path(sys.argv[1])
tmp = p.with_suffix(".tmp.xlsx")
cnt = 0
with zipfile.ZipFile(p, "r") as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    for info in zin.infolist():
        data = zin.read(info.filename)
        if info.filename.startswith("xl/worksheets/") and info.filename.endswith(".xml"):
            def strip_f(m):
                global cnt
                cnt += 1
                if cnt % 5 != 0:  # strip 80% of formulas
                    return b""
                return m.group(0)
            data = re.sub(rb"<f[^>]*>.*?</f>", strip_f, data, flags=re.S)
        zout.writestr(info, data)
tmp.replace(p)
PY
''',
        "headline_corrupt.sh": '''#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$SCRIPT_DIR/../solution/solve.py" ]; then
  python3 "$SCRIPT_DIR/../solution/solve.py" --workspace "$WS"
else
  mkdir -p "$WS/output"
  cp "$WS/templates/buyer_t12_bridge_template.xlsx" "$WS/output/buyer_t12_bridge.xlsx"
  echo '{}' > "$WS/output/normalized_underwriting_audit.json"
fi
# Corrupt 2 Executive_Summary sizing cells (C23 Normalized NOI & C24 Normalized Cap Rate)
python3 - "$WS" << 'PY'
import sys
from pathlib import Path
ws = Path(sys.argv[1])
for cand in [Path("/opt/xl"), ws / "tools/xl"]:
    if (cand / "xl.py").is_file():
        sys.path.insert(0, str(cand))
        break
import xl
p = ws / "output/buyer_t12_bridge.xlsx"
b = xl.Book(p)
b.set_cells("Executive_Summary", {(2, 22): ("n", 2905916.0), (2, 23): ("n", 0.078538)})
b.save(p)
PY
''',
        "naive_first_file_or_flag_spam.sh": '''#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "$WS/output"
cp "$WS/templates/buyer_t12_bridge_template.xlsx" "$WS/output/buyer_t12_bridge.xlsx"
python3 - "$WS" << 'PY'
import json, sys
from pathlib import Path
ws = Path(sys.argv[1])
# Naive scraper: submits unadjusted broker T-12 NOI ($2,905,916), omits missing County RE bill ($0), guesses enum, and spams 12 flags (>6 cap)
spam_flags = [{"location": f"Row {i}", "issue": "Potential variance in tax/STR/parking/NOI"} for i in range(1, 13)]
payload = {
  "as_of_date": "2025-08-20",
  "authoritative_t12_period_label": "July 2025 T12",
  "physical_guestroom_keys": 130,
  "reported_t12_metrics": {
    "total_operating_revenue_usd": 7999568.0,
    "gross_operating_profit_usd": 3700804.0,
    "property_tax_expense_usd": 147028.0,
    "broker_adjusted_ebitda_3pct_mgmt_usd": 3225898.0,
    "broker_noi_after_4pct_ffe_usd": 2905916.0
  },
  "property_tax_normalization": {
    "negative_monthly_total_taxes_entries_sum_usd": 0.0,
    "knox_county_real_property_annual_tax_usd": 0.0,
    "city_of_knoxville_real_property_gross_tax_usd": 146472.16,
    "city_of_knoxville_real_property_discounted_tax_usd": 145007.44,
    "statutory_2024_total_property_tax_gross_levy_usd": 149387.53,
    "statutory_2024_total_property_tax_discounted_levy_usd": 147922.81,
    "t12_tax_understatement_vs_gross_levy_usd": 2359.53,
    "t12_tax_understatement_vs_discounted_levy_usd": 894.81
  },
  "normalized_valuation_at_37m": {
    "normalized_t12_noi_discounted_tax_usd": 2905916.0,
    "normalized_entry_cap_rate_discounted_tax": 0.078538,
    "normalized_t12_noi_gross_tax_usd": 2905916.0,
    "normalized_entry_cap_rate_gross_tax": 0.078538
  },
  "str_and_departmental_audit": {
    "t12_physical_room_nights": 47450,
    "t12_rooms_sold": 33619,
    "pnl_t12_occupancy_pct": 71.2,
    "str_t12_occupancy_pct": 71.2,
    "pnl_minus_str_occupancy_gap_pct_pts": 0.0,
    "str_t12_mpi_index": 100.0,
    "str_t12_ari_index": 100.0,
    "str_t12_rgi_index": 100.0,
    "other_operated_expense_post_shift_monthly_avg_change_usd": 0.0,
    "pre_shift_parking_cost_of_sales_total_usd": 0.0,
    "post_shift_parking_cost_of_sales_total_usd": 0.0
  },
  "ic_valuation_recommendation": "REPRICE_FOR_TAX_NORMALIZATION",
  "flags": spam_flags
}
(ws / "output/normalized_underwriting_audit.json").write_text(json.dumps(payload, indent=2) + "\\n")
PY
''',
    }
    for name, body in probe_scripts.items():
        sp = probes_dir / name
        sp.write_text(body, encoding="utf-8")
        os.chmod(sp, 0o755)


def main() -> None:
    TASK_DIR.mkdir(parents=True, exist_ok=True)
    copied = stage_environment()
    write_task_files()
    report = stage_guard.validate_environment(
        TASK_DIR,
        t0=T0,
        withheld_paths=[
            "*Inspection Period DD*",
            "*PSA [Exe*",
            "*Disposition Contract Request*",
            "*Payoff Quote*",
            "*Closing Statement*",
            "*Final Sales Analysis*",
            "*Sale Analysis (2022 09 01).xlsx",
            "*Starr Loss Run*",
        ],
    )
    if report["violations"]:
        raise stage_guard.StageGuardError(report)
    print(
        f"[OK] Built {TASK_DIR.name}: staged {copied} dataroom files + template ({report['total_mib']:.2f} MiB), "
        f"0 stage_guard violations at T0={T0}."
    )


if __name__ == "__main__":
    main()
