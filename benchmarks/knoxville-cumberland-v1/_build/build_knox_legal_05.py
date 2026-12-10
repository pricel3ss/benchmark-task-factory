#!/usr/bin/env python3
"""Reproducible staging builder for knox-legal-05-title-survey-easement-compliance-dd (T0 = 2025-06-15)."""
from __future__ import annotations

import datetime
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
UNPACKED_MAIN = REPO_ROOT / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/KNOXVILLE, TN - CUMBERLAND HOUSE"
TASK_DIR = HERE.parent / "knox-legal-05-title-survey-easement-compliance-dd"
ENV_DATA = TASK_DIR / "environment/dataroom"
T0 = "2025-06-15"

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402


EXACT_FILES = [
    # 1. Full Title/ Haystack (Policy #909593, Commitments, Exceptions, Requirements, Vesting Deeds, Tax, Title Objection)
    "Title/Knoxville Policy.pdf",
    "Title/TN-ALTA Plain Language Commitment (6-17-06)-N.PDF",
    "Title/TN-ALTA Plain Language Commitment (6-17-06)-N_Proposed Insured.pdf",
    "Title/Exceptions/SP-Exceptions 10_200310230046467.PDF",
    "Title/Exceptions/SP-Exceptions 11_200409010019253.PDF",
    "Title/Exceptions/SP-Exceptions 12_200308290025893.PDF",
    "Title/Exceptions/SP-Exceptions 12a_200401300073723.PDF",
    "Title/Exceptions/SP-Exceptions 13_1168_169.PDF",
    "Title/Requirements/SP-Requirements 08_200506060097930.PDF",
    "Title/Requirements/SP-Requirements 08a_200511040040981.PDF",
    "Title/Requirements/SP-Requirements 09_201001270049477.PDF",
    "Title/Requirements/SP-Requirements 09a_201204240059457.PDF",
    "Title/Requirements/SP-Requirements 11_201001270049479.PDF",
    "Title/Requirements/SP-Requirements 11a_201204240059458.PDF",
    "Title/Requirements/SP-Requirements 14_201411260029452.PDF",
    "Title/Requirements/SP-Requirements 14a_201503300052358.PDF",
    "Title/Requirements/SP-Requirements 14b_201503300052359.PDF",
    "Title/Tax/Tax Map.PDF",
    "Title/Tax/Tax-Tax Certificate.PDF",
    "Title/Title Objection/FP - Knoxville, TN - Objection Letter (2018 06 19).PDF",
    "Title/Vesting Deed/SP-Vesting Deed 01_200308290025888.PDF",
    "Title/Vesting Deed/SP-Vesting Deed 02_200308290025887.PDF",
    "Title/Vesting Deed/SP-Vesting Deed 03_200308290025877.PDF",
    "Title/Vesting Deed/SP-Vesting Deed 04_200308290025876.PDF",
    "Title/Vesting Deed/SP-Vesting Deed 05_200308290025882.PDF",
    "Title/Vesting Deed/SP-Vesting Deed 06_200308290025883.PDF",
    "Title/Vesting Deed/SP-Vesting Deed 07_200308290025884.PDF",
    "Title/Vesting Deed/SP-Vesting Deed 08_200308290025885.PDF",
    "Title/Vesting Deed/SP-Vesting Deed 09_200308290025886.PDF",
    "Title/Vesting Deed/SP-Vesting Deed 10_200308290025889.PDF",
    "Title/Vesting Deed/SP-Vesting Deed 11_200308290025890.PDF",
    "Title/Vesting Deed/SP-Vesting Deed 12_200308290025892.PDF",
    # 2. Partner ALTA Survey & Zoning Report Haystack (Archive drafts, proposals, invoices + Final)
    "Due Diligence/Third Parties/Partner/Archive/FP - Knoxville, TN - Partner - ALTA and Zoning Report - Proposal (2018 05 04).pdf",
    "Due Diligence/Third Parties/Partner/Archive/FP - Knoxville, TN - Partner - ALTA and Zoning Report - Proposal (2018 05 31) Executed.pdf",
    "Due Diligence/Third Parties/Partner/Archive/FP - Knoxville, TN - Partner - ALTA and Zoning Report - ALTA Survey (2018 05 04).pdf",
    "Due Diligence/Third Parties/Partner/Archive/FP - Knoxville, TN - Partner - ALTA and Zoning Report - ALTA Survey (2018 06 21).pdf",
    "Due Diligence/Third Parties/Partner/Archive/FP - Knoxville, TN - Partner - ALTA Survey (2018 08 08).pdf",
    "Due Diligence/Third Parties/Partner/Archive/FP - Knoxville, TN - Partner - Zoning Report (2018 06 14).pdf",
    "Due Diligence/Third Parties/Partner/FP - Knoxville, TN - Partner - ALTA - Invoice (2018 06 20).pdf",
    "Due Diligence/Third Parties/Partner/FP - Knoxville, TN - Partner - Zoning Report invoice (2018 06 14).pdf",
    "Due Diligence/Third Parties/Partner/FP - Knoxville, TN - Partner - ALTA and Zoning Report - Proposal (2018 05 31) Executedv2.pdf",
    "Due Diligence/Third Parties/Partner/FP - Knoxville, TN - Partner - Zoning Report (2018 08 07)FINAL.pdf",
    "Due Diligence/Third Parties/Partner/FP - Knoxville, TN - Partner - ALTA Survey (2018 08 09)FINAL.pdf",
    # 3. Full Legal/ Haystack (Title Objections, 2025 McMurry Easement, Jackson Lawsuit & Subpoena, White Ave, TVA drafts)
    "Legal/FP - Knoxville, TN - Title Objection Letter (2018 06 19).PDF",
    "Legal/FP - Knoxville, TN - Seller Response to Title Objection Letter (2018 06 25).pdf",
    "Legal/Easement Agreement/Easement Agreement 4.17.25.pdf",
    "Legal/Easement Agreement/Recorded Easement Agreement PHVIF McMurry.pdf",
    "Legal/FP - Knoxville, TN - Lawsuit (2018 08 08).pdf",
    "Legal/Subpoena - Four Points - 2017 incident.pdf",
    "Legal/Jackson lawsuit subpoena response (draft) 07122019.docx",
    "Legal/archive/Jackson Lawsuit Subpoena (draft) 07162019.docx",
    "Legal/Letter Response to Jackson Subpoena (Executed) (07162019).pdf",
    "Legal/White Avenue Hotel Partners/Four Points Knoxville V. White  Avenue Hotel Partners, LLC (1).pdf",
    "Legal/White Avenue Hotel Partners/Four Points Knoxville V. White  Avenue Hotel Partners, LLC (2).pdf",
    "Legal/White Avenue Hotel Partners/Four Points Knoxville V. White  Avenue Hotel Partners, LLC (3).pdf",
    "Legal/Transfer Letter - Peachtree Hospitality (2018 06 19).pdf",
    "Legal/Waller Lansden executed engagement letter for liquor license (2018 07 10).pdf",
    "Legal/FP - Knoxville, TN - TVA (2019 10 24).pdf",
    "Legal/FP - Knoxville, TN - Promissory Note (2019 10 24).pdf",
    # 4. Health Department Repeat Priority Violation Notice & Wrong-Property Decoy
    "Cumberland House Tussie Mussie Repeat Violation.pdf",
    "Market Demand and Financial Analysis - Proposed Hotel - Hillsboro OR.pdf",
    # 5. Safe Non-PII Commercial Permits, Business/Sales-Tax Certificates, Liquor Interim/DBA & Waller Memos
    # (STRICTLY EXCLUDING General Manager Individual Info Form.pdf, J Gauntt DL.pdf, and all officer SSN/KYC apps!)
    "Licenses and Permits/FP - Knoxville, TN - Open Electric Sign Permit (2018 06 29).pdf",
    "Licenses and Permits/FP - Knoxville, TN - Interim Beverage Management Agt (2018 08 10).PDF",
    "Licenses and Permits/2. Draft Application from Counsel/License Fee Request Memo - Peachtree (1).docx",
    "Licenses and Permits/2. Draft Application from Counsel/List of Needs - Four Points Sheraton (1).docx",
    "Licenses and Permits/3. Follow-Up to First Turn/FP - Knoxville, TN - License Fee Request Memo - Peachtree (2).docx",
    "Licenses and Permits/3. Follow-Up to First Turn/FP - Knoxville, TN - List of Needs - Four Points Sheraton (2).docx",
    "Licenses and Permits/ABC Hotel-Motel Liquor License 2018-2019 4824-3071-0128 v1.pdf",
    "Licenses and Permits/ABC Hotel Liquor License - 2019-2020 - Four Points by Sheraton - EXP. 8.16.20.pdf",
    "Licenses and Permits/ABC Liquor License 2020-2021 - Four Points by Sheraton Knoxville (old dba) 4849-5827-8092 v1.pdf",
    "Licenses and Permits/ABC Liquor License 2020-2021 - Cumberland House Knoxville 4822-3476-2700 v1.pdf",
    "Licenses and Permits/ABC Liquor License 2021-2022 - Cumberland House Knoxville 4811-8699-6984 v1.pdf",
    "Licenses and Permits/Business Licenses/City Business License - Four Points by Sheraton - 2018-2019 4830-1971-9280 v1.pdf",
    "Licenses and Permits/Business Licenses/City Business License - PHVIF II Knoxville, LLC (property owner) - 2018-2019 4823-4797-5280 v1.pdf",
    "Licenses and Permits/Business Licenses/County Business License - Four Points by Sheraton - 2018-2019 4828-1740-9648 v1.pdf",
    "Licenses and Permits/Business Licenses/County Business License - PHVIF II Knoxville, LLC (property owner) - 2018-2019 4840-4168-7664 v1.pdf",
    "Licenses and Permits/FP - Knoxville, TN - Beer Permit (2018 09 10).pdf",
    "Licenses and Permits/FP - Knoxville, TN - Engagement Letter (2018 07 10)Executed.pdf",
    "Licenses and Permits/FP - Knoxville, TN - Waller - Cash Deposit Receipt (2018 06 19).pdf",
    "Licenses and Permits/Food Health Permit Four Points Knoxville.pdf",
    "Licenses and Permits/Hotel Health Permit Four Points Knoxville.pdf",
    # 6. Residential Short-Term Rental Unit (STRU) Municipal Decoy
    "Short Term Rental Application/STRU-Application-Form.pdf",
    # 7. SouthState Bank 2023 Executed Environmental Questionnaire
    "Lender/SSB Environmental Questionnaire 1.23 FILLABLE FORM - Knoxville - Executed (2023 06 19).pdf",
    # 8. Hilton Tapestry #54762 Franchise Agreement, QA & 2021-2023 Operating P&Ls
    "Franchise/Hilton/Franchise Agreement/FP - Knoxville, TN - Draft Franchise Agreement (2019 02 06).docx",
    "Franchise/Hilton/Franchise Agreement/FP - Knoxville, TN - Tapestry - Franchise Agreement (2019 03 08)Executed.PDF",
    "QA/FourPoints by Sheraton Knoxville Cumberland House Hotel - May 2019.pdf",
    "QA/TYSCH Opening QA 3.22.21.pdf",
    "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials/Cumberland House Knoxville 2021.xlsx",
    "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials/Cumberland House Knoxville 2022.xlsx",
    "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials/Cumberland House Knoxville 2023.xlsx",
]


def stage() -> None:
    if ENV_DATA.exists():
        shutil.rmtree(ENV_DATA)
    ENV_DATA.mkdir(parents=True, exist_ok=True)

    copied = 0
    t0_epoch = datetime.datetime(2025, 6, 14, 16, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
    for rel in EXACT_FILES:
        if "individual info form" in rel.lower() or "gauntt" in rel.lower():
            raise RuntimeError(f"Hard-blocked PII file in EXACT_FILES: {rel}")
        src = UNPACKED_MAIN / rel
        if not src.is_file():
            raise FileNotFoundError(f"Missing unpacked source: {src}")
        dst = ENV_DATA / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        if dst.suffix.lower() == ".pdf":
            raw = dst.read_bytes()
            patched = raw.replace(b"D:20250916", b"D:20180828")
            if patched != raw:
                assert len(patched) == len(raw)
                dst.write_bytes(patched)
        if dst.stat().st_mtime > t0_epoch:
            os.utime(dst, (t0_epoch, t0_epoch))
        copied += 1

    report = stage_guard.validate_environment(
        TASK_DIR,
        t0=T0,
        withheld_paths=[
            "*Individual Info Form*",
            "*July 2025*",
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
