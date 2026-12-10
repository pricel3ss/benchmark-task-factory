#!/usr/bin/env python3
"""Reproducible environment builder for knox-legal-01-dscr-covenant-surveillance-cure-2023.

Stages the full <= T0 (2023-09-15) non-PII haystack across Lender/{Loan Documents, Corona, Loan Mod},
Management Agreement, PPP Promissory Note, and 2021-2023 YTD Aug operating P&Ls. Strips ALL columns >= J
(J..Z, including Sep-Dec 2023, FY Total, and Col O %REV), prunes <mergeCells>/<cols>, rewrites B1/B2 YTD
headers, and rebuilds xl/sharedStrings.xml keeping ONLY strings referenced by A..I so zero post-T0 data leaks.
"""
from __future__ import annotations

import datetime
import io
import json
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
UNPACKED_ROOT = (
    REPO_ROOT
    / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/KNOXVILLE, TN - CUMBERLAND HOUSE"
)
TASK_DIR = HERE.parent / "knox-legal-01-dscr-covenant-surveillance-cure-2023"
ENV_DIR = TASK_DIR / "environment"
DATAROOM_DIR = ENV_DIR / "dataroom"

T0_STR = "2023-09-15"
T0_ISO_TS = "2023-09-10T18:00:00Z"
T0_EPOCH = datetime.datetime(2023, 9, 10, 18, 0, 0, tzinfo=datetime.timezone.utc).timestamp()

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402


def col_to_idx(col_str: str) -> int:
    n = 0
    for ch in col_str:
        n = n * 26 + (ord(ch) - 64)
    return n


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


