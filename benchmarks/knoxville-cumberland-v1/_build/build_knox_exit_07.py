#!/usr/bin/env python3
"""Reproducible staging builder for knox-exit-07-spv-entity-waterfall-and-capital-ledger (T0 = 2025-10-23)."""
from __future__ import annotations

import datetime
import html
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

TASK_DIR = HERE.parent / "knox-exit-07-spv-entity-waterfall-and-capital-ledger"
ENV_DIR = TASK_DIR / "environment"
ENV_DATA = ENV_DIR / "dataroom"
ENV_TEMPLATES = ENV_DIR / "templates"
ENV_TOOLS = ENV_DIR / "tools"
T0 = "2025-10-23"

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402

HAYSTACK_DIRS = [
    "Entity, Operating Agreement and Org Chart",
    "Asset Sale/01. Broker Related",
    "Asset Sale/04. LOI",
    "Asset Sale/05. PSA",
    "Asset Sale/09. Sales Analysis",
    "Asset Sale/11. Consent",
    "Lender/Loan Mod",
    "Lender/Corona",
]

EXACT_SAFE_FILES: list[tuple[str, str, str]] = [
    (
        "Closing/Closing Statement/FP - Knoxville, TN - Closing Statement (2018 08 10) Fully Executed.pdf",
        "Closing/Closing Statement/FP - Knoxville, TN - Closing Statement (2018 08 10) Fully Executed.pdf",
        "2018-08-10",
    ),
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
    "sale analysis (2022 09 01).xlsx",  # strictly block v1 Biloxi PII
    "signature packet",
    "w9",
    "w-9",
    "ein",
    "loss run",
    "census",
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


def _col_letter(c: int) -> str:
    s, n = "", c + 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def _sheet_xml_from_rows(rows_spec: dict[int, list[tuple[int, str, object]]]) -> str:
    sheet_rows_xml = []
    for r_num in sorted(rows_spec):
        cells_xml = []
        for col_idx, kind, val in sorted(rows_spec[r_num], key=lambda x: x[0]):
            ref = f"{_col_letter(col_idx)}{r_num}"
            if kind == "n":
                v_txt = str(int(val)) if isinstance(val, int) or (isinstance(val, float) and val == int(val)) else repr(float(val))
                cells_xml.append(f'<c r="{ref}"><v>{v_txt}</v></c>')
            else:
                esc = html.escape(str(val), quote=False)
                cells_xml.append(f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{esc}</t></is></c>')
        sheet_rows_xml.append(f'<row r="{r_num}">{"".join(cells_xml)}</row>')
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(sheet_rows_xml)}</sheetData>'
        "</worksheet>"
    )


