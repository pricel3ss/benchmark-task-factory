#!/usr/bin/env python3
"""Reproducible staging builder for knox-exit-01-dst-syndication-rollforward (T0 = 2024-09-18)."""
from __future__ import annotations

import datetime
import io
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
UNPACKED_MAIN = REPO_ROOT / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/KNOXVILLE, TN - CUMBERLAND HOUSE"
SHARED_XL = REPO_ROOT / "benchmarks/lender-deals-v1/_shared/xl"

TASK_DIR = HERE.parent / "knox-exit-01-dst-syndication-rollforward"
ENV_DIR = TASK_DIR / "environment"
ENV_DATA = ENV_DIR / "dataroom"
ENV_TOOLS = ENV_DIR / "tools"
T0 = "2024-09-18"

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402
sys.path.insert(0, str(SHARED_XL))
import xl  # type: ignore  # noqa: E402

HAYSTACK_DIRS = [
    "Entity, Operating Agreement and Org Chart",
    "Asset Sale/02. Due Diligence/00. Archive/Cumberland House Knoxville DD Info",
    "Lender/Corona",
    "Lender/Loan Mod",
]

EXACT_SAFE_FILES: list[tuple[str, str, str]] = [
    (
        "Closing/Closing Statement/FP - Knoxville, TN - Closing Statement (2018 08 10) Fully Executed.pdf",
        "Closing/Closing Statement/FP - Knoxville, TN - Closing Statement (2018 08 10) Fully Executed.pdf",
        "2018-08-10",
    ),
]

SKIP_SUBSTRINGS = (
    "sale analysis (2022 09 01).xlsx",  # strictly block v1 Biloxi PII
    "dst model (2024 09 16)",           # strictly withhold target ground-truth model
    "signature packet",
    "w9",
    "w-9",
    "ein",
    "loss run",
    "census",
    "personal tax",
    "1065",
    "room revenue report",
    "ar & advance deposits",
    "gm info",
    "sep 2024",
    "september 2024",
    "oct 2024",
    "october 2024",
    "nov 2024",
    "november 2024",
    "dec 2024",
    "december 2024",
    "2025",
    "thumbs.db",
    ".ds_store",
)

