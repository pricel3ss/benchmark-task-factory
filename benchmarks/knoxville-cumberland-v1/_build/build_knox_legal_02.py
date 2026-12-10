#!/usr/bin/env python3
"""Reproducible environment builder for knox-legal-02-rebrand-underwriting-revision-2019.

Stages the full <= T0 (2019-12-03) non-PII dataroom haystack across Franchise/{Hilton, Marriott},
Supply Notification Letter, PIP #54762, Legal (<= 2019-12-03, including the Oct 24, 2019 TVA/Note
Fort Myers draft decoys), Lender (2018 Loan Documents + Dec 3, 2019 Budget Comparison v1 & v2),
Management Agreement, and Model (Closingv2.xlsm, CBRE 08-10 FourPoints.xlsm, Budget 07-31 Mitul updated.xlsm,
and 2018 Committee/Debt Memos).

Strictly WITHHOLDS:
  - Model/Four Points - Knoxville, TN Model (2019 07 31) Mitul Updated.xlsm (2025-07-24 spoiler)
  - Model/Four Points - Knoxville, TN Model (2019 07 31).pdf
  - Model/Debt Memo/Four Points - Knoxville, TN Proforma (2019 07 31).pdf
  - Franchise/Termination Agreement and Release.pdf (2025-05-24 top-level duplicate)
  - All 2020-2025 files (Corona, Loan Mod, Retainage Escrow, 2025 Easement, Asset Sale)
"""
from __future__ import annotations

import datetime
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
UNPACKED_ROOT = (
    REPO_ROOT
    / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/KNOXVILLE, TN - CUMBERLAND HOUSE"
)
TASK_DIR = HERE.parent / "knox-legal-02-rebrand-underwriting-revision-2019"
ENV_DIR = TASK_DIR / "environment"
DATAROOM_DIR = ENV_DIR / "dataroom"
MWC_SCRIPT = HERE / "make_working_copy_knoxville.py"

T0_STR = "2019-12-03"
T0_ISO_TS = "2019-12-03T18:00:00Z"
T0_EPOCH = datetime.datetime(2019, 12, 3, 18, 0, 0, tzinfo=datetime.timezone.utc).timestamp()

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402
sys.path.insert(0, str(REPO_ROOT / "benchmarks/lender-deals-v1/_shared/xl"))
import xl  # type: ignore  # noqa: E402


def clamp_ooxml_timestamps(path: Path, max_iso_ts: str) -> None:
    if path.suffix.lower() not in {".xlsx", ".xlsm", ".docx"}:
        return
    dt = datetime.datetime.fromisoformat(max_iso_ts.replace("Z", "+00:00"))
    zdt = (dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second)
    buf = io.BytesIO()
    with zipfile.ZipFile(path, "r") as zin:
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == "docProps/core.xml":
                    txt = data.decode("utf-8", errors="ignore")
                    txt = re.sub(
                        r"(<dcterms:created[^>]*>)([^<]+)(</dcterms:created>)",
                        lambda m: m.group(1) + (max_iso_ts if m.group(2).strip() > max_iso_ts else m.group(2)) + m.group(3),
                        txt,
                    )
                    txt = re.sub(
                        r"(<dcterms:modified[^>]*>)([^<]+)(</dcterms:modified>)",
                        lambda m: m.group(1) + (max_iso_ts if m.group(2).strip() > max_iso_ts else m.group(2)) + m.group(3),
                        txt,
                    )
                    data = txt.encode("utf-8")
                ni = zipfile.ZipInfo(item.filename)
                ni.date_time = zdt if item.date_time > zdt else item.date_time
                ni.compress_type = zipfile.ZIP_DEFLATED
                ni.external_attr = item.external_attr
                zout.writestr(ni, data)
    path.write_bytes(buf.getvalue())


