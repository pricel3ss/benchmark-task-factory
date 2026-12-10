#!/usr/bin/env python3
"""Reproducible staging builder for knox-pip-02-draw-ledger-repair-closeout-recon (T0 = 2022-02-15)."""
from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
UNPACKED_MAIN = REPO_ROOT / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/KNOXVILLE, TN - CUMBERLAND HOUSE"
SHARED_XL = REPO_ROOT / "benchmarks/lender-deals-v1/_shared/xl"
TASK_DIR = HERE.parent / "knox-pip-02-draw-ledger-repair-closeout-recon"
ENV_DIR = TASK_DIR / "environment"
ENV_DATA = ENV_DIR / "dataroom"
T0 = "2022-02-15"

sys.path.insert(0, str(HERE))
sys.path.insert(0, str(SHARED_XL))
import stage_guard  # noqa: E402
import xl  # type: ignore  # noqa: E402


EXACT_FILES = [
    # Master Draw Schedules (<= 2022-02-15; strictly withholding 2023-08-07 TM.xlsx!)
    "PIP & Renovation/Draws/Four Points - Knoxville, TN - Draw Schedule (2022 01 19).xlsx",
    # Master Budgets (Approved 2020-02-21 & Final 2022-02-01 [modified 2022-02-15])
    "PIP & Renovation/Estimates/Knoxville Tapestry Budget 20200221 - APPROVED.xlsx",
    "PIP & Renovation/Estimates/Knoxville Tapestry Budget 20220201 FINAL.xlsx",
    # Draw #3 Loan Modification Closing Statement & Fee Backups
    "PIP & Renovation/Draws/Draw #3 - Loan Mod/Cadnece Bank + 04-14-2020 + 2006 + 20569 + 3000.pdf",
    "PIP & Renovation/Draws/Draw #3 - Loan Mod/First American Title + 04-14-2020 + 2006 + 20575 + 3000.pdf",
    "PIP & Renovation/Draws/Draw #3 - Loan Mod/Smith, Gambell & Russell  + 04-14-2020 + 2006 + 20570 + 3000.pdf",
    # Draw #9 Misc Reimbursable backup & form
    "PIP & Renovation/Draws/Draw #9/Comm Constr Draw Req Form (Lender Draw #6).pdf",
    "PIP & Renovation/Draws/Draw #9/Four Points - Knoxville, TN - Draw Schedule (Lender Draw #6).pdf",
    # Draw #16 ABI Direct Invoice 1906-PHG ($59,320.00) & Baskervill Sofa Refund (-$36,473.84)
    "PIP & Renovation/Draws/Draw #16/Comm Constr Draw Req Form.doc.pdf",
    "PIP & Renovation/Draws/Draw #16/Four Points - Knoxville, TN - Draw Schedule (Draw #16 - Lender Draw #13).pdf",
    "PIP & Renovation/Draws/Draw #16/Draw #16 Invoices/American Building Interior + 02-26-2021 + 2006 + 21167 + 3000.pdf",
    "PIP & Renovation/Draws/Draw #16/Draw #16 Invoices/Baskervill + 02-04-2021 + 2006 + 21103 + 3000.pdf",
    # Draw #17 Edward Don ($11,091.66) payment backup & form
    "PIP & Renovation/Draws/Draw #17/Comm Constr Draw Req Form.doc.pdf",
    "PIP & Renovation/Draws/Draw #17/Four Points - Knoxville, TN - Draw Schedule (Draw #17 - Lender Draw #14).pdf",
    "PIP & Renovation/Draws/Draw #17/Draw #17 Invoices/Edward Don & Company + 01-15-2021 + 2006 + 21222 + 3000.pdf",
    "PIP & Renovation/Draws/Draw #17/Draw #17 Invoices/Edward Don & Company + 02-16-2021 + 2006 + 21176 + 3000.pdf",
    "PIP & Renovation/Draws/Draw #17/Draw #17 Invoices/Edward Don & Company + 02-16-2021 + 2006 + 21223 + 3000.pdf",
    "PIP & Renovation/Draws/Draw #17/Draw #17 Invoices/Edward Don & Company + 03-19-2021 + 2006 + 21224 + 3000.pdf",
    # Draw #18..#21 Draw Request Forms & Draw #22 vendor invoices (excluding Amex card statement)
    "PIP & Renovation/Draws/Draw #18/Comm Constr Draw Req Form.doc.pdf",
    "PIP & Renovation/Draws/Draw #19/Comm Constr Draw Req Form.doc.pdf",
    "PIP & Renovation/Draws/Draw #20/Comm Constr Draw Req Form.doc.pdf",
    "PIP & Renovation/Draws/Draw #21/Comm Constr Draw Req Form.doc.pdf",
    "PIP & Renovation/Draws/Draw #22/Baskervill + 08-09-2021 + 2006 + 21405 + 2000.pdf",
    "PIP & Renovation/Draws/Draw #22/Carver & Associates + 07-26-2021 + 2006 + 21423 + 2000.pdf",
    "PIP & Renovation/Draws/Draw #22/Carver & Associates + 10-18-2021 + 2006 + 21445 + 2000.pdf",
    "PIP & Renovation/Draws/Draw #22/Laundry Systems of Tennessee + 11-01-2021 + 2006 + 21443 + 2000.pdf",
    "PIP & Renovation/Draws/Draw #22/Restraunt Equipment Paradise + 08-03-2020 + 2006 + 21484 + 2000.pdf",
    "PIP & Renovation/Draws/Draw #22/The Portable Bar Company + 11-02-2021 + 2006 + 21442 + 2000.pdf",
    # Late Edward Don Aging Statement (02/07/2022) & Carver 9.22.21 Closeout Summary Sheets
    "PIP & Renovation/Additional Owner Buyout/OS&E/Edward Don INV 1224339.pdf",
    "PIP & Renovation/FFE/CLOSE OUT/CUMBERLAND Sales Tax Statement 9.22.21docx.docx",
    "PIP & Renovation/FFE/CLOSE OUT/CUMBERLAND Project Reconciliation Summary  9.22.21.xlsx",
    "PIP & Renovation/FFE/CLOSE OUT/Project Accounting Summary Sheet 9.22.21.xlsx",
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
    """Expand shared formulas on sheet_name into standalone <f>...</f> cells so xl set CLI works in any cell order."""
    book = xl.Book(xlsx_path)
    cs = book.cells(sheet_name)
    shared_map: dict[tuple[int, int], str] = {}
    for pos, rec in cs.items():
        if rec.get("kind") == "shared" and rec.get("f") and rec.get("anchor"):
            ac, ar = rec["anchor"]
            shared_map[pos] = _shift_formula(str(rec["f"]), pos[0] - ac, pos[1] - ar)
    if not shared_map:
        return 0

    cell_re = re.compile(rb'<c r="([A-Z]+)(\d+)"([^>]*?)>(.*?)</c>', re.S)
    ftag_re = re.compile(rb"<f(?:\s[^>]*)?(?:/>|>.*?</f>)", re.S)
    pname = book.part(sheet_name)

    def _expand_cell(m: re.Match[bytes]) -> bytes:
        col_b, row_b, attrs_b, inner_b = m.group(1), m.group(2), m.group(3), m.group(4)
        pos = (xl.col2n(col_b.decode()), int(row_b) - 1)
        if pos not in shared_map:
            return m.group(0)
        f_esc = html.escape(shared_map[pos], quote=False).encode("utf-8")
        new_inner = ftag_re.sub(b"<f>" + f_esc + b"</f>", inner_b, count=1)
        return b'<c r="' + col_b + row_b + b'"' + attrs_b + b">" + new_inner + b"</c>"

    book.parts[pname] = cell_re.sub(_expand_cell, book.parts[pname])
    book.save(xlsx_path)
    return len(shared_map)


def stage() -> None:
    if ENV_DATA.exists():
        shutil.rmtree(ENV_DATA)
    ENV_DATA.mkdir(parents=True, exist_ok=True)

    tools_xl = ENV_DIR / "tools/xl"
    if tools_xl.exists():
        shutil.rmtree(tools_xl)
    tools_xl.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(SHARED_XL, tools_xl, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    copied = 0
    for rel in EXACT_FILES:
        src = UNPACKED_MAIN / rel
        if not src.is_file():
            raise FileNotFoundError(f"Missing unpacked source: {src}")
        dst = ENV_DATA / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied += 1

    # Unshare legacy shared formulas on LENDER first, then build working copy via make_working_copy_knoxville.py
    src_ds = UNPACKED_MAIN / "PIP & Renovation/Draws/Four Points - Knoxville, TN - Draw Schedule (2022 01 28).xlsx"
    dst_ds = ENV_DATA / "PIP & Renovation/Draws/Four Points - Knoxville, TN - Draw Schedule (2022 01 28).xlsx"
    manifest_out = TASK_DIR / "tests/start_draw_schedule_manifest.json"
    manifest_out.parent.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env["PATH"] = "/Applications/LibreOffice.app/Contents/MacOS:" + env.get("PATH", "")
    with tempfile.TemporaryDirectory(prefix="pip02_unshare_") as td:
        pre_ds = Path(td) / src_ds.name
        shutil.copy2(src_ds, pre_ds)
        unshared_n = unshare_sheet_formulas(pre_ds, "LENDER")
        subprocess.run(
            [
                sys.executable,
                "-I",
                str(HERE / "make_working_copy_knoxville.py"),
                str(pre_ds),
                str(dst_ds),
                str(manifest_out),
                "--as-of",
                "2022-01-28",
                "--sync-cache",
            ],
            env=env,
            check=True,
        )
    # Restore original mtime from src_ds so stage_guard sees original <= T0 timestamp
    st_orig = src_ds.stat()
    os.utime(dst_ds, (st_orig.st_atime, st_orig.st_mtime))
    copied += 1

    report = stage_guard.validate_environment(
        TASK_DIR,
        t0=T0,
        withheld_paths=[
            "*2022 01 28)TM*",
            "*SPRINGHILL*",
            "*Plumbing VE*",
            "*Plumbing Specs_EB*",
        ],
    )
    if report["violations"]:
        raise stage_guard.StageGuardError(report)
    print(
        f"[OK] Staged {copied} dataroom files ({report['total_mib']:.2f} MiB; unshared {unshared_n} LENDER cells) "
        f"in {ENV_DATA} with 0 stage_guard violations (T0={T0})."
    )


if __name__ == "__main__":
    stage()