def _build_waterfall_template_xlsx(out_path: Path) -> None:
    """Create zero-spoiler 2-tab Feeder_Waterfall_Template.xlsx (core.xml <= 2025-10-23)."""
    wf_rows: dict[int, list[tuple[int, str, object]]] = {
        1: [(1, "s", "PHVIF II KNOXVILLE, LLC — POSED FUND-LEVEL EUROPEAN COMPOUNDED WATERFALL SCHEDULE")],
        2: [(1, "s", "Waterfall Drivers"), (2, "s", "Value"), (3, "s", "Entry Type")],
        3: [(1, "s", "Annual Preferred Return Hurdle Rate (Decimal)"), (2, "n", 0.08), (3, "s", "Pre-populated driver")],
        4: [(1, "s", "Compounding Year Day-Count Basis"), (2, "n", 365), (3, "s", "Pre-populated driver")],
        5: [(1, "s", "GP Promote Carry Share Above Hurdle (Decimal)"), (2, "n", 0.20), (3, "s", "Pre-populated driver")],
        7: [
            (1, "s", "Period"),
            (2, "s", "Cash Flow Date (Excel Serial)"),
            (3, "s", "Gross Deal Cash Flow ($)"),
            (4, "s", "Elapsed Days"),
            (5, "s", "Beginning Unreturned Capital ($)"),
            (6, "s", "Beginning Unpaid Preferred Return ($)"),
            (7, "s", "Period Preferred Return Accrual ($)"),
            (8, "s", "Distribution to Preferred Return ($)"),
            (9, "s", "Distribution to Return of Capital ($)"),
            (10, "s", "Residual Profit Above Hurdle ($)"),
            (11, "s", "Ending Unreturned Capital ($)"),
            (12, "s", "Ending Unpaid Preferred Return ($)"),
        ],
    }
    for idx in range(1, 27):
        r = 7 + idx
        wf_rows[r] = [(1, "n", idx)] + [(c, "n", 0) for c in range(2, 13)]

    wf_rows[34] = [
        (1, "s", "Totals"),
        (3, "n", 0),
        (8, "n", 0),
        (9, "n", 0),
        (10, "n", 0),
    ]
    wf_rows[36] = [(1, "s", "Total Capital Contributions ($)"), (2, "n", 0), (3, "s", "Live formula")]
    wf_rows[37] = [(1, "s", "Total Gross Distributions ($)"), (2, "n", 0), (3, "s", "Live formula")]
    wf_rows[38] = [(1, "s", "Gross Deal XIRR (Decimal)"), (2, "n", 0), (3, "s", "Live formula")]
    wf_rows[39] = [(1, "s", "Gross Deal Equity Multiple (x)"), (2, "n", 0), (3, "s", "Live formula")]
    wf_rows[40] = [(1, "s", "GP Promote Carry ($)"), (2, "n", 0), (3, "s", "Live formula")]
    wf_rows[41] = [(1, "s", "Total LP-Side Cash Distributions ($)"), (2, "n", 0), (3, "s", "Live formula")]

    fa_rows: dict[int, list[tuple[int, str, object]]] = {
        1: [(1, "s", "PEACHTREE HOTEL VALUE & INCOME FUND GENERAL PARTNERSHIP II, GP — MULTI-FEEDER ALLOCATION")],
        3: [(1, "s", "Note: Populate Columns C (Inputs) and Columns D:G (Live formulas referencing Waterfall summary cells).")],
        5: [
            (1, "s", "Feeder Partnership"),
            (2, "s", "Ownership Share in General Partnership (Decimal)"),
            (3, "s", "Allocated Gross Contributions ($)"),
            (4, "s", "Allocated Gross Distributions Pre-Promote ($)"),
            (5, "s", "Allocated Net Profit Pre-Promote ($)"),
            (6, "s", "Allocated GP Promote Carry ($)"),
        ],
        6: [(1, "s", "Peachtree Hotel Value & Income Fund II, LP"), (2, "n", 0), (3, "n", 0), (4, "n", 0), (5, "n", 0), (6, "n", 0)],
        7: [(1, "s", "Peachtree Hotel Value & Income Fund II RIA, LP"), (2, "n", 0), (3, "n", 0), (4, "n", 0), (5, "n", 0), (6, "n", 0)],
        8: [(1, "s", "PHG V&I Core Investor II, LP"), (2, "n", 0), (3, "n", 0), (4, "n", 0), (5, "n", 0), (6, "n", 0)],
        9: [(1, "s", "Total All Feeders"), (2, "n", 0), (3, "n", 0), (4, "n", 0), (5, "n", 0), (6, "n", 0)],
    }

    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/worksheets/sheet2.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
  <Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>"""

    root_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>"""

    workbook_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets>
    <sheet name="Waterfall" sheetId="1" r:id="rId1"/>
    <sheet name="Feeder_Allocation" sheetId="2" r:id="rId2"/>
  </sheets>
  <calcPr calcId="191029" fullCalcOnLoad="1"/>
</workbook>"""

    wb_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""

    styles_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>
  <fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>
  <borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/></cellXfs>
</styleSheet>"""

    core_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:creator>Fund II Partnership Accounting</dc:creator>
  <dcterms:created xsi:type="dcterms:W3CDTF">2025-10-23T09:00:00Z</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">2025-10-23T09:00:00Z</dcterms:modified>
