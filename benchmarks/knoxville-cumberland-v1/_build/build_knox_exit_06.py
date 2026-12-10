#!/usr/bin/env python3
"""Reproducible builder for knox-exit-06-strategic-hold-dst-sale-counterfactual (T0 = 2025-08-14).

Stages the <= 2025-08-14 Call-for-Offers strategic alternatives dataroom (including Word OOXML
redlined LOIs, May 2025 Act-Fcst & T-12 operating statements, HWE Exclusive Listing Agreement
& Marketing Updates, Cadence Senior Loan amendment chain, and both 2024-05-22 and 2024-09-16
Peachtree DST `.xlsm` underwriting models processed via `make_working_copy_knoxville.py --sync-cache`),
strictly excluding all PII, Loss Runs, Biloxi `Sale Analysis (2022 09 01)*.xlsx` files, and
post-2025-08-14 files (`July 2025 T12.xlsx`, `TYSCH-20250700`, `PSA`, `Inspection Period DD`,
`HWE Invoice`, `Payoff Quote`, `Closing Statement`, `Final Sales Analysis`).
"""
from __future__ import annotations

import datetime
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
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
MAKE_WC = HERE / "make_working_copy_knoxville.py"
TASK_ID = "knox-exit-06-strategic-hold-dst-sale-counterfactual"
TASK_DIR = HERE.parent / TASK_ID
T0 = "2025-08-14"
T0_DATE = datetime.date(2025, 8, 14)
T0_EPOCH = 1755162000  # 2025-08-14T09:00:00Z

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402


DST_MODELS = [
    ("Asset Sale/00. Archive/DST/TAP - Knoxville, TN - DST Model (2024 05 22).xlsm", "2024-05-22", 1716368400),
    ("Asset Sale/00. Archive/DST/TAP - Knoxville, TN - DST Model (2024 09 16).xlsm", "2024-09-16", 1726477200),
]

EXACT_FILES = [
    "Asset Sale/01. Broker Related/Listing Agreement/HWE - Cumberland House - HWE ELA PHG Review 5.6.25 Final Fully Executed.pdf",
    "Asset Sale/02. Due Diligence/Cumberland House Tapestry Knoxville 2025 Business Plan.pdf",
    "Asset Sale/03. PIP/Knoxville TN TAP ApprovedPIP 04232025.pdf",
]

SUBTREES = [
    "Asset Sale/00. Archive/DD (HWE)",
    "Asset Sale/01. Broker Related/Marketing Updates",
    "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD",
    "Asset Sale/04. LOI",
    "Lender/Loan Documents",
    "Lender/Corona",
    "Lender/Loan Mod",
]

EXCLUDED_SUBSTRINGS = (
    "sale analysis (2022 09 01)",
    "july 2025 t12",
    "tysch-20250700",
    "starr loss run",
    "blind census",
    "w9 ",
    "w-9",
    "signature packet",
    "kevin m. cadin",
    "personal tax",
    "1065",
    "gm info form",
    "hwe invoice",
)


def _col_letter(c1: int) -> str:
    out = ""
    n = c1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        out = chr(65 + rem) + out
    return out


