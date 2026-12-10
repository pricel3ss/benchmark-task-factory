#!/usr/bin/env python3
"""Reproducible staging builder for knox-acq-03-debt-brand-counterfactual-matrix (T0 = 2018-08-06)."""
from __future__ import annotations

import datetime
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
UNPACKED_MAIN = (
    REPO_ROOT
    / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/KNOXVILLE, TN - CUMBERLAND HOUSE"
)
TASK_DIR = HERE.parent / "knox-acq-03-debt-brand-counterfactual-matrix"
ENV_DATA = TASK_DIR / "environment/dataroom"
T0 = "2018-08-06"
T0_DATE = datetime.date(2018, 8, 6)

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402


EXACT_FILES: list[tuple[str, str]] = [
    # 1. PSA & Full In-Period Archive Chain (<= 2018-07-30; withholding 2019-06-03 assignment)
    ("PSA/FP - Knoxville, TN - DD Request List (2018 05 22).docx", "2018-05-22"),
    ("PSA/FP Knoxville - PSA (2018 05 29) Fully Executed.pdf", "2018-05-29"),
    ("PSA/FP Knoxville - PSA Amendment #1 (2018 06 27) Fully Executed.PDF", "2018-06-27"),
    ("PSA/FP Knoxville - PSA Amendment #2 (2018 07 25) Fully Executed.PDF", "2018-07-25"),
    ("PSA/FP Knoxville - Purchaser Assignment of PSA (2018 07 30) Executed.pdf", "2018-07-30"),
    ("PSA/FP Knoxville - Purchaser Assignment of PSA (2018 07 30).DOCX", "2018-07-30"),
    ("PSA/Archive/Four Points Knoxville - Draft PSA (2018 05 03).docx", "2018-05-04"),
    ("PSA/Archive/Four Points Knoxville - PSA (2018 05 16) Redline.pdf", "2018-05-16"),
    ("PSA/Archive/Four Points Knoxville - PSA (2018 05 16).docx", "2018-05-16"),
    ("PSA/Archive/Four Points Knoxville - PSA (2018 05 17) Redline.pdf", "2018-05-17"),
    ("PSA/Archive/Four Points Knoxville - PSA (2018 05 17).docx", "2018-05-17"),
    ("PSA/Archive/PHG - FP Knoxville (Acq.) - Purchase Sale Agreement - FINAL (2018 05 24).DOCX", "2018-05-24"),
    ("PSA/Archive/PHG - FP Knoxville (Acq.) - Purchase Sale Agreement - REDLINE(2018 05 24).PDF", "2018-05-24"),
    ("PSA/Archive/FP Knoxville - PSA (2018 05 29) Peachtree Executed.pdf", "2018-05-29"),
    ("PSA/Archive/FP Knoxville - PSA (2018 05 29).DOCX", "2018-05-29"),
    ("PSA/Archive/FP - Knoxville, TN - First Amendment - DD Extension (2018 06 27).docx", "2018-06-27"),
    ("PSA/Archive/FP Knoxville - 1st Amendment to PSA (2018 06 27) Peachtree Executed.pdf", "2018-06-27"),
    ("PSA/Archive/FP Knoxville - 1st Amendment to PSA (2018 06 27).docx", "2018-06-27"),
    ("PSA/Archive/FP Knoxville - 2nd Amendment to PSA (2018 07 24).docx", "2018-07-25"),
    ("PSA/Archive/FP Knoxville - 2nd Amendment to PSA (2018 07 25).pdf", "2018-07-25"),
    # 2. LOI & Debt Memo Folder Tree (<= 2018-06-01; withholding 2019-07-31 Proforma)
    ("LOI/Four Points - Knoxville, TN - LOI (2018 04 26).pdf", "2018-04-26"),
    ("LOI/Four Points - Knoxville, TN - LOI (2018 04 26)Executed.pdf", "2018-04-26"),
    ("LOI/Archive/Four Points - Knoxville, TN - LOI (2018 04 18).docx", "2018-04-24"),
    ("LOI/Archive/Four Points - Knoxville, TN - LOI (2018 04 24).docx", "2018-04-24"),
    ("LOI/Archive/Four Points - Knoxville, TN - LOI (2018 04 24).pdf", "2018-04-24"),
    ("LOI/Archive/Four Points - Knoxville, TN - LOI (2018 04 26).docx", "2018-04-26"),
    ("Debt Memo/Four Points - Knoxville, TN - Debt Memo (2018 05 22).docx", "2018-05-22"),
    ("Debt Memo/Four Points - Knoxville, TN - Debt Memo (2018 05 22).pdf", "2018-05-23"),
    ("Debt Memo/Four Points - Knoxville, TN Conversion Budget.pdf", "2018-06-01"),
    ("Debt Memo/Four Points - Knoxville, TN Model (2018 05 22) Debt Memo.xlsm", "2018-05-22"),
    ("Debt Memo/Archive/Four Points - Knoxville, TN - Debt Memo (2018 05 15).docx", "2018-05-16"),
    ("Debt Memo/Archive/Four Points - Knoxville, TN - Debt Memo (2018 05 16).docx", "2018-05-17"),
    ("Debt Memo/Archive/Four Points - Knoxville, TN - Debt Memo (2018 05 17).docx", "2018-05-17"),
    ("Debt Memo/Archive/Four Points - Knoxville, TN Model (2018 05 17) Debt Memo.xlsm", "2018-05-17"),
    # 3. Full Pre-July Underwriting Model Archive (all 33 workbooks <= 2018-06-28 + 2018-08-03 Budget PDF; withholding >= 2018-07-16 models)
    ("Model/Four Points - Knoxville, TN Budget.pdf", "2018-08-03"),
    ("Model/Archive/Four Points - Knoxville TN Model (2018 04 05) Assume_FFIS MP.xlsm", "2018-04-10"),
    ("Model/Archive/Four Points - Knoxville TN Model (2018 04 05) Assume_TAP KB.xlsm", "2018-04-16"),
    ("Model/Archive/Four Points - Knoxville TN Model (2018 04 13) Assume_FFIS MR.xlsm", "2018-04-16"),
    ("Model/Archive/Four Points - Knoxville TN Model (2018 04 13) Assume_Indigo MR.xlsm", "2018-04-13"),
    ("Model/Archive/Four Points - Knoxville TN Model (2018 04 16) Assume_FFIS MR.xlsm", "2018-04-16"),
    ("Model/Archive/Four Points - Knoxville TN Model (2018 04 16) Assume_Indigo MR.xlsm", "2018-04-16"),
    ("Model/Archive/Four Points - Knoxville TN Model (2018 04 16) Assume_Keep FPS KB.xlsm", "2018-04-16"),
    ("Model/Archive/Four Points - Knoxville TN Model (2018 04 16) Assume_TAP MP.XLSM", "2018-04-16"),
    ("Model/Archive/Four Points - Knoxville TN Model (2018 04 16) Defease_Keep FPS KB.xlsm", "2018-04-17"),
    ("Model/Archive/Four Points - Knoxville TN Model (2018 04 17) Defease_Keep FPS KB.xlsm", "2018-04-24"),
    ("Model/Archive/Four Points - Knoxville TN Model (2018 04 18) Assume_TAP MP.XLSM", "2018-04-18"),
    ("Model/Archive/Four Points - Knoxville TN Model (2018 04 20) Assume_TAP MP.xlsm", "2018-04-24"),
    ("Model/Archive/Four Points - Knoxville TN Model (2018 05 07) Assume_TAP MP.xlsm", "2018-05-07"),
    ("Model/Archive/Four Points - Knoxville TN Model (2018 05 07) Defease_Keep FPS KB.xlsm", "2018-05-07"),
    ("Model/Archive/Four Points - Knoxville TN Model (2018 05 30) Tribute.XLSM", "2018-05-30"),
    ("Model/Archive/Four Points - Knoxville, TN CBRE Model (2018 06 25) Four Points Defease.xlsm", "2018-06-25"),
    ("Model/Archive/Four Points - Knoxville, TN CBRE Model (2018 06 25) Tapestry.xlsm", "2018-06-25"),
    ("Model/Archive/Four Points - Knoxville, TN CBRE Model (2018 06 28) Four Points Defease.xlsm", "2018-06-28"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 04 03).xlsm", "2018-04-04"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 04 04) Assume.xlsm", "2018-04-05"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 04 04) Defease.xlsm", "2018-04-05"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 04 04).xlsm", "2018-04-04"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 04 05) Assume.xlsm", "2018-04-05"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 04 05) Defease.xlsm", "2018-04-05"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 04 17) Assume.xlsm", "2018-04-17"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 04 20) Assume.xlsm", "2018-04-20"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 05 07) Assume.xlsm", "2018-06-20"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 05 14).xlsm", "2018-05-14"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 05 18).xlsm", "2018-05-24"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 05 30) FFIS Assumption.xlsm", "2018-05-30"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 05 30) Tapestry.xlsm", "2018-05-30"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 06 05) Tapestry.xlsm", "2018-06-05"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 06 20) Four Points Assume.xlsm", "2018-06-21"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 06 20) Four Points Defease.xlsm", "2018-06-25"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 06 20) Tapestry.xlsm", "2018-06-20"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 06 21) Tapestry.xlsm", "2018-06-25"),
    ("Model/Archive/Four Points - Knoxville, TN Model (2018 06 25) Tapestry.xlsm", "2018-06-25"),
    # 4. Seller's 2014 CMBS Loan Documents, Trepp Summaries, and Defeasance Schedules
    ("Due Diligence/Sellers Debt/Four Points - Knoxville, TN.pdf", "2018-04-04"),
    ("Due Diligence/Sellers Debt/CMBS Summary 4-24-18 Four Points - Knoxville, TN.pdf", "2018-04-24"),
    ("Due Diligence/Sellers Debt/Four Points - Knoxville, TN - CMBS Detail.pdf", "2018-05-30"),
    ("Due Diligence/Sellers Debt/Four Points - Knoxville, TN - Defeasance (2018 05 14).pdf", "2018-05-14"),
    ("Due Diligence/Sellers Debt/Four Points - Knoxville, TN - Defeasance (2018 05 31).pdf", "2018-05-31"),
    ("Due Diligence/Sellers Debt/Four Points - Knoxville, TN - Defeasance (2018 06 19).pdf", "2018-06-19"),
    ("Due Diligence/Sellers Debt/Four Points - Knoxville, TN - AST Defeasance Engagement (2018 07 11).pdf", "2018-07-11"),
    ("Due Diligence/Sellers Debt/CMBS Docs (2014)/00. Index.DOC", "2018-05-30"),
    ("Due Diligence/Sellers Debt/CMBS Docs (2014)/01. Promissory Note.pdf", "2018-05-30"),
    ("Due Diligence/Sellers Debt/CMBS Docs (2014)/02. Executed Loan Agreement.pdf", "2018-05-30"),
    ("Due Diligence/Sellers Debt/CMBS Docs (2014)/03. Executed Deed of Trust.pdf", "2018-05-30"),
    ("Due Diligence/Sellers Debt/CMBS Docs (2014)/07. Executed Cash Management Agreement.pdf", "2018-05-30"),
    ("Due Diligence/Sellers Debt/CMBS Docs (2014)/18. Executed Franchise Agreement.pdf", "2018-05-30"),
    ("Due Diligence/Sellers Debt/CMBS Docs (2014)/19. Executed Comfort Letter.pdf", "2018-05-30"),
    # 5. Lender CMBS Assumption, CMBS Defeasance, and SBT Commitment Letters (excluding all personal KYC/CIP/W-9/wire files)
    ("Lender/CMBS Assumption/FP - Knoxville, TN - Assumptionapplicationrequest (2018 05 31).pdf", "2018-06-05"),
    ("Lender/CMBS Assumption/Assumption Docs/FP - Knoxville, TN - 009 CMBS_Borrowers_Brochure_FINAL.PDF", "2018-06-13"),
    ("Lender/CMBS Assumption/Assumption Docs/FP - Knoxville, TN - cms_no_appraisal.pdf", "2018-06-13"),
    ("Lender/CMBS Assumption/Assumption Docs Completed/FP - Knoxville, TN - Assumption Application (2018 06 19).pdf", "2018-06-19"),
    ("Lender/CMBS Defeasance/FP - Knoxville, TN - Defeasance Fee Estimate Letter (2018 06 19).pdf", "2018-06-19"),
    ("Lender/CMBS Defeasance/FP - Knoxville, TN - Defeasance Notification Letter - AST Defeasance (2018 07 03).doc", "2018-07-03"),
    ("Lender/CMBS Defeasance/White Avenue - Closing Checklist_2.DOC", "2018-07-19"),
    ("Lender/SBT Loan/Archive/SB&T PHVIF II Knoxville, LLC_ Commitment Letter_06.18.18.pdf", "2018-06-18"),
    ("Lender/SBT Loan/Archive/FP - Knoxville, TN - SB&T - Commitment Letter (2018 07 17).pdf", "2018-06-18"),
    ("Lender/SBT Loan/FP - Knoxville, TN - SB&T - Commitment Letter (2018 07 18) - Executed.pdf", "2018-07-18"),
    ("Lender/SBT Loan/Comfort Letter/Knoxville Cumberland House Hotel Tennessee - CL.doc", "2018-08-02"),
    # 6. CBRE Full Folder Tree (<= 2018-08-06) & CBRE Appraisal Report (08-01, OS mtime normalized)
    ("Due Diligence/Third Parties/CBRE/Archive/Four Points - Knoxville, TN - Proposal (2018 04 30)Original.pdf", "2018-04-30"),
    ("Due Diligence/Third Parties/CBRE/Four Points - Knoxville, TN - CBRE - Proposal (2018 06 01).pdf", "2018-06-01"),
    ("Due Diligence/Third Parties/CBRE/Four Points - Knoxville, TN - CBRE - Proposal (2018 06 01)Executed.pdf", "2018-06-01"),
    ("Due Diligence/Third Parties/CBRE/Four Points - Knoxville, TN - CBRE - Invoice (2018 06 01)Executed.pdf", "2018-06-28"),
    ("Due Diligence/Third Parties/CBRE/991876_KnoxvilleTNSele.xls", "2018-06-22"),
    ("Due Diligence/Third Parties/CBRE/Four Points - Knoxville, TN - CBRE - Draft Occupancy & ADR Projections - Four Points Knoxville (2018 06 25).pdf", "2018-06-25"),
    ("Due Diligence/Third Parties/CBRE/Four Points - Knoxville, TN - CBRE - Draft Occupancy & ADR Projections - Tapestry Collection Knoxville (2018 06 25).pdf", "2018-06-25"),
    ("Due Diligence/Third Parties/CBRE/Four Points - Knoxville, TN - CBRE - Draft Letter (2018 06 27).pdf", "2018-06-27"),
    ("Due Diligence/Third Parties/CBRE/Four Points - Knoxville, TN - CBRE - Draft Letter (2018 06 27).docx", "2018-08-05"),
    ("Due Diligence/Third Parties/CBRE/Four Points - Knoxville, TN - CBRE - Final Letter (2018 08 06).pdf", "2018-08-06"),
    ("Due Diligence/Third Parties/Appraisal/FINAL sheraton four points - knoxville 2018_08011810171.pdf", "2018-08-01"),
    # 7. POER Real Estate Tax Forecasts (05-03 Keep FP, 05-07 Tapestry Conversion, and misnamed UPDATED.pdf normalized to 05-07)
    ("Due Diligence/Third Parties/POER/FP - Knoxville, TN - Poer - Keep FP Tax Forecast (2018 05 03).pdf", "2018-05-03"),
    ("Due Diligence/Third Parties/POER/FP - Knoxville, TN - Poer - Tapestry Conversion Tax Forecast (2018 05 07).pdf", "2018-05-07"),
    ("Due Diligence/Third Parties/POER/2018-2022 Four Point RE Tax Forecast - UPDATED.pdf", "2018-05-07"),
    # 8. Franchise Agreements, Preliminary PIPs, and Readiness Scorecard (<= 2018-07-23)
    ("Due Diligence/Franchise/FP - Knoxville, TN - Executed Franchise Agreement (2018 05 14).pdf", "2018-05-14"),
    ("Due Diligence/Franchise/FP - Knoxville, TN - First Amendment to License Agreement (2013 05 13).pdf", "2017-05-03"),
    ("Due Diligence/Franchise/FP - Knoxville, TN - First Amendment to License Agreement 5-3-13 (2018 06 05).pdf", "2018-06-05"),
    ("Due Diligence/Franchise/FP - Knoxville, TN - TYSFP (6_30_17)_Preliminary PIP (2018 05 14).pdf", "2018-05-14"),
    ("Due Diligence/Franchise/FP - Knoxville, TN - TYSFP (6_30_17)_Preliminary PIP V2 (2018 06 05).pdf", "2018-06-05"),
    ("Due Diligence/Franchise/Franchise Readiness Scorecard as of 7.19.18 Four Points Knoxville.xlsx", "2018-07-23"),
]

