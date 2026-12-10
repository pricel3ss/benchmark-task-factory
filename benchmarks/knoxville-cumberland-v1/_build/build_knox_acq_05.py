#!/usr/bin/env python3
"""Reproducible staging builder for knox-acq-05-xlsm-t12-roll-and-signflip-audit.

Builds /workspace/deal/model/working_model.xlsm from 'Four Points - Knoxville, TN CBRE Model
(2018 06 25) Tapestry.xlsm' via make_working_copy_knoxville.py (--as-of 2018-06-25 --sync-cache),
copies _shared/xl into environment/tools/xl, stages 54 in-period (<= 2018-08-06) non-PII dataroom
files plus Underwriting_Transmittal_2018_08_06.txt, and enforces stage_guard.py --t0 2018-08-06.
"""
from __future__ import annotations

import datetime as dt
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
UNPACKED_ROOT = (
    REPO_ROOT
    / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house"
    / "KNOXVILLE, TN - CUMBERLAND HOUSE"
)
TASK_DIR = (
    REPO_ROOT
    / "benchmarks/knoxville-cumberland-v1/knox-acq-05-xlsm-t12-roll-and-signflip-audit"
)
ENV_DIR = TASK_DIR / "environment"
DEAL_DIR = ENV_DIR / "deal"
TOOLS_DIR = ENV_DIR / "tools"
BUILD_DIR = REPO_ROOT / "benchmarks/knoxville-cumberland-v1/_build"
MAKE_WORKING_COPY = BUILD_DIR / "make_working_copy_knoxville.py"
STAGE_GUARD = BUILD_DIR / "stage_guard.py"
SHARED_XL_DIR = REPO_ROOT / "benchmarks/lender-deals-v1/_shared/xl"

T0 = "2018-08-06"
T0_EPOCH = dt.datetime(2018, 8, 6, 12, 0, 0, tzinfo=dt.timezone.utc).timestamp()
BASE_MODEL_REL = "Model/Archive/Four Points - Knoxville, TN CBRE Model (2018 06 25) Tapestry.xlsm"
BASE_MODEL_EPOCH = dt.datetime(2018, 6, 25, 12, 0, 0, tzinfo=dt.timezone.utc).timestamp()

