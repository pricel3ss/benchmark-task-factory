#!/usr/bin/env python3
"""Runtime-computing reference oracle for knox-acq-04-mep-pca-zoning-capex-reconciliation.

Derives 100% of outputs dynamically from /workspace/dataroom/ files with zero hardcoded
answer literals.
"""
from __future__ import annotations

import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
import zlib
from pathlib import Path

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
DATAROOM = WORKSPACE / "dataroom"
OUT_PATH = WORKSPACE / "output/engineering_capex_reconciliation.json"

WORD_INTS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "twelve": 12,
    "fourteen": 14,
    "sixteen": 16,
    "fifty": 50,
}


def extract_pdf_pages(pdf_path: Path) -> list[str]:
    """Extract per-page text from vector PDFs across Linux container and macOS environments."""
    if not pdf_path.is_file():
        raise FileNotFoundError(f"Missing required PDF: {pdf_path}")

    try:
        import fitz  # type: ignore

        doc = fitz.open(str(pdf_path))
        pages = [p.get_text("text") for p in doc]
        if sum(len(x.strip()) for x in pages) > 80:
            return pages
    except Exception:
        pass

    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(str(pdf_path))
        pages = [(p.extract_text() or "") for p in reader.pages]
        if sum(len(x.strip()) for x in pages) > 80:
            return pages
    except Exception:
        pass

    if shutil.which("pdftotext"):
        try:
            proc = subprocess.run(
                ["pdftotext", "-layout", str(pdf_path), "-"],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if proc.returncode == 0 and len(proc.stdout.strip()) > 80:
                return proc.stdout.split("\f")
        except Exception:
            pass

    if sys.platform == "darwin":
        try:
            objc = ctypes.cdll.LoadLibrary("/usr/lib/libobjc.A.dylib")
            ctypes.cdll.LoadLibrary("/System/Library/Frameworks/Foundation.framework/Foundation")
            ctypes.cdll.LoadLibrary("/System/Library/Frameworks/PDFKit.framework/PDFKit")
            objc.objc_getClass.restype = ctypes.c_void_p
            objc.objc_getClass.argtypes = [ctypes.c_char_p]
            objc.sel_registerName.restype = ctypes.c_void_p
            objc.sel_registerName.argtypes = [ctypes.c_char_p]
            msg0 = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
            msg1 = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(
                ("objc_msgSend", objc)
            )
            msg_idx = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong)(
                ("objc_msgSend", objc)
            )
            msg_cnt = ctypes.CFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
            msg_utf8 = ctypes.CFUNCTYPE(ctypes.c_char_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
            ns_path = msg1(
                objc.objc_getClass(b"NSString"),
                objc.sel_registerName(b"stringWithUTF8String:"),
                str(pdf_path.resolve()).encode("utf-8"),
            )
            ns_url = msg1(objc.objc_getClass(b"NSURL"), objc.sel_registerName(b"fileURLWithPath:"), ns_path)
            doc = msg1(
                msg0(objc.objc_getClass(b"PDFDocument"), objc.sel_registerName(b"alloc")),
                objc.sel_registerName(b"initWithURL:"),
                ns_url,
            )
            if doc:
                n = int(msg_cnt(doc, objc.sel_registerName(b"pageCount")))
                pages = []
                for i in range(n):
                    pg = msg_idx(doc, objc.sel_registerName(b"pageAtIndex:"), i)
                    s = msg0(pg, objc.sel_registerName(b"string"))
                    raw = msg_utf8(s, objc.sel_registerName(b"UTF8String")) if s else None
                    pages.append(raw.decode("utf-8", "ignore") if raw else "")
                if sum(len(x.strip()) for x in pages) > 80:
                    return pages
        except Exception:
            pass

    raw_bytes = pdf_path.read_bytes()
    chunks: list[str] = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw_bytes, re.S):
        blob = m.group(1)
        dec = blob
        for wb in (15, -15):
            try:
                dec = zlib.decompress(blob, wb)
                break
            except Exception:
                pass
        parts = [
            sm.group(1).replace(rb"\(", b"(").replace(rb"\)", b")").replace(rb"\\", b"\\").decode("latin-1", "ignore")
            for sm in re.finditer(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)", dec)
        ]
        if parts:
            chunks.append(" ".join(parts))
    return ["\n".join(chunks)]


