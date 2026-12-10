#!/usr/bin/env python3
"""Reproducible staging builder for knox-legal-04-marriott-ld-note-milestone-audit-2025 (T0 = 2025-08-15)."""
from __future__ import annotations

import datetime
import io
import os
import shutil
import sys
import xml.sax.saxutils as saxutils
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
UNPACKED_MAIN = REPO_ROOT / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/KNOXVILLE, TN - CUMBERLAND HOUSE"
TASK_DIR = HERE.parent / "knox-legal-04-marriott-ld-note-milestone-audit-2025"
ENV_DATA = TASK_DIR / "environment/dataroom"
T0 = "2025-08-15"

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402


EXACT_FILES = [
    # Full Franchise/Marriott in-period haystack (Application, Archive, A&A chain, Comfort Letters, BSA, LD Memos, Termination)
    "Franchise/Marriott/Application/FP - Knoxville, TN - Franchise Application - FP Knoxville Cumberland House TN - DKSKW (002) (2018 05 30).pdf",
    "Franchise/Marriott/Application/FP - Knoxville, TN - Franchise Application - FP Knoxville Cumberland House TN - DKSKW (002) (2018 05 30) Executed.pdf",
    "Franchise/Marriott/Archive/FP - Knoxville, TN - Franchise Agreement (2018 07 02).DOC",
    "Franchise/Marriott/Assignment & Assumption/Archive/FP - Knoxville - A&A Signature Pages (2018 08 10).pdf",
    "Franchise/Marriott/Assignment & Assumption/Archive/FP Knoxville Cumberland House Hotel, Tennessee - A&A (2018 08 06).DOC",
    "Franchise/Marriott/Assignment & Assumption/Archive/Knoxville Cumberland House Hotel, Tennessee - A&A (2018 08 10) Redline.pdf",
    "Franchise/Marriott/Assignment & Assumption/Archive/Knoxville Cumberland House Hotel, Tennessee - A&A (2018 08 10).doc",
    "Franchise/Marriott/Assignment & Assumption/Knoxville Cumberland House Hotel, Tennessee - A&A (2018 08 10) Fully Executed.pdf",
    "Franchise/Marriott/Assignment & Assumption/Knoxville Cumberland House Hotel, Tennessee - A&A (2018 08 14) Redline.pdf",
    "Franchise/Marriott/Assignment & Assumption/Knoxville Cumberland House Hotel, Tennessee - A&A (2018 08 14).doc",
    "Franchise/Marriott/BSA Food-Fire-Life Safety Success Plan-2018.pdf",
    "Franchise/Marriott/BSA Summary Results-2018.pdf",
    "Franchise/Marriott/Business Letter - FP Knoxville Cumberland House, TN - DKSKW.PDF",
    "Franchise/Marriott/Comfort Letter/PHG Comfort Letter Sig Pages.pdf",
    "Franchise/Marriott/Comfort Letter/PHVIF II Knoxville, LLC - Comfort Letter (2018 08 10) Fully Executed.pdf",
    "Franchise/Marriott/FP - Knoxville, TN - AA (2018 08 09)SellerRedline.docx",
    "Franchise/Marriott/FP - Knoxville, TN - Executed Franchise Agreement (2018 05 14).pdf",
    "Franchise/Marriott/FP - Knoxville, TN - Four Points - Assignment and Assumption (2018 08 16)Executed.pdf",
    "Franchise/Marriott/FP - Knoxville, TN - Four Points - Comfort Letter (2018 08 16)Executed.pdf",
    "Franchise/Marriott/FP - Knoxville, TN - Four Points FDD (2018 05 14).pdf",
    "Franchise/Marriott/FP - KnoxvilleFranchise Readiness Scorecard (2018 07 19).xlsx",
    "Franchise/Marriott/Marriott LD Memo/Archive/FP - Knoxville, TN - Email (2019 08 08)Draft.docx",
    "Franchise/Marriott/Marriott LD Memo/Archive/FP - Knoxville, TN - Email (2019 08 08)DraftMP.docx",
    "Franchise/Marriott/Marriott LD Memo/Archive/FP - Knoxville, TN - Email (2019 08 08)Draftv2.docx",
    "Franchise/Marriott/Marriott LD Memo/Archive/FP - Knoxville, TN - Email (2019 08 09).docx",
    "Franchise/Marriott/Marriott LD Memo/FP - Knoxville TN - Email (2019 08 13) (BW Comments).docx",
    "Franchise/Marriott/Marriott LD Memo/FP - Knoxville TN - Email (2019 08 13) (Clean).docx",
    "Franchise/Marriott/Marriott LD Memo/FP - Knoxville TN - Email (2019 08 13) (Clean)v2.docx",
    "Franchise/Marriott/Marriott LD Memo/Knoxville Four Point Restricted Area Map 08092019 with Hotels.png",
    "Franchise/Marriott/Termination/FP Knoxville Cumberland House, TN - TA (Executed) - 2019_10_31.pdf",
    "Franchise/Marriott/Termination/FP Knoxville Cumberland House, TN - Prom. Note (Executed) - 2019_10_31.pdf",
    "Franchise/Letter enclosed with documents related to the system exit and de-branding of the above-referenced hotel.pdf",
    # Hilton Rebrand Franchise Haystack
    "Franchise/Hilton/Application/FP - Knoxville, TN - Tapestry App (2018 07 25).pdf",
    "Franchise/Hilton/Application/FP - Knoxville, TN - Tapestry App Executed (2018 07 26).pdf",
    "Franchise/Hilton/Franchise Agreement/FP - Knoxville, TN - Draft Franchise Agreement (2019 02 06).docx",
    "Franchise/Hilton/Franchise Agreement/FP - Knoxville, TN - Tapestry - Franchise Agreement (2019 03 08)Executed.PDF",
    "Franchise/Hilton/Indemnity Letter/FP - Knoxville, TN - Indemnity Letter (2018 06 18).pdf",
    # Supply Notification, Management Agreement & Wrong-Property Decoy
    "Supply Notification Letter/Peachtree Hotel Group, LLC - SHS TN-Knoxville-Downtown 09-2019.pdf",
    "Management Agreement/PHVIF II Knoxville, LLC - Management Agreement (2018 08 01) Redline.docx",
    "Management Agreement/PHVIF II Knoxville, LLC - Management Agreement (2018 08 08) Executed.pdf",
    "Market Demand and Financial Analysis - Proposed Hotel - Hillsboro OR.pdf",
    # Legal/ Haystack (incl. unexecuted Oct 24, 2019 TVA & Promissory Note draft decoys)
    "Legal/FP - Knoxville, TN - TVA (2019 10 24).pdf",
    "Legal/FP - Knoxville, TN - Promissory Note (2019 10 24).pdf",
    "Legal/FP - Knoxville, TN - Title Objection Letter (2018 06 19).PDF",
    "Legal/FP - Knoxville, TN - Seller Response to Title Objection Letter (2018 06 25).pdf",
    "Legal/FP - Knoxville, TN - Lawsuit (2018 08 08).pdf",
    "Legal/Transfer Letter - Peachtree Hospitality (2018 06 19).pdf",
    "Legal/Easement Agreement/Recorded Easement Agreement PHVIF McMurry.pdf",
    # Commercial Senior Loan & Collateral Documents (confirming Marriott Note has zero property lien)
    "Lender/Loan Documents/SB&T _ PHVIF Knoxville  - Loan Agreement (18791197_4).pdf",
    "Lender/Loan Documents/SB&T _ PHVIF Knoxville - SBT Loan Note (18789400_1).pdf",
    "Lender/Loan Documents/SB&T _PHVIF Knoxville - ACB Loan Note (18789721_1).pdf",
    "Lender/Loan Documents/State Bank & Trust _ PHVIF Knoxville - Deed of Trust, Assignment of Rents and Leases and Security Agreement (18789808_3).pdf",
    "Lender/Loan Documents/State Bank & Trust_ PHVIF Knoxville - Assignment of Leases, Rents and Profits (18790355_2).pdf",
    "Lender/Loan Documents/State Bank & Trust_ PHVIF Knoxville- Guaranty _ PHG II (18791054_2).pdf",
    "Lender/Corona/Tapestry - Knoxville - Loan Mod - Corona (2020 04 04) - Fully Executed.pdf",
    "Lender/Loan Mod/Amendment 1/FP - Knoxville - Loan Mod #1 - Loan Agmt (2020 04 09) - Executed.pdf",
    "Lender/Loan Mod/Amendment 1/FP - Knoxville - Loan Mod #1 - Deed of Trust (2020 04 14) - Executed.Recorded.PDF",
    "Lender/Loan Mod/Tapestry - Knoxville - Loan Mod - #4 (2023 01 06) (003).pdf",
    "Lender/Loan Mod/Loan Extension/Final Loan Extension Documents/Cadence - PHG Knoxville -  5th Amendment (Fully Executed) 07.27.2023.pdf",
]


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


