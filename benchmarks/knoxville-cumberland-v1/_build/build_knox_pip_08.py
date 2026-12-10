#!/usr/bin/env python3
"""Reproducible staging builder for knox-pip-08-ose-nested-invoices-preopening-audit (T0 = 2021-02-10).

Stages the in-period (<= T0) OS&E / pre-opening haystack:
  * PIP & Renovation/Additional Owner Buyout/OS&E/  (all <= T0 files minus PII)
  * PIP & Renovation/Draws/Draw #10 .. Draw #13     (unpacked invoice folders; raw .zip copies skipped)
  * PIP & Renovation/Draws/Draw #14                 (top-level PDFs + side folder) and a REBUILT
    nested `Draw #14 Invoices.zip` that keeps the original member paths/timestamps but drops PII members
  * PIP & Renovation/Draws/Archive/ draw schedules dated 2020-09-14 .. 2021-02-08

PII hard block (task-level, on top of knoxville_pii_blocklist.json):
  * the 4 partner card receipts in Additional Owner Buyout/OS&E/ (Guest Supply - {G. Friedman, J. Desai,
    M.Patel} Online Payment Receipt, Mitul AMEX - Fortessa)
  * any PDF whose text carries a card number / cardholder block (e.g. Draw #14 zip member `Heritage.pdf`,
    Draw #10 Guest Supply partner payment backups)
  * any PDF that is a Concur expense report (employee personal expense data)
  * any PDF with no extractable text (image-only scans cannot be PII-screened, so they are withheld)
"""
from __future__ import annotations

import datetime
import io
import os
import re
import shutil
import sys
import zipfile
from pathlib import Path

import fitz  # PyMuPDF

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
UNPACKED_MAIN = REPO_ROOT / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/KNOXVILLE, TN - CUMBERLAND HOUSE"
TASK_DIR = HERE.parent / "knox-pip-08-ose-nested-invoices-preopening-audit"
ENV_DATA = TASK_DIR / "environment/dataroom"
T0 = "2021-02-10"
T0_DATE = datetime.date.fromisoformat(T0)

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402

OSE_DIR = "PIP & Renovation/Additional Owner Buyout/OS&E"
DRAW_TREES = [
    "PIP & Renovation/Draws/Draw #10",
    "PIP & Renovation/Draws/Draw #11",
    "PIP & Renovation/Draws/Draw #12",
    "PIP & Renovation/Draws/Draw #13",
]
DRAW14_DIR = "PIP & Renovation/Draws/Draw #14"
DRAW14_ZIP = DRAW14_DIR + "/Draw #14 Invoices.zip"
DRAW14_UNPACKED_SUBDIR = "Draw #14 Invoices"  # never staged unpacked: agent must open the nested zip
ARCHIVE_DIR = "PIP & Renovation/Draws/Archive"
ARCHIVE_FROM = datetime.date(2020, 9, 14)

PARTNER_RECEIPT_TOKENS = (
    "Online Payment Receipt",
    "Mitul AMEX",
    "Amazon + 09-30-2020 + 2006 + 20846 + 3000.pdf",
    "Amazon + 11-03-2020 + 2006 + 20922 + 3000.pdf",
    "AquaVerve + 10-29-2020 + 2006 + 20921 + 3000.pdf",
    "Best Buy + 10-26-2020 + 2006 + 20920 + 3000.pdf",
    "West elm + 12-02-2020 + 2006 + 20945 + 3000.pdf",
)
CARD_TEXT_RX = re.compile(
    r"(?i)(cardholder\s*name|card\s*number\s*:|card\s*type\s*:|x{6,}\d{4}|\*{4}\d{4}|"
    r"last\s+digits\s*:\s*\d{4}|card\s+ends\s+with\s*:\s*\d{4}|ending\s+in\s+\d{4}|"
    r"114\s+lee\s+dr|expense\s+report|@yahoo\.com)"
)
CONCUR_TEXT_RX = re.compile(r"(?i)\bconcur\b")
MIN_TEXT_CHARS = 50

EXCLUDED: list[tuple[str, str]] = []


def pdf_screen(raw: bytes) -> str | None:
    """Return an exclusion reason for a PDF byte string, or None if it is safe to stage."""
    try:
        doc = fitz.open(stream=raw, filetype="pdf")
        text = "\n".join(page.get_text() for page in doc)
    except Exception as exc:  # pragma: no cover - corrupt pdf
        return f"unreadable_pdf:{exc}"
    if len(text.strip()) < MIN_TEXT_CHARS:
        return "image_only_unscreenable"
    if CARD_TEXT_RX.search(text):
        return "card_number_or_cardholder"
    if CONCUR_TEXT_RX.search(text):
        return "concur_expense_report"
    return None