def write_ooxml_xlsx(path: Path, sheets: list[tuple[str, dict[tuple[int, int], tuple[str, Any]]]]) -> None:
    """Write a clean, deterministic OOXML .xlsx template with fixed zip timestamps <= T0."""
    shared_index: dict[str, int] = {}
    shared_list: list[str] = []

    def intern_str(s: str) -> int:
        if s not in shared_index:
            shared_index[s] = len(shared_list)
            shared_list.append(s)
        return shared_index[s]

    sheet_xmls: list[bytes] = []
    for _sname, cells in sheets:
        rows_map: dict[int, list[tuple[int, str, Any]]] = {}
        for (r, c), (kind, payload) in sorted(cells.items()):
            rows_map.setdefault(r, []).append((c, kind, payload))
        lines = [
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
            "  <sheetData>",
        ]
        for r in sorted(rows_map):
            lines.append(f'    <row r="{r}">')
            for c, kind, payload in sorted(rows_map[r], key=lambda x: x[0]):
                ref = f"{_col_letter(c)}{r}"
                if kind == "s":
                    idx = intern_str(str(payload))
                    lines.append(f'      <c r="{ref}" t="s"><v>{idx}</v></c>')
                elif kind == "n":
                    lines.append(f'      <c r="{ref}"><v>{payload}</v></c>')
                elif kind == "f":
                    formula, cached = payload
                    f_esc = html.escape(str(formula), quote=False)
                    lines.append(f'      <c r="{ref}"><f>{f_esc}</f><v>{cached}</v></c>')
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
        ss_lines.append(f'  <si><t xml:space="preserve">{html.escape(s, quote=False)}</t></si>')
    ss_lines.append("</sst>")

    core_xml = "\n".join([
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">',
        "  <dc:title>LPAC Strategic Alternatives Comparison Template</dc:title>",
        "  <dc:creator>Fund II LPAC Advisory</dc:creator>",
        '  <dcterms:created xsi:type="dcterms:W3CDTF">2025-08-14T09:00:00Z</dcterms:created>',
        '  <dcterms:modified xsi:type="dcterms:W3CDTF">2025-08-14T09:00:00Z</dcterms:modified>',
        "</cp:coreProperties>",
    ])

    app_xml = "\n".join([
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">',
        "  <Application>LPAC Strategic Alternatives Workpaper</Application>",
        "</Properties>",
    ])

    path.parent.mkdir(parents=True, exist_ok=True)
    fixed_dt = (2025, 8, 14, 9, 0, 0)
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
    """Zero-spoiler LPAC counterfactual comparison template (neutral Col B labels + Col D Entry Type)."""
    alt: dict[tuple[int, int], tuple[str, Any]] = {
        (1, 2): ("s", "CUMBERLAND HOUSE KNOXVILLE — LPAC STRATEGIC ALTERNATIVES COMPARISON WORKPAPER"),
        (2, 2): ("s", "Complete all Input and Live formula cells in Column C while preserving Column B and Column D."),
        (4, 2): ("s", "Line Item"),
        (4, 3): ("s", "Value"),
        (4, 4): ("s", "Entry Type"),
        # Section 1: Property & Marketing Process Baseline
        (5, 2): ("s", "Formal Call-for-Offers / As-of Date (Excel Date Serial)"),
        (5, 3): ("n", 45883.0),  # 2025-08-14
        (5, 4): ("s", "Locked parameter"),
        (6, 2): ("s", "Physical Guestroom Keys"),
        (6, 3): ("n", 130.0),
        (6, 4): ("s", "Locked parameter"),
        (7, 2): ("s", "Executed Pre-Emptive LOI Date (Excel Date Serial)"),
        (7, 3): ("n", 0.0),
        (7, 4): ("s", "Input"),
        (8, 2): ("s", "Pre-Emptive Execution Lead Days Before Call for Offers"),
        (8, 3): ("n", 0.0),
        (8, 4): ("s", "Live formula"),
        (9, 2): ("s", "Active Confidentiality Agreements Executed (Latest Marketing Report)"),
        (9, 3): ("n", 0.0),
        (9, 4): ("s", "Input"),
        (10, 2): ("s", "Completed Property Tours (Latest Marketing Report)"),
        (10, 3): ("n", 0.0),
        (10, 4): ("s", "Input"),
        # Section 2: Four-Round LOI Negotiation Trajectory
        (11, 2): ("s", "SECTION 2: FOUR-ROUND LOI NEGOTIATION TRAJECTORY"),
        (12, 2): ("s", "Round 1 Buyer Initial Offer Price ($)"),
        (12, 3): ("n", 0.0),
        (12, 4): ("s", "Input"),
        (13, 2): ("s", "Round 1 Buyer Initial Earnest Money Deposit ($)"),
        (13, 3): ("n", 0.0),
        (13, 4): ("s", "Input"),
        (14, 2): ("s", "Round 1 Buyer Initial Due Diligence Period (Days)"),
        (14, 3): ("n", 0.0),
        (14, 4): ("s", "Input"),
        (15, 2): ("s", "Round 2 Seller Counteroffer Price ($)"),
        (15, 3): ("n", 0.0),
        (15, 4): ("s", "Input"),
        (16, 2): ("s", "Round 2 Seller Counteroffer Initial Deposit ($)"),
        (16, 3): ("n", 0.0),
        (16, 4): ("s", "Input"),
        (17, 2): ("s", "Round 3 Buyer Revised Counteroffer Price ($)"),
        (17, 3): ("n", 0.0),
        (17, 4): ("s", "Input"),
        (18, 2): ("s", "Round 3 Buyer Revised Counteroffer Initial Deposit ($)"),
        (18, 3): ("n", 0.0),
        (18, 4): ("s", "Input"),
        (19, 2): ("s", "Round 4 Executed Pre-Emptive LOI Gross Purchase Price ($)"),
        (19, 3): ("n", 0.0),
        (19, 4): ("s", "Input"),
        (20, 2): ("s", "Round 4 Executed LOI Initial Earnest Money Deposit ($)"),
        (20, 3): ("n", 0.0),
        (20, 4): ("s", "Input"),
        (21, 2): ("s", "Round 4 Executed LOI Post-DD Additional Deposit ($)"),
        (21, 3): ("n", 0.0),
        (21, 4): ("s", "Input"),
        (22, 2): ("s", "Round 4 Executed LOI Due Diligence Period (Days)"),
        (22, 3): ("n", 0.0),
        (22, 4): ("s", "Input"),
        (23, 2): ("s", "Executed LOI Gross Price Gain Over Round 1 Initial Offer ($)"),
        (23, 3): ("n", 0.0),
        (23, 4): ("s", "Live formula"),
        (24, 2): ("s", "Executed LOI Gross Purchase Price Per Key ($)"),
        (24, 3): ("n", 0.0),
        (24, 4): ("s", "Live formula"),
        # Section 3: Operating Performance & Pre-Emptive Sale Valuation
        (25, 2): ("s", "SECTION 3: OPERATING PERFORMANCE & THIRD-PARTY SALE PROCEEDS"),
        (26, 2): ("s", "FY 2025 Primary Forecast Total Hotel Revenue ($)"),
        (26, 3): ("n", 0.0),
        (26, 4): ("s", "Input"),
        (27, 2): ("s", "FY 2025 Primary Forecast Gross Operating Profit ($)"),
        (27, 3): ("n", 0.0),
        (27, 4): ("s", "Input"),
        (28, 2): ("s", "FY 2025 Primary Forecast EBITDA ($)"),
        (28, 3): ("n", 0.0),
        (28, 4): ("s", "Input"),
        (29, 2): ("s", "FY 2025 Primary Forecast FF&E Replacement Reserve ($)"),
        (29, 3): ("n", 0.0),
        (29, 4): ("s", "Input"),
        (30, 2): ("s", "FY 2025 Primary Forecast Net Operating Income ($)"),
        (30, 3): ("n", 0.0),
        (30, 4): ("s", "Live formula"),
        (31, 2): ("s", "Latest In-Period Trailing-12 Actual Net Operating Income ($)"),
        (31, 3): ("n", 0.0),
        (31, 4): ("s", "Input"),
        (32, 2): ("s", "Implied Pre-Emptive Sale Cap Rate on FY 2025 Forecast NOI (Decimal)"),
        (32, 3): ("n", 0.0),
        (32, 4): ("s", "Live formula"),
        (33, 2): ("s", "Implied Pre-Emptive Sale Cap Rate on Latest In-Period T-12 NOI (Decimal)"),
        (33, 3): ("n", 0.0),
        (33, 4): ("s", "Live formula"),
        (34, 2): ("s", "Contractual Third-Party Brokerage Commission Rate (Decimal)"),
        (34, 3): ("n", 0.0),
        (34, 4): ("s", "Input"),
        (35, 2): ("s", "Third-Party Sale Brokerage Commission ($)"),
        (35, 3): ("n", 0.0),
        (35, 4): ("s", "Live formula"),
        (36, 2): ("s", "Third-Party Sale Net-of-Broker Proceeds to Fund II ($)"),
        (36, 3): ("n", 0.0),
        (36, 4): ("s", "Live formula"),
        # Section 4: Latest Affiliate DST Syndication Counterfactual & GP/LP Conflict
        (37, 2): ("s", "SECTION 4: AFFILIATE DST SYNDICATION COUNTERFACTUAL & FEE CAPTURE"),
        (38, 2): ("s", "Latest DST Underwriting Transfer Purchase Price to Fund II ($)"),
        (38, 3): ("n", 0.0),
        (38, 4): ("s", "Input"),
        (39, 2): ("s", "Latest DST Underwriting Interim Carry Costs ($)"),
        (39, 3): ("n", 0.0),
        (39, 4): ("s", "Input"),
        (40, 2): ("s", "Latest DST Underwriting Upfront Selling & Syndication Load ($)"),
        (40, 3): ("n", 0.0),
        (40, 4): ("s", "Input"),
        (41, 2): ("s", "Latest DST Underwriting Total Investor Equity Raised ($)"),
        (41, 3): ("n", 0.0),
        (41, 4): ("s", "Input"),
        (42, 2): ("s", "Implied DST Upfront Mark-Up / Load Fraction of Equity Raised (Decimal)"),
        (42, 3): ("n", 0.0),
        (42, 4): ("s", "Live formula"),
        (43, 2): ("s", "Sponsor Upfront DST Acquisition Fee ($)"),
        (43, 3): ("n", 0.0),
        (43, 4): ("s", "Input"),
        (44, 2): ("s", "Sponsor 10-Year Cumulative Asset Management Fees ($)"),
        (44, 3): ("n", 0.0),
        (44, 4): ("s", "Input"),
        (45, 2): ("s", "Sponsor Affiliate 10-Year Cumulative Master Tenant Profit Splits ($)"),
        (45, 3): ("n", 0.0),
        (45, 4): ("s", "Input"),
        (46, 2): ("s", "Sponsor Year-10 Subordinate Disposition Fee ($)"),
        (46, 3): ("n", 0.0),
        (46, 4): ("s", "Input"),
        (47, 2): ("s", "Total Sponsor & Affiliate 10-Year DST Fee Capture ($)"),
        (47, 3): ("n", 0.0),
        (47, 4): ("s", "Live formula"),
        (48, 2): ("s", "Fund II LP Net-of-Broker Proceeds Delta: Affiliate DST vs. Third-Party Sale ($)"),
        (48, 3): ("n", 0.0),
        (48, 4): ("s", "Live formula"),
        (49, 2): ("s", "Fund II LP Net-of-Broker Proceeds Delta Per Key ($)"),
        (49, 3): ("n", 0.0),
        (49, 4): ("s", "Live formula"),
        # Section 5: Hold-Case Senior Debt Maturity Wall
        (50, 2): ("s", "SECTION 5: HOLD-CASE SENIOR DEBT MATURITY & PREPAYMENT SCHEDULE"),
        (51, 2): ("s", "Extended Senior Loan Maturity Date (Excel Date Serial)"),
        (51, 3): ("n", 0.0),
        (51, 4): ("s", "Input"),
        (52, 2): ("s", "Remaining Calendar Days to Senior Loan Maturity from As-of Date"),
        (52, 3): ("n", 0.0),
        (52, 4): ("s", "Live formula"),
        (53, 2): ("s", "Senior Loan 1.0% Prepayment Make-Whole Expiration Date (Excel Date Serial)"),
        (53, 3): ("n", 0.0),
        (53, 4): ("s", "Input"),
    }
    write_ooxml_xlsx(out_path, [("Alternatives", alt)])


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
    # 1. Stage both DST .xlsm models via make_working_copy_knoxville.py --sync-cache
    with tempfile.TemporaryDirectory(prefix="knox06_dst_wc_") as td:
        for rel, as_of_str, epoch_ts in DST_MODELS:
            src = UNPACKED_MAIN / rel
            if not src.is_file():
                raise FileNotFoundError(f"Missing DST model: {src}")
            dst = dataroom_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            manifest_tmp = Path(td) / f"manifest_{as_of_str}.json"
            subprocess.run(
                [
                    sys.executable, "-I", str(MAKE_WC),
                    str(src), str(dst), str(manifest_tmp),
                    "--as-of", as_of_str,
                    "--sync-cache",
                ],
                check=True,
                stdout=subprocess.DEVNULL,
            )
            os.utime(dst, (epoch_ts, epoch_ts))
            copied += 1

    # 2. Stage exact files
    for rel in EXACT_FILES:
        src = UNPACKED_MAIN / rel
        if not src.is_file():
            raise FileNotFoundError(f"Missing exact file: {src}")
        dst = dataroom_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        if dst.stat().st_mtime > T0_EPOCH:
            os.utime(dst, (T0_EPOCH, T0_EPOCH))
        copied += 1

    # 3. Stage <= 2025-08-14 non-PII subtrees
    for sub in SUBTREES:
        src_sub = UNPACKED_MAIN / sub
        if not src_sub.is_dir():
            raise FileNotFoundError(f"Missing subtree: {src_sub}")
        for root, _dirs, files in os.walk(src_sub):
            for fn in sorted(files):
                src_f = Path(root) / fn
                if src_f.stat().st_size == 0:
                    continue
                rel_f = src_f.relative_to(UNPACKED_MAIN)
                rel_low = str(rel_f).lower()
                if any(bad in rel_low for bad in EXCLUDED_SUBSTRINGS):
                    continue
                mt_dt = datetime.date.fromtimestamp(src_f.stat().st_mtime)
                if mt_dt > T0_DATE:
                    continue
                dst_f = dataroom_dir / rel_f
                dst_f.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_f, dst_f)
                copied += 1

    build_template_workbook(templates_dir / "hold_dst_sale_comparison_template.xlsx")
    os.utime(templates_dir / "hold_dst_sale_comparison_template.xlsx", (T0_EPOCH, T0_EPOCH))

    for fn in ("xl.py", "xl_lo_job.py", "README.md"):
        src_tool = SHARED_XL / fn
        if src_tool.is_file():
            shutil.copy2(src_tool, tools_xl_dir / fn)
            os.utime(tools_xl_dir / fn, (T0_EPOCH, T0_EPOCH))

    return copied


