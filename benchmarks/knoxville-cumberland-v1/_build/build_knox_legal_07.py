#!/usr/bin/env python3
"""Reproducible staging builder for knox-legal-07-hilton-exit-vs-assumption-counterfactual-2023 (T0 = 2023-01-15)."""
from __future__ import annotations

import datetime
import io
import os
import re
import shutil
import sys
import xml.sax.saxutils as saxutils
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
UNPACKED_MAIN = REPO_ROOT / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/KNOXVILLE, TN - CUMBERLAND HOUSE"
TASK_DIR = HERE.parent / "knox-legal-07-hilton-exit-vs-assumption-counterfactual-2023"
ENV_DATA = TASK_DIR / "environment/dataroom"
T0 = "2023-01-15"

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402


# Map source unpacked paths -> destination relative paths inside environment/dataroom/
STAGED_FILE_MAP = [
    # 1. Hilton Tapestry #54762 Franchise Haystack (FDD, Applications, Draft & Executed FA, Indemnity, PIP, QA)
    ("Franchise/Hilton/Application/FP - Knoxville, TN - Tapestry App (2018 07 25).pdf", "Franchise/Hilton/Application/FP - Knoxville, TN - Tapestry App (2018 07 25).pdf"),
    ("Franchise/Hilton/Application/FP - Knoxville, TN - Tapestry App Executed (2018 07 26).pdf", "Franchise/Hilton/Application/FP - Knoxville, TN - Tapestry App Executed (2018 07 26).pdf"),
    ("Franchise/Hilton/FDD/FP - Knoxville, TN - Tapestry FDD (2018 07 11).pdf", "Franchise/Hilton/FDD/FP - Knoxville, TN - Tapestry FDD (2018 07 11).pdf"),
    ("Franchise/Hilton/Franchise Agreement/FP - Knoxville, TN - Draft Franchise Agreement (2019 02 06).docx", "Franchise/Hilton/Franchise Agreement/FP - Knoxville, TN - Draft Franchise Agreement (2019 02 06).docx"),
    ("Franchise/Hilton/Franchise Agreement/FP - Knoxville, TN - Tapestry - Franchise Agreement (2019 03 08)Executed.PDF", "Franchise/Hilton/Franchise Agreement/FP - Knoxville, TN - Tapestry - Franchise Agreement (2019 03 08)Executed.PDF"),
    ("Franchise/Hilton/Indemnity Letter/FP - Knoxville, TN - Indemnity Letter (2018 06 18).pdf", "Franchise/Hilton/Indemnity Letter/FP - Knoxville, TN - Indemnity Letter (2018 06 18).pdf"),
    ("Franchise/Hilton/PIP/FP - Knoxville, TN - HIlton - Tapestry PIP REQUEST 2017 (2018 07 03).pdf", "Franchise/Hilton/PIP/FP - Knoxville, TN - HIlton - Tapestry PIP REQUEST 2017 (2018 07 03).pdf"),
    ("Franchise/Hilton/PIP/FP - Knoxville, TN - Tapestry Draft PIP (2018 08 07).pdf", "Franchise/Hilton/PIP/FP - Knoxville, TN - Tapestry Draft PIP (2018 08 07).pdf"),
    ("QA/FourPoints by Sheraton Knoxville Cumberland House Hotel - May 2019.pdf", "QA/FourPoints by Sheraton Knoxville Cumberland House Hotel - May 2019.pdf"),
    ("QA/TYSCH Opening QA 3.22.21.pdf", "QA/TYSCH Opening QA 3.22.21.pdf"),
    ("PIP & Renovation/Draws/Draw #15/Knoxville Tapestry - Ra-Lin Cert. of Sub Comp. - Comm._120309 executed.pdf", "QA/Knoxville Tapestry - Ra-Lin Cert. of Sub Comp. - Comm._120309 executed.pdf"),
    # 2. FY2021 & FY2022 Full-Year Operating P&Ls (staged under Financials/ with OOXML core.xml normalized <= T0)
    ("Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials/Cumberland House Knoxville 2021.xlsx", "Financials/Cumberland House Knoxville 2021.xlsx"),
    ("Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials/Cumberland House Knoxville 2022.xlsx", "Financials/Cumberland House Knoxville 2022.xlsx"),
    # 3. Senior Syndicated Loan Documents, Corona Deferrals, Amendment #1 & Mod #4 (strictly withholding July 2023 5th Amendment & Personal Guaranties!)
    ("Lender/FP - Knoxville TN - SBT - Commitment Letter (2018 07 18) - Executed.pdf", "Lender/FP - Knoxville TN - SBT - Commitment Letter (2018 07 18) - Executed.pdf"),
    ("Lender/FP - Knoxville TN - SBT - Loan Closing Statement (2018 08 10) - Executed.PDF", "Lender/FP - Knoxville TN - SBT - Loan Closing Statement (2018 08 10) - Executed.PDF"),
    ("Lender/Loan Documents/PHVIF II Knoxville, LLC - Loan Agreement (2018 08 10) Fully Executed.pdf", "Lender/Loan Documents/PHVIF II Knoxville, LLC - Loan Agreement (2018 08 10) Fully Executed.pdf"),
    ("Lender/Loan Documents/PHVIF II Knoxville, LLC - Loan Closing Statement (2018 08 10) Fully Executed.PDF", "Lender/Loan Documents/PHVIF II Knoxville, LLC - Loan Closing Statement (2018 08 10) Fully Executed.PDF"),
    ("Lender/Loan Documents/SB&T _ PHVIF Knoxville  - Loan Agreement (18791197_4).pdf", "Lender/Loan Documents/SB&T _ PHVIF Knoxville  - Loan Agreement (18791197_4).pdf"),
    ("Lender/Loan Documents/SB&T _ PHVIF Knoxville - SBT Loan Note (18789400_1).pdf", "Lender/Loan Documents/SB&T _ PHVIF Knoxville - SBT Loan Note (18789400_1).pdf"),
    ("Lender/Loan Documents/SB&T _PHVIF Knoxville - ACB Loan Note (18789721_1).pdf", "Lender/Loan Documents/SB&T _PHVIF Knoxville - ACB Loan Note (18789721_1).pdf"),
    ("Lender/Loan Documents/State Bank & Trust _ PHVIF Knoxville - Deed of Trust, Assignment of Rents and Leases and Security Agreement (18789808_3).pdf", "Lender/Loan Documents/State Bank & Trust _ PHVIF Knoxville - Deed of Trust, Assignment of Rents and Leases and Security Agreement (18789808_3).pdf"),
    ("Lender/Loan Documents/State Bank & Trust_ PHVIF Knoxville - Agreement to Provide Insurance (18789755_1).pdf", "Lender/Loan Documents/State Bank & Trust_ PHVIF Knoxville - Agreement to Provide Insurance (18789755_1).pdf"),
    ("Lender/Loan Documents/State Bank & Trust_ PHVIF Knoxville - Assignment of Leases, Rents and Profits (18790355_2).pdf", "Lender/Loan Documents/State Bank & Trust_ PHVIF Knoxville - Assignment of Leases, Rents and Profits (18790355_2).pdf"),
    ("Lender/Loan Documents/State Bank & Trust_ PHVIF Knoxville - Environmental Indemnity (18790426_2).pdf", "Lender/Loan Documents/State Bank & Trust_ PHVIF Knoxville - Environmental Indemnity (18790426_2).pdf"),
    ("Lender/Loan Documents/State Bank & Trust_ PHVIF Knoxville- Guaranty _ PHG II (18791054_2).pdf", "Lender/Loan Documents/State Bank & Trust_ PHVIF Knoxville- Guaranty _ PHG II (18791054_2).pdf"),
    ("Lender/Corona/Tapestry - Knoxville - Loan Mod - Corona (2020 04 04) - Fully Executed.pdf", "Lender/Corona/Tapestry - Knoxville - Loan Mod - Corona (2020 04 04) - Fully Executed.pdf"),
    ("Lender/Corona/Tapestry - Knoxville - Loan Mod - Corona (2020 04 04) - REDLINE.pdf", "Lender/Corona/Tapestry - Knoxville - Loan Mod - Corona (2020 04 04) - REDLINE.pdf"),
    ("Lender/Corona/Tapestry - Knoxville - Loan Mod - Corona RECORDED (2020 04 20).PDF", "Lender/Corona/Tapestry - Knoxville - Loan Mod - Corona RECORDED (2020 04 20).PDF"),
    ("Lender/Corona/Tapestry - Knoxville - Loan Mod - Corona 2nd Deferral (2020 07 09) Executed.pdf", "Lender/Corona/Tapestry - Knoxville - Loan Mod - Corona 2nd Deferral (2020 07 09) Executed.pdf"),
    ("Lender/Loan Mod/Amendment 1/FP - Knoxville - Loan Mod #1 - Loan Agmt (2020 04 09) - Executed.pdf", "Lender/Loan Mod/Amendment 1/FP - Knoxville - Loan Mod #1 - Loan Agmt (2020 04 09) - Executed.pdf"),
    ("Lender/Loan Mod/Amendment 1/FP - Knoxville - Loan Mod #1 - Closing Statement (2020 04 14) - Executed.pdf", "Lender/Loan Mod/Amendment 1/FP - Knoxville - Loan Mod #1 - Closing Statement (2020 04 14) - Executed.pdf"),
    ("Lender/Loan Mod/Amendment 1/FP - Knoxville - Loan Mod #1 - Deed of Trust (2020 04 14) - Executed.Recorded.PDF", "Lender/Loan Mod/Amendment 1/FP - Knoxville - Loan Mod #1 - Deed of Trust (2020 04 14) - Executed.Recorded.PDF"),
    ("Lender/Loan Mod/Amendment 1/FP - Knoxville - Loan Mod #1 - Note - ACB (2020 04 09) - Executed.pdf", "Lender/Loan Mod/Amendment 1/FP - Knoxville - Loan Mod #1 - Note - ACB (2020 04 09) - Executed.pdf"),
    ("Lender/Loan Mod/Amendment 1/FP - Knoxville - Loan Mod #1 - Note - SB&T (2020 04 09) - Executed.pdf", "Lender/Loan Mod/Amendment 1/FP - Knoxville - Loan Mod #1 - Note - SB&T (2020 04 09) - Executed.pdf"),
    ("Lender/Loan Mod/Amendment 1/FP - Knoxville - Title - ALTA 11-06 (2020 04 09).pdf", "Lender/Loan Mod/Amendment 1/FP - Knoxville - Title - ALTA 11-06 (2020 04 09).pdf"),
    ("Lender/Loan Mod/Tapestry - Knoxville - Loan Mod - #4 (2023 01 06) (003).pdf", "Lender/Loan Mod/Tapestry - Knoxville - Loan Mod - #4 (2023 01 06) (003).pdf"),
    ("Lender/Retainage Escrow/PHVIF II Knoxville - Retainage Escrow Agreement - FINAL (2020 06 23).pdf", "Lender/Retainage Escrow/PHVIF II Knoxville - Retainage Escrow Agreement - FINAL (2020 06 23).pdf"),
    # 4. Prior Marriott Franchise, LD Memos, Legal Drafts & Surviving 2019 Marriott Termination / Promissory Note Haystack
    ("Franchise/Marriott/Application/FP - Knoxville, TN - Franchise Application - FP Knoxville Cumberland House TN - DKSKW (002) (2018 05 30) Executed.pdf", "Franchise/Marriott/Application/FP - Knoxville, TN - Franchise Application - FP Knoxville Cumberland House TN - DKSKW (002) (2018 05 30) Executed.pdf"),
    ("Franchise/Marriott/FP - Knoxville, TN - Executed Franchise Agreement (2018 05 14).pdf", "Franchise/Marriott/FP - Knoxville, TN - Executed Franchise Agreement (2018 05 14).pdf"),
    ("Franchise/Marriott/FP - Knoxville, TN - Four Points - Assignment and Assumption (2018 08 16)Executed.pdf", "Franchise/Marriott/FP - Knoxville, TN - Four Points - Assignment and Assumption (2018 08 16)Executed.pdf"),
    ("Franchise/Marriott/FP - Knoxville, TN - Four Points - Comfort Letter (2018 08 16)Executed.pdf", "Franchise/Marriott/FP - Knoxville, TN - Four Points - Comfort Letter (2018 08 16)Executed.pdf"),
    ("Franchise/Marriott/FP - Knoxville, TN - Four Points FDD (2018 05 14).pdf", "Franchise/Marriott/FP - Knoxville, TN - Four Points FDD (2018 05 14).pdf"),
    ("Franchise/Marriott/Marriott LD Memo/FP - Knoxville TN - Email (2019 08 13) (BW Comments).docx", "Franchise/Marriott/Marriott LD Memo/FP - Knoxville TN - Email (2019 08 13) (BW Comments).docx"),
    ("Franchise/Marriott/Marriott LD Memo/FP - Knoxville TN - Email (2019 08 13) (Clean)v2.docx", "Franchise/Marriott/Marriott LD Memo/FP - Knoxville TN - Email (2019 08 13) (Clean)v2.docx"),
    ("Franchise/Marriott/Termination/FP Knoxville Cumberland House, TN - TA (Executed) - 2019_10_31.pdf", "Franchise/Marriott/Termination/FP Knoxville Cumberland House, TN - TA (Executed) - 2019_10_31.pdf"),
    ("Franchise/Marriott/Termination/FP Knoxville Cumberland House, TN - Prom. Note (Executed) - 2019_10_31.pdf", "Franchise/Marriott/Termination/FP Knoxville Cumberland House, TN - Prom. Note (Executed) - 2019_10_31.pdf"),
    # 5. Management Agreement, PPP Note, Legal Correspondence & Wrong-Property Decoy (all <= 2023-01-15)
    ("Legal/FP - Knoxville, TN - TVA (2019 10 24).pdf", "Legal/FP - Knoxville, TN - TVA (2019 10 24).pdf"),
    ("Legal/FP - Knoxville, TN - Promissory Note (2019 10 24).pdf", "Legal/FP - Knoxville, TN - Promissory Note (2019 10 24).pdf"),
    ("Legal/FP - Knoxville, TN - Title Objection Letter (2018 06 19).PDF", "Legal/FP - Knoxville, TN - Title Objection Letter (2018 06 19).PDF"),
    ("Legal/FP - Knoxville, TN - Seller Response to Title Objection Letter (2018 06 25).pdf", "Legal/FP - Knoxville, TN - Seller Response to Title Objection Letter (2018 06 25).pdf"),
    ("Legal/FP - Knoxville, TN - Lawsuit (2018 08 08).pdf", "Legal/FP - Knoxville, TN - Lawsuit (2018 08 08).pdf"),
    ("Management Agreement/PHVIF II Knoxville, LLC - Management Agreement (2018 08 01) Redline.docx", "Management Agreement/PHVIF II Knoxville, LLC - Management Agreement (2018 08 01) Redline.docx"),
    ("Management Agreement/PHVIF II Knoxville, LLC - Management Agreement (2018 08 08) Executed.pdf", "Management Agreement/PHVIF II Knoxville, LLC - Management Agreement (2018 08 08) Executed.pdf"),
    ("PPP Promissory Note/FP Knoxville - Promissory Note (Executed).pdf", "PPP Promissory Note/FP Knoxville - Promissory Note (Executed).pdf"),
    ("Supply Notification Letter/Peachtree Hotel Group, LLC - SHS TN-Knoxville-Downtown 09-2019.pdf", "Supply Notification Letter/Peachtree Hotel Group, LLC - SHS TN-Knoxville-Downtown 09-2019.pdf"),
    ("Market Demand and Financial Analysis - Proposed Hotel - Hillsboro OR.pdf", "Market Demand and Financial Analysis - Proposed Hotel - Hillsboro OR.pdf"),
]


