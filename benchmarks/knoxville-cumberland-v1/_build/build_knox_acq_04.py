#!/usr/bin/env python3
"""Reproducible staging builder for knox-acq-04-mep-pca-zoning-capex-reconciliation (T0 = 2018-08-07)."""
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
TASK_DIR = HERE.parent / "knox-acq-04-mep-pca-zoning-capex-reconciliation"
ENV_DATA = TASK_DIR / "environment/dataroom"
T0 = "2018-08-07"
T0_DATE = datetime.date(2018, 8, 7)

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402


EXACT_FILES: list[tuple[str, str]] = [
    # 1. Allana Buick & Bers (ABB) Mechanical Assessment & Deferred Maintenance Workbook (excluding wire sheet)
    ("Due Diligence/Third Parties/ABB/FP - Knoxville, TN - ABB - Mechanical Assessment Proposal (2018 06 13).pdf", "2018-06-13"),
    ("Due Diligence/Third Parties/ABB/FP - Knoxville, TN - ABB - Mechanical Assessment Proposal (2018 06 13) Executed.pdf", "2018-06-13"),
    ("Due Diligence/Third Parties/ABB/FP - Knoxville, TN - ABB - Mechanical Assessment Report (2018 06 22).pdf", "2018-06-22"),
    ("Due Diligence/Third Parties/ABB/FP - Knoxville, TN - ABB - Mechanical Assessment Invoice (2018 08 06).pdf", "2018-08-06"),
    ("Due Diligence/Third Parties/ABB/Knoxville Deferred Maintenance.xlsx", "2018-07-10"),
    # 2. Terracon PCA & Phase I ESA (Draft 06-25 & Final 07-31)
    ("Due Diligence/Third Parties/Terracon/FP - Knoxville, TN - Terracon - ESA and PCA Proposal (2018 05 04).pdf", "2018-05-04"),
    ("Due Diligence/Third Parties/Terracon/FP - Knoxville, TN - Terracon - ESA and PCA Proposal (2018 05 31) Executed.pdf", "2018-05-31"),
    ("Due Diligence/Third Parties/Terracon/Archive/FP - Knoxville, TN - Terracon - PCA (2018 06 25).PDF", "2018-06-25"),
    ("Due Diligence/Third Parties/Terracon/Archive/FP - Knoxville, TN - Terracon - ESA (2018 06 25).pdf", "2018-06-25"),
    ("Due Diligence/Third Parties/Terracon/FP - Knoxville, TN - Terracon - PCA Invoice (2018 06 25).pdf", "2018-06-25"),
    ("Due Diligence/Third Parties/Terracon/FP - Knoxville, TN - Terracon - ESA Invoice (2018 06 25).pdf", "2018-06-25"),
    ("Due Diligence/Third Parties/Terracon/FP - Knoxville, TN - Terracon - State Bank Reliance Agreement (2018 07 26).pdf", "2018-07-26"),
    ("Due Diligence/Third Parties/Terracon/FP - Knoxville, TN - Terracon - PCA (2018 07 31) FINAL.pdf", "2018-07-31"),
    ("Due Diligence/Third Parties/Terracon/FP - Knoxville, TN - Terracon - ESA (2018 07 31) FINAL.pdf", "2018-07-31"),
    # 3. Partner Engineering ALTA Survey & Zoning Reports <= 2018-08-07 (withholding 08-08 & 08-09 ALTA Surveys)
    ("Due Diligence/Third Parties/Partner/Archive/FP - Knoxville, TN - Partner - ALTA and Zoning Report - Proposal (2018 05 04).pdf", "2018-05-04"),
    ("Due Diligence/Third Parties/Partner/Archive/FP - Knoxville, TN - Partner - ALTA and Zoning Report - Proposal (2018 05 31) Executed.pdf", "2018-05-31"),
    ("Due Diligence/Third Parties/Partner/FP - Knoxville, TN - Partner - ALTA and Zoning Report - Proposal (2018 05 31) Executedv2.pdf", "2018-05-31"),
    ("Due Diligence/Third Parties/Partner/Archive/FP - Knoxville, TN - Partner - ALTA and Zoning Report - ALTA Survey (2018 05 04).pdf", "2018-05-04"),
    ("Due Diligence/Third Parties/Partner/Archive/FP - Knoxville, TN - Partner - ALTA and Zoning Report - ALTA Survey (2018 06 21).pdf", "2018-06-21"),
    ("Due Diligence/Third Parties/Partner/Archive/FP - Knoxville, TN - Partner - Zoning Report (2018 06 14).pdf", "2018-06-14"),
    ("Due Diligence/Third Parties/Partner/Archive/FP - Knoxville, TN - Partner - Zoning Report (2018 06 14)v2.pdf", "2018-06-14"),
    ("Due Diligence/Third Parties/Partner/Archive/FP - Knoxville, TN - Partner - Zoning Report (2018 06 26).pdf", "2018-06-26"),
    ("Due Diligence/Third Parties/Partner/FP - Knoxville, TN - Partner - Zoning Report invoice (2018 06 14).pdf", "2018-06-14"),
    ("Due Diligence/Third Parties/Partner/FP - Knoxville, TN - Partner - ALTA - Invoice (2018 06 20).pdf", "2018-06-20"),
    ("Due Diligence/Third Parties/Partner/FP - Knoxville, TN - Partner - Zoning Report (2018 08 07)FINAL.pdf", "2018-08-07"),
    # 4. Preliminary PIPs & Franchise Readiness Scorecard <= 2018-08-07
    ("Due Diligence/Franchise/FP - Knoxville, TN - TYSFP (6_30_17)_Preliminary PIP (2018 05 14).pdf", "2018-05-14"),
    ("Due Diligence/Franchise/FP - Knoxville, TN - TYSFP (6_30_17)_Preliminary PIP V2 (2018 06 05).pdf", "2018-06-05"),
    ("Due Diligence/Franchise/Franchise Readiness Scorecard as of 7.19.18 Four Points Knoxville.xlsx", "2018-07-19"),
    ("Franchise/Hilton/PIP/FP - Knoxville, TN - HIlton - Tapestry PIP REQUEST 2017 (2018 07 03).pdf", "2018-07-03"),
    ("Franchise/Hilton/PIP/FP - Knoxville, TN - Tapestry Draft PIP (2018 08 07).pdf", "2018-08-07"),
    # 5. Property COPE Insurance Schedules (strictly excluding all Loss Run files!)
    ("Due Diligence/Insurance/PHG/FP - Knoxville, TN - Insurance Quote - New Location Form (2018 05 22).xlsx", "2018-05-22"),
    ("Due Diligence/Insurance/PHG/FP - Knoxville TN - Estimated Rates & Pricing (2018 05 30).xlsx", "2018-05-30"),
    # 6. SBT Commitment Letters <= 2018-07-18 & May 2018 Debt Memo / Conversion Budget
    ("Lender/SBT Loan/Archive/SB&T PHVIF II Knoxville, LLC_ Commitment Letter_06.18.18.pdf", "2018-06-18"),
    ("Lender/SBT Loan/FP - Knoxville, TN - SB&T - Commitment Letter (2018 07 18) - Executed.pdf", "2018-07-18"),
    ("Debt Memo/Four Points - Knoxville, TN - Debt Memo (2018 05 22).pdf", "2018-05-22"),
    ("Debt Memo/Four Points - Knoxville, TN Conversion Budget.pdf", "2018-06-01"),
]

WITHHELD_PATTERNS = [
    "*Budget Sensitivity*",
    "*2018 08 08*",
    "*2018 08 09*",
    "*2018 08 10*",
    "*Closing*",
    "*Loss Run*",
    "*PIP & Renovation*",
    "*2019*",
    "*2020*",
    "*2021*",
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
