#!/usr/bin/env python3
"""Reproducible environment builder for knox-pip-07-lowvoltage-portmap-tech-buyout (T0 = 2021-04-15)."""

from __future__ import annotations

import html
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
SHARED_XL = REPO_ROOT / "benchmarks/lender-deals-v1/_shared/xl"

sys.path.insert(0, str(BUILD_DIR))
sys.path.insert(0, str(SHARED_XL))

import stage_guard  # noqa: E402
import xl  # type: ignore  # noqa: E402

RAW_DEAL_ROOT = (
    REPO_ROOT
    / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/KNOXVILLE, TN - CUMBERLAND HOUSE"
)
TASK_DIR = BENCH_DIR / "knox-pip-07-lowvoltage-portmap-tech-buyout"
ENV_DIR = TASK_DIR / "environment"
DEAL_DIR = ENV_DIR / "deal"
T0 = "2021-04-15"
T0_EPOCH = datetime(2021, 4, 15, 23, 59, 59, tzinfo=timezone.utc).timestamp()

TECH_SUBDIRS = [
    "Low Voltage",
    "Internet Service",
    "Locksets",
    "PMS",
    "Temp. PMS",
    "POS",
    "Phones",
    "Music-AV",
    "TV Service",
    "TVs",
]

WITHHELD_PATTERNS = [
    "*Draw Schedule (2021 04 20)*",
    "*Draw Schedule (2021 05*",
    "*Draw Schedule (2021 06*",
    "*Draw Schedule (2021 07*",
    "*Draw Schedule (2021 08*",
    "*Draw Schedule (2021 09*",
    "*Draw Schedule (2021 10*",
    "*Draw Schedule (2021 11*",
    "*Draw Schedule (2021 12*",
    "*Draw Schedule (2022*",
    "PIP & Renovation/Draws/Four Points - Knoxville, TN - Draw Schedule.xlsx",
    "*20210430*",
    "*20210531*",
    "*20210630*",
    "*20210731*",
    "*20210831*",
    "*20210930*",
    "*20211031*",
    "*20211130*",
    "*20220131*",
    "*20220201*",
    "*Invoice_1644149_attachments*",
    "*OS&E Invoices (OSE Tab)*",
    "*Wire Information for Retainage Disbursement*",
]

_A1_TOKEN = re.compile(r"(?<![A-Za-z0-9_!'])(\$?)([A-Z]{1,3})(\$?)(\d+)(?![A-Za-z0-9_(])")


def _shift_formula(master_f: str, dc: int, dr: int) -> str:
    """Shift relative A1 cell references in a shared master formula by (dc, dr)."""
    if dc == 0 and dr == 0:
        return master_f

    def _repl(m: re.Match[str]) -> str:
        c_abs, col_s, r_abs, row_s = m.group(1), m.group(2), m.group(3), m.group(4)
        new_c = xl.col2n(col_s) if c_abs else (xl.col2n(col_s) + dc)
        new_r = (int(row_s) - 1) if r_abs else (int(row_s) - 1 + dr)
        col_out = xl.a1(new_c, 0)[:-1]
        return f"{c_abs}{col_out}{r_abs}{new_r + 1}"

    return _A1_TOKEN.sub(_repl, master_f)


def unshare_sheet_formulas(xlsx_path: Path, sheet_name: str) -> int:
    """Expand shared formulas into standalone <f>...</f> tags so `xl set` works on any cell in any order."""
    book = xl.Book(xlsx_path)
    cs = book.cells(sheet_name)
    shared_map: dict[tuple[int, int], str] = {}
    for pos, rec in cs.items():
        if rec.get("kind") == "shared" and rec.get("f") and rec.get("anchor"):
            ac, ar = rec["anchor"]
            shared_map[pos] = _shift_formula(str(rec["f"]), pos[0] - ac, pos[1] - ar)
    if not shared_map:
        return 0

    ftag_re = re.compile(rb"<f(?:\s[^>/]*)?(?:/>|>.*?</f>)", re.S)
    pname = book.part(sheet_name)

    def _expand_cell(m: re.Match[bytes]) -> bytes:
        col_b, row_b, attrs_b, inner_b = m.group(1), m.group(2), m.group(3), m.group(4)
        if inner_b is None:
            return m.group(0)
        pos = (xl.col2n(col_b.decode()), int(row_b) - 1)
        if pos not in shared_map:
            return m.group(0)
        f_esc = html.escape(shared_map[pos], quote=False).encode("utf-8")
        new_inner, n_sub = ftag_re.subn(b"<f>" + f_esc + b"</f>", inner_b, count=1)
        if n_sub != 1:
            raise RuntimeError(f"Failed to unshare formula at {col_b.decode()}{row_b.decode()}: {inner_b!r}")
        return b'<c r="' + col_b + row_b + b'"' + attrs_b + b">" + new_inner + b"</c>"

    book.parts[pname] = xl.CELL.sub(_expand_cell, book.parts[pname])
    if b't="shared"' in book.parts[pname]:
        raise RuntimeError(f"Residual shared formulas remained in {xlsx_path} :: {sheet_name}")
    book.save(xlsx_path)
    return len(shared_map)