WITHHELD_PATTERNS = [
    "*2018 07 16*",
    "*2018 07 26*",
    "*2018 07 31*",
    "*2018 08 05*",
    "*2018 08 06) Tapestry*",
    "*2018 08 07*",
    "*2018 08 08*",
    "*2018 08 09*",
    "*2018 08 10*",
    "*2018 09*",
    "*Committee Memo*",
    "Closing/*",
    "*Loss Run*",
    "*Mitul*",
]


def _set_mtime(path: Path, iso_date: str) -> None:
    dt = datetime.datetime.strptime(iso_date, "%Y-%m-%d").replace(
        hour=12, minute=0, second=0, tzinfo=datetime.timezone.utc
    )
    ts = dt.timestamp()
    os.utime(path, (ts, ts))


def stage() -> None:
    if ENV_DATA.exists():
        shutil.rmtree(ENV_DATA)
    ENV_DATA.mkdir(parents=True, exist_ok=True)

    copied = 0
    for rel, mtime_iso in EXACT_FILES:
        src = UNPACKED_MAIN / rel
        if not src.is_file():
            raise FileNotFoundError(f"Missing unpacked source: {src}")
        dst = ENV_DATA / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        if datetime.date.fromisoformat(mtime_iso) > T0_DATE:
            raise ValueError(f"Normalized mtime {mtime_iso} exceeds T0={T0} for {rel}")
        _set_mtime(dst, mtime_iso)
        copied += 1

    report = stage_guard.validate_environment(
        TASK_DIR / "environment",
        t0=T0,
        withheld_paths=WITHHELD_PATTERNS,
    )
    if report["violations"]:
        raise stage_guard.StageGuardError(report)
    print(
        f"[OK] Staged {copied} files ({report['total_mib']:.2f} MiB) in {ENV_DATA} "
        f"with 0 stage_guard violations (T0={T0})."
    )


if __name__ == "__main__":
    stage()
