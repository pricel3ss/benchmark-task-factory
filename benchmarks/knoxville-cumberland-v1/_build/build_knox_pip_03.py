#!/usr/bin/env python3
"""Reproducible environment builder for knox-pip-03-dual-gc-ve-co-attribution (T0 = 2021-03-15)."""

from __future__ import annotations

import os
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

BUILD_DIR = Path(__file__).resolve().parent
BENCH_DIR = BUILD_DIR.parent
REPO_ROOT = BENCH_DIR.parent.parent
sys.path.insert(0, str(BUILD_DIR))

import stage_guard  # noqa: E402

RAW_DEAL_ROOT = (
    REPO_ROOT
    / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/KNOXVILLE, TN - CUMBERLAND HOUSE"
)
TASK_DIR = BENCH_DIR / "knox-pip-03-dual-gc-ve-co-attribution"
ENV_DIR = TASK_DIR / "environment"
DEAL_DIR = ENV_DIR / "deal"
T0 = "2021-03-15"
T0_EPOCH = datetime(2021, 3, 15, 23, 59, 59, tzinfo=timezone.utc).timestamp()

WITHHELD_PATTERNS = [
    "*20220201*",
    "*20201031*",
    "*20201130*",
    "*20201231*",
    "*20210131*",
    "*20210228*",
    "*20210331*",
    "*20210430*",
    "*20210531*",
    "*20210630*",
    "*20210731*",
    "*20210831*",
    "*20210930*",
    "*20211031*",
    "*20211130*",
    "*20220131*",
    "*SPRINGHILL SUITES*",
    "*Knoxville GC CO*",
    "*Plumbing VE Options*",
]


def _copy_rel(rel_path: str) -> None:
    src = RAW_DEAL_ROOT / rel_path
    if not src.is_file():
        raise FileNotFoundError(f"Missing raw source file: {src}")
    dst = DEAL_DIR / rel_path
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    st = dst.stat()
    if st.st_mtime > T0_EPOCH:
        os.utime(dst, (T0_EPOCH, T0_EPOCH))


