#!/usr/bin/env python3
"""Reproducible environment builder for knox-legal-06-covid-deferral-relief-reforecast-2020.

Stages the full <= T0 (2020-11-10) non-PII dataroom haystack across:
  - Lender/Corona/ (CH Knoxville 6-24-2020ii.xlsx, Cumberland FYFCST 11-6-20 (002).xlsx, 2020-04-04 First Amendment Draft/Redline/Executed/Recorded, 2020-07-09 Third Amendment, State of TN Grant App & Approval 2020-07-26)
  - Lender/Loan Mod/Amendment 1/ (all 34 April 2020 Second Amendment ['Loan Mod #1'] Executed, Recorded & Archive files)
  - Lender/Loan Mod/Tapestry - Knoxville - Loan Mod - Corona* (<= 2020-07-09 files only; strictly withholding 2023 Mod #4 & July 2023 Loan Extension!)
  - Lender/Loan Documents/ (2018-08-10 Origination Loan Agreement, Notes, Deed of Trust, Closing Statement)
  - Lender/Retainage Escrow/ (2020-06-23 Retainage Escrow drafts & FINAL)
  - PPP Promissory Note/ (2020-04-27 Executed PPP Intercompany Promissory Note)
  - Management Agreement/ (2018-08-08 Executed Management Agreement + 2018-08-01 Redline)

Strictly WITHHOLDS all post-2020-11-10 files (2021-2025 P&Ls, 2023 Mod #4, 2023 5th Amendment Loan Extension, 2023 SSB Questionnaire, 2024-2025 Asset Sale).
"""
from __future__ import annotations

import datetime
import io
import json
import os
import re
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
UNPACKED_ROOT = (
    REPO_ROOT
    / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/KNOXVILLE, TN - CUMBERLAND HOUSE"
)
TASK_DIR = HERE.parent / "knox-legal-06-covid-deferral-relief-reforecast-2020"
ENV_DIR = TASK_DIR / "environment"
DATAROOM_DIR = ENV_DIR / "dataroom"

T0_STR = "2020-11-10"
T0_ISO_TS = "2020-11-06T18:00:00Z"
T0_EPOCH = datetime.datetime(2020, 11, 6, 18, 0, 0, tzinfo=datetime.timezone.utc).timestamp()

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402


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


def main() -> None:
    if DATAROOM_DIR.exists():
        shutil.rmtree(DATAROOM_DIR)
    DATAROOM_DIR.mkdir(parents=True, exist_ok=True)

    blk = json.loads((HERE / "knoxville_pii_blocklist.json").read_text(encoding="utf-8"))
    blocked_set = {entry["path"] for entry in blk["exact_blocked_archive_paths"]}

    staged_rels: list[str] = []

    for folder_rel in [
        "Lender/Loan Documents",
        "Lender/Corona",
        "Lender/Loan Mod/Amendment 1",
        "Lender/Retainage Escrow",
        "PPP Promissory Note",
        "Management Agreement",
    ]:
        folder = UNPACKED_ROOT / folder_rel
        for p in sorted(folder.rglob("*")):
            if not p.is_file() or p.name.startswith("."):
                continue
            rel = str(p.relative_to(UNPACKED_ROOT))
            if rel in blocked_set:
                continue
            staged_rels.append(rel)

    # Top-level 2018-2019 Lender files (excluding 2023 SSB Questionnaire)
    for p in sorted((UNPACKED_ROOT / "Lender").glob("*")):
        if not p.is_file() or p.name.startswith(".") or "2023" in p.name:
            continue
        rel = str(p.relative_to(UNPACKED_ROOT))
        if rel not in blocked_set:
            staged_rels.append(rel)

    # Top-level 2020 Corona files inside Lender/Loan Mod/ (excluding 2023 Mod #4 & Loan Extension)
    for p in sorted((UNPACKED_ROOT / "Lender/Loan Mod").glob("*Corona*")):
        if p.is_file() and not p.name.startswith("."):
            staged_rels.append(str(p.relative_to(UNPACKED_ROOT)))

    for rel in staged_rels:
        src = UNPACKED_ROOT / rel
        dst = DATAROOM_DIR / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        clamp_ooxml_timestamps(dst, T0_ISO_TS)
        clamp_pdf_timestamps(dst, T0_ISO_TS)
        os.utime(dst, (T0_EPOCH, T0_EPOCH))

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
        "--withheld", "*2021*",
        "--withheld", "*2022*",
        "--withheld", "*2023*",
        "--withheld", "*2024*",
        "--withheld", "*2025*",
        "--withheld", "*Loan Extension*",
    ])
    if rc != 0:
        raise SystemExit(rc)


if __name__ == "__main__":
    main()