def path_screen(rel: str) -> str | None:
    low = rel.lower()
    if any(tok.lower() in low for tok in PARTNER_RECEIPT_TOKENS):
        return "partner_card_receipt"
    if "concur" in low:
        return "concur_expense_report"
    if low.endswith(".zip"):
        return "raw_zip_duplicate_of_unpacked_folder"
    if "/" + DRAW14_UNPACKED_SUBDIR.lower() + "/" in "/" + low:
        return "draw14_unpacked_copy_withheld_use_nested_zip"
    return None


def copy_one(src: Path, rel: str) -> bool:
    reason = path_screen(rel)
    if reason is None:
        mdate = datetime.date.fromtimestamp(src.stat().st_mtime)
        if mdate > T0_DATE:
            reason = "post_t0_mtime"
    if reason is None and src.suffix.lower() == ".pdf":
        reason = pdf_screen(src.read_bytes())
    if reason is not None:
        EXCLUDED.append((rel, reason))
        return False
    dst = ENV_DATA / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return True


def stage_tree(tree_rel: str, recursive: bool = True) -> int:
    src_dir = UNPACKED_MAIN / tree_rel
    if not src_dir.is_dir():
        raise FileNotFoundError(f"Missing unpacked directory: {src_dir}")
    it = src_dir.rglob("*") if recursive else src_dir.iterdir()
    n = 0
    for src in sorted(it):
        if src.is_file() and not src.name.startswith("."):
            n += copy_one(src, str(src.relative_to(UNPACKED_MAIN)))
    return n


def rebuild_draw14_zip() -> int:
    src_zip = UNPACKED_MAIN / DRAW14_ZIP
    dst_zip = ENV_DATA / DRAW14_ZIP
    dst_zip.parent.mkdir(parents=True, exist_ok=True)
    kept = 0
    with zipfile.ZipFile(src_zip, "r") as zin, zipfile.ZipFile(dst_zip, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            if info.is_dir():
                continue
            rel = f"{DRAW14_ZIP}::{info.filename}"
            if "os&e invoices (ose tab)" in info.filename.lower():
                EXCLUDED.append((rel, "blocked_by_repo_pii_blocklist_ose_tab_bundle"))
                continue
            raw = zin.read(info)
            reason = None
            if info.filename.lower().endswith(".pdf"):
                reason = pdf_screen(raw)
            if reason is not None:
                EXCLUDED.append((rel, reason))
                continue
            out = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            out.compress_type = zipfile.ZIP_DEFLATED
            out.external_attr = info.external_attr
            zout.writestr(out, raw)
            kept += 1
    st = (UNPACKED_MAIN / DRAW14_ZIP).stat()
    os.utime(dst_zip, (st.st_atime, st.st_mtime))
    return kept


def stage() -> None:
    if ENV_DATA.exists():
        shutil.rmtree(ENV_DATA)
    ENV_DATA.mkdir(parents=True, exist_ok=True)
    EXCLUDED.clear()

    copied = 0
    copied += stage_tree(OSE_DIR, recursive=True)
    for tree in DRAW_TREES:
        copied += stage_tree(tree, recursive=True)
    copied += stage_tree(DRAW14_DIR, recursive=True)  # unpacked invoice subfolder filtered by path_screen
    zip_members = rebuild_draw14_zip()
    copied += 1

    arch = UNPACKED_MAIN / ARCHIVE_DIR
    rx = re.compile(r"\((\d{4}) (\d{2}) (\d{2})\)")
    for src in sorted(arch.glob("*.xlsx")):
        m = rx.search(src.name)
        if not m:
            continue
        d = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if ARCHIVE_FROM <= d <= T0_DATE:
            copied += copy_one(src, str(src.relative_to(UNPACKED_MAIN)))

    report = stage_guard.validate_environment(
        TASK_DIR,
        t0=T0,
        withheld_paths=[
            "*Draw #15*",
            "*Draw #16*",
            "*Draw #17*",
            "*Draw #18*",
            "*Draw #19*",
            "*Draw #2[0-2]*",
            "*20220201*",
            "*Draw Schedule (2021 03*",
            "*Online Payment Receipt*",
            "*Mitul AMEX*",
            "*Concur*",
            "*Heritage.pdf",
        ],
    )
    if report["violations"]:
        raise stage_guard.StageGuardError(report)
    excl_path = HERE / "pip08_staging_exclusions.txt"
    excl_path.write_text(
        "\n".join(f"{reason}\t{rel}" for rel, reason in sorted(EXCLUDED)) + "\n", encoding="utf-8"
    )
    print(
        f"[OK] Staged {copied} dataroom files (+{zip_members} nested zip members) "
        f"({report['total_mib']:.2f} MiB) in {ENV_DATA} with 0 stage_guard violations (T0={T0}); "
        f"{len(EXCLUDED)} exclusions logged to {excl_path.name}."
    )


if __name__ == "__main__":
    stage()