def col_to_idx(col_str: str) -> int:
    idx = 0
    for ch in col_str:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def read_xlsx_sheets(xlsx_path: Path) -> dict[str, dict[tuple[int, int], object]]:
    if not xlsx_path.is_file():
        raise FileNotFoundError(f"Missing XLSX: {xlsx_path}")
    ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    with zipfile.ZipFile(xlsx_path, "r") as zf:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            sroot = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sroot.findall(f"{ns}si"):
                shared.append("".join(t.text or "" for t in si.iter(f"{ns}t")))
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rid_map = {r.attrib["Id"]: r.attrib["Target"].lstrip("/") for r in rels}
        out: dict[str, dict[tuple[int, int], object]] = {}
        for sh in wb.findall(f".//{ns}sheet"):
            name = sh.attrib["name"]
            target = rid_map[sh.attrib[f"{rel_ns}id"]]
            if not target.startswith("xl/"):
                target = f"xl/{target}"
            sxml = ET.fromstring(zf.read(target))
            cells: dict[tuple[int, int], object] = {}
            for c in sxml.findall(f".//{ns}c"):
                ref = c.attrib.get("r", "")
                m = re.match(r"^([A-Z]+)(\d+)$", ref)
                if not m:
                    continue
                ci = col_to_idx(m.group(1))
                ri = int(m.group(2)) - 1
                ctype = c.attrib.get("t", "")
                vel = c.find(f"{ns}v")
                iel = c.find(f"{ns}is")
                val: object = None
                if ctype == "s" and vel is not None and vel.text is not None:
                    val = shared[int(vel.text)]
                elif ctype == "inlineStr" and iel is not None:
                    val = "".join(t.text or "" for t in iel.iter(f"{ns}t"))
                elif vel is not None and vel.text is not None:
                    try:
                        val = float(vel.text)
                    except ValueError:
                        val = vel.text
                if val is not None:
                    cells[(ci, ri)] = val
            out[name] = cells
        return out


def parse_money(s: str) -> float:
    return float(s.replace(",", "").replace("$", "").strip())


