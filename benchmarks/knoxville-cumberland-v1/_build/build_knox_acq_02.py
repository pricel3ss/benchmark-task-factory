#!/usr/bin/env python3
"""Reproducible staging builder for knox-acq-02-cutoff-prorations-trueup-audit.

Stages executed PSA/Closing agreements, the August 10, 2018 Executed Closing Statement,
Closing/Prorations schedules and backup packets (strictly excluding guest-folio/guest-name
PDFs AR & Advance Deposits.pdf and Room Revenue Report.pdf), and Due Diligence property
tax, utility, and vendor contract assumption files as of T0 = 2018-08-15.
"""
from __future__ import annotations

import datetime as dt
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
UNPACKED_ROOT = (
    REPO_ROOT
    / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house"
    / "KNOXVILLE, TN - CUMBERLAND HOUSE"
)
TASK_DIR = (
    REPO_ROOT
    / "benchmarks/knoxville-cumberland-v1/knox-acq-02-cutoff-prorations-trueup-audit"
)
DEAL_DIR = TASK_DIR / "environment/deal"
STAGE_GUARD = REPO_ROOT / "benchmarks/knoxville-cumberland-v1/_build/stage_guard.py"

T0 = "2018-08-15"
T0_EPOCH = dt.datetime(2018, 8, 15, 12, 0, 0, tzinfo=dt.timezone.utc).timestamp()

STAGED_FILES: list[tuple[str, str | None]] = [
    # Executed PSA & Amendments
    ("PSA/FP Knoxville - PSA (2018 05 29) Fully Executed.pdf", None),
    ("PSA/FP Knoxville - PSA Amendment #1 (2018 06 27) Fully Executed.PDF", None),
    ("PSA/FP Knoxville - PSA Amendment #2 (2018 07 25) Fully Executed.PDF", None),
    ("PSA/FP Knoxville - Purchaser Assignment of PSA (2018 07 30) Executed.pdf", None),
    # Executed Closing Statement & Post-Closing / Escrow Holdback Agreements
    ("Closing/Closing Statement/FP - Knoxville, TN - Closing Statement (2018 08 10) Fully Executed.pdf", None),
    (
        "Closing/Closing Documents/PHVIF II Knoxville, LLC - Escrow Holdback Agt (executed August 10, 2018)).PDF",
        "2018-08-10",
    ),
    (
        "Closing/Closing Documents/PHVIF II Knoxville, LLC - Post-Closing Matters Agreement (2018 08 10).pdf",
        "2018-08-10",
    ),
    # Closing Prorations Workbook & Commercial Backup (EXCLUDING AR & Advance Deposits.pdf & Room Revenue Report.pdf)
    ("Closing/Prorations/Proration Schedule Template 08 10 18.xls", "2018-08-10"),
    ("Closing/Prorations/Bank Counts.pdf", None),
    ("Closing/Prorations/Beverage Inventory.xls", None),
    ("Closing/Prorations/Food Inventory.xlsx", None),
    ("Closing/Prorations/Gift Shop Inventory.xls", None),
    ("Closing/Prorations/Linen Storage Inventory.xlsx", None),
    ("Closing/Prorations/Prepaids.pdf", None),
    ("Closing/Prorations/Pro Rata.pdf", None),
    ("Closing/Prorations/utilities.pdf", None),
    # Due Diligence Real Estate Tax, Utilities & Contracts Assumption
    ("Due Diligence/Taxes/Real Estate Tax/FP - Knoxville, TN - City RE Tax (2017).pdf", None),
    ("Due Diligence/Taxes/Real Estate Tax/FP - Knoxville, TN - County RE Tax (2017).pdf", None),
    ("Due Diligence/Utilities/FP - Knoxville, TN - KUB (2018 03).pdf", None),
    ("Due Diligence/Utilities/FP - Knoxville, TN - KUB (2018 04).pdf", None),
    ("Due Diligence/Utilities/FP - Knoxville, TN - KUB (2018 05).pdf", None),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Contracts Assumption (2018 06 18).xlsx", None),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Contracts Assumption (2018 07 10)PSCompleted.xlsx", None),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Contracts Assumption (2018 07 12)Final.pdf", None),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Contracts Assumption (2018 07 12)Final.xlsx", None),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Safety_NetAccess_Inc.pdf", None),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Simplex 1 - 2012 Bundle & Backflow Agreements - signed.pdf", None),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Simplex 2 - Full Bundle Agreement.pdf", None),
    ("Due Diligence/Contracts/FP - Knoxville, TN - Waste Management.pdf", None),
]

WITHHELD_PATTERNS = [
    "AR & Advance Deposits.pdf",
    "Room Revenue Report.pdf",
    "Advance Deposits (2018 06 04).pdf",
    "Committee Memo",
    ".xlsm",
]


def main() -> int:
    if not UNPACKED_ROOT.exists():
        raise FileNotFoundError(f"Unpacked dataroom missing: {UNPACKED_ROOT}")

    if DEAL_DIR.exists():
        shutil.rmtree(DEAL_DIR)
    DEAL_DIR.mkdir(parents=True, exist_ok=True)

    total_bytes = 0
    for rel_path, override_date in STAGED_FILES:
        src = UNPACKED_ROOT / rel_path
        if not src.exists():
            raise FileNotFoundError(f"Missing source file: {src}")
        dst = DEAL_DIR / rel_path
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

        if override_date is not None:
            ts = dt.datetime.strptime(override_date, "%Y-%m-%d").replace(
                hour=12, minute=0, second=0, tzinfo=dt.timezone.utc
            ).timestamp()
            os.utime(dst, (ts, ts))
        elif dst.stat().st_mtime > T0_EPOCH:
            os.utime(dst, (T0_EPOCH, T0_EPOCH))

        total_bytes += dst.stat().st_size

    cmd = [sys.executable, str(STAGE_GUARD), str(TASK_DIR), "--t0", T0]
    for w in WITHHELD_PATTERNS:
        cmd.extend(["--withheld", w])
    res = subprocess.run(cmd, capture_output=True, text=True)
    print(res.stdout)
    if res.returncode != 0:
        print(res.stderr, file=sys.stderr)
        raise SystemExit(res.returncode)

    print(
        f"Staged {len(STAGED_FILES)} files ({total_bytes / (1024 * 1024):.2f} MB) into {DEAL_DIR}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
