#!/usr/bin/env python3
"""Reproducible staging builder for knox-pip-06-ffe-carver-tax-bankruptcy-sofa-audit (T0 = 2021-12-05)."""
from __future__ import annotations

import datetime
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
UNPACKED_MAIN = REPO_ROOT / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/KNOXVILLE, TN - CUMBERLAND HOUSE"
TASK_DIR = HERE.parent / "knox-pip-06-ffe-carver-tax-bankruptcy-sofa-audit"
ENV_DATA = TASK_DIR / "environment/dataroom"
T0 = "2021-12-05"
T0_DATE = datetime.date.fromisoformat(T0)

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402


# Directory trees under PIP & Renovation staged recursively (filtered <= T0 and excluding PII/card receipts/60MB spec bloat)
TREE_DIRS = [
    "PIP & Renovation/FFE/Budget",
    "PIP & Renovation/FFE/CLOSE OUT",
    "PIP & Renovation/FFE/Contract",
    "PIP & Renovation/FFE/D&L",
    "PIP & Renovation/FFE/Invoices",
    "PIP & Renovation/FFE/Meeting Room Tables",
    "PIP & Renovation/FFE/Warehouse",
    "PIP & Renovation/GC/Interior/Contract/COC",
]

EXACT_FILES = [
    # Top-level FFE trackers, receiving sheet & delivery reports
    "PIP & Renovation/FFE/48421 Peachtree Hospitality Management - Cumberland House Knoxville, Tapestry Collection 2.6.20.pdf",
    "PIP & Renovation/FFE/CUMBERLAND HOUSE TAPESTRY COLLECITON BY HILTON- BUDGET  6.8.20.xls",
    "PIP & Renovation/FFE/ESTIMATED DELIVERY REPORT DATED 2.20.20.xls",
    "PIP & Renovation/FFE/ESTIMATED DELIVERY REPORT DATED 5.15.20.xls",
    "PIP & Renovation/FFE/ESTIMATED DELIVERY REPORT DATED 8.4.20.xls",
    "PIP & Renovation/FFE/Knoxville Outstanding FFE 11.13.20.xlsx",
    "PIP & Renovation/FFE/Knoxville Outstanding FFE 11.20.20.xlsx",
    "PIP & Renovation/FFE/Knoxville Outstanding FFE 12.10.20.xlsx",
    "PIP & Renovation/FFE/Knoxville Outstanding FFE 1.06.21.xlsx",
    "PIP & Renovation/FFE/Knoxville Outstanding FFE 1.11.21 Updated.xlsx",
    "PIP & Renovation/FFE/Knoxville Outstanding FFE 2.16.21.xlsx",
    "PIP & Renovation/FFE/Knoxville Outstanding FFE 11.30.21.xlsx",
    "PIP & Renovation/FFE/Owner Supplied Receiving Sheet KNOXVILLE.xlsx",
    # Carpet / LVT estimating .xlsm & FFE matrices
    "PIP & Renovation/FFE/Specs/191022-CumberlandHouse_Guestroom FFE Matrix.pdf",
    "PIP & Renovation/FFE/Specs/191022-CumberlandHouse_Public Space FFE Matrix.pdf",
    "PIP & Renovation/FFE/Specs/191120-CumberlandHouse_Guestroom FFE Matrix.xls",
    "PIP & Renovation/FFE/Specs/191211-CumberlandHouse-VanitySchedule.xlsx",
    "PIP & Renovation/FFE/Specs/Carpet/191119-CA-TKTN-02-R3-NET.pdf",
    "PIP & Renovation/FFE/Specs/Carpet/Tapestry Knoxville - Crossley Axminster Quote - 10-23-19.pdf",
    "PIP & Renovation/FFE/Specs/Carpet/email-736999 Tapestry, Knoxville-EQ (1).xlsm",
    # Approved Baseline & In-Period Interim Budgets (<= 2021-12-05; strictly withholding 20211130 [mtime 2022-01-17] & 20220201 FINAL)
    "PIP & Renovation/Estimates/Knoxville Tapestry Budget 20200221 - APPROVED.xlsx",
    "PIP & Renovation/Estimates/Archive/Knoxville Tapestry Budget 20210831.xlsx",
    "PIP & Renovation/Estimates/Archive/Knoxville Tapestry Budget 20210930.xlsx",
    "PIP & Renovation/Estimates/Archive/Knoxville Tapestry Budget 20211031.xlsx",
    # In-Period Archive Draw Schedules & Draw #16 / #20 / #21 / #22 (<= 2021-12-05) FF&E & Architect refund backups
    "PIP & Renovation/Draws/Archive/Four Points - Knoxville, TN - Draw Schedule (2021 07 15).xlsx",
    "PIP & Renovation/Draws/Archive/Four Points - Knoxville, TN - Draw Schedule (2021 08 12).xlsx",
    "PIP & Renovation/Draws/Archive/Four Points - Knoxville, TN - Draw Schedule (2021 09 20).xlsx",
    "PIP & Renovation/Draws/Draw #16/Comm Constr Draw Req Form.doc.pdf",
    "PIP & Renovation/Draws/Draw #16/Four Points - Knoxville, TN - Draw Schedule (Draw #16 - Lender Draw #13).pdf",
    "PIP & Renovation/Draws/Draw #16/Draw #16 Invoices/Baskervill + 02-04-2021 + 2006 + 21103 + 3000.pdf",
    "PIP & Renovation/Draws/Draw #20/Comm Constr Draw Req Form.doc.pdf",
    "PIP & Renovation/Draws/Draw #21/Comm Constr Draw Req Form.doc.pdf",
    "PIP & Renovation/Draws/Draw #22/Carver & Associates + 07-26-2021 + 2006 + 21423 + 2000.pdf",
    "PIP & Renovation/Draws/Draw #22/Carver & Associates + 10-18-2021 + 2006 + 21445 + 2000.pdf",
]

EXCLUDE_SUBSTRINGS = (
    "AMEX",
    "American Express",
    "RECEIPT",
    "W-9",
    "W9",
)


def stage() -> None:
    if ENV_DATA.exists():
        shutil.rmtree(ENV_DATA)
    ENV_DATA.mkdir(parents=True, exist_ok=True)

    blocklist = json.loads((HERE / "knoxville_pii_blocklist.json").read_text(encoding="utf-8"))
    blocked_rxs = [re.compile(r["pattern"]) for r in blocklist.get("blocked_path_rules", [])]

    def _is_blocked(rel_p: str) -> bool:
        norm_p = rel_p.replace("\\", "/")
        return any(rx.search(norm_p) for rx in blocked_rxs)

    copied = 0
    for tree_rel in TREE_DIRS:
        src_dir = UNPACKED_MAIN / tree_rel
        if not src_dir.is_dir():
            raise FileNotFoundError(f"Missing unpacked directory: {src_dir}")
        for src in sorted(src_dir.rglob("*")):
            if not src.is_file():
                continue
            if any(tok.lower() in str(src).lower() for tok in EXCLUDE_SUBSTRINGS):
                continue
            mtime_dt = datetime.date.fromtimestamp(src.stat().st_mtime)
            if mtime_dt > T0_DATE:
                continue
            rel = src.relative_to(UNPACKED_MAIN)
            if _is_blocked(str(rel)):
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

    report = stage_guard.validate_environment(
        TASK_DIR,
        t0=T0,
        withheld_paths=[
            "*20220201*",
            "*20220131*",
            "*20211130*",
            "*Draw Schedule (2022*",
            "*SPRINGHILL*",
            "*Plumbing VE*",
            "*Plumbing Specs_EB*",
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