def _copy_rel(rel_path: str) -> Path:
    src = RAW_DEAL_ROOT / rel_path
    if not src.is_file():
        raise FileNotFoundError(f"Missing raw source file: {src}")
    dst = DEAL_DIR / rel_path
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    if dst.stat().st_mtime > T0_EPOCH:
        os.utime(dst, (T0_EPOCH, T0_EPOCH))
    return dst


def stage_deal_files() -> tuple[list[str], int]:
    if DEAL_DIR.exists():
        shutil.rmtree(DEAL_DIR)
    DEAL_DIR.mkdir(parents=True, exist_ok=True)

    tools_xl = ENV_DIR / "tools/xl"
    if tools_xl.exists():
        shutil.rmtree(tools_xl)
    tools_xl.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SHARED_XL, tools_xl, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (tools_xl / "README.md").write_text(
        "# `xl` — Direct XML Workbook Inspection, Editing, and Headless LibreOffice Recalculation\n\n"
        "`xl` (`/usr/local/bin/xl`, backed by `/opt/xl/xl.py`) inspects and edits `.xlsx` / `.xlsm` workbooks "
        "directly at the XML level without stripping macros, comments, drawings, or data-validation rules, "
        "and refreshes formula results in a temporary headless LibreOffice Calc session (`xl recalc FILE --write`).\n",
        encoding="utf-8",
    )

    blocklist = json.loads((BUILD_DIR / "knoxville_pii_blocklist.json").read_text(encoding="utf-8"))
    blocked_rxs = [re.compile(r["pattern"]) for r in blocklist.get("blocked_path_rules", [])]

    def _is_blocked(rel_p: str) -> bool:
        norm_p = rel_p.replace("\\", "/")
        return any(rx.search(norm_p) for rx in blocked_rxs)

    staged: list[str] = []
    unshared_total = 0

    # 1. All 10 Additional Owner Buyout hospitality technology folders (excluding W-9s and raw .zip bundles)
    for sub in TECH_SUBDIRS:
        sub_dir = RAW_DEAL_ROOT / "PIP & Renovation/Additional Owner Buyout" / sub
        if not sub_dir.is_dir():
            raise FileNotFoundError(f"Missing tech buyout directory: {sub_dir}")
        for p in sorted(sub_dir.rglob("*")):
            if not p.is_file() or p.name.startswith("."):
                continue
            low = p.name.lower()
            if low in ("thumbs.db", "desktop.ini") or p.suffix.lower() in (".zip", ".lnk"):
                continue
            if "w-9" in low or "w9" in low:
                continue
            rel = str(p.relative_to(RAW_DEAL_ROOT))
            if _is_blocked(rel):
                continue
            dst = _copy_rel(rel)
            if dst.name == "PORT MAP_TEMPLATE V1 TAPESTRY.xlsm":
                unshared_total += unshare_sheet_formulas(dst, "Sheet1")
                if dst.stat().st_mtime > T0_EPOCH:
                    os.utime(dst, (T0_EPOCH, T0_EPOCH))
            staged.append(rel)

    # 2. Pre-T0 Construction Loan Draw Schedule (2021-04-08) & Approved Renovation Budget (2020-02-21)
    for rel in [
        "PIP & Renovation/Draws/Archive/Four Points - Knoxville, TN - Draw Schedule (2021 04 08).xlsx",
        "PIP & Renovation/Estimates/Knoxville Tapestry Budget 20200221 - APPROVED.xlsx",
    ]:
        _copy_rel(rel)
        staged.append(rel)

    # 3. Pre-T0 Draw Request packages & vendor invoices covering Tech Buyout & Working Capital (Draws #6, #8, #10-#16)
    for draw_num in (6, 8, 10, 11, 12, 13, 14, 15, 16):
        d_dir = RAW_DEAL_ROOT / f"PIP & Renovation/Draws/Draw #{draw_num}"
        if not d_dir.is_dir():
            continue
        for p in sorted(d_dir.rglob("*")):
            if not p.is_file() or p.name.startswith("."):
                continue
            rel = str(p.relative_to(RAW_DEAL_ROOT))
            low_rel = rel.lower()
            if p.suffix.lower() in (".zip", ".lnk") or p.name.lower() in ("thumbs.db", "desktop.ini"):
                continue
            if "w-9" in low_rel or "w9" in low_rel:
                continue
            if "os&e invoices (ose tab)" in low_rel:
                continue
            if "wire information for retainage disbursement" in low_rel:
                continue
            if _is_blocked(rel):
                continue
            _copy_rel(rel)
            staged.append(rel)

    return sorted(set(staged)), unshared_total