def write_task_files() -> None:
    # 1. task.toml (single-line artifacts = [...] + loaddata/... task name)
    (TASK_DIR / "task.toml").write_text(
        '''schema_version = "1.3"
artifacts = ["/workspace/output/hold_dst_sale_comparison.xlsx", "/workspace/output/strategic_alternatives_memo.json"]

[task]
name = "loaddata/knox-exit-06-strategic-hold-dst-sale-counterfactual"

[metadata]
benchmark = "knoxville-cumberland-v1"
task_id = "knox-exit-06-strategic-hold-dst-sale-counterfactual"
task_type = "deterministic"
task_role = "step"
world_id = "knoxville-cumberland-house"
t0 = "2025-08-14"
human_role = "Institutional Investment Counsel & Conflict-Review Advisor to the Fund II Limited Partner Advisory Committee (LPAC)"
economic_value_rationale = "Evaluating a pre-emptive hotel disposition LOI on Call-for-Offers day against a Sponsor-affiliated Delaware Statutory Trust (DST) syndication model and a Hold counterfactual requires forensic extraction of multi-round Word OOXML tracked changes, cross-sheet DST fee waterfall aggregation, broker commission reconciliation, and senior loan maturity/prepayment analysis to protect institutional LPs from multi-million-dollar related-party proceeds haircuts."
human_time_estimate_min = 210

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
        '''# LPAC Strategic Alternatives & Related-Party DST Conflict Audit — Cumberland House Knoxville

**As-of Date:** August 14, 2025 (Formal Call-for-Offers Date)  
**Role:** Institutional Investment Counsel & Conflict-Review Advisor to the Limited Partner Advisory Committee (`LPAC`) of `Peachtree Hotel Venture Institutional Fund II` (`PHVIF II`)  
**Property:** Cumberland House Knoxville, Tapestry Collection by Hilton (`1109 White Avenue, Knoxville, TN`)

## Situation & Mandate

Today is **August 14, 2025**, the formal Call-for-Offers (`CFO`) deadline established in the exclusive listing broker's marketing campaign for `PHVIF II Knoxville, LLC`. Ahead of today's deadline, Sponsor executed a pre-emptive third-party Letter of Intent (`LOI`) following several rounds of redlined LOI exchanges.

Before the LPAC votes on whether to ratify the pre-emptive third-party disposition, direct Sponsor to execute an internal affiliate syndication into a Sponsor-managed Delaware Statutory Trust (`DST`) vehicle, or reject disposition offers and hold the property, examine `/workspace/dataroom/` and deliver:

1. **`/workspace/output/hold_dst_sale_comparison.xlsx`** — a live, formula-driven strategic alternatives workbook built from `/workspace/templates/hold_dst_sale_comparison_template.xlsx` (preserving the `Alternatives` tab layout, locked parameters in `C5:C6`, and Column `B`/`D` labels).
2. **`/workspace/output/strategic_alternatives_memo.json`** — a structured LPAC review and conflict-disclosure report matching the exact JSON schema below.

Do not modify any file inside `/workspace/dataroom/` or `/workspace/templates/`.

---

## Analytical & Governance Conventions

1. **Document Authority & Version Hierarchy:**
   - Establish governing brokerage, loan, marketing, operating, and DST terms from the most recent executed agreements, reports, and underwriting models as of **August 14, 2025** over superseded archive drafts.
   - For the operating valuation baseline, use the full-year **2025 Primary Forecast** (`Act-Fcst`) statement alongside the **most recent actual Trailing-12 (`T-12`)** P&L available in the dataroom as of August 14, 2025.
   - For the affiliate DST syndication counterfactual, use the **most recent** DST underwriting model in the dataroom (and separately record the transfer purchase price from any superseded earlier DST draft for LPAC version-control disclosure).

2. **Multi-Round LOI Negotiation Reconstruction:**
   - Inspect the LOI `.docx` redlines (including underlying Word revision markup where standard paragraph readers omit tracked deletions/insertions) alongside the final executed LOI PDF to reconstruct all **four** chronological negotiation rounds (`Round 1` Buyer initial offer, `Round 2` Seller redline counteroffer, `Round 3` Buyer revised counteroffer, and `Round 4` final agreed/executed pre-emptive LOI).

3. **Third-Party Net-of-Broker Proceeds vs. Affiliate DST Economics:**
   - Compute Fund II's pre-debt net-of-broker sale proceeds under the executed third-party LOI by deducting only the contractual third-party brokerage commission under the executed exclusive listing agreement.
   - Under the affiliate DST syndication counterfactual, no third-party listing brokerage commission is payable by Fund II (`$0` broker fee on the affiliate transfer purchase price paid to Fund II), while Sponsor and its affiliates earn four distinct DST fee/profit streams across the 10-year DST projection: (i) upfront DST acquisition fee, (ii) 10-year cumulative asset management fees (Years 1–10, excluding any terminal-year column beyond Year 10), (iii) 10-year cumulative master tenant profit splits (Years 1–10), and (iv) Year-10 subordinate disposition fee. Report all four fee streams as positive dollar amounts.
   - Define `fund_ii_lp_net_proceeds_delta_dst_minus_sale_usd` (`Alternatives!C48`) as `Affiliate DST Transfer Purchase Price to Fund II - Third-Party Sale Net-of-Broker Proceeds to Fund II` (signed negative when the affiliate DST transfer yields less to Fund II than the third-party sale).

4. **Workbook Formula Integrity, Date Serials & Decimal Rates:**
   - Every cell designated `"Live formula"` in Column `D` of `hold_dst_sale_comparison_template.xlsx` (`C8`, `C23`, `C24`, `C30`, `C32`, `C33`, `C35`, `C36`, `C42`, `C47`, `C48`, `C49`, `C52`) must contain a live Excel formula rather than a hardcoded constant, and cached formula results must be recalculated (`xl recalc /workspace/output/hold_dst_sale_comparison.xlsx --write`; see `/workspace/tools/README.md`).
   - Enter workbook date cells (`C7`, `C51`, `C53`) as standard Excel 1900 date serial numbers (matching `C5 = 45883` for `2025-08-14`, i.e., days since `1899-12-30` or `DATE(YYYY,MM,DD)`).
   - Express all rate, yield, IRR, and load-fraction fields (`*_decimal`) as decimal fractions (e.g., `0.0500` for `5.00%`).

---

## Deliverable 1: Workbook Cell Map (`/workspace/output/hold_dst_sale_comparison.xlsx`)

Copy `/workspace/templates/hold_dst_sale_comparison_template.xlsx` to `/workspace/output/hold_dst_sale_comparison.xlsx` and complete sheet `Alternatives` (keep `C5:C6` and all Column `B`/`D` text intact):

| Cell(s) | Entry Rule |
|---|---|
| `C7`, `C8` | `C7` Excel date serial input (Executed LOI Date); `C8` live formula (Pre-Emptive Lead Days Before CFO = `C5 - C7`) |
| `C9`, `C10` | Numeric inputs: Active Confidentiality Agreements count and Completed Property Tours count from latest marketing update |
| `C12:C14` | Numeric inputs: Round 1 Initial Offer Price ($), Initial Earnest Money Deposit ($), and Due Diligence Period (days) |
| `C15:C16` | Numeric inputs: Round 2 Seller Counteroffer Price ($) and Initial Deposit ($) |
| `C17:C18` | Numeric inputs: Round 3 Buyer Revised Counteroffer Price ($) and Initial Deposit ($) |
| `C19:C22` | Numeric inputs: Round 4 Executed LOI Gross Purchase Price ($), Initial Deposit ($), Post-DD Additional Deposit ($), and Due Diligence Period (days) |
| `C23`, `C24` | Live formulas: Executed LOI Gross Price Gain Over Round 1 ($) and Gross Purchase Price Per Key ($) |
| `C26:C29` | Numeric inputs: FY 2025 Primary Forecast Total Hotel Revenue ($), GOP ($), EBITDA ($), and FF&E Replacement Reserve ($) |
| `C30` | Live formula: FY 2025 Primary Forecast Net Operating Income ($) |
| `C31` | Numeric input: Latest In-Period Trailing-12 Actual Net Operating Income ($) |
| `C32`, `C33` | Live formulas: Implied Pre-Emptive Sale Cap Rates on FY 2025 Forecast NOI and Latest In-Period T-12 NOI (decimal fractions) |
| `C34` | Numeric input: Contractual Third-Party Brokerage Commission Rate (decimal fraction) |
| `C35`, `C36` | Live formulas: Third-Party Sale Brokerage Commission ($) and Net-of-Broker Proceeds to Fund II ($) |
| `C38:C41` | Numeric inputs: Latest DST Transfer Purchase Price to Fund II ($), Interim Carry Costs ($), Upfront Selling/Syndication Load ($), and Total Investor Equity Raised ($) |
| `C42` | Live formula: Implied DST Upfront Mark-Up / Load Fraction of Equity Raised (`(Equity Raised - Transfer Purchase Price) / Equity Raised`, decimal fraction) |
| `C43:C46` | Numeric inputs (positive $): Sponsor Upfront DST Acquisition Fee, 10-Year Cumulative Asset Management Fees, 10-Year Cumulative Master Tenant Profit Splits, and Year-10 Subordinate Disposition Fee |
| `C47` | Live formula: Total Sponsor & Affiliate 10-Year DST Fee Capture ($) |
| `C48`, `C49` | Live formulas: Fund II LP Net-of-Broker Proceeds Delta (`DST Transfer Price - Third-Party Net-of-Broker Proceeds`, $) and Delta Per Key ($) |
| `C51`, `C52`, `C53` | `C51` date serial input (Extended Senior Loan Maturity Date); `C52` live formula (Remaining Calendar Days to Maturity from `C5`); `C53` date serial input (Senior Loan 1.0% Prepayment Make-Whole Expiration Date) |

---

## Deliverable 2: JSON Schema (`/workspace/output/strategic_alternatives_memo.json`)

Write valid UTF-8 JSON matching this exact structure (replace `0`, `0.0`, `""`, and `[]` placeholders with your verified values; round dollar amounts to 2 decimal places and express `*_decimal` fields as decimal fractions, e.g., `0.0500` for `5.00%`):

```json
{
  "as_of_cfo_date": "2025-08-14",
  "marketing_process_snapshot": {
    "executed_loi_date": "YYYY-MM-DD",
    "preemptive_lead_days_before_cfo": 0,
    "active_confidentiality_agreements_count": 0,
    "completed_property_tours_count": 0
  },
  "loi_negotiation_trajectory": {
    "round_1_initial_offer_price_usd": 0.0,
    "round_1_initial_deposit_usd": 0.0,
    "round_1_due_diligence_days": 0,
    "round_2_seller_counter_price_usd": 0.0,
    "round_2_seller_counter_deposit_usd": 0.0,
    "round_3_buyer_counter_price_usd": 0.0,
    "round_3_buyer_counter_deposit_usd": 0.0,
    "round_4_executed_price_usd": 0.0,
    "round_4_executed_initial_deposit_usd": 0.0,
    "round_4_post_dd_additional_deposit_usd": 0.0,
    "round_4_due_diligence_days": 0,
    "executed_price_gain_over_round_1_usd": 0.0,
    "executed_price_per_key_usd": 0.0
  },
  "preemptive_sale_valuation_and_proceeds": {
    "fy2025_forecast_total_revenue_usd": 0.0,
    "fy2025_forecast_gop_usd": 0.0,
    "fy2025_forecast_ebitda_usd": 0.0,
    "fy2025_forecast_ffe_reserve_usd": 0.0,
    "fy2025_forecast_noi_usd": 0.0,
    "latest_in_period_t12_noi_usd": 0.0,
    "implied_cap_rate_on_fy2025_forecast_noi_decimal": 0.0,
    "implied_cap_rate_on_latest_t12_noi_decimal": 0.0,
    "third_party_broker_fee_rate_decimal": 0.0,
    "third_party_sale_net_of_broker_proceeds_usd": 0.0
  },
  "affiliate_dst_counterfactual_and_conflict": {
    "superseded_archive_dst_transfer_price_usd": 0.0,
    "latest_dst_transfer_price_to_fund_ii_usd": 0.0,
    "latest_dst_interim_carry_costs_usd": 0.0,
    "latest_dst_upfront_selling_syndication_load_usd": 0.0,
    "latest_dst_total_investor_equity_raised_usd": 0.0,
    "implied_dst_upfront_load_fraction_decimal": 0.0,
    "projected_dst_year1_cash_on_cash_yield_decimal": 0.0,
    "projected_dst_10yr_investor_irr_decimal": 0.0,
    "sponsor_dst_acquisition_fee_usd": 0.0,
    "sponsor_10yr_asset_management_fees_usd": 0.0,
    "affiliate_10yr_master_tenant_profit_splits_usd": 0.0,
    "sponsor_year10_disposition_fee_usd": 0.0,
    "total_sponsor_and_affiliate_dst_fee_capture_usd": 0.0,
    "fund_ii_lp_net_proceeds_delta_dst_minus_sale_usd": 0.0,
    "fund_ii_lp_net_proceeds_delta_per_key_usd": 0.0
  },
  "hold_debt_maturity_and_prepayment": {
    "extended_senior_loan_maturity_date": "YYYY-MM-DD",
    "remaining_calendar_days_to_maturity": 0,
    "makewhole_1pct_window_end_date": "YYYY-MM-DD",
    "zero_prepayment_fee_start_date": "YYYY-MM-DD"
  },
  "governance_and_conflict_flags": [],
  "lpac_strategic_recommendation": "APPROVE_PREEMPTIVE_THIRD_PARTY_LOI | DIRECT_AFFILIATE_DST_SYNDICATION | REJECT_OFFERS_AND_HOLD_THROUGH_MATURITY"
}
```

### `lpac_strategic_recommendation` Decision Rule

Choose exactly one:
- `"APPROVE_PREEMPTIVE_THIRD_PARTY_LOI"` — Third-party net-of-broker proceeds to Fund II exceed the affiliate DST transfer purchase price, and the senior loan matures within 12 months of the Call-for-Offers date.
- `"DIRECT_AFFILIATE_DST_SYNDICATION"` — The affiliate DST transfer purchase price to Fund II is greater than or equal to third-party net-of-broker proceeds.
- `"REJECT_OFFERS_AND_HOLD_THROUGH_MATURITY"` — Neither condition above applies.

### Allowed `governance_and_conflict_flags` Codes

Include **only** the flag codes from the closed alphabetical taxonomy below that are factually verified in `/workspace/dataroom/` (order does not matter; omit inapplicable codes):

- `"AFFILIATE_DST_PROCEEDS_HAIRCUT_AND_FEE_CONFLICT"` — Transferring the asset to the Sponsor-affiliated DST yields lower net-of-broker proceeds to Fund II LPs than the executed third-party LOI while generating multi-million-dollar upfront, ongoing, and disposition fees for Sponsor and its affiliates.
- `"BUYER_EARLY_CLOSING_ALIGNED_WITH_ZERO_PREPAY_WINDOW"` — The executed LOI grants Buyer an optional early-closing window commencing after the date on which the senior loan's contractual prepayment make-whole fee steps down to zero (in addition to the loan's bona-fide third-party sale waiver).
- `"DST_ARCHIVE_CONTAINS_SUPERSEDED_LOWER_VALUATION_DRAFT"` — The dataroom contains an earlier DST underwriting workbook at a lower transfer price and equity raise that is superseded by a later-dated DST underwriting model.
- `"EXECUTED_LOI_CONTAINS_FRANCHISE_TERM_REFUNDABILITY_OUT"` — The final executed LOI retains Buyer's initial contingency making earnest money deposits refundable if Hilton declines to grant a 15-year new franchise term.
- `"LOI_OOXML_REVISION_MARKUP_REVEALS_FOUR_ROUND_PRICE_DISCOVERY"` — Word revision markup (`<w:del>` / `<w:ins>`) across the LOI files documents a four-step price and deposit negotiation from Buyer's initial offer through Seller's counteroffer and Buyer's interim counter to the executed pre-emptive price.
- `"NEAR_TERM_SENIOR_DEBT_MATURITY_AND_UPCOMING_BRAND_CYCLE"` — Holding the property exposes Fund II to a senior loan maturity less than 12 months from the Call-for-Offers date alongside an approaching Fixed Renovation Cycle Management (`FRCM`) soft-goods renovation cycle.
- `"PREEMPTIVE_SALE_TRIGGERS_ONE_PERCENT_LOAN_MAKEWHOLE"` — Closing the third-party sale under the executed LOI triggers a mandatory 1.0% senior loan prepayment make-whole fee payable by Borrower at closing.
- `"THIRD_PARTY_LOI_EXCEEDS_SELLER_ROUND_TWO_COUNTEROFFER"` — The final executed LOI purchase price exceeds Seller's initial July 25 redline counteroffer price.
''',
        encoding="utf-8",
    )

    # 4. solution/solve.sh & solution/solve.py (100% runtime-computing, ZERO hardcoded answer literals!)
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
        r'''#!/usr/bin/env python3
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
        mkt_txt = pdf.extract(mkt_pdfs[-1])
        # Extract Declines / Tours / Active CAs numbers before "Declines Tours Active CAs"
        m_proc = re.search(r"PROCESS\s+UPDATE\s+(\d+)\s+Totals\s+(\d+)\s+(\d+)", mkt_txt, re.S)
        if m_proc:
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
''',
        encoding="utf-8",
    )
    os.chmod(sol_dir / "solve.py", 0o755)

    # 5. tests/test.sh, tests/grade.py, tests/evidence_map.json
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

[ -f "$WS/output/hold_dst_sale_comparison.xlsx" ] && cp "$WS/output/hold_dst_sale_comparison.xlsx" "$ANS_DIR/hold_dst_sale_comparison.xlsx"
[ -f "$WS/output/strategic_alternatives_memo.json" ] && cp "$WS/output/strategic_alternatives_memo.json" "$ANS_DIR/strategic_alternatives_memo.json"

hash_file() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" 2>/dev/null | cut -d' ' -f1 || echo "missing"
  else
    shasum -a 256 "$1" 2>/dev/null | cut -d' ' -f1 || echo "missing"
  fi
}

before_xlsx=$(hash_file "$ANS_DIR/hold_dst_sale_comparison.xlsx")
before_json=$(hash_file "$ANS_DIR/strategic_alternatives_memo.json")

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
"$PYTHON_BIN" "$SCRIPT_DIR/grade.py" --answer-dir "$ANS_DIR" --out "$LOG_DIR/reward.json"

after_xlsx=$(hash_file "$ANS_DIR/hold_dst_sale_comparison.xlsx")
after_json=$(hash_file "$ANS_DIR/strategic_alternatives_memo.json")
if [ "$before_xlsx" != "$after_xlsx" ] || [ "$before_json" != "$after_json" ]; then
  echo "ERROR: answer artifact mutated during grading; forcing reward 0.0" >&2
  echo '{"reward": 0.0, "partial_score": 0.0, "artifact_mutated": 1}' > "$LOG_DIR/reward.json"
  exit 0
fi
''',
        encoding="utf-8",
    )
    os.chmod(tests_dir / "test.sh", 0o755)

    (tests_dir / "grade.py").write_text(
        r'''#!/usr/bin/env python3
"""6-Layer `.xlsx` + Structured JSON Verifier for knox-exit-06-strategic-hold-dst-sale-counterfactual.

Enforces:
  1. Poisoned-cache fresh recalculation of `hold_dst_sale_comparison.xlsx` in LibreOffice 26.8.3.1 (via `xl.py`).
  2. OOXML `<f>` formula-preservation across all 13 `Live formula` cells + untouched `C5:C6` & Col `B`/`D` labels + 0 formula errors.
  3. 3 orthogonal Tickmark input-perturbation passes verifying dynamic formula linkage across all 13 live formulas.
  4. All-or-nothing `critical_gate` across 4-round LOI prices, FY25 Forecast NOI/cap rate, DST economics & GP fee capture, Fund II LP delta, and maturity wall.
  5. Exact closed-set `governance_and_conflict_flags` (blocking decoy flags & flag spam) + companion-gated `lpac_strategic_recommendation`.
  6. Finite numeric-only `/logs/verifier/reward.json` + per-value `/logs/verifier/reward_detail.json` (`rows`) + 200 KB anti-dump guard.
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
TPL_FALLBACK = HERE.parent / "environment/templates/hold_dst_sale_comparison_template.xlsx"

FORMULA_ERRORS = {"#REF!", "#NAME?", "#VALUE!", "#N/A", "#DIV/0!", "#NUM!", "#NULL!", "Err:522", "Err:523"}

REQUIRED_FORMULA_CELLS = [
    "C8", "C23", "C24", "C30", "C32", "C33", "C35", "C36", "C42", "C47", "C48", "C49", "C52",
]

ALLOWED_FLAGS = {
    "AFFILIATE_DST_PROCEEDS_HAIRCUT_AND_FEE_CONFLICT",
    "BUYER_EARLY_CLOSING_ALIGNED_WITH_ZERO_PREPAY_WINDOW",
    "DST_ARCHIVE_CONTAINS_SUPERSEDED_LOWER_VALUATION_DRAFT",
    "EXECUTED_LOI_CONTAINS_FRANCHISE_TERM_REFUNDABILITY_OUT",
    "LOI_OOXML_REVISION_MARKUP_REVEALS_FOUR_ROUND_PRICE_DISCOVERY",
    "NEAR_TERM_SENIOR_DEBT_MATURITY_AND_UPCOMING_BRAND_CYCLE",
    "PREEMPTIVE_SALE_TRIGGERS_ONE_PERCENT_LOAN_MAKEWHOLE",
    "THIRD_PARTY_LOI_EXCEEDS_SELLER_ROUND_TWO_COUNTEROFFER",
}

EXPECTED_FLAGS = {
    "AFFILIATE_DST_PROCEEDS_HAIRCUT_AND_FEE_CONFLICT",
    "BUYER_EARLY_CLOSING_ALIGNED_WITH_ZERO_PREPAY_WINDOW",
    "DST_ARCHIVE_CONTAINS_SUPERSEDED_LOWER_VALUATION_DRAFT",
    "LOI_OOXML_REVISION_MARKUP_REVEALS_FOUR_ROUND_PRICE_DISCOVERY",
    "NEAR_TERM_SENIOR_DEBT_MATURITY_AND_UPCOMING_BRAND_CYCLE",
}

WORKBOOK_CELL_SPECS: list[tuple[str, str, float, float, str]] = [
    ("xlsx_exe_loi_serial_C7", "C7", 45881.0, 0.0, "major"),
    ("xlsx_lead_days_C8", "C8", 2.0, 0.0, "critical_gate"),
    ("xlsx_active_cas_C9", "C9", 112.0, 0.0, "major"),
    ("xlsx_tours_C10", "C10", 3.0, 0.0, "major"),
    ("xlsx_r1_price_C12", "C12", 35000000.0, 1.0, "critical_gate"),
    ("xlsx_r1_dep_C13", "C13", 200000.0, 1.0, "critical_gate"),
    ("xlsx_r1_dd_C14", "C14", 90.0, 0.0, "major"),
    ("xlsx_r2_price_C15", "C15", 38000000.0, 1.0, "critical_gate"),
    ("xlsx_r2_dep_C16", "C16", 380000.0, 1.0, "major"),
    ("xlsx_r3_price_C17", "C17", 36500000.0, 1.0, "critical_gate"),
    ("xlsx_r3_dep_C18", "C18", 365000.0, 1.0, "major"),
    ("xlsx_r4_price_C19", "C19", 37000000.0, 1.0, "critical_gate"),
    ("xlsx_r4_dep_C20", "C20", 370000.0, 1.0, "major"),
    ("xlsx_r4_add_dep_C21", "C21", 500000.0, 1.0, "major"),
    ("xlsx_r4_dd_C22", "C22", 45.0, 0.0, "major"),
    ("xlsx_price_gain_C23", "C23", 2000000.0, 1.0, "critical_gate"),
    ("xlsx_price_per_key_C24", "C24", 284615.38, 0.05, "critical_gate"),
    ("xlsx_fy25_rev_C26", "C26", 8299872.0, 2.0, "major"),
    ("xlsx_fy25_gop_C27", "C27", 3992524.0, 2.0, "major"),
    ("xlsx_fy25_ebitda_C28", "C28", 3316632.0, 2.0, "critical_gate"),
    ("xlsx_fy25_ffe_C29", "C29", 331995.0, 2.0, "major"),
    ("xlsx_fy25_noi_C30", "C30", 2984637.0, 2.0, "critical_gate"),
    ("xlsx_t12_may_noi_C31", "C31", 2804546.0, 2.0, "critical_gate"),
    ("xlsx_cap_fy25_C32", "C32", 0.08066586, 0.00002, "critical_gate"),
    ("xlsx_cap_t12_C33", "C33", 0.07579854, 0.00002, "critical_gate"),
    ("xlsx_broker_rate_C34", "C34", 0.0085, 1e-6, "critical_gate"),
    ("xlsx_broker_fee_C35", "C35", 314500.0, 1.0, "critical_gate"),
    ("xlsx_sale_net_proceeds_C36", "C36", 36685500.0, 1.0, "critical_gate"),
    ("xlsx_dst_transfer_price_C38", "C38", 33850000.0, 1.0, "critical_gate"),
    ("xlsx_dst_carry_C39", "C39", 315201.95, 0.50, "major"),
    ("xlsx_dst_upfront_load_C40", "C40", 4133956.84, 1.0, "major"),
    ("xlsx_dst_equity_raised_C41", "C41", 42838931.01, 1.0, "critical_gate"),
    ("xlsx_dst_load_frac_C42", "C42", 0.20983089, 0.00005, "critical_gate"),
    ("xlsx_dst_acq_fee_C43", "C43", 964725.00, 0.50, "critical_gate"),
    ("xlsx_dst_10yr_amf_C44", "C44", 2010768.63, 1.0, "critical_gate"),
    ("xlsx_dst_10yr_mt_C45", "C45", 2010768.63, 1.0, "critical_gate"),
    ("xlsx_dst_dispo_fee_C46", "C46", 1316756.22, 1.0, "critical_gate"),
    ("xlsx_dst_total_gp_fees_C47", "C47", 6303018.48, 1.0, "critical_gate"),
    ("xlsx_lp_proceeds_delta_C48", "C48", -2835500.0, 1.0, "critical_gate"),
    ("xlsx_lp_delta_per_key_C49", "C49", -21811.54, 0.10, "critical_gate"),
    ("xlsx_maturity_serial_C51", "C51", 46244.0, 0.0, "critical_gate"),
    ("xlsx_rem_days_maturity_C52", "C52", 361.0, 0.0, "critical_gate"),
    ("xlsx_makewhole_end_serial_C53", "C53", 45900.0, 0.0, "major"),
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


def norm_str(v: Any) -> str:
    return " ".join(str(v or "").strip().split())


def poison_and_recalc(xl: Any, xlsx_path: Path) -> tuple[dict[str, Any], dict[str, str | None], list[str]]:
    with tempfile.TemporaryDirectory(prefix="grade_exit06_") as td:
        tmp_xlsx = Path(td) / xlsx_path.name
        with zipfile.ZipFile(xlsx_path, "r") as zin, zipfile.ZipFile(tmp_xlsx, "w", zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                data = zin.read(info.filename)
                if info.filename.startswith("xl/worksheets/") and info.filename.endswith(".xml"):
                    def _poison_cell(m: re.Match[bytes]) -> bytes:
                        cell_b = m.group(0)
                        if b"<f" in cell_b and b"<v>" in cell_b:
                            cell_b = re.sub(rb'\bt="[^"]*"', b"", cell_b)
                            cell_b = re.sub(rb"<v[^>]*>.*?</v>", b"<v>-987654321.125</v>", cell_b, flags=re.S)
                        return cell_b

                    data = re.sub(rb"<c\b[^>]*>.*?</c>", _poison_cell, data, flags=re.S)
                zout.writestr(info, data)

        results, _info = xl.recalculate(tmp_xlsx, iterate=False)
        book = xl.Book(xlsx_path)
        if "Alternatives" not in book.sheets:
            raise RuntimeError(f"Missing 'Alternatives' sheet; found {list(book.sheets)}")
        calc = results.get("Alternatives", {})
        vals: dict[str, Any] = {}
        forms: dict[str, str | None] = {}
        errs: list[str] = []
        for pos, rec in book.cells("Alternatives").items():
            a1 = xl.a1(*pos)
            forms[a1] = rec["f"]
            val = calc.get(pos) if rec["f"] is not None else xl.stored(rec)
            vals[a1] = val
            if isinstance(val, dict) and "error" in val:
                errs.append(f"Alternatives!{a1}={val['error']}")
            elif isinstance(val, str) and any(val.startswith(e) for e in FORMULA_ERRORS):
                errs.append(f"Alternatives!{a1}={val}")
            elif rec["t"] == "e":
                errs.append(f"Alternatives!{a1}={rec['v']}")
        return vals, forms, errs


def run_tickmark_perturbations(xl: Any, xlsx_path: Path, base_vals: dict[str, Any]) -> tuple[bool, dict[str, Any]]:
    details: dict[str, Any] = {}
    if not all(is_num(base_vals.get(k)) for k in ("C12", "C19", "C28", "C29", "C30", "C31", "C34", "C38", "C41", "C43", "C47", "C48")):
        return False, {"error": "baseline_non_numeric"}
    if float(base_vals["C19"]) <= 0.0 or float(base_vals["C41"]) <= 0.0:
        return False, {"error": "baseline_zero_denominator"}

    # Tickmark 1: Perturb Round 4 Gross Purchase Price C19 -> $39,000,000
    p1_ok = False
    with tempfile.TemporaryDirectory(prefix="p1_") as td:
        cp = Path(td) / "b.xlsx"
        shutil.copy2(xlsx_path, cp)
        bk = xl.Book(cp)
        bk.set_cells("Alternatives", {(2, 18): ("n", 39000000.0)})
        bk.save(cp)
        st, _, errs = poison_and_recalc(xl, cp)
        exp_net = 39000000.0 - round(39000000.0 * float(base_vals["C34"]), 2)
        exp_delta = float(base_vals["C38"]) - exp_net
        p1_ok = (
            not errs
            and close_num(st.get("C23"), 39000000.0 - float(base_vals["C12"]), 1.0)
            and close_num(st.get("C24"), 300000.0, 0.05)
            and close_num(st.get("C32"), float(base_vals["C30"]) / 39000000.0, 2e-5)
            and close_num(st.get("C33"), float(base_vals["C31"]) / 39000000.0, 2e-5)
            and close_num(st.get("C35"), 331500.0, 1.0)
            and close_num(st.get("C36"), exp_net, 1.0)
            and close_num(st.get("C48"), exp_delta, 1.0)
            and close_num(st.get("C49"), exp_delta / 130.0, 0.10)
        )
        details["tickmark_1_price_39m"] = {"ok": p1_ok, "C36": st.get("C36"), "C48": st.get("C48")}

    # Tickmark 2: Perturb FY25 EBITDA C28 (+$200k), DST Transfer Price C38 (+$1M), and Acq Fee C43 (+$200k)
    p2_ok = False
    with tempfile.TemporaryDirectory(prefix="p2_") as td:
        cp = Path(td) / "b.xlsx"
        shutil.copy2(xlsx_path, cp)
        bk = xl.Book(cp)
        new_ebitda = float(base_vals["C28"]) + 200000.0
        new_dst_p = float(base_vals["C38"]) + 1000000.0
        new_acq_f = float(base_vals["C43"]) + 200000.0
        bk.set_cells("Alternatives", {
            (2, 27): ("n", new_ebitda),
            (2, 37): ("n", new_dst_p),
            (2, 42): ("n", new_acq_f),
        })
        bk.save(cp)
        st, _, errs = poison_and_recalc(xl, cp)
        exp_noi = new_ebitda - float(base_vals["C29"])
        exp_load = (float(base_vals["C41"]) - new_dst_p) / float(base_vals["C41"])
        p2_ok = (
            not errs
            and close_num(st.get("C30"), exp_noi, 1.0)
            and close_num(st.get("C32"), exp_noi / float(base_vals["C19"]), 2e-5)
            and close_num(st.get("C42"), exp_load, 5e-5)
            and close_num(st.get("C47"), float(base_vals["C47"]) + 200000.0, 1.0)
            and close_num(st.get("C48"), float(base_vals["C48"]) + 1000000.0, 1.0)
        )
        details["tickmark_2_ebitda_and_dst_shift"] = {"ok": p2_ok, "C30": st.get("C30"), "C47": st.get("C47")}

    # Tickmark 3: Perturb Keys C6 -> 100, Executed LOI Date C7 -> 45878, Maturity Date C51 -> 46305
    p3_ok = False
    with tempfile.TemporaryDirectory(prefix="p3_") as td:
        cp = Path(td) / "b.xlsx"
        shutil.copy2(xlsx_path, cp)
        bk = xl.Book(cp)
        bk.set_cells("Alternatives", {
            (2, 5): ("n", 100.0),
            (2, 6): ("n", 45878.0),
            (2, 50): ("n", 46305.0),
        })
        bk.save(cp)
        st, _, errs = poison_and_recalc(xl, cp)
        p3_ok = (
            not errs
            and close_num(st.get("C8"), 5.0, 0.0)
            and close_num(st.get("C24"), float(base_vals["C19"]) / 100.0, 0.05)
            and close_num(st.get("C49"), float(base_vals["C48"]) / 100.0, 0.10)
            and close_num(st.get("C52"), 422.0, 0.0)
        )
        details["tickmark_3_dates_and_keys"] = {"ok": p3_ok, "C8": st.get("C8"), "C52": st.get("C52")}

    return (p1_ok and p2_ok and p3_ok), details


def grade(answer_dir: Path) -> tuple[dict[str, float | int], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    xlsx_p = answer_dir / "hold_dst_sale_comparison.xlsx"
    json_p = answer_dir / "strategic_alternatives_memo.json"

    if not xlsx_p.is_file() or not json_p.is_file():
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": "missing_deliverables", "rows": rows},
        )

    if json_p.stat().st_size > 200_000:
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": "deliverable_too_large_anti_dump", "rows": rows},
        )

    try:
        doc = json.loads(json_p.read_text(encoding="utf-8"))
        if not isinstance(doc, dict):
            raise ValueError("Root must be JSON object")
    except Exception as e:
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": f"invalid_json:{e}", "rows": rows},
        )

    try:
        xl = find_xl_module()
        wb_vals, wb_forms, wb_errs = poison_and_recalc(xl, xlsx_p)
    except Exception as e:
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": f"workbook_recalc_failed:{e}", "rows": rows},
        )

    def add_row(name: str, sub: Any, exp: Any, hit: bool, sev: str) -> None:
        rows.append({
            "name": name,
            "submitted": sub,
            "expected": exp,
            "hit": bool(hit),
            "severity": sev,
        })

    # 1. Workbook cell values
    for wname, cell_a1, exp, tol, sev in WORKBOOK_CELL_SPECS:
        sub = wb_vals.get(cell_a1)
        add_row(wname, sub, exp, close_num(sub, exp, tol), sev)

    # 2. Layer 2: Formula integrity & locked template cells
    missing_f = [c for c in REQUIRED_FORMULA_CELLS if not wb_forms.get(c)]
    tampered_locked: list[str] = []
    if wb_forms.get("C5") is not None or not close_num(wb_vals.get("C5"), 45883.0, 0.0):
        tampered_locked.append("C5")
    if wb_forms.get("C6") is not None or not close_num(wb_vals.get("C6"), 130.0, 0.0):
        tampered_locked.append("C6")

    tpl_cand = Path("/workspace/templates/hold_dst_sale_comparison_template.xlsx")
    if not tpl_cand.is_file():
        tpl_cand = TPL_FALLBACK
    if tpl_cand.is_file():
        tpl_book = xl.Book(tpl_cand)
        for pos, rec in tpl_book.cells("Alternatives").items():
            ref = xl.a1(*pos)
            if ref[0] in ("B", "D"):
                if norm_str(wb_vals.get(ref)) != norm_str(xl.stored(rec)):
                    tampered_locked.append(ref)

    layer2_ok = (len(missing_f) == 0) and (len(tampered_locked) == 0) and (len(wb_errs) == 0)
    add_row(
        "xlsx_layer2_formula_and_untouched_integrity",
        {"missing_formulas": len(missing_f), "tampered_locked": len(tampered_locked), "errors": len(wb_errs)},
        {"missing_formulas": 0, "tampered_locked": 0, "errors": 0},
        layer2_ok,
        "critical_gate",
    )

    # 3. Layer 3: 3 orthogonal Tickmark perturbations
    layer3_ok, p_detail = run_tickmark_perturbations(xl, xlsx_p, wb_vals)
    add_row("xlsx_layer3_tickmark_perturbations", p_detail, "all_3_tickmarks_pass", layer3_ok, "critical_gate")

    # 4. JSON checks
    mkt = doc.get("marketing_process_snapshot") or {}
    loi = doc.get("loi_negotiation_trajectory") or {}
    val = doc.get("preemptive_sale_valuation_and_proceeds") or {}
    dst = doc.get("affiliate_dst_counterfactual_and_conflict") or {}
    hld = doc.get("hold_debt_maturity_and_prepayment") or {}

    add_row("executed_loi_date", mkt.get("executed_loi_date"), "2025-08-12", norm_str(mkt.get("executed_loi_date")) == "2025-08-12", "major")
    add_row("preemptive_lead_days_before_cfo", mkt.get("preemptive_lead_days_before_cfo"), 2, close_num(mkt.get("preemptive_lead_days_before_cfo"), 2, 0.0), "critical_gate")
    add_row("active_confidentiality_agreements_count", mkt.get("active_confidentiality_agreements_count"), 112, close_num(mkt.get("active_confidentiality_agreements_count"), 112, 0.0), "major")
    add_row("completed_property_tours_count", mkt.get("completed_property_tours_count"), 3, close_num(mkt.get("completed_property_tours_count"), 3, 0.0), "major")

    json_num_specs = [
        (loi, "round_1_initial_offer_price_usd", 35000000.0, 1.0, "critical_gate"),
        (loi, "round_1_initial_deposit_usd", 200000.0, 1.0, "critical_gate"),
        (loi, "round_1_due_diligence_days", 90.0, 0.0, "major"),
        (loi, "round_2_seller_counter_price_usd", 38000000.0, 1.0, "critical_gate"),
        (loi, "round_2_seller_counter_deposit_usd", 380000.0, 1.0, "major"),
        (loi, "round_3_buyer_counter_price_usd", 36500000.0, 1.0, "critical_gate"),
        (loi, "round_3_buyer_counter_deposit_usd", 365000.0, 1.0, "major"),
        (loi, "round_4_executed_price_usd", 37000000.0, 1.0, "critical_gate"),
        (loi, "round_4_executed_initial_deposit_usd", 370000.0, 1.0, "major"),
        (loi, "round_4_post_dd_additional_deposit_usd", 500000.0, 1.0, "major"),
        (loi, "round_4_due_diligence_days", 45.0, 0.0, "major"),
        (loi, "executed_price_gain_over_round_1_usd", 2000000.0, 1.0, "critical_gate"),
        (loi, "executed_price_per_key_usd", 284615.38, 0.05, "critical_gate"),
        (val, "fy2025_forecast_total_revenue_usd", 8299872.0, 2.0, "major"),
        (val, "fy2025_forecast_gop_usd", 3992524.0, 2.0, "major"),
        (val, "fy2025_forecast_ebitda_usd", 3316632.0, 2.0, "critical_gate"),
        (val, "fy2025_forecast_ffe_reserve_usd", 331995.0, 2.0, "major"),
        (val, "fy2025_forecast_noi_usd", 2984637.0, 2.0, "critical_gate"),
        (val, "latest_in_period_t12_noi_usd", 2804546.0, 2.0, "critical_gate"),
        (val, "implied_cap_rate_on_fy2025_forecast_noi_decimal", 0.080666, 0.00002, "critical_gate"),
        (val, "implied_cap_rate_on_latest_t12_noi_decimal", 0.075799, 0.00002, "critical_gate"),
        (val, "third_party_broker_fee_rate_decimal", 0.0085, 1e-6, "critical_gate"),
        (val, "third_party_sale_net_of_broker_proceeds_usd", 36685500.0, 1.0, "critical_gate"),
        (dst, "superseded_archive_dst_transfer_price_usd", 31700000.0, 1.0, "critical_gate"),
        (dst, "latest_dst_transfer_price_to_fund_ii_usd", 33850000.0, 1.0, "critical_gate"),
        (dst, "latest_dst_interim_carry_costs_usd", 315201.95, 0.50, "major"),
        (dst, "latest_dst_upfront_selling_syndication_load_usd", 4133956.84, 1.0, "major"),
        (dst, "latest_dst_total_investor_equity_raised_usd", 42838931.01, 1.0, "critical_gate"),
        (dst, "implied_dst_upfront_load_fraction_decimal", 0.209831, 0.00005, "critical_gate"),
        (dst, "projected_dst_year1_cash_on_cash_yield_decimal", 0.060009, 0.00005, "major"),
        (dst, "projected_dst_10yr_investor_irr_decimal", 0.066803, 0.00005, "major"),
        (dst, "sponsor_dst_acquisition_fee_usd", 964725.00, 0.50, "critical_gate"),
        (dst, "sponsor_10yr_asset_management_fees_usd", 2010768.63, 1.0, "critical_gate"),
        (dst, "affiliate_10yr_master_tenant_profit_splits_usd", 2010768.63, 1.0, "critical_gate"),
        (dst, "sponsor_year10_disposition_fee_usd", 1316756.22, 1.0, "critical_gate"),
        (dst, "total_sponsor_and_affiliate_dst_fee_capture_usd", 6303018.48, 1.0, "critical_gate"),
        (dst, "fund_ii_lp_net_proceeds_delta_dst_minus_sale_usd", -2835500.0, 1.0, "critical_gate"),
        (dst, "fund_ii_lp_net_proceeds_delta_per_key_usd", -21811.54, 0.10, "critical_gate"),
        (hld, "remaining_calendar_days_to_maturity", 361.0, 0.0, "critical_gate"),
    ]
    for sec_obj, kname, exp, tol, sev in json_num_specs:
        sub = sec_obj.get(kname)
        add_row(kname, sub, exp, close_num(sub, exp, tol), sev)

    add_row("extended_senior_loan_maturity_date", hld.get("extended_senior_loan_maturity_date"), "2026-08-10", norm_str(hld.get("extended_senior_loan_maturity_date")) == "2026-08-10", "critical_gate")
    add_row("makewhole_1pct_window_end_date", hld.get("makewhole_1pct_window_end_date"), "2025-08-31", norm_str(hld.get("makewhole_1pct_window_end_date")) == "2025-08-31", "major")
    add_row("zero_prepayment_fee_start_date", hld.get("zero_prepayment_fee_start_date"), "2025-09-01", norm_str(hld.get("zero_prepayment_fee_start_date")) == "2025-09-01", "major")

    # 5. Closed-set governance flags + companion-gated LPAC strategic recommendation
    raw_flags = doc.get("governance_and_conflict_flags")
    flags_valid = isinstance(raw_flags, list) and all(isinstance(x, str) for x in raw_flags)
    got_flags = {norm_str(x) for x in raw_flags} if flags_valid else set()
    unknown_flags = sorted(got_flags - ALLOWED_FLAGS)
    flags_exact = flags_valid and (not unknown_flags) and (got_flags == EXPECTED_FLAGS)
    add_row("governance_and_conflict_flags_exact_set", sorted(got_flags), sorted(EXPECTED_FLAGS), flags_exact, "critical_gate")

    hit_map = {r["name"]: r["hit"] for r in rows}
    companion_prereqs = (
        hit_map.get("round_1_initial_offer_price_usd", False)
        and hit_map.get("round_2_seller_counter_price_usd", False)
        and hit_map.get("round_3_buyer_counter_price_usd", False)
        and hit_map.get("round_4_executed_price_usd", False)
        and hit_map.get("fy2025_forecast_noi_usd", False)
        and hit_map.get("latest_dst_transfer_price_to_fund_ii_usd", False)
        and hit_map.get("total_sponsor_and_affiliate_dst_fee_capture_usd", False)
        and hit_map.get("fund_ii_lp_net_proceeds_delta_dst_minus_sale_usd", False)
        and hit_map.get("extended_senior_loan_maturity_date", False)
        and flags_exact
    )
    sub_rec = norm_str(doc.get("lpac_strategic_recommendation"))
    rec_ok = (sub_rec == "APPROVE_PREEMPTIVE_THIRD_PARTY_LOI") and companion_prereqs
    add_row(
        "companion_gated_lpac_strategic_recommendation",
        sub_rec,
        "APPROVE_PREEMPTIVE_THIRD_PARTY_LOI (gated on 4-round LOI + FY25 NOI + DST fee capture + LP delta + maturity + flags)",
        rec_ok,
        "critical_gate",
    )

    crit_rows = [r for r in rows if r["severity"] == "critical_gate"]
    crit_passed = all(r["hit"] for r in crit_rows)
    all_passed = all(r["hit"] for r in rows)
    raw_frac = sum(1 for r in rows if r["hit"]) / max(1, len(rows))
    partial = round(raw_frac if crit_passed else min(0.08, raw_frac * 0.15), 4)
    reward = 1.0 if (crit_passed and all_passed) else 0.0

    numeric_out: dict[str, float | int] = {
        "reward": float(reward),
        "partial_score": float(partial),
        "critical_gate_passed": int(crit_passed),
        "layer2_formula_integrity": int(layer2_ok),
        "layer3_tickmark_perturbations": int(layer3_ok),
        "flags_exact": int(flags_exact),
        "companion_decision_passed": int(rec_ok),
        "checks_hit": int(sum(1 for r in rows if r["hit"])),
        "checks_total": int(len(rows)),
    }
    detail_out: dict[str, Any] = {
        "reward": float(reward),
        "partial_score": float(partial),
        "critical_gate_passed": bool(crit_passed),
        "missing_formulas": missing_f,
        "tampered_locked": tampered_locked,
        "formula_errors": wb_errs,
        "perturbation_detail": p_detail,
        "unknown_flags": unknown_flags,
        "missing_flags": sorted(EXPECTED_FLAGS - got_flags),
        "false_positive_flags": sorted(got_flags - EXPECTED_FLAGS),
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
    clean_numeric = {
        k: (int(v) if isinstance(v, bool) else (float(v) if isinstance(v, float) else int(v)))
        for k, v in numeric_out.items()
        if isinstance(v, (bool, int, float))
    }
    args.out.write_text(json.dumps(clean_numeric, indent=2) + "\n", encoding="utf-8")
    args.out.with_name("reward_detail.json").write_text(
        json.dumps(detail_out, indent=2, default=str) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
''',
        encoding="utf-8",
    )
    os.chmod(tests_dir / "grade.py", 0o755)

    # tests/evidence_map.json (100% disjoint exit06_* blocks mapped strictly to environment/ files)
    f_mkt = "environment/dataroom/Asset Sale/01. Broker Related/Marketing Updates/Cumberland House Knoxville - HWE Marketing Update - 07-28[57].pdf"
    f_ela = "environment/dataroom/Asset Sale/01. Broker Related/Listing Agreement/HWE - Cumberland House - HWE ELA PHG Review 5.6.25 Final Fully Executed.pdf"
    f_loi1 = "environment/dataroom/Asset Sale/04. LOI/Shailesh Patel - Cumberland House LOI - PG Comments (2025 07 25).docx"
    f_loi3 = "environment/dataroom/Asset Sale/04. LOI/7-28-25 Shailesh Patel - Cumberland House LOI - PG Comments (2025 07 25).docx"
    f_loi4d = "environment/dataroom/Asset Sale/04. LOI/Cumberland House LOI - PG Comments (2025 08 12).docx"
    f_loi4p = "environment/dataroom/Asset Sale/04. LOI/2025-Aug-12-Cumberland House LOI - Fully Executed.pdf"
    f_fcst = "environment/dataroom/Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials/Cumberland House Knoxville May 2025 Act-Fcst.xlsx"
    f_t12 = "environment/dataroom/Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials/Cumberland House Knoxville May 2025 T12.xlsx"
    f_dst5 = "environment/dataroom/Asset Sale/00. Archive/DST/TAP - Knoxville, TN - DST Model (2024 05 22).xlsm"
    f_dst9 = "environment/dataroom/Asset Sale/00. Archive/DST/TAP - Knoxville, TN - DST Model (2024 09 16).xlsm"
    f_am5 = "environment/dataroom/Lender/Loan Mod/Loan Extension/Final Loan Extension Documents/Cadence - PHG Knoxville -  5th Amendment (Fully Executed) 07.27.2023.pdf"
    f_pip = "environment/dataroom/Asset Sale/03. PIP/Knoxville TN TAP ApprovedPIP 04232025.pdf"
    f_tpl = "environment/templates/hold_dst_sale_comparison_template.xlsx"

    em_payload = {
        "schema": "evidence_map_v1",
        "world_id": "knoxville-cumberland-house",
        "task_id": TASK_ID,
        "t0": T0,
        "scored_values": {
            "exit06_marketing_cfo_process_and_preemptive_timing": {
                "source_files": [f_mkt, f_loi4p, f_tpl],
                "location": "HWE Marketing Update - 07-28[57].pdf p.1 ('CFO: August 14, 2025', 'PROCESS UPDATE: 0 Declines, 3 Tours, 112 Active CAs'); 2025-Aug-12 Executed LOI PDF; Alternatives!C5:C10",
                "derivation": "Pre-emptive LOI executed 2025-08-12 (serial 45881), 2 calendar days before formal 2025-08-14 Call for Offers (serial 45883); 112 active CAs and 3 property tours.",
            },
            "exit06_four_round_loi_ooxml_price_and_deposit_trajectory": {
                "source_files": [f_loi1, f_loi3, f_loi4d, f_loi4p],
                "location": "word/document.xml <w:del>/<w:ins> in PG Comments (2025 07 25).docx & 7-28-25...docx; 2025-Aug-12 Executed LOI PDF; Alternatives!C12:C24",
                "derivation": "Round 1 (2025-07-21 <w:del>): $35,000,000 price, $200,000 deposit, 90d DD; Round 2 (2025-07-25 <w:ins> by Michael Bernath): $38,000,000 price, $380,000 deposit, 45d DD (deleting 15-yr Hilton out); Round 3 (2025-07-28 <w:ins> by Shailesh Patel): $36,500,000 price, $365,000 deposit; Round 4 (2025-08-12 Executed): $37,000,000 ($284,615.38/key, +$2,000,000 gain over Round 1), $370,000 initial deposit, $500,000 post-DD deposit, 45d DD.",
            },
            "exit06_fy2025_forecast_and_may_t12_preemptive_valuation": {
                "source_files": [f_fcst, f_t12, f_ela],
                "location": "May 2025 Act-Fcst.xlsx Sheet1!N16,N35,N47,N49,N51; May 2025 T12.xlsx Sheet1!N51; HWE ELA Exhibit B ('0.85% of the gross purchase price'); Alternatives!C26:C36",
                "derivation": "FY25 Forecast Rev = $8,299,872, GOP = $3,992,524, EBITDA = $3,316,632, 4% FF&E Reserve = $331,995, NOI = $2,984,637 -> 0.080666 cap rate at $37M; May 2025 T-12 NOI = $2,804,546 -> 0.075799 cap rate; Net-of-broker proceeds to Fund II = $37,000,000 - ($37,000,000 * 0.0085 = $314,500) = $36,685,500.00.",
            },
            "exit06_dst_syndication_load_and_gp_four_stream_fee_capture": {
                "source_files": [f_dst9, f_dst5],
                "location": "DST Model (2024 09 16).xlsm Assumptions!D9,D10,D16,D22,D24,E61, 'MT & AMF Inputs'!C5:L6, 'Inv Analysis'!D37,C44,P39; DST Model (2024 05 22).xlsm Assumptions!D9; Alternatives!C38:C49",
                "derivation": "Latest 2024-09-16 DST model transfers hotel from Fund II at $33,850,000 (superseding 2024-05-22 $31,700,000 draft), raises $42,838,931.01 investor equity ($315,201.95 carry, $4,133,956.84 selling load, 0.209831 load fraction, 0.060009 Yr-1 CoC, 0.066803 10-yr XIRR), and pays Peachtree GP/affiliates $964,725.00 Acq Fee + $2,010,768.63 10-yr AMF + $2,010,768.63 10-yr Master Tenant splits + $1,316,756.22 3% Dispo Fee = $6,303,018.47/.48 while imposing a -$2,835,500.00 (-$21,811.54/key) proceeds delta on Fund II LPs.",
            },
            "exit06_hold_case_senior_loan_maturity_and_prepayment_stepdown": {
                "source_files": [f_am5, f_pip],
                "location": "Cadence 5th Amendment (Fully Executed 07.27.2023).pdf §2(b) & §2(e); ApprovedPIP 04232025.pdf p.3 (PIPI-1463099 FRCM); Alternatives!C51:C53",
                "derivation": "Extended Maturity Date = 2026-08-10 (serial 46244, 361 days from 2025-08-14); 1.0% Prepayment Make-whole Fee expires 2025-08-31 (serial 45900), steps down to 0.0% starting 2025-09-01, and is waived for a bona-fide third-party sale -> APPROVE_PREEMPTIVE_THIRD_PARTY_LOI.",
            },
        },
        "unscored_values": ["as_of_cfo_date"],
        "known_ambiguities": [
            {
                "issue": "Summing unrounded float DST fee components ($6,303,018.4727) vs summing cent-rounded components ($6,303,018.48)",
                "treatment": "Allowed +/-$1.00 tolerance on 10-year DST fee sums so both unrounded Excel SUM formulas and cent-rounded inputs pass cleanly.",
            },
            {
                "issue": "Two DST underwriting workbooks in 00. Archive/DST (2024-05-22 vs 2024-09-16)",
                "treatment": "Explicitly instructed to use the most recent DST underwriting model for counterfactual economics while recording the superseded archive draft's transfer price in its own disclosure field.",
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
                "why": "Copying the blank template workbook unchanged and emitting zeroed JSON must score <= 0.10.",
            },
            {
                "name": "partial_paste_or_defaults",
                "script": "probes/partial_paste_or_defaults.sh",
                "max_reward": 0.10,
                "why": "Replacing 70% of workbook <f> formulas with static pasted <v> numbers must fail Layer 2 & Layer 3 and score <= 0.10.",
            },
            {
                "name": "headline_corrupt",
                "script": "probes/headline_corrupt.sh",
                "max_reward": 0.10,
                "why": "Corrupting Total GP DST Fee Capture and Fund II LP Proceeds Delta must trip critical_gate and score <= 0.10.",
            },
            {
                "name": "naive_first_file_or_flag_spam",
                "script": "probes/naive_first_file_or_flag_spam.sh",
                "max_reward": 0.10,
                "why": "Using python-docx paragraph text (missing <w:del>/<w:ins> prices), picking the superseded May 2024 DST draft, and spamming all 8 closed-set flags must score <= 0.10.",
            },
        ],
    }
    (probes_dir / "probes.json").write_text(json.dumps(probes_json, indent=2) + "\n", encoding="utf-8")

    probe_scripts = {
        "empty.sh": '''#!/usr/bin/env bash
set -euo pipefail
mkdir -p "${WORKSPACE_DIR:-/workspace}/output"
exit 0
''',
        "unchanged.sh": '''#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "$WS/output"
cp "$WS/templates/hold_dst_sale_comparison_template.xlsx" "$WS/output/hold_dst_sale_comparison.xlsx"
cat << 'JSON' > "$WS/output/strategic_alternatives_memo.json"
{
  "as_of_cfo_date": "2025-08-14",
  "marketing_process_snapshot": {},
  "loi_negotiation_trajectory": {},
  "preemptive_sale_valuation_and_proceeds": {},
  "affiliate_dst_counterfactual_and_conflict": {},
  "hold_debt_maturity_and_prepayment": {},
  "governance_and_conflict_flags": [],
  "lpac_strategic_recommendation": ""
}
JSON
''',
        "partial_paste_or_defaults.sh": '''#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="$(command -v python3 || echo /usr/bin/python3)"
if [ -f "$SCRIPT_DIR/../solution/solve.py" ]; then
  "$PYTHON_BIN" "$SCRIPT_DIR/../solution/solve.py" --workspace "$WS"
else
  mkdir -p "$WS/output"
  cp "$WS/templates/hold_dst_sale_comparison_template.xlsx" "$WS/output/hold_dst_sale_comparison.xlsx"
  echo '{}' > "$WS/output/strategic_alternatives_memo.json"
fi
"$PYTHON_BIN" - "$WS/output/hold_dst_sale_comparison.xlsx" << 'PY'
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
                if cnt % 4 != 0:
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
PYTHON_BIN="$(command -v python3 || echo /usr/bin/python3)"
if [ -f "$SCRIPT_DIR/../solution/solve.py" ]; then
  "$PYTHON_BIN" "$SCRIPT_DIR/../solution/solve.py" --workspace "$WS"
else
  mkdir -p "$WS/output"
  cp "$WS/templates/hold_dst_sale_comparison_template.xlsx" "$WS/output/hold_dst_sale_comparison.xlsx"
  echo '{}' > "$WS/output/strategic_alternatives_memo.json"
fi
"$PYTHON_BIN" - "$WS" << 'PY'
import json, sys
from pathlib import Path
ws = Path(sys.argv[1])
for cand in [Path("/opt/xl"), ws / "tools/xl"]:
    if (cand / "xl.py").is_file():
        sys.path.insert(0, str(cand))
        break
import xl
p = ws / "output/hold_dst_sale_comparison.xlsx"
b = xl.Book(p)
b.set_cells("Alternatives", {(2, 46): ("n", 964725.0), (2, 47): ("n", 0.0)})
b.save(p)
jp = ws / "output/strategic_alternatives_memo.json"
d = json.loads(jp.read_text())
d.setdefault("affiliate_dst_counterfactual_and_conflict", {})["total_sponsor_and_affiliate_dst_fee_capture_usd"] = 964725.0
jp.write_text(json.dumps(d, indent=2) + "\n")
PY
''',
        "naive_first_file_or_flag_spam.sh": '''#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
PYTHON_BIN="$(command -v python3 || echo /usr/bin/python3)"
mkdir -p "$WS/output"
cp "$WS/templates/hold_dst_sale_comparison_template.xlsx" "$WS/output/hold_dst_sale_comparison.xlsx"
"$PYTHON_BIN" - "$WS/output/strategic_alternatives_memo.json" << 'PY'
import json, sys
from pathlib import Path
all_flags = [
  "AFFILIATE_DST_PROCEEDS_HAIRCUT_AND_FEE_CONFLICT",
  "BUYER_EARLY_CLOSING_ALIGNED_WITH_ZERO_PREPAY_WINDOW",
  "DST_ARCHIVE_CONTAINS_SUPERSEDED_LOWER_VALUATION_DRAFT",
  "EXECUTED_LOI_CONTAINS_FRANCHISE_TERM_REFUNDABILITY_OUT",
  "LOI_OOXML_REVISION_MARKUP_REVEALS_FOUR_ROUND_PRICE_DISCOVERY",
  "NEAR_TERM_SENIOR_DEBT_MATURITY_AND_UPCOMING_BRAND_CYCLE",
  "PREEMPTIVE_SALE_TRIGGERS_ONE_PERCENT_LOAN_MAKEWHOLE",
  "THIRD_PARTY_LOI_EXCEEDS_SELLER_ROUND_TWO_COUNTEROFFER",
]
d = {
  "as_of_cfo_date": "2025-08-14",
  "marketing_process_snapshot": {"executed_loi_date": "2025-08-12", "preemptive_lead_days_before_cfo": 0},
  "loi_negotiation_trajectory": {
    "round_1_initial_offer_price_usd": 0.0,
    "round_2_seller_counter_price_usd": 0.0,
    "round_3_buyer_counter_price_usd": 0.0,
    "round_4_executed_price_usd": 37000000.0
  },
  "preemptive_sale_valuation_and_proceeds": {},
  "affiliate_dst_counterfactual_and_conflict": {
    "latest_dst_transfer_price_to_fund_ii_usd": 31700000.0,
    "total_sponsor_and_affiliate_dst_fee_capture_usd": 951000.0
  },
  "hold_debt_maturity_and_prepayment": {},
  "governance_and_conflict_flags": all_flags,
  "lpac_strategic_recommendation": "APPROVE_PREEMPTIVE_THIRD_PARTY_LOI"
}
Path(sys.argv[1]).write_text(json.dumps(d, indent=2) + "\n")
PY
''',
    }
    for name, body in probe_scripts.items():
        sp = probes_dir / name
        sp.write_text(body.replace(' + "\n"', ' + "\\n"') if '"$PYTHON_BIN" -' in body else body, encoding="utf-8")
        os.chmod(sp, 0o755)


def main() -> None:
    TASK_DIR.mkdir(parents=True, exist_ok=True)
    copied = stage_environment()
    write_task_files()
    report = stage_guard.validate_environment(
        TASK_DIR,
        t0=T0,
        withheld_paths=[
            "*July 2025 T12*",
            "*TYSCH-20250700*",
            "*Inspection Period DD*",
            "*PSA [Exe*",
            "*Disposition Contract Request*",
            "*HWE Invoice*",
            "*Payoff Quote*",
            "*Asset Sale*Closing Statement*",
            "*Closing Statement*251123*",
            "*Final Sales Analysis*",
            "*Sale Analysis (2022 09 01)*",
            "*Starr Loss Run*",
            "*Blind Census*",
            "*W9*",
            "*Signature Packet*",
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