STAGED_FILES: list[tuple[str, str | None]] = [
    # Executed PSA & Amendments (<= 2018-07-30)
    ("PSA/FP Knoxville - PSA (2018 05 29) Fully Executed.pdf", None),
    ("PSA/FP Knoxville - PSA Amendment #1 (2018 06 27) Fully Executed.PDF", None),
    ("PSA/FP Knoxville - PSA Amendment #2 (2018 07 25) Fully Executed.PDF", None),
    ("PSA/FP Knoxville - Purchaser Assignment of PSA (2018 07 30) Executed.pdf", None),
    # Due Diligence Financials (strictly excluding guest-name Advance Deposits / Detail Advance Deposits / AR Aging / post-T0 08-17 June 2018.xls)
    (
        "Due Diligence/Financials/FP - Knoxville, TN - Current year budget andor reforecast detail.pdf",
        None,
    ),
    (
        "Due Diligence/Financials/FP - Knoxville, TN - Current year budget andor reforecast detail 2.pdf",
        None,
    ),
    (
        "Due Diligence/Financials/FP - Knoxville, TN - Full Service Profit and Loss Statement (2015 12).pdf",
        None,
    ),
    (
        "Due Diligence/Financials/FP - Knoxville, TN - Full Service Profit and Loss Statement (2016 12).pdf",
        None,
    ),
    (
        "Due Diligence/Financials/FP - Knoxville, TN - Full Service Profit and Loss Statement (2017 12).pdf",
        None,
    ),
    (
        "Due Diligence/Financials/FP - Knoxville, TN - Full Service Profit and Loss Statement (2018 04).pdf",
        None,
    ),
    ("Due Diligence/Financials/FP - Knoxville, TN - Knoxville PL (2016 12).pdf", None),
    ("Due Diligence/Financials/FP - Knoxville, TN - Knoxville PL  (2017 12).pdf", None),
    ("Due Diligence/Financials/FP - Knoxville, TN - Knoxville PL (2017 12).xlsx", None),
    ("Due Diligence/Financials/FP - Knoxville, TN - Knoxville PL 0618.xls", "2018-07-26"),
    ("Due Diligence/Financials/FP - Knoxville, TN - Knoxville TT 0618.xls", "2018-07-26"),
    # Due Diligence STR Reports (Created <= July 18, 2018)
    ("Due Diligence/STR/3038-20141200-USD-E.xls", "2018-05-15"),
    ("Due Diligence/STR/3038-20151200-USD-E.xls", "2018-05-15"),
    ("Due Diligence/STR/3038-20171200-USD-E.xls", "2018-05-15"),
    ("Due Diligence/STR/3038-20180400-USD-E.xls", "2018-05-20"),
    ("Due Diligence/STR/3038-20180527-USD-E.xls", "2018-06-05"),
    ("Due Diligence/STR/February 2018.xls", "2018-04-15"),
    ("Due Diligence/STR/April 2018.xls", "2018-06-20"),
    ("Due Diligence/STR/June 2018.xls", "2018-07-18"),
    ("Due Diligence/STR/Weekly/3038-20170625-USD-E.xls", "2018-05-15"),
    ("Due Diligence/STR/Weekly/3038-20170700-USD-E.xls", "2018-05-15"),
    ("Due Diligence/STR/Weekly/3038-20170709-USD-E.xls", "2018-05-15"),
    ("Due Diligence/STR/Weekly/3038-20170716-USD-E.xls", "2018-05-15"),
    ("Due Diligence/STR/Weekly/3038-20170723-USD-E.xls", "2018-05-15"),
    ("Due Diligence/STR/Weekly/3038-20170730-USD-E.xls", "2018-05-15"),
    ("Due Diligence/STR/Weekly/3038-20170813-USD-E.xls", "2018-05-15"),
    ("Due Diligence/STR/Weekly/3038-20170820-USD-E.xls", "2018-05-15"),
    # Due Diligence Sellers Debt & Real Estate Taxes
    ("Due Diligence/Sellers Debt/Four Points - Knoxville, TN - Defeasance (2018 05 14).pdf", None),
    ("Due Diligence/Sellers Debt/Four Points - Knoxville, TN - Defeasance (2018 05 31).pdf", None),
    ("Due Diligence/Sellers Debt/Four Points - Knoxville, TN - Defeasance (2018 06 19).pdf", None),
    ("Due Diligence/Taxes/Real Estate Tax/FP - Knoxville, TN - City RE Tax (2017).pdf", None),
    ("Due Diligence/Taxes/Real Estate Tax/FP - Knoxville, TN - County RE Tax (2014).pdf", None),
    ("Due Diligence/Taxes/Real Estate Tax/FP - Knoxville, TN - County RE Tax (2015).pdf", None),
    ("Due Diligence/Taxes/Real Estate Tax/FP - Knoxville, TN - County RE Tax (2016).pdf", None),
    ("Due Diligence/Taxes/Real Estate Tax/FP - Knoxville, TN - County RE Tax (2017).pdf", None),
    # Due Diligence Third Parties (Appraisal, ABB, CBRE, POER)
    (
        "Due Diligence/Third Parties/Appraisal/FINAL sheraton four points - knoxville 2018_08011810171.pdf",
        "2018-08-01",
    ),
    (
        "Due Diligence/Third Parties/ABB/FP - Knoxville, TN - ABB - Mechanical Assessment Proposal (2018 06 13) Executed.pdf",
        None,
    ),
    (
        "Due Diligence/Third Parties/ABB/FP - Knoxville, TN - ABB - Mechanical Assessment Report (2018 06 22).pdf",
        None,
    ),
    (
        "Due Diligence/Third Parties/ABB/FP - Knoxville, TN - ABB - Mechanical Assessment Invoice (2018 08 06).pdf",
        None,
    ),
    ("Due Diligence/Third Parties/ABB/Knoxville Deferred Maintenance.xlsx", None),
    ("Due Diligence/Third Parties/CBRE/991876_KnoxvilleTNSele.xls", None),
    (
        "Due Diligence/Third Parties/CBRE/Four Points - Knoxville, TN - CBRE - Draft Letter (2018 06 27).pdf",
        None,
    ),
    (
        "Due Diligence/Third Parties/CBRE/Four Points - Knoxville, TN - CBRE - Draft Occupancy & ADR Projections - Four Points Knoxville (2018 06 25).pdf",
        None,
    ),
    (
        "Due Diligence/Third Parties/CBRE/Four Points - Knoxville, TN - CBRE - Draft Occupancy & ADR Projections - Tapestry Collection Knoxville (2018 06 25).pdf",
        None,
    ),
    (
        "Due Diligence/Third Parties/CBRE/Four Points - Knoxville, TN - CBRE - Final Letter (2018 08 06).pdf",
        None,
    ),
    (
        "Due Diligence/Third Parties/CBRE/Four Points - Knoxville, TN - CBRE - Proposal (2018 06 01)Executed.pdf",
        None,
    ),
    (
        "Due Diligence/Third Parties/POER/FP - Knoxville, TN - Poer - Keep FP Tax Forecast (2018 05 03).pdf",
        None,
    ),
    (
        "Due Diligence/Third Parties/POER/FP - Knoxville, TN - Poer - Tapestry Conversion Tax Forecast (2018 05 07).pdf",
        None,
    ),
    # Debt Memo (non-.xlsm documents)
    ("Debt Memo/Four Points - Knoxville, TN - Debt Memo (2018 05 22).pdf", None),
    ("Debt Memo/Four Points - Knoxville, TN Conversion Budget.pdf", None),
    # Lender (SBT Commitment Letters, AST CMBS Defeasance, Docs to Appraiser)
    (
        "Lender/Archive/FP - Knoxville, TN - PHVIF II Knoxville, LLC - State Bank Commitment Letter (2018 06 18).pdf",
        None,
    ),
    (
        "Lender/SBT Loan/Archive/FP - Knoxville, TN - SB&T - Commitment Letter (2018 07 17).pdf",
        None,
    ),
    ("Lender/FP - Knoxville TN - SBT - Commitment Letter (2018 07 18) - Executed.pdf", "2018-07-18"),
    ("Lender/CMBS Defeasance/FP - Knoxville, TN - Defeasance Fee Estimate Letter (2018 06 19).pdf", None),
    (
        "Lender/CMBS Defeasance/FP - Knoxville, TN - Defeasance Notification Letter - AST Defeasance (2018 07 03).doc",
        None,
    ),
    ("Lender/CMBS Defeasance/FP - Knoxville, TN - Defeasance Contact Sheet (2018 07 11).doc", None),
    ("Lender/Docs to Appraiser/Four Points - Knoxville, TN - Tapestry Budget (2018 07 03).pdf", None),
    ("Lender/Docs to Appraiser/Four Points - Knoxville, TN - Tapestry Pro Forma (2018 07 03).pdf", None),
]