def main() -> None:
    # -------------------------------------------------------------------------
    # 1. Parse ABB Mechanical Assessment Report (2018-06-22)
    # -------------------------------------------------------------------------
    abb_rel = "Due Diligence/Third Parties/ABB/FP - Knoxville, TN - ABB - Mechanical Assessment Report (2018 06 22).pdf"
    abb_pages = extract_pdf_pages(DATAROOM / abb_rel)
    abb_full = "\n".join(abb_pages)

    # Operating guestroom count & story count from ABB Executive Summary
    m_abb_stories = re.search(r"hotel\s+is\s+([a-z]+)\s+stories\s+tall\s+and\s+is\s+comprised\s+of\s+(\d+)\s+guestrooms", abb_full, re.I)
    if not m_abb_stories:
        raise RuntimeError("Failed to parse story/guestroom counts from ABB report")
    abb_stories = WORD_INTS[m_abb_stories.group(1).lower()]
    hotel_keys = int(m_abb_stories.group(2))

    # Parse ABB body bullet recommendations with inline ($X,XXX) costs + Exhibit C SS1..SSN split system costs
    # Body bullets (pages 4-9):
    body_recs: list[tuple[str, float]] = []
    for pg in abb_pages[:10]:
        for m_rec in re.finditer(r"[•]\s*((?:(?!\(\$[\d,])[^•])+?)\s*\(\$([\d,]+)\s*(/\s*room)?\)", pg):
            desc = " ".join(m_rec.group(1).split())
            amt = parse_money(m_rec.group(2))
            per_room = bool(m_rec.group(3))
            if per_room:
                ptac_per_room_usd = amt
            else:
                body_recs.append((desc, amt))

    abb_guestroom_ptac_allowance_usd = round(ptac_per_room_usd * hotel_keys, 2)

    # Parse Exhibit C: Split System Estimates (SS1..SSN)
    exhibit_c_page = next(pg for pg in abb_pages if "Exhibit C: Split System Estimates" in pg)
    split_estimates = [
        (m.group(1), parse_money(m.group(2)))
        for m in re.finditer(r"\b(SS\d+)\s+\$([\d,]+)", exhibit_c_page)
    ]
    if not split_estimates:
        raise RuntimeError("Failed to parse Exhibit C split system estimates from ABB report")
    abb_split_unit_count = len(split_estimates)
    abb_split_replacement_budget_usd = round(sum(v for _, v in split_estimates), 2)

    # Separate base recommendations vs Alternate DHW option vs ST2/WH1/WH2 multi-year tank replacement
    alt_dhw_usd = 0.0
    multi_yr_guest_tank_usd = 0.0
    base_non_split_sum = 0.0
    abb_rtu1_budget_usd = 0.0
    abb_min_fixed_item_usd = float("inf")

    for desc, amt in body_recs:
        low = desc.lower()
        if low.startswith("alternate"):
            alt_dhw_usd = amt
        else:
            base_non_split_sum += amt
            if amt < abb_min_fixed_item_usd:
                abb_min_fixed_item_usd = amt
            if "st2" in low and "wh1" in low:
                multi_yr_guest_tank_usd = amt
            if "rtu1" in low:
                abb_rtu1_budget_usd = amt

    abb_base_mep_total_usd = round(base_non_split_sum + abb_split_replacement_budget_usd, 2)
    abb_alternate_dhw_option_mep_total_usd = round(
        abb_base_mep_total_usd - multi_yr_guest_tank_usd + alt_dhw_usd, 2
    )

    # Parse ABB Split Systems tonnage across AHU1..AHU16 in Split Systems section (pages 7-8)
    split_section = "\n".join(pg for pg in abb_pages if "AHU1" in pg or "AHU11" in pg)
    # Match each AHU<k> block prior to Exhibit A
    split_narr_pages = "\n".join(pg for pg in abb_pages if ("AHU1" in pg or "AHU11" in pg) and "Exhibit A" not in pg)
    ahu_tons: dict[int, float] = {}
    for m_ahu in re.finditer(r"\bAHU(\d+)\b[\s\S]{0,140}?(\d+(?:\.\d+)?)-ton", split_narr_pages):
        idx = int(m_ahu.group(1))
        if idx not in ahu_tons:
            ahu_tons[idx] = float(m_ahu.group(2))
    if len(ahu_tons) != abb_split_unit_count:
        raise RuntimeError(f"Parsed {len(ahu_tons)} AHU tonnages vs {abb_split_unit_count} SS units")
    abb_split_total_tons = round(sum(ahu_tons.values()), 2)

    # Parse ABB Out-of-Service equipment narrative tag, duplicate table tag, and BTUH input
    dhw_narr_page = next(pg for pg in abb_pages if "Domestic Hot Water" in pg and "out of service" in pg.lower())
    m_oos_narr = re.search(
        r"(\d[\d,]*)\s*BTU\s+input[^.]*?\((WH\d+)\)\.\s*This\s+water\s+heater[\s\S]{0,160}?out\s+of\s+service",
        dhw_narr_page,
        re.I,
    )
    if not m_oos_narr:
        raise RuntimeError("Failed to parse out-of-service water heater from ABB DHW narrative")
    abb_out_of_service_btu_input = int(m_oos_narr.group(1).replace(",", ""))
    abb_out_of_service_narrative_tag = m_oos_narr.group(2).upper()

    dhw_tbl_page = next(pg for pg in abb_pages if "Out of" in pg and str(abb_out_of_service_btu_input)[:3] in pg)
    m_oos_tbl = re.search(
        r"\b(WH\d+)\s+Kitchen\s+State[\s\S]{0,120}?" + re.escape(f"{abb_out_of_service_btu_input:,}") + r"\s*BTU[\s\S]{0,140}?Out\s+of\s+Service",
        dhw_tbl_page,
        re.I,
    )
    if not m_oos_tbl:
        raise RuntimeError("Failed to parse duplicate table tag for out-of-service Kitchen water heater")
    abb_out_of_service_table_tag = m_oos_tbl.group(1).upper()

    # Parse ABB fire pump propulsion
    m_abb_fp = re.search(r"hotel\s+has\s+a\s+(diesel|electric)\s+powered\s+fire\s+pump", abb_full, re.I)
    if not m_abb_fp:
        raise RuntimeError("Failed to parse ABB fire pump driver type")
    abb_fire_pump_driver_type = m_abb_fp.group(1).lower()

    # -------------------------------------------------------------------------
    # 2. Parse Knoxville Deferred Maintenance.xlsx & Debt Memo Conversion Budget
    # -------------------------------------------------------------------------
    dm_rel = "Due Diligence/Third Parties/ABB/Knoxville Deferred Maintenance.xlsx"
    dm_sheets = read_xlsx_sheets(DATAROOM / dm_rel)

    # Identify Knoxville summary tab vs wrong-property decoy tabs by inspecting headers
    dm_subject_total = 0.0
    dm_subject_items: list[float] = []
    decoy_candidates: list[tuple[float, int, int, str]] = []

    for sname, cells in dm_sheets.items():
        header_blob = " ".join(str(v) for (c, r), v in cells.items() if r <= 5)
        if "knoxville" in header_blob.lower():
            # Sum or read Total Project Cost row on Summary tab
            for (c, r), v in cells.items():
                if c == 1 and isinstance(v, str) and "total project cost" in v.lower():
                    dm_subject_total = round(float(cells[(2, r)]), 2)
                elif c == 2 and r >= 7 and isinstance(v, (int, float)):
                    lbl = str(cells.get((1, r), "")).lower()
                    if "total" not in lbl:
                        dm_subject_items.append(float(v))
        else:
            # Non-Knoxville decoy tab: check if it has Keys, SF, and Total Project Cost
            keys_val = 0
            sf_val = 0
            tot_val = 0.0
            for (c, r), v in cells.items():
                if isinstance(v, str):
                    vl = v.strip().lower()
                    if vl == "keys" and isinstance(cells.get((c + 1, r)), (int, float)):
                        keys_val = int(round(float(cells[(c + 1, r)])))
                    elif vl == "sf" and isinstance(cells.get((c + 1, r)), (int, float)):
                        sf_val = int(round(float(cells[(c + 1, r)])))
                    elif vl == "total project cost" and isinstance(cells.get((c + 1, r)), (int, float)):
                        tot_val = round(float(cells[(c + 1, r)]), 2)
            if tot_val > 0:
                decoy_candidates.append((tot_val, keys_val, sf_val, sname))

    if dm_subject_total <= 0 or not decoy_candidates:
        raise RuntimeError("Failed to classify Knoxville summary vs decoy tabs in Deferred Maintenance workbook")

    decoy_candidates.sort(reverse=True)
    largest_decoy_total, largest_decoy_keys, largest_decoy_sf, _ = decoy_candidates[0]
    dm_workbook_vs_abb_base_delta_usd = round(dm_subject_total - abb_base_mep_total_usd, 2)

    # Identify omitted ABB fixed-dollar item (MAU1 damper repair $500 not represented in Summary tab's 7 rows)
    dm_workbook_omitted_abb_line_item_usd = round(abb_min_fixed_item_usd, 2)

    # Parse Debt Memo Conversion Budget Deferred Maintenance placeholder
    conv_rel = "Debt Memo/Four Points - Knoxville, TN Conversion Budget.pdf"
    conv_txt = "\n".join(extract_pdf_pages(DATAROOM / conv_rel))
    m_conv_dm = re.search(r"Deferred\s+Maintenance\s+\$?\s*([\d,]+)", conv_txt, re.I)
    if not m_conv_dm:
        raise RuntimeError("Failed to parse Deferred Maintenance placeholder from Debt Memo Conversion Budget")
    debt_memo_dm_placeholder_usd = round(parse_money(m_conv_dm.group(1)), 2)
    debt_memo_vs_dm_summary_overstatement_usd = round(debt_memo_dm_placeholder_usd - dm_subject_total, 2)

    # -------------------------------------------------------------------------
    # 3. Parse Final Terracon PCA (2018-07-31)
    # -------------------------------------------------------------------------
    pca_rel = "Due Diligence/Third Parties/Terracon/FP - Knoxville, TN - Terracon - PCA (2018 07 31) FINAL.pdf"
    pca_pages = extract_pdf_pages(DATAROOM / pca_rel)
    pca_full = "\n".join(pca_pages)

    m_pca_parking = re.search(r"Total\s+Parking\s+Spaces\s+(\d+)", pca_full, re.I)
    pca_reported_parking_spaces = int(m_pca_parking.group(1))

    m_pca_gsf = re.search(r"Building\(s\)\s+Area\s*\(SF\)\s*([\d,]+)", pca_full, re.I)
    pca_reported_gross_sf = int(m_pca_gsf.group(1).replace(",", ""))

    m_pca_fp = re.search(r"fire\s+sprinkler\s+system\s+utilizes\s+an\s+(electric|diesel)\s+fire\s+pump", pca_full, re.I)
    pca_reported_fire_pump_driver_type = m_pca_fp.group(1).lower()

    m_pca_imm = re.search(r"Total\s+Immediate\s+Repair\s+Cost\s+\$([\d,]+)", pca_full, re.I)
    pca_immediate_repairs_total_usd = round(parse_money(m_pca_imm.group(1)), 2)

    m_pca_term = re.search(r"Evaluation\s+Term\s+(\d+)", pca_full, re.I)
    pca_reserve_term_years = int(m_pca_term.group(1))

    m_pca_uninf = re.search(r"Total\s+Replacement\s+Reserve\s+Cost\s+\$([\d,]+)", pca_full, re.I)
    pca_uninflated_reserve_total_usd = round(parse_money(m_pca_uninf.group(1)), 2)

    m_pca_inf = re.search(r"Total\s+Inflated\s+Replacement\s+Reserve\s+Cost\s+\$([\d,]+)", pca_full, re.I)
    pca_inflated_reserve_total_usd = round(parse_money(m_pca_inf.group(1)), 2)

    m_pca_ptac = re.search(r"Allowance\s+to\s+replace\s+PTAC\s+units\.\s+\d+\s+(\d+)\s+Allow", pca_full, re.I)
    pca_ptac_reserve_unit_count = int(m_pca_ptac.group(1))

    m_pca_split_row = re.search(
        r"Allowance\s+to\s+replace\s+split-system\s+equipment\.\s+\d+\s+(\d+(?:\.\d+)?)\s+TON\s+\$[\d,]+\s+\$([\d,]+)",
        pca_full,
        re.I,
    )
    pca_reported_split_total_tons = float(m_pca_split_row.group(1))
    pca_split_reserve_budget_usd = round(parse_money(m_pca_split_row.group(2)), 2)

    m_pca_split_cnt = re.search(r"(\d+)\s+split\s+systems\s+ranging\s+in\s+capacity[\s\S]{0,80}?total\s+of\s+approximately\s+\d+\s+tons", pca_full, re.I)
    pca_reported_split_unit_count = int(m_pca_split_cnt.group(1))

    m_pca_stories = re.search(r"consists\s+of\s+a\s+([a-z]+)-story\s+hotel\s+building", pca_full, re.I)
    pca_reported_story_count = WORD_INTS[m_pca_stories.group(1).lower()]

    split_system_tonnage_understatement_tons = round(abb_split_total_tons - pca_reported_split_total_tons, 2)
    split_system_budget_understatement_usd = round(abb_split_replacement_budget_usd - pca_split_reserve_budget_usd, 2)

    # -------------------------------------------------------------------------
    # 4. Parse Insurance COPE Schedule & Final Partner Zoning Report (2018-08-07)
    # -------------------------------------------------------------------------
    ins_rel = "Due Diligence/Insurance/PHG/FP - Knoxville TN - Estimated Rates & Pricing (2018 05 30).xlsx"
    ins_sheets = read_xlsx_sheets(DATAROOM / ins_rel)
    nlf_sheet = next(cells for name, cells in ins_sheets.items() if "new location" in name.lower())

    cope_stories = 0
    insured_cope_square_feet = 0
    for (c, r), v in nlf_sheet.items():
        if isinstance(v, str) and "knoxville cumberland house" in v.lower():
            cope_stories = int(round(float(nlf_sheet[(14, r)])))
            insured_cope_square_feet = int(round(float(nlf_sheet[(16, r)])))
            break
    if insured_cope_square_feet <= 0 or cope_stories != abb_stories:
        raise RuntimeError("Failed to verify 7-story / square-footage match on Insurance New Location Form")

    zoning_rel = "Due Diligence/Third Parties/Partner/FP - Knoxville, TN - Partner - Zoning Report (2018 08 07)FINAL.pdf"
    zoning_pages = extract_pdf_pages(DATAROOM / zoning_rel)
    zoning_head = "\n".join(zoning_pages[:12])

    m_zcode = re.search(r"Zoning\s+Designation\s+([A-Z]+-\d+)", zoning_head)
    zoning_district_code = m_zcode.group(1).strip()

    m_co_rooms = re.search(r"Certificate\s+of\s+Occupancy\s+issued\s+\d+/\d+/\d+,\s*(\d+)\s+room\s+hotel", zoning_head, re.I)
    co_approved_room_count = int(m_co_rooms.group(1))

    m_park_tot = re.search(r"6\.1\s+Number\s+of\s+Parking\s+Spaces[\s\S]{0,180}?Total\s+(\d+)", zoning_head, re.I)
    partner_surveyed_total_parking_spaces = int(m_park_tot.group(1))

    m_ff = re.search(r"First\s+Floor[\s\S]{0,60}?(\d+)\s+and\s+(\d+)\s+handicapped", zoning_head, re.I)
    partner_first_floor_parking_spaces = int(m_ff.group(1)) + int(m_ff.group(2))

    m_ug = re.search(r"Underground\s+Parking\s+Garage\s+Spaces\s+(\d+)\s+and\s+(\d+)\s+handicapped", zoning_head, re.I)
    partner_underground_parking_spaces = int(m_ug.group(1)) + int(m_ug.group(2))

    if partner_first_floor_parking_spaces + partner_underground_parking_spaces != partner_surveyed_total_parking_spaces:
        raise RuntimeError("First-floor + underground parking spaces do not sum to Partner total")

    m_req_p = re.search(r"Total\s+Minimum\s+Required\s+Parking\s*=\s*(\d+)\s*spaces", zoning_head, re.I)
    kzo_minimum_required_parking_spaces = int(m_req_p.group(1))

    m_def_p = re.search(r"Deficient\s+Parking\s*=\s*(\d+)\s*spaces", zoning_head, re.I)
    legal_nonconforming_parking_deficit_spaces = int(m_def_p.group(1))
    if kzo_minimum_required_parking_spaces - partner_surveyed_total_parking_spaces != legal_nonconforming_parking_deficit_spaces:
        raise RuntimeError("Parking deficit arithmetic mismatch in Partner Zoning Report")

    m_cliff = re.search(r"more\s+than\s+[a-z]+\s*\((\d+(?:\.\d+)?)\)\s*percent\s+of\s+its\s+value", zoning_head, re.I)
    casualty_reconstruction_forfeiture_cliff_pct = float(m_cliff.group(1))

    m_rep_yr = re.search(r"completed\s+within\s+[a-z]+\s*\((\d+)\)\s*year\s+of\s+the\s+date\s+of\s+such\s+damage", zoning_head, re.I)
    casualty_repair_completion_deadline_years = int(m_rep_yr.group(1))

    # -------------------------------------------------------------------------
    # 5. Structured Contradiction & Decoy Flags (<= 8 cap)
    # -------------------------------------------------------------------------
    fp_encode = {"diesel": 1, "electric": 0}
    flags = [
        {
            "source_files": [dm_rel],
            "category": "wrong_property_decoy_tab",
            "primary_value": dm_subject_total,
            "conflicting_value": largest_decoy_total,
            "summary": f"Knoxville Deferred Maintenance.xlsx embeds a non-Knoxville development budget tab (${largest_decoy_total:,.2f}, {largest_decoy_keys} keys, {largest_decoy_sf:,} SF) alongside the ${dm_subject_total:,.2f} Knoxville Summary tab.",
        },
        {
            "source_files": [abb_rel, pca_rel],
            "category": "split_system_tonnage_contradiction",
            "primary_value": abb_split_total_tons,
            "conflicting_value": pca_reported_split_total_tons,
            "summary": f"ABB inventoried {abb_split_unit_count} public-area split systems totaling {abb_split_total_tons:.1f} tons (${abb_split_replacement_budget_usd:,.2f}), whereas Terracon PCA reported only {pca_reported_split_unit_count} units / {pca_reported_split_total_tons:.1f} tons (${pca_split_reserve_budget_usd:,.2f}).",
        },
        {
            "source_files": [abb_rel, pca_rel],
            "category": "equipment_status_contradiction",
            "primary_value": abb_rtu1_budget_usd,
            "conflicting_value": pca_immediate_repairs_total_usd,
            "summary": f"Terracon PCA flags RTU1 as inoperable (${pca_immediate_repairs_total_usd:,.2f} Immediate Repair), whereas ABB inspected RTU1 in Fair operating condition (${abb_rtu1_budget_usd:,.2f} 3-5 yr replacement) and found Kitchen water heater {abb_out_of_service_narrative_tag} (table-tagged {abb_out_of_service_table_tag}) Out of Service.",
        },
        {
            "source_files": [abb_rel, pca_rel],
            "category": "fire_pump_driver_contradiction",
            "primary_value": fp_encode[abb_fire_pump_driver_type],
            "conflicting_value": fp_encode[pca_reported_fire_pump_driver_type],
            "summary": f"ABB inspected a {abb_fire_pump_driver_type}-powered Patterson fire pump, contradicting Terracon PCA's statement that the sprinkler system uses an {pca_reported_fire_pump_driver_type} fire pump.",
        },
        {
            "source_files": [ins_rel, pca_rel],
            "category": "building_scale_contradiction",
            "primary_value": insured_cope_square_feet,
            "conflicting_value": pca_reported_gross_sf,
            "summary": f"Insurance COPE, ABB, and the 2005 Certificate of Occupancy confirm a {abb_stories}-story hotel ({insured_cope_square_feet:,} insured SF), whereas Terracon PCA describes a {pca_reported_story_count}-story, {pca_reported_gross_sf:,} SF building.",
        },
        {
            "source_files": [zoning_rel, pca_rel],
            "category": "zoning_parking_casualty_cliff",
            "primary_value": legal_nonconforming_parking_deficit_spaces,
            "conflicting_value": casualty_reconstruction_forfeiture_cliff_pct,
            "summary": f"Partner Zoning surveys {partner_surveyed_total_parking_spaces} spaces (vs {pca_reported_parking_spaces} in PCA) against {kzo_minimum_required_parking_spaces} required under KZO ({legal_nonconforming_parking_deficit_spaces}-space legal nonconforming deficit, forfeited if casualty damage exceeds {casualty_reconstruction_forfeiture_cliff_pct:.1f}% of value).",
        },
    ]

    output = {
        "mep_budget_reconciliation": {
            "abb_base_mep_total_usd": abb_base_mep_total_usd,
            "abb_alternate_dhw_option_mep_total_usd": abb_alternate_dhw_option_mep_total_usd,
            "abb_guestroom_ptac_allowance_usd": abb_guestroom_ptac_allowance_usd,
            "dm_workbook_subject_summary_total_usd": dm_subject_total,
            "dm_workbook_vs_abb_base_delta_usd": dm_workbook_vs_abb_base_delta_usd,
            "dm_workbook_omitted_abb_line_item_usd": dm_workbook_omitted_abb_line_item_usd,
            "debt_memo_dm_placeholder_usd": debt_memo_dm_placeholder_usd,
            "debt_memo_vs_dm_summary_overstatement_usd": debt_memo_vs_dm_summary_overstatement_usd,
            "largest_wrong_property_decoy_tab_total_usd": largest_decoy_total,
            "largest_wrong_property_decoy_keys": largest_decoy_keys,
            "largest_wrong_property_decoy_sf": largest_decoy_sf,
        },
        "mechanical_and_pca_contradictions": {
            "abb_split_unit_count": abb_split_unit_count,
            "abb_split_total_tons": abb_split_total_tons,
            "abb_split_replacement_budget_usd": abb_split_replacement_budget_usd,
            "pca_reported_split_unit_count": pca_reported_split_unit_count,
            "pca_reported_split_total_tons": pca_reported_split_total_tons,
            "pca_split_reserve_budget_usd": pca_split_reserve_budget_usd,
            "split_system_tonnage_understatement_tons": split_system_tonnage_understatement_tons,
            "split_system_budget_understatement_usd": split_system_budget_understatement_usd,
            "pca_immediate_repairs_total_usd": pca_immediate_repairs_total_usd,
            "pca_reserve_term_years": pca_reserve_term_years,
            "pca_uninflated_reserve_total_usd": pca_uninflated_reserve_total_usd,
            "pca_inflated_reserve_total_usd": pca_inflated_reserve_total_usd,
            "pca_ptac_reserve_unit_count": pca_ptac_reserve_unit_count,
            "abb_out_of_service_narrative_tag": abb_out_of_service_narrative_tag,
            "abb_out_of_service_table_tag": abb_out_of_service_table_tag,
            "abb_out_of_service_btu_input": abb_out_of_service_btu_input,
            "abb_fire_pump_driver_type": abb_fire_pump_driver_type,
            "pca_reported_fire_pump_driver_type": pca_reported_fire_pump_driver_type,
        },
        "physical_and_zoning_reconciliation": {
            "authoritative_story_count": abb_stories,
            "pca_reported_story_count": pca_reported_story_count,
            "insured_cope_square_feet": insured_cope_square_feet,
            "pca_reported_gross_sf": pca_reported_gross_sf,
            "zoning_district_code": zoning_district_code,
            "co_approved_room_count": co_approved_room_count,
            "partner_surveyed_total_parking_spaces": partner_surveyed_total_parking_spaces,
            "partner_first_floor_parking_spaces": partner_first_floor_parking_spaces,
            "partner_underground_parking_spaces": partner_underground_parking_spaces,
            "pca_reported_parking_spaces": pca_reported_parking_spaces,
            "kzo_minimum_required_parking_spaces": kzo_minimum_required_parking_spaces,
            "legal_nonconforming_parking_deficit_spaces": legal_nonconforming_parking_deficit_spaces,
            "casualty_reconstruction_forfeiture_cliff_pct": casualty_reconstruction_forfeiture_cliff_pct,
            "casualty_repair_completion_deadline_years": casualty_repair_completion_deadline_years,
        },
        "contradiction_and_decoy_flags": flags,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