def stage_deal_files() -> list[str]:
    if DEAL_DIR.exists():
        shutil.rmtree(DEAL_DIR)
    DEAL_DIR.mkdir(parents=True, exist_ok=True)

    explicit_files = [
        "Lender/FP - Knoxville, TN - Budget Comparison (2019 12 03).xlsx",
        "Lender/FP - Knoxville, TN - Budget Comparison (2019 12 03)v2.xlsx",
        "PIP & Renovation/Estimates/FP - Knoxville TN - Budget Comparison (2020 02 06)LS.xlsx",
        "PIP & Renovation/Estimates/Knoxville Tapestry Budget 20200221 - APPROVED.xlsx",
        "PIP & Renovation/Estimates/Interim/Knoxville Tapestry Budget 20191121.xlsx",
        "PIP & Renovation/Estimates/Interim/Knoxville Tapestry Budget 20200309.xlsx",
        "PIP & Renovation/Estimates/Interim/Knoxville Tapestry Budget 20200504.xlsx",
        "PIP & Renovation/Estimates/Interim/Knoxville Tapestry Budget 20200622.xlsx",
        "PIP & Renovation/Estimates/Archive/Knoxville Tapestry Budget PRELIM.xlsx",
        "PIP & Renovation/GC/Interior/Contract/ABI Contract Tapestry Knoxville TN executed.pdf",
        "PIP & Renovation/GC/Interior/Contract/Contract Tapestry Knoxville TN.pdf",
        "PIP & Renovation/GC/Interior/Contract/Knox Summary 10-28-19.xlsx",
        "PIP & Renovation/GC/Interior/Contract/Knox Summary 2-11-2020.xlsx",
        "PIP & Renovation/GC/Interior/Contract/Offical VE Breakdown 6-25-20.xlsx",
        "PIP & Renovation/GC/Interior/Invoices/PHG Invoice Tapestry Hotel.pdf",
        "PIP & Renovation/GC/Interior/Invoices/SOV Breakdown Pay App #1.pdf",
        "PIP & Renovation/GC/Interior/Invoices/Lien Release.pdf",
        "PIP & Renovation/Draws/Archive/Four Points - Knoxville, TN - Draw Schedule (2021 03 08).xlsx",
        "PIP & Renovation/Draws/Draw #15/Comm Constr Draw Req Form.doc.pdf",
        "PIP & Renovation/Draws/Draw #15/Four Points - Knoxville, TN - Draw Schedule (Draw #15 - Lender Draw #12).pdf",
        "PIP & Renovation/Draws/Draw #15/Knoxville Tapestry - Ra-Lin Cert. of Sub Comp. - Comm._120309 executed.pdf",
        "PIP & Renovation/Draws/Draw #15/Draw #15 Invoices/RA-LIN & Associates, Inc + 01-30-2021 + 2006 + 21086 + 3000.pdf",
        "PIP & Renovation/Draws/Draw #16/Comm Constr Draw Req Form.doc.pdf",
        "PIP & Renovation/Draws/Draw #16/Four Points - Knoxville, TN - Draw Schedule (Draw #16 - Lender Draw #13).pdf",
        "PIP & Renovation/Draws/Draw #16/Draw #16 Invoices/American Building Interior + 02-26-2021 + 2006 + 21167 + 3000.pdf",
    ]
    staged: list[str] = []
    for rel in explicit_files:
        _copy_rel(rel)
        staged.append(rel)

    # Archive budgets strictly <= 20200930 (Sept 2020 in-progress tracker; withhold Oct 2020..Feb 2022 closeouts)
    arch_dir = RAW_DEAL_ROOT / "PIP & Renovation/Estimates/Archive"
    for p in sorted(arch_dir.glob("Knoxville Tapestry Budget *.xlsx")):
        m = re.search(r"(\d{8})", p.name)
        if m and int(m.group(1)) <= 20200930:
            rel = str(p.relative_to(RAW_DEAL_ROOT))
            _copy_rel(rel)
            staged.append(rel)

    # All RA-LIN Exterior Contract & COC files (PCO #01..#25 + Owner CO #1..#8 + Executed Contract & VE schedules)
    ext_contract_dir = RAW_DEAL_ROOT / "PIP & Renovation/GC/Exterior/Contract"
    for p in sorted(ext_contract_dir.rglob("*")):
        if p.is_file() and not p.name.startswith("."):
            rel = str(p.relative_to(RAW_DEAL_ROOT))
            _copy_rel(rel)
            staged.append(rel)

    # All ABI Interior COC logs (through Knoxville CO Log 2020.12.21.xlsx)
    int_coc_dir = RAW_DEAL_ROOT / "PIP & Renovation/GC/Interior/Contract/COC"
    for p in sorted(int_coc_dir.iterdir()):
        if p.is_file() and not p.name.startswith("."):
            rel = str(p.relative_to(RAW_DEAL_ROOT))
            _copy_rel(rel)
            staged.append(rel)

    # All 2020 Project Status Reports (.docx and .pdf)
    rep_dir = RAW_DEAL_ROOT / "PIP & Renovation/Reports"
    for p in sorted(rep_dir.iterdir()):
        if p.is_file() and not p.name.startswith("."):
            rel = str(p.relative_to(RAW_DEAL_ROOT))
            _copy_rel(rel)
            staged.append(rel)

    return sorted(set(staged))


def write_dockerfile() -> None:
    dockerfile = ENV_DIR / "Dockerfile"
    dockerfile.write_text(
        """FROM python:3.11-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \\
      poppler-utils ca-certificates \\
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \\
      pymupdf==1.24.10 PyMuPDFb==1.24.10 pypdf==4.3.1 \\
      openpyxl==3.1.5 et-xmlfile==2.0.0 xlrd==2.0.1 \\
      python-docx==1.1.2 lxml==5.3.0 \\
      pandas==2.2.3 numpy==2.1.2 python-dateutil==2.9.0.post0

WORKDIR /workspace
COPY deal/ /workspace/deal/
RUN mkdir -p /workspace/deliverables \\
    && find /workspace/deal -type f -exec sha256sum {} + | sort > /etc/loaddata_input_sha256.txt
""",
        encoding="utf-8",
    )


def main() -> None:
    ENV_DIR.mkdir(parents=True, exist_ok=True)
    staged = stage_deal_files()
    write_dockerfile()
    res = stage_guard.assert_environment_clean(
        TASK_DIR,
        t0=T0,
        withheld_paths=WITHHELD_PATTERNS,
    )
    print(
        f"[build_knox_pip_03] Staged {len(staged)} deal files "
        f"({res['total_mib']:.2f} MiB), T0={T0}, stage_guard=PASS"
    )


if __name__ == "__main__":
    main()
