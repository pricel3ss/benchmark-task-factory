#!/usr/bin/env python3
"""Reproducible staging builder for knox-pip-01-retainage-escrow-draw15-gate (T0 = 2021-03-02)."""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
UNPACKED_MAIN = REPO_ROOT / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/KNOXVILLE, TN - CUMBERLAND HOUSE"
TASK_DIR = HERE.parent / "knox-pip-01-retainage-escrow-draw15-gate"
ENV_DATA = TASK_DIR / "environment/dataroom"
T0 = "2021-03-02"

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402


EXACT_FILES = [
    # 1. Retainage Escrow Agreements (Lender/)
    "Lender/Retainage Escrow/PHVIF II Knoxville - Retainage Escrow Agreement - FINAL (2020 06 23).docx",
    "Lender/Retainage Escrow/PHVIF II Knoxville - Retainage Escrow Agreement - FINAL (2020 06 23).pdf",
    "Lender/Retainage Escrow/Retainage Escrow Agreement.v6_22844402(v1) RA-LIN edits (005).docx",
    # 2. Archive Draw Schedules <= 2021-03-02
    "PIP & Renovation/Draws/Archive/Four Points - Knoxville, TN - Draw Schedule (2020 12 10).xlsx",
    "PIP & Renovation/Draws/Archive/Four Points - Knoxville, TN - Draw Schedule (2021 01 14).xlsx",
    "PIP & Renovation/Draws/Archive/Four Points - Knoxville, TN - Draw Schedule (2021 02 04).xlsx",
    "PIP & Renovation/Draws/Archive/Four Points - Knoxville, TN - Draw Schedule (2021 02 08).xlsx",
    # 3. Loan Mod Closing Statement (Draw #3)
    "PIP & Renovation/Draws/Draw #3 - Loan Mod/Cadnece Bank + 04-14-2020 + 2006 + 20569 + 3000.pdf",
    # 4. Exterior GC Contract, VE, Owner Change Orders #1-#8, and Executed Pay Apps #1-#14
    "PIP & Renovation/GC/Exterior/Contract/Owner_Contract_for_Approval_-_Tapestry EXECUTED.pdf",
    "PIP & Renovation/GC/Exterior/Contract/Tapestry Knoxville VE 02.03.2020.pdf",
    "PIP & Renovation/GC/Exterior/Contract/COC/Owner_Change_Order_1_for_Approval_20-001.pdf",
    "PIP & Renovation/GC/Exterior/Contract/COC/Owner_Change_Order_2_for_Approval_20-001.pdf",
    "PIP & Renovation/GC/Exterior/Contract/COC/_Owner CO4 executed.pdf",
    "PIP & Renovation/GC/Exterior/Contract/COC/Owner CO5 revised with completion dates partially executed.pdf",
    "PIP & Renovation/GC/Exterior/Contract/COC/Owner CO6 with backup partially executed.pdf",
    "PIP & Renovation/GC/Exterior/Contract/COC/Owner CO7 with backup partially executed.pdf",
    "PIP & Renovation/GC/Exterior/Contract/COC/Owner CO8 with backup partially executed.pdf",
    "PIP & Renovation/GC/Exterior/Invoices/Owner Pay Application #1 executed.pdf",
    "PIP & Renovation/GC/Exterior/Invoices/Owner Pay Application #2 executed.pdf",
    "PIP & Renovation/GC/Exterior/Invoices/Owner Pay Application #2 revised executed.pdf",
    "PIP & Renovation/GC/Exterior/Invoices/Owner Pay Application #3 executed.pdf",
    "PIP & Renovation/GC/Exterior/Invoices/Owner Pay Application #4 executed.pdf",
    "PIP & Renovation/GC/Exterior/Invoices/Owner Pay Application #5 executed.pdf",
    "PIP & Renovation/GC/Exterior/Invoices/Owner Pay Application #6 executed.pdf",
    "PIP & Renovation/GC/Exterior/Invoices/Owner Pay Application #7 executed.pdf",
    "PIP & Renovation/GC/Exterior/Invoices/Owner Pay Application #8 executed.pdf",
    "PIP & Renovation/GC/Exterior/Invoices/Owner Pay Application #9 executed.pdf",
    "PIP & Renovation/GC/Exterior/Invoices/Owner Pay Application #10 executed retainage.pdf",
    "PIP & Renovation/GC/Exterior/Invoices/Owner Pay Application #11 executed.pdf",
    "PIP & Renovation/GC/Exterior/Invoices/Owner Pay Application #12 executed.pdf",
    "PIP & Renovation/GC/Exterior/Invoices/Owner Pay Application #13 executed.pdf",
    "PIP & Renovation/GC/Exterior/Invoices/Owner Pay Application #14 executed.pdf",
]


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
    for rel in EXACT_FILES:
        src = UNPACKED_MAIN / rel
        if not src.is_file():
            raise FileNotFoundError(f"Missing unpacked source: {src}")
        dst = ENV_DATA / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied += 1

    # Copy top-level Draw #4..#14 forms, PDF schedules, .msg emails, and Draw #5/#11/#13/#15 invoice backups
    for dnum in range(4, 16):
        d_rel = f"PIP & Renovation/Draws/Draw #{dnum}"
        d_src = UNPACKED_MAIN / d_rel
        if not d_src.is_dir():
            continue
        for root, dirs, files in os.walk(d_src):
            rel_root = Path(root).relative_to(UNPACKED_MAIN)
            rel_parts_low = [p.lower() for p in rel_root.parts]
            # Skip duplicate CO's folder in Draw #15 and vendor bank wire routing sheet
            if "co's" in rel_parts_low or "wire information for retainage disbursement" in rel_parts_low:
                continue
            for fn in sorted(files):
                low = fn.lower()
                # Skip raw .zip bundles when unpacked folders are already present
                if low.endswith(".zip"):
                    continue
                # For Draws 6..14 invoice subfolders, keep RA-LIN pay apps and top-level draw forms/schedules/emails
                in_invoice_sub = len(rel_root.parts) > 3
                if in_invoice_sub and dnum not in (5, 13, 15) and "ra-lin" not in low and "pay app" not in low:
                    continue
                rel_f = str(rel_root / fn)
                if _is_blocked(rel_f):
                    continue
                src_f = Path(root) / fn
                dst_f = ENV_DATA / rel_root / fn
                dst_f.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_f, dst_f)
                copied += 1

    report = stage_guard.validate_environment(
        TASK_DIR,
        t0=T0,
        withheld_paths=[
            "*2022 01*",
            "*20220201*",
            "*Draw #16*",
            "*Draw #17*",
            "*Draw #18*",
            "*Draw #19*",
            "*Draw #20*",
            "*Draw #21*",
            "*Draw #22*",
        ],
    )
    if report["violations"]:
        raise stage_guard.StageGuardError(report)
    print(f"[OK] Staged {copied} files ({report['total_mib']:.2f} MiB) in {ENV_DATA} with 0 stage_guard violations (T0={T0}).")


if __name__ == "__main__":
    stage()