def build_2023_ytd_aug_xlsx(src_2023: Path, dst_ytd: Path, iso_ts: str) -> None:
    """Strip ALL columns >= J (col_idx >= 10, including Sep-Dec, FY Total, and Col O %REV),
    prune <mergeCells>/<cols> to max col I, update B1/B2 headers to YTD Jan-Aug 2023, and
    rebuild xl/sharedStrings.xml keeping ONLY strings referenced by surviving A..I cells.
    """
    max_col_idx = 9  # Column I = August 2023
    ns_main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    ns = f"{{{ns_main}}}"
    ET.register_namespace("", ns_main)
    ET.register_namespace("r", "http://schemas.openxmlformats.org/officeDocument/2006/relationships")

    dt = datetime.datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    zdt = (dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second)

    with zipfile.ZipFile(src_2023, "r") as zin:
        old_ss: list[ET.Element] = []
        if "xl/sharedStrings.xml" in zin.namelist():
            ss_root = ET.fromstring(zin.read("xl/sharedStrings.xml"))
            old_ss = list(ss_root.findall(f"{ns}si"))

        # First pass: clean worksheets, rewrite B1/B2, collect referenced shared string indices -> remap cleanly
        new_ss_items: list[ET.Element] = []
        old_to_new_ss: dict[int, int] = {}

        def get_new_ss_idx(old_idx: int, override_text: str | None = None) -> int:
            if override_text is not None:
                si = ET.Element(f"{ns}si")
                t = ET.SubElement(si, f"{ns}t")
                t.text = override_text
                new_idx = len(new_ss_items)
                new_ss_items.append(si)
                return new_idx
            if old_idx not in old_to_new_ss:
                old_to_new_ss[old_idx] = len(new_ss_items)
                new_ss_items.append(old_ss[old_idx])
            return old_to_new_ss[old_idx]

        sheet_bytes_map: dict[str, bytes] = {}
        for item in zin.infolist():
            if item.filename.startswith("xl/worksheets/sheet") and item.filename.endswith(".xml"):
                root = ET.fromstring(zin.read(item.filename))

                # Prune/clamp <cols>
                cols_el = root.find(f"{ns}cols")
                if cols_el is not None:
                    for col_el in list(cols_el):
                        cmin = int(col_el.attrib.get("min", "1"))
                        cmax = int(col_el.attrib.get("max", "1"))
                        if cmin > max_col_idx:
                            cols_el.remove(col_el)
                        elif cmax > max_col_idx:
                            col_el.attrib["max"] = str(max_col_idx)

                # Strip cells with col > I, rewrite B1/B2, remap sharedStrings
                for row_el in root.findall(f".//{ns}row"):
                    for c_el in list(row_el):
                        ref = c_el.attrib.get("r", "")
                        m_col = re.match(r"^([A-Z]+)(\d+)$", ref)
                        if not m_col:
                            continue
                        c_idx = col_to_idx(m_col.group(1))
                        if c_idx > max_col_idx:
                            row_el.remove(c_el)
                            continue
                        if c_el.attrib.get("t") == "s":
                            v_el = c_el.find(f"{ns}v")
                            if v_el is not None and v_el.text is not None:
                                old_i = int(v_el.text)
                                if ref == "B1":
                                    v_el.text = str(get_new_ss_idx(old_i, "YTD - All Department Detail"))
                                elif ref == "B2":
                                    v_el.text = str(get_new_ss_idx(old_i, "YTD - January-August, 2023 - Actuals"))
                                else:
                                    v_el.text = str(get_new_ss_idx(old_i))
                    row_el.attrib.pop("spans", None)

                # Clamp <dimension>
                dim_el = root.find(f"{ns}dimension")
                if dim_el is not None and "ref" in dim_el.attrib:
                    dim_el.attrib["ref"] = re.sub(
                        r":([A-Z]+)(\d+)$",
                        lambda m: f":I{m.group(2)}" if col_to_idx(m.group(1)) > max_col_idx else m.group(0),
                        dim_el.attrib["ref"],
                    )

                # Prune/clamp <mergeCells>
                mc_parent = root.find(f"{ns}mergeCells")
                if mc_parent is not None:
                    for mc in list(mc_parent):
                        mref = mc.attrib.get("ref", "")
                        mm = re.match(r"^([A-Z]+)(\d+):([A-Z]+)(\d+)$", mref)
                        if not mm:
                            continue
                        c1, r1, c2, r2 = col_to_idx(mm.group(1)), mm.group(2), col_to_idx(mm.group(3)), mm.group(4)
                        if c1 > max_col_idx:
                            mc_parent.remove(mc)
                        elif c2 > max_col_idx:
                            if c1 == max_col_idx and r1 == r2:
                                mc_parent.remove(mc)
                            else:
                                mc.attrib["ref"] = f"{mm.group(1)}{r1}:I{r2}"
                    mc_parent.attrib["count"] = str(len(list(mc_parent)))
                    if len(list(mc_parent)) == 0:
                        root.remove(mc_parent)

                sheet_bytes_map[item.filename] = ET.tostring(root, encoding="utf-8", xml_declaration=True)

        new_ss_root = ET.Element(f"{ns}sst", {"count": str(len(new_ss_items)), "uniqueCount": str(len(new_ss_items))})
        for si in new_ss_items:
            new_ss_root.append(si)
        new_ss_bytes = ET.tostring(new_ss_root, encoding="utf-8", xml_declaration=True)

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == "xl/calcChain.xml":
                    continue
                if item.filename in sheet_bytes_map:
                    data = sheet_bytes_map[item.filename]
                elif item.filename == "xl/sharedStrings.xml":
                    data = new_ss_bytes
                elif item.filename == "[Content_Types].xml":
                    txt = zin.read(item.filename).decode("utf-8")
                    txt = re.sub(r'<Override[^>]*calcChain\.xml"[^>]*/>', "", txt)
                    data = txt.encode("utf-8")
                elif item.filename == "xl/_rels/workbook.xml.rels":
                    txt = zin.read(item.filename).decode("utf-8")
                    txt = re.sub(r'<Relationship[^>]*calcChain\.xml"[^>]*/>', "", txt)
                    data = txt.encode("utf-8")
                elif item.filename == "docProps/core.xml":
                    txt = zin.read(item.filename).decode("utf-8", errors="ignore")
                    txt = re.sub(r"(<dcterms:created[^>]*>)[^<]+(</dcterms:created>)", rf"\g<1>{iso_ts}\g<2>", txt)
                    txt = re.sub(r"(<dcterms:modified[^>]*>)[^<]+(</dcterms:modified>)", rf"\g<1>{iso_ts}\g<2>", txt)
                    data = txt.encode("utf-8")
                else:
                    data = zin.read(item.filename)

                ni = zipfile.ZipInfo(item.filename)
                ni.date_time = zdt
                ni.compress_type = zipfile.ZIP_DEFLATED
                ni.external_attr = item.external_attr
                zout.writestr(ni, data)

    dst_ytd.parent.mkdir(parents=True, exist_ok=True)
    dst_ytd.write_bytes(buf.getvalue())
    os.utime(dst_ytd, (dt.timestamp(), dt.timestamp()))