SKIP_EXTS = {".zip", ".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".mp4", ".psd", ".lnk"}


DST_TERM_SHEET_MD = """# PEACHTREE SECURITIZATIONS — INTERNAL CAPITAL MARKETS TERM SHEET

**Date:** September 16, 2024  
**Subject:** September 2024 All-Equity DST Syndication Structuring Roll-Forward  
**Asset:** Cumberland House Knoxville, Tapestry Collection by Hilton (`130` Keys)  
**Selling Sponsor Entity:** `PHVIF II Knoxville, LLC` (`Peachtree Hotel Value & Income Fund II`)  

---

## 1. Acquisition, Capitalization & Closing Timeline Updates

Roll the September 2024 DST operating-reforecast working draft forward from the archived May 2024 structuring baseline to reflect final Capital Markets Committee terms:

- **Broker Pricing Guidance:** `$38,000,000`
- **DST Purchase Price Paid to Fund II Seller:** `$33,850,000`
- **Due Diligence Commencement Date:** `2024-10-01`
- **Projected DST Closing / Purchase Date:** `2024-12-01`
- **DST Venture Hold Period:** `10` years (`0%` permanent senior debt LTV — all-equity DST structure)
- **Sponsor Acquisition Fee Rate:** `2.85%` of Purchase Price
- **Miscellaneous Per-Key Closing Fee Allowance:** `$0` per key (eliminate the prior `$250` per-key allowance)
- **Additional Upfront Trust Reserves Funded at Closing:** `$2,175,000` (in addition to the `$275,000` ongoing Trust Reserves line)
- **Upfront DST Syndication & Offering Load Rate:** `9.65%` of Total Purchaser Equity Required
- **Terminal Valuation Exit Cap Rate (Year 10):** `8.50%`

---

## 2. Circular Bridge-Carry Facility (`Ameris Bank` / `Peachtree` Split Facility)

Replace the legacy flat bridge-carry link on the main transaction assumptions schedule with the dedicated 8-month `Ameris Bank` / `Peachtree` split bridge-carry schedule (`90%` Ameris Bank senior bridge tranche / `10%` Peachtree co-bridge equity tranche):

- **Ameris Bank Bridge Interest Rate:** `8.25%` per annum
- **Peachtree Co-Bridge Equity Interest Rate:** `10.00%` per annum
- **Upfront Bridge Facility Points:** `$75,000`
- **Bridge Legal & Administrative Expenses:** `$20,000`
- **Bridge Interest Reserve:** `$200,000`
- **Projected Monthly DST Investor Equity Syndication Ramp:**
  - **Month 1:** `$0`
  - **Month 2:** `$5,550,000`
  - **Month 3:** `$5,750,000`
  - **Month 4:** `$6,000,000`
  - **Month 5:** `$6,250,000`
  - **Month 6:** `$6,500,000`
  - **Month 7:** `$6,750,000`
  - **Month 8:** Remaining unsold DST equity balance required to reach `100%` syndication (`Total Capitalization` minus `Months 1–7` sales)

*(Note: Because Total DST Capitalization includes Carry Costs and upfront percentage load, and Month 8 syndication sales plus unsold-interest cash-flow offsets depend on Total DST Capitalization, iterative calculation must be enabled when recalculating the model so the circular bridge-carry loop converges.)*

---

## 3. Ongoing FF&E Reserves, 2027 Year-3 Soft-Goods Refresh & Room Displacement

- **Ongoing FF&E Replacement Reserve Schedule:**
  - **Initial Pre-Renovation Years (Years 1–2):** `4.00%` of Total Revenue
  - **Year 3 (2027 Renovation Year):** `1.50%` of Total Revenue
  - **Post-Renovation Years (Years 4–10):** `4.50%` of Total Revenue
- **Year 3 (`2027`) 7-Year Soft-Goods Refresh Budget:** Live formula equal to `$22,000` per key across the hotel's key count on the capital reserve schedule.
- **Year 3 Renovation Room-Displacement Parameter:** Set the average `Length of Unavailability` in the market displacement block to `2.0` months (with half of the hotel's keys unavailable at a time, `30` days per month).

---

## 4. Sculpted 10-Year Asset Management Fee (`AMF`) & Master Tenant (`MT`) Profit Schedule

Update both the annual **Asset Management Fee (`AMF`)** input rates and the annual **Master Tenant (`MT`)** input rates (% of Total Revenue) across **Years 1 through 10** to protect Year 1–3 investor distribution yields during ramp and Year-3 renovation while maintaining a `2.00%` 10-year average each (ensure the average column averages all `10` hold years):

| Hold Year | AMF Input Rate (% of Total Revenue) | MT Input Rate (% of Total Revenue) |
| :--- | :---: | :---: |
| **Year 1** | `0.65%` | `0.65%` |
| **Year 2** | `1.05%` | `1.05%` |
| **Year 3 (Renovation)** | `0.40%` | `0.40%` |
| **Year 4** | `1.30%` | `1.30%` |
| **Year 5** | `2.20%` | `2.20%` |
| **Year 6** | `2.45%` | `2.45%` |
| **Year 7** | `2.70%` | `2.70%` |
| **Year 8** | `2.90%` | `2.90%` |
| **Year 9** | `3.10%` | `3.10%` |
| **Year 10** | `3.25%` | `3.25%` |

---

## 5. Subordinate `3.00%` Disposition-Fee Return-of-Capital Hurdle Gate

Under the DST Trust & Master Lease terms, Peachtree's `3.00%` Disposition Fee (already embedded inside the `5.00%` total terminal sales & disposition cost deduction) is subordinate to DST investors first achieving full `100%` return of initial equity from terminal exit proceeds. Ensure both the investor return analysis schedule and the transaction-assumptions `Net Return of Capital` check reflect the 10-year hold:

- **`Net Return of Capital`:** Live formula summing total gross terminal value across the hold period, net of total terminal disposition/sales costs, plus terminal replacement-reserve cashout returned to investors, minus initial DST investor equity funded at closing (i.e., terminal exit proceeds + reserve cashout less initial equity invested).
- **`3% Disposition Fee`:** Live formula equal to `3.00%` of gross terminal value.
- **`Disposition Fee Check`:** Live conditional formula evaluating to `"PASS"` when `Net Return of Capital` strictly exceeds `3% Disposition Fee`, and `"FAIL"` otherwise.
"""


TOOLS_README = """# Working on Macro-Enabled `.xlsm` & `.xlsx` Workbooks Without Desktop Excel (`xl`)

`xl` edits `.xlsm` and `.xlsx` workbooks directly at the OOXML level (preserving `xl/vbaProject.bin` macros and all formatting/formulas) and recalculates formulas via headless LibreOffice:

```bash
xl sheets  FILE
xl get     FILE 'Assumptions!A1:T65' [--json]
xl find    FILE TEXT [--sheet NAME]
xl set     FILE 'Assumptions!D9=33850000' "Assumptions!D10=='Ameris Carry'!D29" [--out OUT.xlsm]
xl recalc  FILE --write --iterate
```

**Important for `.xlsm` models:**
1. Always edit `.xlsm` workbooks via `xl` (`xl set` CLI or `import xl; book = xl.Book(...)`), **never** by resaving in `openpyxl` without `keep_vba=True` or resaving directly via LibreOffice Calc, which strips `vbaProject.bin` or corrupts shared formulas.
2. When a workbook contains circular references (such as bridge-carry capitalization), always pass `--iterate` to `xl recalc FILE --write --iterate` (or `xl.recalculate(path, iterate=True)`).
"""


def _normalize_ooxml_bytes(raw: bytes, iso_date: str) -> bytes:
    y, mo, d = (int(x) for x in iso_date.split("-"))
    iso_ts = f"{iso_date}T15:00:00Z"
    buf = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw), "r") as zin, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            clean_name = info.filename.replace("\\", "/")
            if clean_name == "docProps/core.xml":
                txt = data.decode("utf-8", "ignore")
                txt = re.sub(
                    r"(<(?:dcterms:created|dcterms:modified)[^>]*>)\s*(\d{4}-\d{2}-\d{2})[^<]*(</(?:dcterms:created|dcterms:modified)>)",
                    lambda m: m.group(0) if m.group(2) <= iso_date else f"{m.group(1)}{iso_ts}{m.group(3)}",
                    txt,
                )
                data = txt.encode("utf-8")
            zi = zipfile.ZipInfo(clean_name, date_time=(y, mo, d, 15, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, data)
    return buf.getvalue()


def _strip_cube_formulas_ooxml(raw_xlsx: bytes) -> bytes:
    out_buf = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw_xlsx), "r") as zin, zipfile.ZipFile(out_buf, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename.startswith("xl/worksheets/sheet") and info.filename.endswith(".xml") and b"CUBE" in data.upper():
                txt = data.decode("utf-8", "ignore")
                cube_sis = set(
                    re.findall(
                        r'<f\b[^>]*\bsi="(\d+)"[^>]*>[^<]*\bCUBE(?:MEMBER|VALUE|SET|RANKEDMEMBER|KPIMEMBER)\b[^<]*</f>',
                        txt,
                        re.I,
                    )
                )
                txt = re.sub(
                    r"<f\b[^>]*>[^<]*\bCUBE(?:MEMBER|VALUE|SET|RANKEDMEMBER|KPIMEMBER)\b[^<]*</f>",
                    "",
                    txt,
                    flags=re.I,
                )
                if cube_sis:
                    si_alt = "|".join(re.escape(x) for x in sorted(cube_sis))
                    txt = re.sub(rf'<f\b[^>]*\bsi="(?:{si_alt})"\s*/>', "", txt)
                    txt = re.sub(rf'<f\b[^>]*\bsi="(?:{si_alt})"[^>]*></f>', "", txt)
                data = txt.encode("utf-8")
            zout.writestr(info, data)
    return out_buf.getvalue()


def _build_working_draft_2024_09(src_0916: Path, dst_draft: Path, lo_env: dict[str, str]) -> None:
    """Create TAP - Knoxville, TN - DST Working Draft (2024 09).xlsm with Sept 2024 P&L/reforecast
    tabs intact and capital-markets structuring inputs rolled back to May 2024 baseline."""
    dst_draft.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="wc_dst_draft_") as td:
        man_tmp = Path(td) / "manifest.json"
        subprocess.run(
            [
                sys.executable,
                "-I",
                str(HERE / "make_working_copy_knoxville.py"),
                "--as-of",
                "2024-09-16",
                str(src_0916),
                str(dst_draft),
                str(man_tmp),
            ],
            env=lo_env,
            check=True,
        )

    b = xl.Book(dst_draft)
    rollback_by_sheet: dict[str, dict[str, tuple[str, object]]] = {
        "Scenarios": {
            "E16": ("n", 0.03),
            "E28": ("n", 0.0525),
            "E29": ("n", 0.0525),
            "E35": ("n", 9.0),
        },
        "Assumptions": {
            "D7": ("n", 33250000.0),
            "D9": ("n", 31700000.0),
            "D10": ("f", "'Carry Cost Calculation'!C24"),
            "D11": ("n", 1560000.0),
            "B20": ("n", 250.0),
            "B22": ("n", 0.099),
            "E26": ("n", 45383.0),
            "E27": ("n", 45597.0),
            "B62": ("n", 0.09),
            "I62": ("f", "'Inv Analysis'!P36+'Inv Analysis'!L25+'Inv Analysis'!L29+'Inv Analysis'!L30"),
        },
        "Ameris Carry": {
            "I5": ("n", 0.09),
            "I6": ("n", 0.12),
            "G13": ("n", 0.0),
            "G14": ("n", 0.0),
            "G15": ("n", 0.0),
            "G16": ("n", 0.0),
            "G17": ("n", 0.0),
            "G18": ("n", 0.0),
            "G19": ("n", 0.0),
            "D24": ("n", 0.0),
            "D27": ("n", 0.0),
            "D31": ("n", 0.0),
        },
        "Reserve Schedule": {
            "D21": ("n", 0.0),
        },
        "5 YR CF Analysis": {
            "AF49": ("n", 0.0175),
        },
        "Market Performance - Input": {
            "V86": ("n", 0.0),
        },
        "MT & AMF Inputs": {
            **{
                f"{c}14": ("n", v)
                for c, v in zip(
                    ["C", "D", "E", "F", "G", "H", "I", "J", "K", "L"],
                    [0.011, 0.015, 0.02, 0.0215, 0.0215, 0.022, 0.022, 0.023, 0.024, 0.025],
                )
            },
            **{
                f"{c}15": ("n", v)
                for c, v in zip(
                    ["C", "D", "E", "F", "G", "H", "I", "J", "K", "L"],
                    [0.011, 0.015, 0.02, 0.0215, 0.0215, 0.022, 0.022, 0.023, 0.024, 0.025],
                )
            },
            "M11": ("f", "AVERAGE(C11:K11)"),
            "M12": ("f", "AVERAGE(C12:K12)"),
            "M14": ("f", "AVERAGE(C14:K14)"),
            "M15": ("f", "AVERAGE(C15:K15)"),
        },
        "Inv Analysis": {
            "C43": ("n", 0.0),
            "C44": ("n", 0.0),
            "C46": ("s", ""),
        },
    }
    for sname, emap in rollback_by_sheet.items():
        cedits = {}
        for cref, tv in emap.items():
            _, ci, ri, _, _ = xl.split_ref(f"'{sname}'!{cref}")
            cedits[(ci, ri)] = tv
        b.set_cells(sname, cedits)
    b.save(dst_draft)

    res, _ = xl.recalculate(dst_draft, iterate=True)
    b = xl.Book(dst_draft)
    b.store_results(res)
    b.save(dst_draft)
    dst_draft.write_bytes(_normalize_ooxml_bytes(dst_draft.read_bytes(), "2024-09-16"))