def clamp_pdf_timestamps(path: Path, max_iso_ts: str) -> None:
    if path.suffix.lower() != ".pdf":
        return
    raw = path.read_bytes()
    ymd = max_iso_ts[:10].replace("-", "")
    iso_d = max_iso_ts[:10]

    def repl_pdf_date(m: re.Match[bytes]) -> bytes:
        prefix, d8 = m.group(1), m.group(2).decode("ascii")
        return (prefix + ymd.encode("ascii")) if d8 > ymd else m.group(0)

    patched = re.sub(rb"(/(?:CreationDate|ModDate)\s*\(\s*D:)(\d{8})", repl_pdf_date, raw)

    def repl_xmp_date(m: re.Match[bytes]) -> bytes:
        prefix, d10 = m.group(1), m.group(2).decode("ascii")
        return (prefix + iso_d.encode("ascii")) if d10 > iso_d else m.group(0)

    patched = re.sub(
        rb"(<(?:xmp:CreateDate|xmp:ModifyDate|pdf:CreationDate|dcterms:created|dcterms:modified)[^>]*>\s*)(\d{4}-\d{2}-\d{2})",
        repl_xmp_date,
        patched,
    )
    if patched != raw:
        path.write_bytes(patched)


def expand_shared_formulas_on_sheets(xlsm_path: Path, target_sheets: list[str]) -> None:
    """Convert shared formulas on target_sheets into standalone normal formulas via xl.Book.set_cells
    (followers first, anchors second) so `xl set` works in any order with zero XlError.
    """
    book = xl.Book(xlsm_path)
    changed = False
    for sname in target_sheets:
        if sname not in book.sheets:
            continue
        cells = book.cells(sname)
        followers = {
            pos: ("f", rec["f"])
            for pos, rec in cells.items()
            if rec["kind"] == "shared" and rec["anchor"] != pos and rec["f"]
        }
        anchors = {
            pos: ("f", rec["f"])
            for pos, rec in cells.items()
            if rec["kind"] == "shared" and rec["anchor"] == pos and rec["f"]
        }
        if followers:
            book.set_cells(sname, followers)
            changed = True
        if anchors:
            book.set_cells(sname, anchors)
            changed = True
    if changed:
        book.save(xlsm_path)


def stage_xlsm_working_copy(src: Path, dst: Path, unshare_sheets: list[str]) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="mwc_l02_") as td:
        td_p = Path(td)
        pre = td_p / src.name
        shutil.copy2(src, pre)
        if unshare_sheets:
            expand_shared_formulas_on_sheets(pre, unshare_sheets)
        manifest = td_p / "manifest.json"
        subprocess.run(
            [
                sys.executable,
                "-I",
                str(MWC_SCRIPT),
                str(pre),
                str(dst),
                str(manifest),
                "--as-of",
                T0_STR,
                "--sync-cache",
            ],
            check=True,
        )
    clamp_ooxml_timestamps(dst, T0_ISO_TS)
    os.utime(dst, (T0_EPOCH, T0_EPOCH))