TRANSMITTAL_TEXT = """TO:       Acquisitions Senior Associate
FROM:     Acquisitions Analyst
DATE:     August 6, 2018
SUBJECT:  Four Points Knoxville (Tapestry Conversion) — Final Pre-IC Underwriting Model Roll

Ahead of locking our Investment Committee package for the PHVIF II Knoxville, LLC acquisition, please roll the June 25 baseline workbook (model/working_model.xlsm) forward using the final due-diligence, market, defeasance, and executed senior loan files now in the dataroom:

1. Historical Financials: Update the YE 2017 column on 'CF Analysis - Input' from Seller's restated 12/31/2017 Full Service Profit and Loss Statement and roll the trailing-twelve column forward to 'June 2018 T-12' from Seller's 6/30/2018 Trailing Twelve statement (retaining the workbook's standardized 4% Property Management Fee and 4% Replacement Reserve formulas and its combined Real Estate + Personal Property Tax convention on the Property Tax Bill line). In my quick offline scratch check of the June 2018 T-12 statement, I got Total Revenues of $4,520,291 and Gross Operating Profit of $1,873,221 (41.44% GOP margin) — please verify or reconcile my scratch GOP figure when you complete the workbook roll.

2. Market Benchmarking: Roll the historical running-12-month STR benchmarking table and T-12 end date on 'Market Performance - Input' forward to the June 2018 Knoxville STAR report.

3. Capital Budget & Defeasance: Update 'Renovation & AP' for the executed senior loan commitment's approved Deferred Maintenance budget and the latest June 19, 2018 third-party CMBS defeasance penalty estimate letter.

4. Senior Debt Terms: Update the active Fund scenario's financing terms on 'Scenarios' to match the executed July 18, 2018 senior loan commitment (retaining 70.0% Loan-to-Cost sizing on the workbook's Total Purchase Price) and confirm that the senior loan amortization schedule on 'Amort' dynamically links to the active scenario's amortization period.
"""

WITHHELD_PATTERNS = [
    "Advance Deposits (2018 06 04).pdf",
    "Detail Advance Deposits.pdf",
    "AR Reports (2018 05).pdf",
    "Knoxville AR Aging (2017 12).pdf",
    "CBRE Model (2018 07",
    "CBRE Model (2018 08",
    "Closingv2.xlsm",
    "Committee Memo",
    "Closing Statement",
    "Loan Agreement (2018 08 10)",
]


def _clamp_zip_timestamps(zip_path: Path, max_dt: tuple[int, int, int, int, int, int]) -> None:
    tmp_path = zip_path.with_suffix(".clamped.tmp")
    with zipfile.ZipFile(zip_path, "r") as zin, zipfile.ZipFile(
        tmp_path, "w", zipfile.ZIP_DEFLATED
    ) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.date_time > max_dt:
                info.date_time = max_dt
            zout.writestr(info, data)
    os.replace(tmp_path, zip_path)


