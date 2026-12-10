#!/usr/bin/env python3
"""Reproducible environment builder for knox-legal-03-syndicated-debt-state-machine-2023.

Stages the full <= T0 (2023-08-15) non-PII dataroom haystack across:
  - Lender/Loan Documents/ (2018-08-10 Origination Loan Agmt, SBT & ACB Notes, Deed of Trust, ALR, Guaranty, Closing Statement + Drafts)
  - Lender/ top-level <= 2023-08-15 non-PII files (Commitment Letter, SBT Closing Statements, Cost Statements, SSB Environmental Questionnaire 2023-06-19)
  - Lender/Corona/ (2020-04-04 First Amendment Draft/Redline/Executed/Recorded + 2020-07-09 Third Amendment Executed/DOCX + reforecasts)
  - Lender/Loan Mod/ (all 34 'Amendment 1/' Second Amendment Executed/Recorded/Archive files, Jan 2023 Fourth Amendment, and July 27, 2023 Fifth Amendment Extension + Recorded DOT Mod 2 + Closing Statement + .msg summary)
  - Lender/Retainage Escrow/ (2020-06-23 Retainage Escrow drafts & FINAL)
  - Management Agreement/ & Entity, Operating Agreement and Org Chart/ (non-PII entity/operating agreements)

Strictly WITHHOLDS all post-2023-08-15 files (2023 full-year P&Ls, 2024-2025 Asset Sale / Payoff / McMurry Easement).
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
TASK_DIR = HERE.parent / "knox-legal-03-syndicated-debt-state-machine-2023"
ENV_DIR = TASK_DIR / "environment"
DATAROOM_DIR = ENV_DIR / "dataroom"

T0_STR = "2023-08-15"
T0_ISO_TS = "2023-08-10T18:00:00Z"
T0_EPOCH = datetime.datetime(2023, 8, 10, 18, 0, 0, tzinfo=datetime.timezone.utc).timestamp()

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

    # 1. Lender top-level non-PII files
    for p in sorted((UNPACKED_ROOT / "Lender").glob("*")):
        if p.is_file() and not p.name.startswith("."):
            rel = str(p.relative_to(UNPACKED_ROOT))
            if rel not in blocked_set:
                staged_rels.append(rel)

    # 2. Full Lender/{Loan Documents, Corona, Loan Mod, Retainage Escrow} + Management Agreement + Title
    for folder_rel in [
        "Lender/Loan Documents",
        "Lender/Corona",
        "Lender/Loan Mod",
        "Lender/Retainage Escrow",
        "Management Agreement",
    ]:
        folder = UNPACKED_ROOT / folder_rel
        for p in sorted(folder.rglob("*")):
            if not p.is_file() or p.name.startswith("."):
                continue
            rel = str(p.relative_to(UNPACKED_ROOT))
            if rel in blocked_set:
                continue
            if "State of TN Grant Application" in p.name:
                continue
            staged_rels.append(rel)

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
        "--withheld", "*2024*",
        "--withheld", "*2025*",
        "--withheld", "*Payoff*",
    ])
    if rc != 0:
        raise SystemExit(rc)


if __name__ == "__main__":
    main()