def main() -> None:
    if DATAROOM_DIR.exists():
        shutil.rmtree(DATAROOM_DIR)
    DATAROOM_DIR.mkdir(parents=True, exist_ok=True)

    blk = json.loads((HERE / "knoxville_pii_blocklist.json").read_text(encoding="utf-8"))
    blocked_set = {entry["path"] for entry in blk["exact_blocked_archive_paths"]}

    withheld_exact = {
        "Franchise/Termination Agreement and Release.pdf",
        "Franchise/Promissory Note.pdf",
        "Model/Four Points - Knoxville, TN Model (2019 07 31) Mitul Updated.xlsm",
        "Model/Four Points - Knoxville, TN Model (2019 07 31).pdf",
        "Model/Debt Memo/Four Points - Knoxville, TN Proforma (2019 07 31).pdf",
    }

    staged_files: list[str] = []

    # 1. All Franchise/, Supply Notification Letter/, Management Agreement/, Lender/Loan Documents/
    for folder_rel in [
        "Franchise",
        "Supply Notification Letter",
        "Management Agreement",
        "Lender/Loan Documents",
        "Model/Committee Memo",
    ]:
        folder = UNPACKED_ROOT / folder_rel
        for p in sorted(folder.rglob("*")):
            if not p.is_file():
                continue
            rel = str(p.relative_to(UNPACKED_ROOT))
            if rel in blocked_set or rel in withheld_exact or p.name.startswith("."):
                continue
            staged_files.append(rel)

    # 2. Legal/ <= 2019-12-03 (excluding 2025 Easement Agreement folder)
    for p in sorted((UNPACKED_ROOT / "Legal").rglob("*")):
        if not p.is_file():
            continue
        rel = str(p.relative_to(UNPACKED_ROOT))
        if rel.startswith("Legal/Easement Agreement/") or rel in blocked_set or p.name.startswith("."):
            continue
        staged_files.append(rel)

    # 3. Specific PIP #54762 and Dec 3, 2019 Budget Comparison workbooks
    staged_files.extend([
        "PIP & Renovation/PIP/UP CUMBERLAND HOUSE KNOXVILLE, TN_FinalApproved_54762.pdf",
        "Lender/FP - Knoxville, TN - Budget Comparison (2019 12 03).xlsx",
        "Lender/FP - Knoxville, TN - Budget Comparison (2019 12 03)v2.xlsx",
        "Model/Four Points - Knoxville, TN Budget.pdf",
        "Model/Debt Memo/Four Points - Knoxville, TN - Debt Memo (2018 05 22).pdf",
        "Model/Debt Memo/Four Points - Knoxville, TN Conversion Budget.pdf",
    ])

    for rel in staged_files:
        src = UNPACKED_ROOT / rel
        if not src.is_file():
            raise FileNotFoundError(f"Missing unpacked source: {src}")
        dst = DATAROOM_DIR / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        clamp_ooxml_timestamps(dst, T0_ISO_TS)
        clamp_pdf_timestamps(dst, T0_ISO_TS)
        os.utime(dst, (T0_EPOCH, T0_EPOCH))

    # 4. Stage .xlsm models via make_working_copy_knoxville.py --sync-cache --as-of 2019-12-03
    for xlsm_rel, unshare in [
        (
            "Model/Four Points - Knoxville, TN Model (2018 09 24)Closingv2.xlsm",
            ["Renovation & AP"],
        ),
        (
            "Model/Four Points - Knoxville, TN Budget (2019 07 31) Mitul updated.xlsm",
            ["Renovation & AP"],
        ),
        (
            "Model/Four Points - Knoxville, TN CBRE Model (2018 08 10)FourPoints.xlsm",
            [],
        ),
    ]:
        stage_xlsm_working_copy(UNPACKED_ROOT / xlsm_rel, DATAROOM_DIR / xlsm_rel, unshare)

    # 5. Stage _shared/xl tools
    tools_xl_src = REPO_ROOT / "benchmarks/lender-deals-v1/_shared/xl"
    tools_xl_dst = ENV_DIR / "tools/xl"
    if tools_xl_dst.exists():
        shutil.rmtree(tools_xl_dst)
    tools_xl_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(tools_xl_src, tools_xl_dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for p in tools_xl_dst.rglob("*"):
        if p.is_file():
            os.utime(p, (T0_EPOCH, T0_EPOCH))

    rc = stage_guard.main([
        str(TASK_DIR),
        "--t0", T0_STR,
        "--withheld", "*Model (2019 07 31) Mitul Updated.xlsm*",
        "--withheld", "*Model (2019 07 31).pdf*",
        "--withheld", "*Proforma (2019 07 31).pdf*",
        "--withheld", "Franchise/Termination Agreement and Release.pdf",
        "--withheld", "Franchise/Promissory Note.pdf",
        "--withheld", "*2020*",
        "--withheld", "*2021*",
        "--withheld", "*2022*",
        "--withheld", "*2023*",
        "--withheld", "*2024*",
        "--withheld", "*2025*",
    ])
    if rc != 0:
        raise SystemExit(rc)


if __name__ == "__main__":
    main()
