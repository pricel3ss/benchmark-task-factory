#!/usr/bin/env python3
"""Reproducible environment builder for knox-pip-05-hvac-pca-capex-tb-closeout (T0 = 2021-08-15)."""

from __future__ import annotations

import json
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
TASK_DIR = BENCH_DIR / "knox-pip-05-hvac-pca-capex-tb-closeout"
ENV_DIR = TASK_DIR / "environment"
DEAL_DIR = ENV_DIR / "deal"
T0 = "2021-08-15"
T0_EPOCH = datetime(2021, 8, 15, 23, 59, 59, tzinfo=timezone.utc).timestamp()

WITHHELD_PATTERNS = [
    "*20220201*",
    "*20210831*",
    "*20210930*",
    "*20211031*",
    "*20211130*",
    "*20220131*",
    "*Draw Schedule (2021 08 26)*",
    "*Draw Schedule (2021 09*",
    "*Draw Schedule (2021 10*",
    "*Draw Schedule (2021 11*",
    "*Draw Schedule (2021 12*",
    "*Draw Schedule (2022*",
    "*Draw #21 - Lender Draw #18).pdf",
]


def _copy_rel(rel_path: str) -> None:
    src = RAW_DEAL_ROOT / rel_path
    if not src.is_file():
        raise FileNotFoundError(f"Missing raw source file: {src}")
    dst = DEAL_DIR / rel_path
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    if dst.stat().st_mtime > T0_EPOCH:
        os.utime(dst, (T0_EPOCH, T0_EPOCH))


def stage_deal_files() -> list[str]:
    if DEAL_DIR.exists():
        shutil.rmtree(DEAL_DIR)
    DEAL_DIR.mkdir(parents=True, exist_ok=True)

    blocklist = json.loads((BUILD_DIR / "knoxville_pii_blocklist.json").read_text(encoding="utf-8"))
    blocked_rxs = [re.compile(r["pattern"]) for r in blocklist.get("blocked_path_rules", [])]

    def _is_blocked(rel_p: str) -> bool:
        norm_p = rel_p.replace("\\", "/")
        return any(rx.search(norm_p) for rx in blocked_rxs)

    staged: list[str] = []

    # 1. All non-PII files in PIP & Renovation/HVAC/
    hvac_dir = RAW_DEAL_ROOT / "PIP & Renovation/HVAC"
    for p in sorted(hvac_dir.rglob("*")):
        if not p.is_file() or p.name.startswith("."):
            continue
        if "w-9" in p.name.lower() or "w9" in p.name.lower():
            continue
        rel = str(p.relative_to(RAW_DEAL_ROOT))
        if _is_blocked(rel):
            continue
        _copy_rel(rel)
        staged.append(rel)

    # 2. Approved & July 2021 in-period Owner renovation budgets (<= 2021-08-15)
    for rel in [
        "PIP & Renovation/Estimates/Knoxville Tapestry Budget 20200221 - APPROVED.xlsx",
        "PIP & Renovation/Estimates/Archive/Knoxville Tapestry Budget 20210731.xlsx",
        "PIP & Renovation/Draws/Archive/Four Points - Knoxville, TN - Draw Schedule (2021 08 12).xlsx",
    ]:
        _copy_rel(rel)
        staged.append(rel)

    # 3. Draws #17 through #21 (excluding post-T0 Draw #21 summary PDF modified 2021-08-30)
    for draw_num in (17, 18, 19, 20, 21):
        d_dir = RAW_DEAL_ROOT / f"PIP & Renovation/Draws/Draw #{draw_num}"
        if not d_dir.is_dir():
            continue
        for p in sorted(d_dir.rglob("*")):
            if not p.is_file() or p.name.startswith("."):
                continue
            if p.suffix.lower() == ".zip":
                continue
            if "w-9" in p.name.lower() or "w9" in p.name.lower():
                continue
            if p.name == "Four Points - Knoxville, TN - Draw Schedule (Draw #21 - Lender Draw #18).pdf":
                continue
            rel = str(p.relative_to(RAW_DEAL_ROOT))
            if _is_blocked(rel):
                continue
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
        f"[build_knox_pip_05] Staged {len(staged)} deal files "
        f"({res['total_mib']:.2f} MiB), T0={T0}, stage_guard=PASS"
    )


if __name__ == "__main__":
    main()