def normalize_ooxml_metadata(path: Path, iso_ts: str, dt_tuple: tuple[int, int, int, int, int, int]) -> None:
    """Rewrite docProps/core.xml created/modified timestamps <= T0 without altering any worksheet XML."""
    raw = path.read_bytes()
    buf = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw), "r") as zin, zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "docProps/core.xml":
                txt = data.decode("utf-8", "ignore")
                txt = re.sub(r"(<dcterms:created[^>]*>)[^<]+(</dcterms:created>)", rf"\g<1>{iso_ts}\g<2>", txt)
                txt = re.sub(r"(<dcterms:modified[^>]*>)[^<]+(</dcterms:modified>)", rf"\g<1>{iso_ts}\g<2>", txt)
                data = txt.encode("utf-8")
            zi = zipfile.ZipInfo(filename=item.filename, date_time=dt_tuple)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, data)
    path.write_bytes(buf.getvalue())


def _col_letter(idx: int) -> str:
    out = ""
    n = idx + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        out = chr(65 + rem) + out
    return out


def _build_sheet_xml(rows: list[list[object]]) -> bytes:
    lines = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
        "  <sheetData>",
    ]
    for r_idx, row in enumerate(rows, start=1):
        lines.append(f'    <row r="{r_idx}">')
        for c_idx, val in enumerate(row):
            ref = f"{_col_letter(c_idx)}{r_idx}"
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                lines.append(f'      <c r="{ref}"><v>{val}</v></c>')
            else:
                esc = saxutils.escape(str(val))
                lines.append(f'      <c r="{ref}" t="inlineStr"><is><t>{esc}</t></is></c>')
        lines.append("    </row>")
    lines.append("  </sheetData>")
    lines.append("</worksheet>")
    return "\n".join(lines).encode("utf-8")