def write_dockerfile() -> None:
    dockerfile = ENV_DIR / "Dockerfile"
    dockerfile.write_text(
        """FROM python:3.11-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8

ARG LO_VERSION=26.8.3.1
ARG LO_SHA256_X86_64=e7cd3538e85818ff9dd9bb65386769fde927011242aace5a144989f4000dcabf
ARG LO_SHA256_AARCH64=378a0766e4a815a5a96fb7473f346d072e23e3cc28606bdc8cd6f834cfaa14db
RUN apt-get update && apt-get install -y --no-install-recommends \\
      curl ca-certificates file jq poppler-utils \\
      libxinerama1 libdbus-1-3 libcups2 libcairo2 libsm6 libice6 libx11-6 libx11-xcb1 libxext6 libxrender1 \\
      libxrandr2 libxslt1.1 libnss3 libnspr4 libfontconfig1 libfreetype6 libglib2.0-0 libgl1 fonts-liberation fonts-dejavu-core \\
    && case "$(dpkg --print-architecture)" in \\
         amd64) lo_dir=x86_64;  lo_file=x86-64;  lo_sha="${LO_SHA256_X86_64}" ;; \\
         arm64) lo_dir=aarch64; lo_file=aarch64; lo_sha="${LO_SHA256_AARCH64}" ;; \\
         *) echo "no pinned LibreOffice build for $(dpkg --print-architecture)" >&2; exit 1 ;; \\
       esac \\
    && curl -fsSL -o /tmp/lo.tar.gz "https://downloadarchive.documentfoundation.org/libreoffice/old/${LO_VERSION}/deb/${lo_dir}/LibreOffice_${LO_VERSION}_Linux_${lo_file}_deb.tar.gz" \\
    && echo "${lo_sha}  /tmp/lo.tar.gz" | sha256sum -c - \\
    && mkdir /tmp/lo && tar -xzf /tmp/lo.tar.gz -C /tmp/lo --strip-components=1 \\
    && rm -f /tmp/lo/DEBS/*debian-menus*.deb \\
    && dpkg -i /tmp/lo/DEBS/*.deb \\
    && ln -s "$(ls -d /opt/libreoffice*/program | head -1)/soffice" /usr/bin/soffice \\
    && rm -rf /tmp/lo /tmp/lo.tar.gz /var/lib/apt/lists/*

RUN pip install --no-cache-dir \\
      pymupdf==1.24.10 \\
      PyMuPDFb==1.24.10 \\
      pypdf==5.4.0 \\
      openpyxl==3.1.5 \\
      et-xmlfile==2.0.0 \\
      xlrd==2.0.1 \\
      python-docx==1.1.2

COPY tools/xl /opt/xl
RUN printf '#!/bin/sh\\nexec python3 /opt/xl/xl.py "$@"\\n' > /usr/local/bin/xl && chmod +x /usr/local/bin/xl

WORKDIR /workspace
RUN mkdir -p /workspace/deal /workspace/deliverables

COPY deal/ /workspace/deal/

RUN find /workspace/deal -type f -exec sha256sum {} + | sort > /etc/loaddata_input_sha256.txt \\
    && chmod 444 /etc/loaddata_input_sha256.txt
""",
        encoding="utf-8",
    )


def main() -> None:
    ENV_DIR.mkdir(parents=True, exist_ok=True)
    staged, unshared_total = stage_deal_files()
    write_dockerfile()
    res = stage_guard.assert_environment_clean(
        TASK_DIR,
        t0=T0,
        allow_tool_prefixes=["tools/"],
        withheld_paths=WITHHELD_PATTERNS,
    )
    print(
        f"[build_knox_pip_07] Staged {len(staged)} deal files "
        f"({res['total_mib']:.2f} MiB), unshared_portmap_cells={unshared_total}, T0={T0}, stage_guard=PASS"
    )


if __name__ == "__main__":
    main()
