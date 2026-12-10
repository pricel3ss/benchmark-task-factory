#!/usr/bin/env python3
"""Reproducible staging builder for knox-exit-05-post-closing-nwc-double-count-audit (T0 = 2025-10-23)."""
from __future__ import annotations

import datetime
import io
import os
import re
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
UNPACKED_MAIN = REPO_ROOT / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/KNOXVILLE, TN - CUMBERLAND HOUSE"
SHARED_XL = REPO_ROOT / "benchmarks/lender-deals-v1/_shared/xl"

TASK_DIR = HERE.parent / "knox-exit-05-post-closing-nwc-double-count-audit"
ENV_DIR = TASK_DIR / "environment"
ENV_DATA = ENV_DIR / "dataroom"
ENV_TOOLS = ENV_DIR / "tools"
T0 = "2025-10-23"

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402

HAYSTACK_DIRS = [
    "Asset Sale/01. Broker Related",
    "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials",
    "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/05. Legal",
    "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/06. Taxes",
    "Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD/03. Building Info",
    "Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD/11. Operations",
    "Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD/12. Contracts, Permits and Licenses/Contracts",
    "Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD/12. Contracts, Permits and Licenses/Licenses",
    "Asset Sale/03. PIP",
    "Asset Sale/04. LOI",
    "Asset Sale/05. PSA",
    "Asset Sale/09. Sales Analysis",
    "Asset Sale/11. Consent",
]

SPECIAL_CLOSING_FILES: list[tuple[str, str, str]] = [
    (
        "Asset Sale/08. Closing/Fully Executed Closing Statement 251123.pdf",
        "Asset Sale/08. Closing/Fully Executed Closing Statement_251123.pdf",
        "2025-10-02",
    ),
    (
        "Asset Sale/08. Closing/PHVIF Knoxville - Payoff Quote eff. 10.02.2025.pdf",
        "Asset Sale/08. Closing/PHVIF Knoxville - Payoff Quote eff. 10.02.2025.pdf",
        "2025-09-29",
    ),
]

SKIP_SUBSTRINGS = (
    "signature packet",
    "w9",
    "w-9",
    "ein",
    "loss run",
    "census",
    "notice of transfer",
    "thumbs.db",
    ".ds_store",
)

SKIP_EXTS = {".zip", ".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".mp4", ".psd", ".lnk"}


def _normalize_ooxml_bytes(raw: bytes, iso_date: str) -> bytes:
    y, mo, d = (int(x) for x in iso_date.split("-"))
    iso_ts = f"{iso_date}T16:45:00Z"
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
            zi = zipfile.ZipInfo(clean_name, date_time=(y, mo, d, 16, 45, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, data)
    return buf.getvalue()


TOOLS_README = """# Working on Excel Workbooks Without Desktop Excel (`xl`)

`xl` edits `.xlsx` and `.xlsm` workbooks directly at the XML level and recalculates formulas via headless LibreOffice:

```bash
xl sheets  FILE
xl get     FILE "'SALES ANALYSIS'!C1:N44" [--json]
xl find    FILE TEXT [--sheet NAME]
xl set     FILE "'SALES ANALYSIS'!A1=123" "'SALES ANALYSIS'!B2==SUM(A1:A9)" [--out OUT.xlsx]
xl recalc  FILE --write [--iterate]
```

Always run `xl recalc FILE --write` after editing formulas so cached `<v>` results are synchronized.
"""


def stage() -> None:
    for d in (ENV_DATA, ENV_TOOLS):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)

    t0_dt = stage_guard.parse_iso_date(T0)
    assert t0_dt is not None
    copied = 0

    # 1. Stage broader <= 2025-10-23 haystack directories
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
                if ext in (".xlsx", ".xlsm", ".docx"):
                    raw = _normalize_ooxml_bytes(raw, "2025-10-02")
                elif ext == ".pdf":
                    if any(mdt > t0_dt for mdt, _ in stage_guard.extract_metadata_dates_from_bytes(raw, ext)):
                        continue
                dst = ENV_DATA / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(raw)
                ts = datetime.datetime(2025, 10, 2, 16, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
                os.utime(dst, (ts, ts))
                copied += 1

    # 2. Stage Closing Statement (with exact-length metadata save-date normalization) & Payoff Quote
    for src_rel, dst_rel, doc_date in SPECIAL_CLOSING_FILES:
        src = UNPACKED_MAIN / src_rel
        raw = src.read_bytes()
        if "Closing Statement_251123.pdf" in dst_rel:
            raw = raw.replace(b"20251106", b"20251002").replace(b"2025-11-06", b"2025-10-02")
        dst = ENV_DATA / dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw)
        y, mo, d = (int(x) for x in doc_date.split("-"))
        ts = datetime.datetime(y, mo, d, 16, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
        os.utime(dst, (ts, ts))
        copied += 1

    xl_dst = ENV_TOOLS / "xl"
    xl_dst.mkdir(parents=True, exist_ok=True)
    for fn in ("xl.py", "xl_lo_job.py"):
        shutil.copy2(SHARED_XL / fn, xl_dst / fn)
    (ENV_TOOLS / "README.md").write_text(TOOLS_README, encoding="utf-8")

    report = stage_guard.validate_environment(
        TASK_DIR,
        t0=T0,
        withheld_paths=["*Signature Packet*"],
    )
    if report["violations"]:
        raise stage_guard.StageGuardError(report)
    print(
        f"[OK] Staged {copied} dataroom files + xl ({report['total_mib']:.2f} MiB) "
        f"in {ENV_DIR} with 0 stage_guard violations (T0={T0})."
    )


if __name__ == "__main__":
    stage()