def stage() -> None:
    for d in (ENV_DATA, ENV_TOOLS):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)

    t0_dt = stage_guard.parse_iso_date(T0)
    assert t0_dt is not None
    copied = 0

    # 1. Stage safe <= 2024-09-18 haystack directories
    for d_rel in HAYSTACK_DIRS:
        d_src = UNPACKED_MAIN / d_rel
        if not d_src.is_dir():
            continue
        for root, _, files in os.walk(d_src):
            for fn in sorted(files):
                src = Path(root) / fn
                rel = src.relative_to(UNPACKED_MAIN).as_posix()
                low = rel.lower()
                ext = src.suffix.lower()
                if ext in SKIP_EXTS or any(tok in low for tok in SKIP_SUBSTRINGS):
                    continue
                if any(dt > t0_dt for dt, _ in stage_guard.extract_filename_dates(rel)):
                    continue
                raw = src.read_bytes()
                if ext in (".xlsx", ".xlsm", ".docx", ".pptx"):
                    raw = _normalize_ooxml_bytes(raw, "2024-09-01")
                elif ext == ".pdf":
                    if any(mdt > t0_dt for mdt, _ in stage_guard.extract_metadata_dates_from_bytes(raw, ext)):
                        continue
                dst = ENV_DATA / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(raw)
                ts = datetime.datetime(2024, 9, 1, 15, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
                os.utime(dst, (ts, ts))
                copied += 1

    # 2. Stage exact safe historical closing statement
    for src_rel, dst_rel, doc_date in EXACT_SAFE_FILES:
        src = UNPACKED_MAIN / src_rel
        raw = src.read_bytes()
        dst = ENV_DATA / dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw)
        y, mo, d = (int(x) for x in doc_date.split("-"))
        ts = datetime.datetime(y, mo, d, 15, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
        os.utime(dst, (ts, ts))
        copied += 1

    lo_env = dict(os.environ, PATH="/Applications/LibreOffice.app/Contents/MacOS:" + os.environ.get("PATH", ""))

    # 3. Stage 2022 Sale Analysis v2 working copy (strictly omitting v1 Biloxi!)
    v2_rel = "Asset Sale/00. Archive/Cumberland House Knoxville - Sale Analysis (2022 09 01)v2.xlsx"
    v2_src = UNPACKED_MAIN / v2_rel
    v2_dst = ENV_DATA / v2_rel
    v2_dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="wc_exit01_v2_") as td:
        man_tmp = Path(td) / "manifest.json"
        subprocess.run(
            [
                sys.executable,
                "-I",
                str(HERE / "make_working_copy_knoxville.py"),
                "--as-of",
                "2022-09-01",
                str(v2_src),
                str(v2_dst),
                str(man_tmp),
            ],
            env=lo_env,
            check=True,
        )
    v2_dst.write_bytes(_strip_cube_formulas_ooxml(v2_dst.read_bytes()))
    v2_res, _ = xl.recalculate(v2_dst, iterate=False)
    wb_v2 = xl.Book(v2_dst)
    wb_v2.store_results(v2_res)
    wb_v2.save(v2_dst)
    v2_dst.write_bytes(_normalize_ooxml_bytes(v2_dst.read_bytes(), "2022-09-01"))
    ts_2022 = datetime.datetime(2022, 9, 1, 15, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
    os.utime(v2_dst, (ts_2022, ts_2022))
    copied += 1

    # 4. Stage Archived May 2024 DST Model working copy + September 2024 Working Draft .xlsm + Term Sheet .md
    dst_0522_rel = "Asset Sale/00. Archive/DST/TAP - Knoxville, TN - DST Model (2024 05 22).xlsm"
    dst_0522_src = UNPACKED_MAIN / dst_0522_rel
    dst_0522_out = ENV_DATA / dst_0522_rel
    dst_0522_out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="wc_dst_0522_") as td:
        man_tmp = Path(td) / "manifest.json"
        subprocess.run(
            [
                sys.executable,
                "-I",
                str(HERE / "make_working_copy_knoxville.py"),
                "--as-of",
                "2024-05-22",
                "--sync-cache",
                str(dst_0522_src),
                str(dst_0522_out),
                str(man_tmp),
            ],
            env=lo_env,
            check=True,
        )
    dst_0522_out.write_bytes(_normalize_ooxml_bytes(dst_0522_out.read_bytes(), "2024-05-22"))
    ts_0522 = datetime.datetime(2024, 5, 22, 15, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
    os.utime(dst_0522_out, (ts_0522, ts_0522))
    copied += 1

    src_0916 = UNPACKED_MAIN / "Asset Sale/00. Archive/DST/TAP - Knoxville, TN - DST Model (2024 09 16).xlsm"
    draft_out = ENV_DATA / "Asset Sale/00. Archive/DST/TAP - Knoxville, TN - DST Working Draft (2024 09).xlsm"
    _build_working_draft_2024_09(src_0916, draft_out, lo_env)
    ts_0916 = datetime.datetime(2024, 9, 16, 15, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
    os.utime(draft_out, (ts_0916, ts_0916))
    copied += 1

    term_md_out = ENV_DATA / "Asset Sale/00. Archive/DST/DST_Capital_Markets_Term_Sheet_2024_09_16.md"
    term_md_out.write_text(DST_TERM_SHEET_MD, encoding="utf-8")
    os.utime(term_md_out, (ts_0916, ts_0916))
    copied += 1

    # 5. Stage xl CLI/library
    xl_dst = ENV_TOOLS / "xl"
    xl_dst.mkdir(parents=True, exist_ok=True)
    for fn in ("xl.py", "xl_lo_job.py"):
        shutil.copy2(SHARED_XL / fn, xl_dst / fn)
    (ENV_TOOLS / "README.md").write_text(TOOLS_README, encoding="utf-8")

    report = stage_guard.validate_environment(
        TASK_DIR,
        t0=T0,
        withheld_paths=[
            "*DST Model (2024 09 16)*",
            "*Sale Analysis (2022 09 01).xlsx*",
            "*Final Sales Analysis*",
            "*Closing Statement 251123*",
            "*Closing Statement_251123*",
            "*Signature Packet*",
        ],
    )
    if report["violations"]:
        raise stage_guard.StageGuardError(report)
    print(
        f"[OK] Staged {copied} dataroom files + xl ({report['total_mib']:.2f} MiB) "
        f"in {ENV_DIR} with 0 stage_guard violations (T0={T0})."
    )


if __name__ == "__main__":
    stage()