def build_disposition_advisory_workbook(dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    dt_tuple = (2023, 1, 13, 16, 0, 0)
    iso_ts = "2023-01-13T16:00:00Z"

    loi_rows: list[list[object]] = [
        [
            "Bid_Code",
            "Bidder_Entity",
            "Assumed_Closing_Date",
            "Gross_Purchase_Price_USD",
            "Brokerage_And_Closing_Cost_Pct",
            "Franchise_Structure",
            "Franchise_Fee_Allocation_Terms",
        ],
        [
            "OFFER_A_UNENCUMBERED",
            "Sovereign Lifestyle Hospitality Fund IV, LP",
            "2023-01-15",
            32650000.00,
            1.50,
            "Unencumbered Brand-Exit Delivery",
            "Seller terminates Hilton Tapestry Collection Franchise Agreement #54762 effective as of Closing and bears 100% of contractual Hilton termination Liquidated Damages out of Seller closing proceeds.",
        ],
        [
            "OFFER_B_HILTON_ASSUMPTION",
            "Magnolia Regional Lodging REIT, LLC",
            "2023-01-15",
            31450000.00,
            1.50,
            "Hilton Tapestry Change of Ownership Transfer",
            "Buyer assumes Tapestry branding via a Change of Ownership Transfer: Buyer (Transferee) pays 100% of Hilton's standard Change of Ownership Franchise Application Fee directly to Hilton; Seller pays 100% of Hilton's standard Product Improvement Plan (PIP) preparation fee at Closing (zero termination LDs).",
        ],
    ]

    servicer_rows: list[list[object]] = [
        ["Field", "Value", "Servicing_Notes"],
        ["Facility_Name", "Cadence Bank / SouthState Bank Syndicated Senior Mortgage Loan", "Originated Aug 10, 2018; amended through Fourth Amendment executed Jan 2023"],
        ["Last_P_And_I_Payment_Applied_Date", "2023-01-10", "Regular monthly payment applied Jan 10, 2023"],
        ["Principal_Balance_As_Of_2023_01_10_USD", 20226450.00, "Unpaid principal balance following Jan 10, 2023 installment"],
        ["Accrued_Interest_Start_Date", "2023-01-10", "Accrues from Last_P_And_I_Payment_Applied_Date through Assumed_Closing_Date at contractual fixed rate & day-count basis"],
        ["Payoff_Reconveyance_And_Wire_Admin_Fee_USD", 750.00, "Administrative Agent release & wire processing fee payable at closing"],
        ["Prepayment_Make_Whole_Rule", "Per Executed Senior Loan Agreement", "Verify applicable Prepayment Make-whole Fee % for a bona-fide third-party sale on Assumed_Closing_Date"],
    ]

    broker_note_rows: list[list[object]] = [
        ["Item_ID", "Preliminary_Broker_Underwriting_Assumption", "Counsel_Audit_Directive"],
        [
            "BRK-1",
            "Preliminary broker deck modeled Offer A franchise termination LDs using an industry rule-of-thumb equal to 36 months x T-12 (FY2022) combined Monthly Royalty + Monthly Program Fees at Year-2 ramped rates, while an analyst comment questioned whether grossing Royalty up to its full un-ramped rate applies.",
            "Quantify BOTH the 36x T-12 combined-fee heuristic (ramped vs un-ramped and their spread) AND the actual binding contractual Liquidated Damages under the executed Hilton Franchise Agreement across the operating statements.",
        ],
        [
            "BRK-2",
            "Preliminary broker deck deducted a 1.00% senior bank prepayment fee and deducted full face payoff of the October 31, 2019 Marriott Promissory Note at property closing to clear title.",
            "Verify exact senior loan prepayment fee %, recent loan amendment collateral status, and whether the 2019 Marriott Promissory Note encumbers 1109 White Avenue or accelerates upon a third-party property sale.",
        ],
    ]

    sheets = [
        ("Competing_Buyer_LOIs", loi_rows),
        ("Cadence_Servicer_Statement", servicer_rows),
        ("Broker_Draft_Assumptions", broker_note_rows),
    ]

    content_types = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
        '  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
        '  <Default Extension="xml" ContentType="application/xml"/>',
        '  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
        '  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>',
        '  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>',
    ]
    for idx in range(1, len(sheets) + 1):
        content_types.append(
            f'  <Override PartName="/xl/worksheets/sheet{idx}.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        )
    content_types.append("</Types>")

    root_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>"""

    wb_lines = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">',
        "  <sheets>",
    ]
    wb_rels = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
    ]
    for idx, (sname, _) in enumerate(sheets, start=1):
        wb_lines.append(f'    <sheet name="{saxutils.escape(sname)}" sheetId="{idx}" r:id="rId{idx}"/>')
        wb_rels.append(
            f'  <Relationship Id="rId{idx}" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            f'Target="worksheets/sheet{idx}.xml"/>'
        )
    wb_lines.append("  </sheets>")
    wb_lines.append("</workbook>")
    wb_rels.append("</Relationships>")

    core_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
  xmlns:dc="http://purl.org/dc/elements/1.1/"
  xmlns:dcterms="http://purl.org/dc/terms/"
  xmlns:dcmitype="http://purl.org/dc/dcmitype/"
  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:creator>PHG Dispositions Advisory</dc:creator>
  <cp:lastModifiedBy>PHG Dispositions Advisory</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDTF">{iso_ts}</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">{iso_ts}</dcterms:modified>
</cp:coreProperties>"""

    app_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">
  <Application>Microsoft Excel</Application>
</Properties>"""

    def add_entry(zf: zipfile.ZipFile, arcname: str, data: bytes) -> None:
        zi = zipfile.ZipInfo(filename=arcname, date_time=dt_tuple)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zf.writestr(zi, data)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        add_entry(zf, "[Content_Types].xml", "\n".join(content_types).encode("utf-8"))
        add_entry(zf, "_rels/.rels", root_rels.encode("utf-8"))
        add_entry(zf, "docProps/core.xml", core_xml.encode("utf-8"))
        add_entry(zf, "docProps/app.xml", app_xml.encode("utf-8"))
        add_entry(zf, "xl/workbook.xml", "\n".join(wb_lines).encode("utf-8"))
        add_entry(zf, "xl/_rels/workbook.xml.rels", "\n".join(wb_rels).encode("utf-8"))
        for idx, (_, rows) in enumerate(sheets, start=1):
            add_entry(zf, f"xl/worksheets/sheet{idx}.xml", _build_sheet_xml(rows))

    dest.write_bytes(buf.getvalue())
    ts_epoch = datetime.datetime(2023, 1, 13, 16, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
    os.utime(dest, (ts_epoch, ts_epoch))


def stage() -> None:
    if ENV_DATA.exists():
        shutil.rmtree(ENV_DATA)
    ENV_DATA.mkdir(parents=True, exist_ok=True)

    copied = 0
    t0_epoch = datetime.datetime(2023, 1, 14, 16, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
    for src_rel, dst_rel in STAGED_FILE_MAP:
        src = UNPACKED_MAIN / src_rel
        if not src.is_file():
            raise FileNotFoundError(f"Missing unpacked source: {src}")
        dst = ENV_DATA / dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        if dst.name == "Cumberland House Knoxville 2021.xlsx":
            normalize_ooxml_metadata(dst, "2022-01-14T16:00:00Z", (2022, 1, 14, 16, 0, 0))
        elif dst.name == "Cumberland House Knoxville 2022.xlsx":
            normalize_ooxml_metadata(dst, "2023-01-11T16:00:00Z", (2023, 1, 11, 16, 0, 0))
        if dst.stat().st_mtime > t0_epoch:
            os.utime(dst, (t0_epoch, t0_epoch))
        copied += 1

    adv_xlsx = ENV_DATA / "Disposition_Advisory/Competing_LOIs_and_Servicer_Statement_2023_01_13.xlsx"
    build_disposition_advisory_workbook(adv_xlsx)
    copied += 1

    report = stage_guard.validate_environment(
        TASK_DIR,
        t0=T0,
        withheld_paths=[
            "*5th Amendment*",
            "*07.27.2023*",
            "*Loan Extension*",
            "*2023.xlsx*",
            "*2024*",
            "*2025*",
            "*DST*",
            "*McMurry*",
        ],
    )
    if report["violations"]:
        raise stage_guard.StageGuardError(report)
    print(f"[OK] Staged {copied} files ({report['total_mib']:.2f} MiB) in {ENV_DATA} with 0 stage_guard violations (T0={T0}).")


if __name__ == "__main__":
    stage()