def write_clean_xlsx(dest: Path, sheets: list[tuple[str, list[list[object]]]], iso_ts: str) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    dt_tuple = (2025, 8, 14, 16, 0, 0)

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
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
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
  <dc:creator>Peachtree Hotel Group Asset Management</dc:creator>
  <cp:lastModifiedBy>Peachtree Hotel Group Asset Management</cp:lastModifiedBy>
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
    ts_epoch = datetime.datetime(2025, 8, 14, 16, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
    os.utime(dest, (ts_epoch, ts_epoch))


def build_pipeline_workbook(dest: Path) -> None:
    pipeline_rows: list[list[object]] = [
        [
            "Project_ID",
            "Hotel_Project_Name",
            "Market_Location",
            "Marriott_Brand",
            "Applicant_Entity",
            "Controlling_Principals",
            "Development_Type",
            "Application_Submitted_Date",
            "Full_App_Fee_Paid",
            "HDC_Approval_Date",
            "HDC_FA_Execution_Deadline_Days",
            "FA_Executed_Date",
            "Authorized_Opening_Date",
            "Sponsor_Status_Notes",
        ],
        [
            "PHG-M01",
            "Aloft Chattanooga Downtown",
            "Chattanooga Downtown, TN",
            "Aloft",
            "PHG Chattanooga Downtown, LLC",
            "Gregory M. Friedman, Jatin Desai & Mitul K. Patel",
            "New Construction",
            "2020-03-10",
            "Yes",
            "2020-05-12",
            150,
            "2020-08-04",
            "2022-06-15",
            "Ground-up downtown hotel; opened with Marriott authorization.",
        ],
        [
            "PHG-M02",
            "Courtyard Savannah Historic District",
            "Savannah, GA",
            "Courtyard by Marriott",
            "PHG Savannah Courtyard, LLC",
            "Gregory M. Friedman, Jatin Desai & Mitul K. Patel",
            "Conversion of Existing Independent Hotel",
            "2020-08-14",
            "Yes",
            "2020-10-16",
            150,
            "2021-01-12",
            "2022-04-01",
            "Conversion of existing non-Marriott boutique lodging facility; opened April 1, 2022.",
        ],
        [
            "PHG-M03",
            "AC Hotel Huntsville Research Park",
            "Huntsville, AL",
            "AC Hotel by Marriott",
            "PHVIF III Huntsville, LLC",
            "Gregory M. Friedman, Jatin Desai & Mitul K. Patel",
            "New Construction",
            "2020-06-15",
            "Yes",
            "2020-08-15",
            150,
            "2020-11-10",
            "2023-05-10",
            "To-be-constructed new development; FA signed within HDC window; opened May 10, 2023.",
        ],
        [
            "PHG-M04",
            "Residence Inn Nashville Airport South",
            "Nashville, TN",
            "Residence Inn by Marriott",
            "PHVIF III Nashville Airport, LLC",
            "Gregory M. Friedman, Jatin Desai & Mitul K. Patel",
            "New Construction",
            "2021-01-15",
            "Yes",
            "2021-03-20",
            150,
            "2021-06-15",
            "2024-10-01",
            "To-be-constructed new development; FA signed within HDC window; MEP switchgear delay pushed authorized opening to Oct 1, 2024.",
        ],
        [
            "PHG-M05",
            "SpringHill Suites Asheville Biltmore",
            "Asheville, NC",
            "SpringHill Suites by Marriott",
            "PHG Asheville Biltmore, LLC",
            "Gregory M. Friedman, Jatin Desai & Mitul K. Patel",
            "New Construction",
            "2021-05-03",
            "Yes",
            "2021-07-01",
            150,
            "2022-02-14",
            "N/A",
            "HDC Approval terms required Franchise Agreement execution within 150 calendar days of HDC Approval; applicant missed deadline and HDC Approval terminated 2021-11-29.",
        ],
        [
            "PHG-M06",
            "TownePlace Suites Greenville Downtown",
            "Greenville, SC",
            "TownePlace Suites by Marriott",
            "PHVIF III Greenville, LLC",
            "Gregory M. Friedman, Jatin Desai & Mitul K. Patel",
            "New Construction",
            "2021-12-20",
            "Yes",
            "2022-02-18",
            150,
            "2022-05-15",
            "2024-06-01",
            "To-be-constructed new development; FA signed within HDC window; opened June 1, 2024.",
        ],
    ]

    notice_rows: list[list[object]] = [
        [
            "Notice_ID",
            "Notice_Date",
            "Sender",
            "Recipients",
            "Contract_Provision_Invoked",
            "Formal_Notice_Action",
        ],
        [
            "MAR-2021-12-18",
            "2021-12-18",
            "The Sheraton LLC (Franchise Legal & Development Administration)",
            "PHVIF II Knoxville, LLC & Peachtree Hotel Group II, LLC",
            "Termination Agreement Section 4(b)(1) & Promissory Note",
            "Formal written Milestone 1 determination and 90-day payment demand notifying Licensee that only the qualifying applications active on the Milestone 1 Date were accepted toward Milestone 1, demanding payment of the resulting Milestone 1 shortfall installment within 90 calendar days of Notice_Date, and electing immediate acceleration upon nonpayment.",
        ],
        [
            "MAR-2022-01-05",
            "2022-01-05",
            "The Sheraton LLC (Franchise Legal & Development Administration)",
            "PHVIF II Knoxville, LLC & Peachtree Hotel Group II, LLC",
            "Termination Agreement Section 4(b)(1)",
            "Written notice rejecting Project PHG-M06 for Knoxville Deferred-Fee waiver credit because the application was submitted after the Milestone 1 Date.",
        ],
        [
            "MAR-2023-05-25",
            "2023-05-25",
            "The Sheraton LLC (Franchise Legal & Development Administration)",
            "PHVIF II Knoxville, LLC & Peachtree Hotel Group II, LLC",
            "Termination Agreement Section 4(b)(2) & Section 4(b)(4)",
            "Written confirmation that Project PHG-M03 timely opened with Licensor authorization prior to its applicable Milestone 2 Date, earning the corresponding Deferred-Fee principal waiver retroactive to the Termination Date.",
        ],
        [
            "MAR-2024-09-16",
            "2024-09-16",
            "The Sheraton LLC (Franchise Legal & Development Administration)",
            "PHVIF II Knoxville, LLC & Peachtree Hotel Group II, LLC",
            "Termination Agreement Section 4(b)(2)(D) & Promissory Note",
            "Formal written election of acceleration confirming that Project PHG-M04 failed to open on or before its applicable Milestone 2 Date and declaring the corresponding Section 4(b)(2)(D) Deferred-Fee tranche immediately due as of that missed Milestone 2 Date.",
        ],
        [
            "MAR-2025-08-05",
            "2025-08-05",
            "The Sheraton LLC (Outside Collection Counsel)",
            "PHVIF II Knoxville, LLC & Peachtree Hotel Group II, LLC",
            "Termination Agreement Sections 4(b)(3), 8 & Promissory Note",
            "Post-Maturity default demand confirming zero principal or interest payments have been made on the Promissory Note through the Maturity Date / Outside Due Date and demanding immediate wire payment of all unpaid principal plus Default Rate interest accrued from each defaulted tranche due date.",
        ],
    ]

    write_clean_xlsx(
        dest,
        [("Pipeline_Projects", pipeline_rows), ("Marriott_Notice_Log", notice_rows)],
        "2025-08-14T16:00:00Z",
    )


def stage() -> None:
    if ENV_DATA.exists():
        shutil.rmtree(ENV_DATA)
    ENV_DATA.mkdir(parents=True, exist_ok=True)

    copied = 0
    t0_epoch = datetime.datetime(2025, 8, 14, 16, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
    for rel in EXACT_FILES:
        src = UNPACKED_MAIN / rel
        if not src.is_file():
            raise FileNotFoundError(f"Missing unpacked source: {src}")
        dst = ENV_DATA / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        if dst.stat().st_mtime > t0_epoch:
            os.utime(dst, (t0_epoch, t0_epoch))
        copied += 1

    pipeline_xlsx = ENV_DATA / "Sponsor_Pipeline/PHG_Marriott_Pipeline_Schedule_2025_08.xlsx"
    build_pipeline_workbook(pipeline_xlsx)
    copied += 1

    report = stage_guard.validate_environment(
        TASK_DIR,
        t0=T0,
        withheld_paths=[
            "*2025 09*",
            "*2025-09*",
            "*2025 10*",
            "*2025-10*",
            "*2025 11*",
            "*2025-11*",
            "*Final Sales Analysis*",
            "*251123*",
        ],
    )
    if report["violations"]:
        raise stage_guard.StageGuardError(report)
    print(f"[OK] Staged {copied} files ({report['total_mib']:.2f} MiB) in {ENV_DATA} with 0 stage_guard violations (T0={T0}).")


if __name__ == "__main__":
    stage()