def main() -> int:
    if not UNPACKED_ROOT.exists():
        raise FileNotFoundError(f"Unpacked dataroom missing: {UNPACKED_ROOT}")

    if DEAL_DIR.exists():
        shutil.rmtree(DEAL_DIR)
    if TOOLS_DIR.exists():
        shutil.rmtree(TOOLS_DIR)
    DEAL_DIR.mkdir(parents=True, exist_ok=True)
    TOOLS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Copy _shared/xl into environment/tools/xl
    dst_xl = TOOLS_DIR / "xl"
    shutil.copytree(
        SHARED_XL_DIR,
        dst_xl,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    (TOOLS_DIR / "README.md").write_text(
        """# Working on the .xlsm model without Excel

`xl` edits workbook OOXML directly and recalculates via headless LibreOffice without ever saving
through LibreOffice, keeping VBA macros, defined names, charts, shared formulas, and styles intact.

```
xl sheets  FILE                               list sheets with their used range
xl get     FILE 'Sheet!A1:C10' [more ...]     stored value and formula of each cell (--json for JSON)
xl find    FILE TEXT [--sheet NAME]           cells whose value or formula contains TEXT
xl set     FILE 'Sheet!A1=123' 'Sheet!B2==SUM(A1:A9)' 'Sheet!C3=some text' [--out NEW.xlsm]
xl set     FILE --json edits.json             [{"cell": "Sheet!A1", "value": 123}, {"cell": "Sheet!B2", "formula": "SUM(A1:A9)"}]
xl recalc  FILE [--write] [--iterate] [--json values.json]
```

- Quote sheet names containing spaces: `"'CF Analysis - Input'!S21"`.
- After `xl set`, run `xl recalc FILE --write --iterate` to refresh cached formula results.
- From Python: `import sys; sys.path.insert(0, "/opt/xl"); import xl` exposes `xl.Book(path)`,
  `book.cells(sheet)`, `book.set_cells(sheet, {...})`, `book.mark_dirty()`, `book.save()`, and
  `xl.recalculate(path, iterate=True)`.
""",
        encoding="utf-8",
    )
    for p in TOOLS_DIR.rglob("*"):
        if p.is_file():
            os.utime(p, (BASE_MODEL_EPOCH, BASE_MODEL_EPOCH))

    # 2. Build working_model.xlsm via make_working_copy_knoxville.py
    src_model = UNPACKED_ROOT / BASE_MODEL_REL
    dst_model = DEAL_DIR / "model/working_model.xlsm"
    dst_model.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="acq05_wc_") as td:
        manifest_path = Path(td) / "working_copy_manifest.json"
        subprocess.run(
            [
                sys.executable,
                str(MAKE_WORKING_COPY),
                str(src_model),
                str(dst_model),
                str(manifest_path),
                "--as-of",
                "2018-06-25",
                "--sync-cache",
            ],
            check=True,
        )
    _clamp_zip_timestamps(dst_model, (2018, 6, 25, 12, 0, 0))
    os.utime(dst_model, (BASE_MODEL_EPOCH, BASE_MODEL_EPOCH))

    # 3. Write Underwriting_Transmittal_2018_08_06.txt
    transmittal_path = DEAL_DIR / "Underwriting_Transmittal_2018_08_06.txt"
    transmittal_path.write_text(TRANSMITTAL_TEXT, encoding="utf-8")
    os.utime(transmittal_path, (T0_EPOCH, T0_EPOCH))

    # 4. Stage 63 in-period non-PII dataroom files
    total_bytes = dst_model.stat().st_size + transmittal_path.stat().st_size
    for rel_path, override_date in STAGED_FILES:
        src = UNPACKED_ROOT / rel_path
        if not src.exists():
            raise FileNotFoundError(f"Missing source file: {src}")
        dst = DEAL_DIR / rel_path
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

        if override_date is not None:
            ts = dt.datetime.strptime(override_date, "%Y-%m-%d").replace(
                hour=12, minute=0, second=0, tzinfo=dt.timezone.utc
            ).timestamp()
            os.utime(dst, (ts, ts))
        elif dst.stat().st_mtime > T0_EPOCH:
            os.utime(dst, (T0_EPOCH, T0_EPOCH))

        total_bytes += dst.stat().st_size

    # 5. Enforce stage_guard.py --t0 2018-08-06
    cmd = [sys.executable, str(STAGE_GUARD), str(TASK_DIR), "--t0", T0]
    for w in WITHHELD_PATTERNS:
        cmd.extend(["--withheld", w])
    res = subprocess.run(cmd, capture_output=True, text=True)
    print(res.stdout)
    if res.returncode != 0:
        print(res.stderr, file=sys.stderr)
        raise SystemExit(res.returncode)

    print(
        f"Staged {len(STAGED_FILES) + 2} deal files ({total_bytes / (1024 * 1024):.2f} MiB) into {DEAL_DIR}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
