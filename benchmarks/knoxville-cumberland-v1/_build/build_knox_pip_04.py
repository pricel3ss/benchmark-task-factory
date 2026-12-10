#!/usr/bin/env python3
"""Reproducible staging builder for knox-pip-04-signage-cad-zoning-buyout-audit (T0 = 2021-07-15)."""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
UNPACKED_MAIN = REPO_ROOT / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/KNOXVILLE, TN - CUMBERLAND HOUSE"
TASK_DIR = HERE.parent / "knox-pip-04-signage-cad-zoning-buyout-audit"
ENV_DATA = TASK_DIR / "environment/dataroom"
T0 = "2021-07-15"

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402


EXACT_FILES = [
    "PIP & Renovation/Architectural/Contract/2180752_Tapestry Knoxville_ASC#04 (Blade Sign) executed.pdf",
    "PIP & Renovation/Architectural/Contract/2180753_Tapestry Knoxville_SF REV#02 EXECUTED.pdf",
    "PIP & Renovation/Draws/Archive/Four Points - Knoxville, TN - Draw Schedule (2021 07 15).xlsx",
    "PIP & Renovation/Draws/Draw #16/Draw #16 Invoices/American Building Interior + 02-26-2021 + 2006 + 21167 + 3000.pdf",
    "PIP & Renovation/Estimates/Knoxville Tapestry Budget 20200221 - APPROVED.xlsx",
    "PIP & Renovation/Estimates/Archive/Knoxville Tapestry Budget 20210630.xlsx",
]

SUBTREES = [
    "PIP & Renovation/Additional Owner Buyout/Exterior Signage",
    "PIP & Renovation/Additional Owner Buyout/Interior Signage",
]


def stage() -> None:
    if ENV_DATA.exists():
        shutil.rmtree(ENV_DATA)
    ENV_DATA.mkdir(parents=True, exist_ok=True)

    copied = 0
    for rel in EXACT_FILES:
        src = UNPACKED_MAIN / rel
        if not src.is_file():
            raise FileNotFoundError(f"Missing unpacked source: {src}")
        dst = ENV_DATA / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied += 1

    for sub in SUBTREES:
        src_root = UNPACKED_MAIN / sub
        for r, _, fs in os.walk(src_root):
            for fn in sorted(fs):
                low = fn.lower()
                # Skip photo zips and credit-card receipt scans
                if low.endswith(".zip") or "cc " in low or "receipt" in low:
                    continue
                src_f = Path(r) / fn
                rel_f = src_f.relative_to(UNPACKED_MAIN)
                dst_f = ENV_DATA / rel_f
                dst_f.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_f, dst_f)
                copied += 1

    report = stage_guard.validate_environment(
        TASK_DIR,
        t0=T0,
        withheld_paths=[
            "*20220201*",
            "*20210731*",
            "*20210831*",
            "*20210930*",
            "*20211031*",
            "*20211130*",
            "*20220131*",
            "*2022 01*",
            "*install progress photos*",
        ],
    )
    if report["violations"]:
        raise stage_guard.StageGuardError(report)
    print(f"[OK] Staged {copied} files ({report['total_mib']:.2f} MiB) in {ENV_DATA} with 0 stage_guard violations (T0={T0}).")


if __name__ == "__main__":
    stage()