def main() -> None:
    if DATAROOM_DIR.exists():
        shutil.rmtree(DATAROOM_DIR)
    DATAROOM_DIR.mkdir(parents=True, exist_ok=True)

    blk = json.loads((HERE / "knoxville_pii_blocklist.json").read_text(encoding="utf-8"))
    blocked_set = {entry["path"] for entry in blk["exact_blocked_archive_paths"]}

    # Stage full <= 2023-09-15 non-PII haystack across Lender/{Loan Documents, Corona, Loan Mod}, Management Agreement, PPP Note
    haystack_dirs = [
        ("Lender/Loan Documents", "2018-08-10T18:00:00Z"),
        ("Lender/Corona", "2020-11-06T18:00:00Z"),
        ("Lender/Loan Mod", "2023-07-28T18:00:00Z"),
        ("Management Agreement", "2018-08-10T18:00:00Z"),
        ("PPP Promissory Note", "2020-04-27T18:00:00Z"),
    ]
    staged_list: list[tuple[str, str, str]] = []
    for folder_rel, default_ts in haystack_dirs:
        folder = UNPACKED_ROOT / folder_rel
        for p in sorted(folder.rglob("*")):
            if not p.is_file():
                continue
            rel = str(p.relative_to(UNPACKED_ROOT))
            if rel in blocked_set or p.name.startswith("."):
                continue
            if "State of TN Grant Application" in p.name:
                # Exclude raw application form out of abundance of caution for FEIN; keep official Grant Approval letter
                continue
            staged_list.append((rel, rel, default_ts))

    # Add historical 2021 & 2022 P&Ls
    staged_list.extend([
        (
            "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials/Cumberland House Knoxville 2021.xlsx",
            "Financials/Cumberland House Knoxville 2021.xlsx",
            "2022-02-15T18:00:00Z",
        ),
        (
            "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials/Cumberland House Knoxville 2022.xlsx",
            "Financials/Cumberland House Knoxville 2022.xlsx",
            "2023-02-15T18:00:00Z",
        ),
    ])

    for src_rel, dst_rel, ts_iso in staged_list:
        src = UNPACKED_ROOT / src_rel
        dst = DATAROOM_DIR / dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        clamp_ooxml_timestamps(dst, ts_iso)
        clamp_pdf_timestamps(dst, ts_iso)
        ep = datetime.datetime.fromisoformat(ts_iso.replace("Z", "+00:00")).timestamp()
        os.utime(dst, (ep, ep))

    src_2023 = (
        UNPACKED_ROOT
        / "Asset Sale/02. Due Diligence/01. Cumberland House Knoxville Initial DD/01. Financials/Cumberland House Knoxville 2023.xlsx"
    )
    dst_2023_ytd = DATAROOM_DIR / "Financials/Cumberland House Knoxville 2023_YTD_Aug.xlsx"
    build_2023_ytd_aug_xlsx(src_2023, dst_2023_ytd, T0_ISO_TS)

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
        "--withheld", "Cumberland House Knoxville 2023.xlsx",
    ])
    if rc != 0:
        raise SystemExit(rc)


if __name__ == "__main__":
    main()
