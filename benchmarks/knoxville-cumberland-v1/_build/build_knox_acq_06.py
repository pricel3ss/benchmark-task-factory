#!/usr/bin/env python3
"""Reproducible staging builder for knox-acq-06-vendor-contracts-transition-liability (T0 = 2018-07-12)."""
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
TASK_DIR = HERE.parent / "knox-acq-06-vendor-contracts-transition-liability"
ENV_DATA = TASK_DIR / "environment/dataroom"
T0 = "2018-07-12"
T0_DATE = datetime.date(2018, 7, 12)

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402


EXACT_FILES: list[tuple[str, str | None]] = [
    # 1. Root Due Diligence Seller Summary (<= 2018-07-12)
    ("FP - Knoxville, TN - Due Diligence Request - Seller Summary (2018 06 11).xlsx", "2018-06-11"),
    # 2. PSA & Archive chain <= 2018-07-12 (strictly withholding 07-24/07-25 2nd Amendment & 07-30 Assignment)
    ("PSA/FP - Knoxville, TN - DD Request List (2018 05 22).docx", "2018-05-22"),
    ("PSA/FP Knoxville - PSA (2018 05 29) Fully Executed.pdf", "2018-05-29"),
    ("PSA/FP Knoxville - PSA Amendment #1 (2018 06 27) Fully Executed.PDF", "2018-06-27"),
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
    # 3. Due Diligence/Contracts (3-stage assumption schedules, vendor summary, active agreements & 75pp scanned packets)
    ("Due Diligence/Contracts/FP - Knoxville, TN - Avendra 1-17.pdf", "2017-01-06"),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Contracts Assumption (2018 06 18).xlsx", "2018-06-18"),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Contracts Assumption (2018 07 10)PSCompleted.xlsx", "2018-07-10"),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Contracts Assumption (2018 07 12)Final.pdf", "2018-07-12"),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Contracts Assumption (2018 07 12)Final.xlsx", "2018-07-12"),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Safety Net W-Fi Access Points.pdf", "2018-06-12"),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Safety_NetAccess_Inc.pdf", "2018-05-01"),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Simplex 1 - 2012 Bundle & Backflow Agreements - signed.pdf", "2012-03-16"),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Simplex 2 - Full Bundle Agreement.pdf", "2012-03-16"),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Vendor 1 (2018 06 05).pdf", "2018-06-05"),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Vendor 2 (2018 06 05).pdf", "2018-06-05"),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Vendor Summary (2018 06 14).docx", "2018-06-14"),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Waste Management.pdf", "2018-07-02"),
    ("Due Diligence/Contracts/FP - Knoxville, TN - safetynet access Knoxville.pdf", "2017-08-21"),
    # 4. Due Diligence/Leases (equipment finance lease)
    ("Due Diligence/Leases/FP - Knoxville, TN - printworks knoxville.pdf", "2018-06-12"),
]

WITHHELD_PATTERNS = [
    "*Amendment #2*",
    "*2nd Amendment*",
    "*Purchaser Assignment*",
    "*Transition Checklist*",
    "*Closing*",
    "*2018 07 24*",
    "*2018 07 25*",
    "*2018 07 30*",
    "*2018 08*",
    "*2019*",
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
        norm_iso = mtime_iso or T0
        if datetime.date.fromisoformat(norm_iso) > T0_DATE:
            raise ValueError(f"Normalized mtime {norm_iso} exceeds T0={T0} for {rel}")
        _set_mtime(dst, norm_iso)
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
