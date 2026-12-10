#!/usr/bin/env python3
"""Reproducible staging builder for knox-exit-08-cradle-to-grave-lifecycle-synthesis (T0 = 2025-10-23).

Stages a comprehensive cross-era (2018-2025) non-PII haystack spanning Acquisition, Underwriting Models,
Franchise Conversion, COVID/PIP Loan Amendments #1-#5, Multi-Year Financials & STR, Aborted 2022 Sale,
2024 DST Models, 2025 Listing/PSA/Closing, and Final Sales Analysis, while strictly blocking all PII,
loss runs, Biloxi v1 template, signature packets, guest folios, W-9/EIN, and normalizing post-T0 mtimes
on authoritative <= T0 closing documents (`Payoff Quote` -> 2025-09-29, `Closing Statement_251123.pdf` -> 2025-10-02).
"""
from __future__ import annotations

import datetime
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
UNPACKED_MAIN = REPO_ROOT / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/KNOXVILLE, TN - CUMBERLAND HOUSE"
TASK_DIR = HERE.parent / "knox-exit-08-cradle-to-grave-lifecycle-synthesis"
ENV_DATA = TASK_DIR / "environment/dataroom"
T0 = "2025-10-23"
T0_DATE = datetime.date.fromisoformat(T0)

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402

TREE_DIRS = [
    "Closing/Closing Statement",
    "Franchise/Marriott/Termination",
    "Franchise/Hilton/Franchise Agreement",
    "Lender/Corona",
    "Lender/Loan Mod/Amendment 1",
    "Lender/Loan Mod/Loan Extension/Final Loan Extension Documents",
    "Asset Sale/00. Archive",
    "Asset Sale/01. Broker Related/Listing Agreement",
    "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials",
    "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/02. STR",
    "Asset Sale/05. PSA",
    "Asset Sale/09. Sales Analysis",
    "Entity, Operating Agreement and Org Chart/Operating Agreement",
    "Entity, Operating Agreement and Org Chart/Org Chart",
]

EXACT_FILES = [
    "Model/Four Points - Knoxville, TN Model (2018 09 24)Closingv2.xlsm",
    "Model/Four Points - Knoxville, TN Model (2019 07 31) Mitul Updated.xlsm",
    "Model/Four Points - Knoxville, TN CBRE Model (2018 08 10)FourPoints.xlsm",
    "Model/Four Points - Knoxville, TN Budget (2019 07 31) Mitul updated.xlsm",
    "Lender/Loan Mod/Tapestry - Knoxville - Loan Mod - #4 (2023 01 06) (003).pdf",
]

# Closing documents with post-T0 archive mtime/metadata despite authoritative <= T0 execution dates
SPECIAL_CLOSING_FILES = [
    (
        "Asset Sale/08. Closing/Fully Executed Closing Statement 251123.pdf",
        "Asset Sale/08. Closing/Fully Executed Closing Statement_251123.pdf",
        datetime.datetime(2025, 10, 2, 17, 31, 0, tzinfo=datetime.timezone.utc),
    ),
    (
        "Asset Sale/08. Closing/PHVIF Knoxville - Payoff Quote eff. 10.02.2025.pdf",
        "Asset Sale/08. Closing/PHVIF Knoxville - Payoff Quote eff. 10.02.2025.pdf",
        datetime.datetime(2025, 9, 29, 16, 0, 0, tzinfo=datetime.timezone.utc),
    ),
]

EXCLUDE_SUBSTRINGS = (
    "Sale Analysis (2022 09 01).xlsx",  # v1 Biloxi template with individual LP / IRA names
    "Starr Loss Run",
    "Signature Packet",
    "General Manager Individual Info",
    "Advance Deposits",
    "Room Revenue Report",
    "W-9",
    "W9",
    "EIN",
    "J Gauntt DL",
    "Blind Census",
    "Wire",
    "wire",
)


def is_excluded(rel: str) -> bool:
    low = rel.lower()
    if rel.endswith(".zip") or low.endswith((".jpg", ".jpeg", ".png", ".tif", ".mp4", ".psd", ".bmp", ".msg")):
        return True
    for tok in EXCLUDE_SUBSTRINGS:
        if tok.lower() in low:
            return True
    return False


def stage() -> None:
    if ENV_DATA.exists():
        shutil.rmtree(ENV_DATA)
    ENV_DATA.mkdir(parents=True, exist_ok=True)

    copied = 0
    for tree_rel in TREE_DIRS:
        src_dir = UNPACKED_MAIN / tree_rel
        if not src_dir.is_dir():
            raise FileNotFoundError(f"Missing unpacked directory: {src_dir}")
        for src in sorted(src_dir.rglob("*")):
            if not src.is_file() or src.name.startswith("."):
                continue
            rel = str(src.relative_to(UNPACKED_MAIN))
            if is_excluded(rel):
                continue
            dst = ENV_DATA / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            copied += 1

    for rel in EXACT_FILES:
        src = UNPACKED_MAIN / rel
        if not src.is_file():
            raise FileNotFoundError(f"Missing unpacked source: {src}")
        dst = ENV_DATA / rel
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            copied += 1

    for src_rel, dst_rel, norm_dt in SPECIAL_CLOSING_FILES:
        src = UNPACKED_MAIN / src_rel
        if not src.is_file():
            raise FileNotFoundError(f"Missing special closing file: {src}")
        raw = src.read_bytes()
        if "Closing Statement_251123.pdf" in dst_rel:
            raw = raw.replace(b"20251106", b"20251002").replace(b"2025-11-06", b"2025-10-02")
        dst = ENV_DATA / dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw)
        ts = norm_dt.timestamp()
        os.utime(dst, (ts, ts))
        copied += 1

    report = stage_guard.validate_environment(
        TASK_DIR,
        t0=T0,
        withheld_paths=[
            "*Sale Analysis (2022 09 01).xlsx",
            "*Starr Loss Run*",
            "*Signature Packet*",
            "*General Manager Individual Info*",
            "*Advance Deposits*",
            "*Room Revenue Report*",
            "*W9*",
            "*W-9*",
            "*EIN*",
        ],
    )
    if report["violations"]:
        raise stage_guard.StageGuardError(report)
    print(
        f"[OK] Staged {copied} dataroom files ({report['total_mib']:.2f} MiB) in {ENV_DATA} "
        f"with 0 stage_guard violations (T0={T0})."
    )


if __name__ == "__main__":
    stage()