</cp:coreProperties>"""

    app_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">
  <Application>Microsoft Excel</Application>
</Properties>"""

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for arcname, content in [
            ("[Content_Types].xml", content_types),
            ("_rels/.rels", root_rels),
            ("xl/workbook.xml", workbook_xml),
            ("xl/_rels/workbook.xml.rels", wb_rels),
            ("xl/styles.xml", styles_xml),
            ("xl/worksheets/sheet1.xml", _sheet_xml_from_rows(wf_rows)),
            ("xl/worksheets/sheet2.xml", _sheet_xml_from_rows(fa_rows)),
            ("docProps/core.xml", core_xml),
            ("docProps/app.xml", app_xml),
        ]:
            zi = zipfile.ZipInfo(arcname, date_time=(2025, 10, 23, 9, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(zi, content.encode("utf-8"))


TOOLS_README = """# Working on Excel Workbooks Without Desktop Excel (`xl`)

`xl` edits `.xlsx` and `.xlsm` workbooks directly at the XML level and recalculates formulas via headless LibreOffice:

```bash
xl sheets  FILE
xl get     FILE 'Waterfall!A1:M41' [--json]
xl find    FILE TEXT [--sheet NAME]
xl set     FILE 'Waterfall!A1=123' 'Waterfall!B2==SUM(A1:A9)' [--out OUT.xlsx]
xl recalc  FILE --write [--iterate]
```

Always run `xl recalc FILE --write` after editing formulas so cached `<v>` results are synchronized.
"""


def stage() -> None:
    for d in (ENV_DATA, ENV_TEMPLATES, ENV_TOOLS):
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
                if ext in (".xlsx", ".xlsm", ".docx", ".pptx"):
                    raw = _normalize_ooxml_bytes(raw, "2025-10-02")
                elif ext == ".pdf":
                    if any(mdt > t0_dt for mdt, _ in stage_guard.extract_metadata_dates_from_bytes(raw, ext)):
                        continue
                dst = ENV_DATA / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(raw)
                ts = datetime.datetime(2025, 10, 2, 15, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
                os.utime(dst, (ts, ts))
                copied += 1

    # 2. Stage 2022 Sale Analysis v2 via make_working_copy_knoxville.py + freeze OLAP CUBE* add-in cells (strictly omitting v1 Biloxi!)
    v2_rel = "Asset Sale/00. Archive/Cumberland House Knoxville - Sale Analysis (2022 09 01)v2.xlsx"
    v2_src = UNPACKED_MAIN / v2_rel
    v2_dst = ENV_DATA / v2_rel
    v2_dst.parent.mkdir(parents=True, exist_ok=True)
    lo_env = dict(os.environ, PATH=f"/Applications/LibreOffice.app/Contents/MacOS:{os.environ.get('PATH', '')}")
    with tempfile.TemporaryDirectory(prefix="wc_v2_") as td:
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

    v2_dst.write_bytes(_strip_cube_formulas_ooxml(v2_dst.read_bytes()))
    sys.path.insert(0, str(SHARED_XL))
    import xl as _xl  # type: ignore
    v2_res, _ = _xl.recalculate(v2_dst, iterate=False)
    wb_v2 = _xl.Book(v2_dst)
    wb_v2.store_results(v2_res)
    wb_v2.save(v2_dst)
    v2_dst.write_bytes(_normalize_ooxml_bytes(v2_dst.read_bytes(), "2022-09-01"))
    ts_2022 = datetime.datetime(2022, 9, 1, 15, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
    os.utime(v2_dst, (ts_2022, ts_2022))
    copied += 1

    # 3. Stage 2018 & 2025 Closing files
    for src_rel, dst_rel, doc_date in EXACT_SAFE_FILES:
        src = UNPACKED_MAIN / src_rel
        raw = src.read_bytes()
        if "Closing Statement_251123.pdf" in dst_rel:
            raw = raw.replace(b"20251106", b"20251002").replace(b"2025-11-06", b"2025-10-02")
        dst = ENV_DATA / dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw)
        y, mo, d = (int(x) for x in doc_date.split("-"))
        ts = datetime.datetime(y, mo, d, 15, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
        os.utime(dst, (ts, ts))
        copied += 1

    # 4. Build Feeder_Waterfall_Template.xlsx & stage xl
    tpl_path = ENV_TEMPLATES / "Feeder_Waterfall_Template.xlsx"
    _build_waterfall_template_xlsx(tpl_path)
    ts_t0 = datetime.datetime(2025, 10, 23, 9, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
    os.utime(tpl_path, (ts_t0, ts_t0))

    xl_dst = ENV_TOOLS / "xl"
    xl_dst.mkdir(parents=True, exist_ok=True)
    for fn in ("xl.py", "xl_lo_job.py"):
        shutil.copy2(SHARED_XL / fn, xl_dst / fn)
    (ENV_TOOLS / "README.md").write_text(TOOLS_README, encoding="utf-8")

    report = stage_guard.validate_environment(
        TASK_DIR,
        t0=T0,
        withheld_paths=[
            "*Sale Analysis (2022 09 01).xlsx*",
            "*Signature Packet*",
        ],
    )
    if report["violations"]:
        raise stage_guard.StageGuardError(report)
    print(
        f"[OK] Staged {copied} dataroom files + template + xl ({report['total_mib']:.2f} MiB) "
        f"in {ENV_DIR} with 0 stage_guard violations (T0={T0})."
    )


if __name__ == "__main__":
    stage()
