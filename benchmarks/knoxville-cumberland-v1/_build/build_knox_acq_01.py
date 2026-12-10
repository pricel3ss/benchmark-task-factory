#!/usr/bin/env python3
"""Reproducible staging builder for knox-acq-01-closing-settlement-defeasance-audit.

Stages pre-settlement acquisition, PSA, CMBS defeasance, senior loan, proration summary,
and closing invoice files as of T0 = 2018-08-10 (morning draft cutoff), strictly
excluding all PII/Tax/HR/CIP/guest-folio files and withholding afternoon executed
settlement revisions, closing statement signature pages, underwriting models, and IC memos.
"""
from __future__ import annotations

import datetime as dt
import json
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
    / "benchmarks/knoxville-cumberland-v1/knox-acq-01-closing-settlement-defeasance-audit"
)
DEAL_DIR = TASK_DIR / "environment/deal"
STAGE_GUARD = REPO_ROOT / "benchmarks/knoxville-cumberland-v1/_build/stage_guard.py"

T0 = "2018-08-10"
T0_EPOCH = dt.datetime(2018, 8, 10, 12, 0, 0, tzinfo=dt.timezone.utc).timestamp()

# Explicit allowlist of archive-relative files staged into environment/deal/
STAGED_FILES: list[tuple[str, str | None]] = [
    # PSA & Amendments (<= 2018-08-10)
    ("PSA/FP Knoxville - PSA (2018 05 29) Fully Executed.pdf", None),
    ("PSA/FP Knoxville - PSA Amendment #1 (2018 06 27) Fully Executed.PDF", None),
    ("PSA/FP Knoxville - PSA Amendment #2 (2018 07 25) Fully Executed.PDF", None),
    ("PSA/FP Knoxville - Purchaser Assignment of PSA (2018 07 30) Executed.pdf", None),
    ("PSA/Archive/Four Points Knoxville - Draft PSA (2018 05 03).docx", None),
    ("PSA/Archive/FP Knoxville - 2nd Amendment to PSA (2018 07 24).docx", None),
    # Closing Statement Archive drafts up to 08-10 9:46 AM morning draft ONLY
    ("Closing/Closing Statement/Archive/FP - Knoxville, TN - Closing Statement (2018 08 06).pdf", None),
    ("Closing/Closing Statement/Archive/FP - Knoxville, TN - Closing Statement (2018 08 07).pdf", None),
    ("Closing/Closing Statement/Archive/FP - Knoxville, TN - Closing Statement (2018 08 08).pdf", None),
    ("Closing/Closing Statement/Archive/FP - Knoxville, TN - Closing Statement (2018 08 09).pdf", None),
    ("Closing/Closing Statement/Archive/FP - Knoxville, TN - Closing Statement (2018 08 10).pdf", None),
    # Defeasance portfolio & cost statements
    ("Closing/Final Executed Portfolio - Four Points Sheraton Final.xlsx", None),
    ("Closing/FP - Knoxville, TN - Final Statement of Costs (2018 08 09).doc", None),
    ("Closing/Archives/FP - Knoxville, TN - Draft Statement of Costs (2018 08 05).doc", None),
    ("Closing/FP Knoxville - Closing Agenda (2018 06 04).DOCX", None),
    # Executed Closing Agreements (internally created 2018-08-10; normalize zip mtime)
    (
        "Closing/Closing Documents/PHVIF II Knoxville, LLC - Escrow Holdback Agt (executed August 10, 2018)).PDF",
        "2018-08-10",
    ),
    (
        "Closing/Closing Documents/PHVIF II Knoxville, LLC - Post-Closing Matters Agreement (2018 08 10).pdf",
        "2018-08-10",
    ),
    (
        "Closing/Closing Documents/PHVIF II Knoxville, LLC - Special Warranty Deed (2018 08 10) Fully Executed.pdf",
        "2018-08-10",
    ),
    # Closing-day agreed operating proration schedule (normalize zip mtime to 2018-08-10)
    ("Closing/Prorations/Proration Schedule Template 08 10 18.xls", "2018-08-10"),
    # Closing Invoices (including Charlottesville wrong-hotel decoy & Softnet duplicate)
    ("Closing/Invoices/EXTERNAL  909593   Marttiott Payment at Closing.msg", None),
    ("Closing/Invoices/FP - Knoxville, TN - ABB - Mechanical Assessment Invoice (2018 08 06).pdf", None),
    ("Closing/Invoices/FP - Knoxville, TN - Baker McKenzie - Invoice (2018 08 09).pdf", None),
    ("Closing/Invoices/FP - Knoxville, TN - Eckert Seamans Invoice (2018 08 07).pdf", None),
    ("Closing/Invoices/FP - Knoxville, TN - PHC - Acquisition Fee Invoice - 8.7.18.pdf", None),
    ("Closing/Invoices/FP - Knoxville, TN - PHC - Reimbursement Invoice - 8.7.18.pdf", None),
    ("Closing/Invoices/FP - Knoxville, TN - PHVIF II - Invoice to PHVIF II Knoxville (2018 08 09)Revised.pdf", None),
    ("Closing/Invoices/Archive/FP - Knoxville, TN - PHVIF II - Invoice to PHVIF II Knoxville (2018 08 06).pdf", None),
    ("Closing/Invoices/FP - Knoxville, TN - Partner - ALTA - Invoice (2018 06 20).pdf", None),
    ("Closing/Invoices/FP - Knoxville, TN - Partner - Zoning Report invoice (2018 06 14).pdf", None),
    ("Closing/Invoices/FP - Knoxville, TN - SSC - Debt Brokerage Fee Invoice - 8.7.18.pdf", None),
    ("Closing/Invoices/FP - Knoxville, TN - Terracon - ESA Invoice (2018 06 25).pdf", None),
    ("Closing/Invoices/FP - Knoxville, TN - Terracon - PCA Invoice (2018 06 25).pdf", None),
    ("Closing/Invoices/FP - Knoxville, TN - Waller - Invoice (2018 08 08).pdf", None),
    ("Closing/Invoices/Four Points - Knoxville, TN - CBRE - Invoice (2018 06 01).pdf", None),
    ("Closing/Invoices/Glankler Brown legal invoice.docx", None),
    # Senior Lender (SBT / ACB) Loan Closing Statement, Notes, Commitment & Loan Agreement
    ("Lender/FP - Knoxville TN - SBT - Commitment Letter (2018 07 18) - Executed.pdf", None),
    ("Lender/FP - Knoxville TN - SBT - Loan Closing Statement (2018 08 10) - Executed.PDF", None),
    ("Lender/FP - Knoxville, TN - SBT - Loan Closing Statement (2018 08 08).doc", None),
    ("Lender/FP - Knoxville, TN - Source & Uses (2018 08 07).xlsx", None),
    ("Lender/Four Points Sheraton Bloomberg.pdf", None),
    ("Lender/Loan Documents/PHVIF II Knoxville, LLC - Loan Agreement (2018 08 10) Fully Executed.pdf", None),
    ("Lender/Loan Documents/SB&T _ PHVIF Knoxville - SBT Loan Note (18789400_1).pdf", None),
    ("Lender/Loan Documents/SB&T _PHVIF Knoxville - ACB Loan Note (18789721_1).pdf", None),
    ("Lender/CMBS Defeasance/FP - Knoxville, TN - Defeasance Fee Estimate Letter (2018 06 19).pdf", None),
    ("Lender/CMBS Defeasance/FP - Knoxville, TN - Defeasance Notification Letter - AST Defeasance (2018 07 03).doc", None),
    # Seller 2014 CMBS Loan Documents & Defeasance Detail
    ("Due Diligence/Sellers Debt/CMBS Summary 4-24-18 Four Points - Knoxville, TN.pdf", None),
    ("Due Diligence/Sellers Debt/Four Points - Knoxville, TN - AST Defeasance Engagement (2018 07 11).pdf", None),
    ("Due Diligence/Sellers Debt/Four Points - Knoxville, TN - CMBS Detail.pdf", None),
    ("Due Diligence/Sellers Debt/Four Points - Knoxville, TN - Defeasance (2018 05 14).pdf", None),
    ("Due Diligence/Sellers Debt/Four Points - Knoxville, TN - Defeasance (2018 06 19).pdf", None),
    ("Due Diligence/Sellers Debt/CMBS Docs (2014)/01. Promissory Note.pdf", None),
    ("Due Diligence/Sellers Debt/CMBS Docs (2014)/02. Executed Loan Agreement.pdf", None),
]

WITHHELD_BASENAMES = [
    "ProposedRevision.xlsx",
    "Closing Statement (2018 08 10) Fully Executed.pdf",
    "FINAL Fully Executed with all back up.pdf",
    "Buyer Closing Statement Sig Page",
    "Seller Closing Statement Sig Page",
    "Committee Memo",
    ".xlsm",
    "AR & Advance Deposits.pdf",
    "Advance Deposits (2018 06 04).pdf",
]


def main() -> int:
    if not UNPACKED_ROOT.exists():
        raise FileNotFoundError(f"Unpacked dataroom missing: {UNPACKED_ROOT}")

    if DEAL_DIR.exists():
        shutil.rmtree(DEAL_DIR)
    DEAL_DIR.mkdir(parents=True, exist_ok=True)

    manifest = []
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
        else:
            st = dst.stat()
            if st.st_mtime > T0_EPOCH:
                os.utime(dst, (T0_EPOCH, T0_EPOCH))

        manifest.append(
            {
                "archive_rel_path": rel_path,
                "bytes": dst.stat().st_size,
                "mtime_utc": dt.datetime.fromtimestamp(
                    dst.stat().st_mtime, tz=dt.timezone.utc
                ).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
        )

    cmd = [
        sys.executable,
        str(STAGE_GUARD),
        str(TASK_DIR),
        "--t0",
        T0,
    ]
    for w in WITHHELD_BASENAMES:
        cmd.extend(["--withheld", w])
    res = subprocess.run(cmd, capture_output=True, text=True)
    print(res.stdout)
    if res.returncode != 0:
        print(res.stderr, file=sys.stderr)
        raise SystemExit(res.returncode)

    total_mb = sum(x["bytes"] for x in manifest) / (1024 * 1024)
    print(f"Staged {len(manifest)} files ({total_mb:.2f} MB) into {DEAL_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
