#!/usr/bin/env python3
"""Runtime computing oracle for knox-pip-07-lowvoltage-portmap-tech-buyout."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

DEAL_DIR = Path(os.environ.get("DEAL_DIR", "/workspace/deal"))
DELIV_DIR = Path(os.environ.get("DELIVERABLES_DIR", "/workspace/deliverables"))


def find_xl_py() -> Path:
    candidates = [
        Path(os.environ.get("XL_PY", "/opt/xl/xl.py")),
        DEAL_DIR.parent / "tools/xl/xl.py",
        Path(__file__).resolve().parent.parent / "environment/tools/xl/xl.py",
    ]
    for c in candidates:
        if c.is_file():
            return c
    raise FileNotFoundError("Could not locate xl.py")


def read_xlsx_sheets(path: Path) -> dict[str, dict[int, dict[str, tuple[str | None, str | None]]]]:
    """Pure-stdlib XML reader returning {sheet_name: {row_1based: {col_letter: (value_str, formula_str)}}}."""
    res: dict[str, dict[int, dict[str, tuple[str | None, str | None]]]] = {}
    with zipfile.ZipFile(path, "r") as zf:
        names = set(zf.namelist())
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            sroot = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sroot.iter():
                if si.tag.endswith("}si") or si.tag == "si":
                    shared.append(
                        "".join(
                            (t.text or "")
                            for t in si.iter()
                            if t.tag.endswith("}t") or t.tag == "t"
                        )
                    )
        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
        rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rmap: dict[str, str] = {}
        for rel in rels_root.iter():
            if rel.tag.endswith("}Relationship") or rel.tag == "Relationship":
                tgt = rel.attrib.get("Target", "").lstrip("/")
                if not tgt.startswith("xl/"):
                    tgt = "xl/" + tgt
                rmap[rel.attrib.get("Id", "")] = tgt

        for sh in wb_root.iter():
            if not (sh.tag.endswith("}sheet") or sh.tag == "sheet"):
                continue
            sname = sh.attrib.get("name", "")
            rid = next((v for k, v in sh.attrib.items() if k.endswith("}id") or k == "r:id"), "")
            tgt = rmap.get(rid, "")
            if tgt not in names:
                continue
            sroot = ET.fromstring(zf.read(tgt))
            rows: dict[int, dict[str, tuple[str | None, str | None]]] = defaultdict(dict)
            for c in sroot.iter():
                if not (c.tag.endswith("}c") or c.tag == "c"):
                    continue
                ref = c.attrib.get("r", "")
                m = re.match(r"^([A-Z]+)(\d+)$", ref)
                if not m:
                    continue
                col_s, r_s = m.group(1), int(m.group(2))
                ct = c.attrib.get("t", "")
                vt, ft, is_txt = None, None, None
                for ch in c:
                    if ch.tag.endswith("}v") or ch.tag == "v":
                        vt = ch.text
                    elif ch.tag.endswith("}f") or ch.tag == "f":
                        ft = ch.text
                    elif ch.tag.endswith("}is") or ch.tag == "is":
                        is_txt = "".join(
                            (t.text or "")
                            for t in ch.iter()
                            if t.tag.endswith("}t") or t.tag == "t"
                        )
                if ct == "s" and vt is not None:
                    val = shared[int(vt)] if 0 <= int(vt) < len(shared) else ""
                elif ct == "inlineStr" and is_txt is not None:
                    val = is_txt
                else:
                    val = vt
                rows[r_s][col_s] = (val, ft)
            res[sname] = rows
    return res


def extract_pdf_pages(paths: list[Path]) -> dict[Path, list[str]]:
    """Extract per-page text via PyMuPDF when installed, else macOS PDFKit via swift."""
    try:
        import fitz  # type: ignore

        out: dict[Path, list[str]] = {}
        for p in paths:
            doc = fitz.open(str(p))
            out[p] = [pg.get_text("text") for pg in doc]
            doc.close()
        return out
    except ImportError:
        pass

    swift_code = """
import Foundation
import PDFKit
var result: [String: [String]] = [:]
for arg in CommandLine.arguments.dropFirst() {
    var pages: [String] = []
    if let doc = PDFDocument(url: URL(fileURLWithPath: arg)) {
        for i in 0..<doc.pageCount {
            pages.append(doc.page(at: i)?.string ?? "")
        }
    }
    result[arg] = pages
}
let data = try! JSONSerialization.data(withJSONObject: result, options: [])
FileHandle.standardOutput.write(data)
"""
    cache_dir = Path(tempfile.gettempdir()) / "swift_pdf_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
        tf.write(swift_code)
        sp = tf.name
    try:
        proc = subprocess.run(
            ["swift", "-module-cache-path", str(cache_dir), sp] + [str(p) for p in paths],
            capture_output=True,
            text=True,
            check=True,
        )
        raw = json.loads(proc.stdout)
        return {Path(k): v for k, v in raw.items()}
    finally:
        if os.path.exists(sp):
            os.unlink(sp)


def normalize_cable_id(cid: str) -> str:
    s = cid.strip().upper()
    m = re.match(r"^([A-Z]+)0*(\d+[A-Z]*)$", s)
    if m:
        return f"{m.group(1)}{m.group(2)}"
    return s


def repair_port_map_and_audit(xl_py: Path) -> tuple[Path, dict, Path, Path]:
    pm_candidates = sorted(DEAL_DIR.rglob("PORT MAP_TEMPLATE V1 TAPESTRY.xlsm"))
    if not pm_candidates:
        raise FileNotFoundError("PORT MAP_TEMPLATE V1 TAPESTRY.xlsm not found under DEAL_DIR")
    pm_src = pm_candidates[0]

    sheets = read_xlsx_sheets(pm_src)
    sname = next(iter(sheets.keys()))
    rows = sheets[sname]

    # Locate header row & column letters dynamically
    hdr_row = None
    col_map: dict[str, str] = {}
    for r in sorted(rows):
        vals = {col: (v[0] or "").strip().upper() for col, v in rows[r].items()}
        if any("JACK#" in v for v in vals.values()) and any("ROOM #" in v for v in vals.values()):
            hdr_row = r
            for col, v in vals.items():
                if "JACK#" in v:
                    col_map["jack"] = col
                elif "FLUKE" in v:
                    col_map["fluke"] = col
                elif "ROOM #" in v:
                    col_map["room"] = col
                elif v.startswith("TV"):
                    col_map["tv"] = col
            break
    if hdr_row is None or len(col_map) < 4:
        raise RuntimeError("Failed to locate port map header columns")

    first_data_row = hdr_row + 1
    max_row = max(rows.keys())
    jack_col = col_map["jack"]
    fluke_col = col_map["fluke"]
    room_col = col_map["room"]
    tv_col = col_map["tv"]

    populated_rows: list[int] = []
    ws_padded_spare_count = 0
    edits: list[dict] = []
    for r in range(first_data_row, max_row + 1):
        jack_v = (rows.get(r, {}).get(jack_col, (None, None))[0] or "").strip()
        room_raw = rows.get(r, {}).get(room_col, (None, None))[0]
        if jack_v:
            populated_rows.append(r)
            if room_raw is not None and room_raw.strip() == "":
                ws_padded_spare_count += 1
                edits.append({"cell": f"{sname}!{room_col}{r}", "clear": True})
        formula = (
            f'=IF(TRIM({room_col}{r})="","",'
            f'CHAR(64+COUNTIF(${room_col}${first_data_row}:{room_col}{r},{room_col}{r})))'
        )
        edits.append({"cell": f"{sname}!{tv_col}{r}", "formula": formula})

    DELIV_DIR.mkdir(parents=True, exist_ok=True)
    out_xlsm = DELIV_DIR / "connected_room_port_map_repaired.xlsm"
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
        json.dump(edits, tf)
        edits_path = tf.name
    try:
        subprocess.run(
            [sys.executable, str(xl_py), "set", str(pm_src), "--json", edits_path, "--out", str(out_xlsm)],
            check=True,
            capture_output=True,
            text=True,
        )
        subprocess.run(
            [sys.executable, str(xl_py), "recalc", str(out_xlsm), "--write"],
            check=True,
            capture_output=True,
            text=True,
        )
    finally:
        if os.path.exists(edits_path):
            os.unlink(edits_path)

    # Read freshly recalculated output workbook
    rep_rows = read_xlsx_sheets(out_xlsm)[sname]
    total_ports = len(populated_rows)
    assigned_ports = 0
    spare_ports = 0
    guestroom_drops = 0
    non_guestroom_drops = 0
    distinct_guestrooms: set[str] = set()
    label_counts: Counter[str] = Counter()
    fluke_mismatch_count = 0
    fluke_counts: Counter[str] = Counter()
    port_map_norm_flukes: set[str] = set()

    for r in populated_rows:
        rm_s = (rep_rows.get(r, {}).get(room_col, (None, None))[0] or "").strip()
        if rm_s.endswith(".0") and rm_s[:-2].isdigit():
            rm_s = rm_s[:-2]
        fl_s = (rep_rows.get(r, {}).get(fluke_col, (None, None))[0] or "").strip()
        tv_s = (rep_rows.get(r, {}).get(tv_col, (None, None))[0] or "").strip()

        if not rm_s:
            spare_ports += 1
        else:
            assigned_ports += 1
            if rm_s.isdigit():
                guestroom_drops += 1
                distinct_guestrooms.add(rm_s)
            else:
                non_guestroom_drops += 1
        if tv_s:
            label_counts[tv_s] += 1

        if fl_s:
            fluke_counts[fl_s.upper()] += 1
            port_map_norm_flukes.add(normalize_cable_id(fl_s))
            m_rm = re.match(r"^R[MN](\d{3})", fl_s.upper())
            if m_rm and rm_s != m_rm.group(1):
                fluke_mismatch_count += 1

    dup_fluke_count = sum(1 for _, cnt in fluke_counts.items() if cnt > 1)

    # Select latest cumulative Fluke certification PDF
    cert_pdfs = sorted(DEAL_DIR.glob("PIP & Renovation/Additional Owner Buyout/Low Voltage/Certification*.pdf"))
    if not cert_pdfs:
        cert_pdfs = sorted(DEAL_DIR.rglob("Certification*.pdf"))

    def _cert_date_key(p: Path) -> tuple[int, int, int]:
        m = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{2,4})", p.name)
        if not m:
            return (0, 0, 0)
        mo, dy, yr = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if yr < 100:
            yr += 2000
        return (yr, mo, dy)

    latest_cert = max(cert_pdfs, key=_cert_date_key)
    cert_pages = extract_pdf_pages([latest_cert])[latest_cert]
    cert_cable_ids: list[str] = []
    for pg in cert_pages:
        for m in re.finditer(r"Cable\s+ID:\s*([A-Za-z0-9_-]+)", pg):
            cert_cable_ids.append(m.group(1).strip())

    missing_cables = sorted(
        cid for cid in cert_cable_ids if normalize_cable_id(cid) not in port_map_norm_flukes
    )

    pm_audit = {
        "total_patch_panel_ports": total_ports,
        "assigned_port_count": assigned_ports,
        "unassigned_spare_port_count": spare_ports,
        "assigned_guestroom_drop_count": guestroom_drops,
        "distinct_port_map_guestroom_count": len(distinct_guestrooms),
        "assigned_non_guestroom_drop_count": non_guestroom_drops,
        "repaired_label_a_count": label_counts["A"],
        "repaired_label_b_count": label_counts["B"],
        "repaired_label_c_or_higher_count": sum(
            cnt for lbl, cnt in label_counts.items() if len(lbl) == 1 and "C" <= lbl <= "Z"
        ),
        "certified_cable_count_latest_report": len(cert_cable_ids),
        "fluke_to_room_mismatch_port_count": fluke_mismatch_count,
        "duplicate_fluke_id_count": dup_fluke_count,
        "certified_cables_missing_from_port_map_sorted": missing_cables,
    }
    return out_xlsm, pm_audit, pm_src, latest_cert, ws_padded_spare_count


def expand_saflok_guestrooms(rows: dict[int, dict[str, tuple[str | None, str | None]]]) -> set[str]:
    rooms: set[str] = set()
    for r in sorted(rows):
        v = (rows[r].get("B", (None, None))[0] or "").strip()
        if v.endswith(".0"):
            v = v[:-2]
        m = re.match(r"^(\d{3})\s*-\s*(\d{3})$", v)
        if m:
            for num in range(int(m.group(1)), int(m.group(2)) + 1):
                rooms.add(str(num))
        elif re.match(r"^\d{3}$", v):
            rooms.add(v)
    return rooms


def extract_saflok_boh_locks(rows: dict[int, dict[str, tuple[str | None, str | None]]]) -> set[str]:
    boh: set[str] = set()
    hdr_r = None
    for r in sorted(rows):
        if "back of house" in (rows[r].get("E", (None, None))[0] or "").lower():
            hdr_r = r
            break
    if hdr_r is None:
        return boh
    for r in sorted(rows):
        if r <= hdr_r:
            continue
        v = (rows[r].get("E", (None, None))[0] or "").strip()
        if v:
            boh.add(v)
    return boh


def main() -> None:
    xl_py = find_xl_py()
    _, pm_audit, pm_src, latest_cert, ws_padded_spare_count = repair_port_map_and_audit(xl_py)

    # Locate latest Draw Schedule workbook in DEAL_DIR
    draw_sched_candidates = sorted(DEAL_DIR.rglob("*Draw Schedule*.xlsx"))
    if not draw_sched_candidates:
        raise FileNotFoundError("No Draw Schedule .xlsx found in DEAL_DIR")
    draw_sched_path = draw_sched_candidates[-1]
    ds_sheets = read_xlsx_sheets(draw_sched_path)
    ds_summary = ds_sheets["Summary"]
    ds_detail = ds_sheets["Draw Detail"]

    # Extract header key count from Summary tab
    header_keys = None
    for r in range(1, 10):
        for col, (val, _) in ds_summary.get(r, {}).items():
            if (val or "").strip().lower() == "keys":
                next_col = chr(ord(col) + 1)
                kv = ds_summary[r].get(next_col, (None, None))[0]
                if kv is not None:
                    header_keys = int(round(float(kv)))
                    break
    if header_keys is None:
        raise RuntimeError("Could not find Keys count on Draw Schedule Summary header")

    # Parse Draw Detail rows
    detail_entries: list[dict] = []
    for r in sorted(ds_detail):
        if r < 7:
            continue
        payee = (ds_detail[r].get("B", (None, None))[0] or "").strip()
        cat = (ds_detail[r].get("C", (None, None))[0] or "").strip()
        draw_s = (ds_detail[r].get("D", (None, None))[0] or "").strip()
        if draw_s.endswith(".0"):
            draw_s = draw_s[:-2]
        inv_no = (ds_detail[r].get("F", (None, None))[0] or "").strip()
        amt_raw = ds_detail[r].get("G", (None, None))[0]
        memo = (ds_detail[r].get("H", (None, None))[0] or "").strip()
        if not payee and not cat and amt_raw is None:
            continue
        try:
            amt = float(amt_raw) if amt_raw is not None else 0.0
        except ValueError:
            continue
        detail_entries.append(
            {"row": r, "payee": payee, "category": cat, "draw": draw_s, "invoice": inv_no, "amount": amt, "memo": memo}
        )

    # 2. Saflok & Dormakaba Locksets audit
    saflok_files = sorted(DEAL_DIR.glob("PIP & Renovation/Additional Owner Buyout/Locksets/*Saflok Database Design*.xlsx"))
    if len(saflok_files) < 2:
        raise RuntimeError("Expected initial and revised Saflok Database Design workbooks")

    def _saflok_date_key(p: Path) -> tuple[int, int]:
        m = re.search(r"(\d{1,2})-(\d{1,2})\.xlsx$", p.name)
        return (int(m.group(1)), int(m.group(2))) if m else (0, 0)

    saflok_sorted = sorted(saflok_files, key=_saflok_date_key)
    saf_early = read_xlsx_sheets(saflok_sorted[0])["Sheet1"]
    saf_latest = read_xlsx_sheets(saflok_sorted[-1])["Sheet1"]

    auth_rooms = expand_saflok_guestrooms(saf_latest)
    boh_early = extract_saflok_boh_locks(saf_early)
    boh_latest = extract_saflok_boh_locks(saf_latest)
    boh_removed_count = len(boh_early - boh_latest)

    dorma_entries = [e for e in detail_entries if e["payee"].lower() == "dormakaba"]
    dorma_gross_credits = round(sum(e["amount"] for e in dorma_entries if e["amount"] < 0), 2)
    dorma_restock = round(
        sum(e["amount"] for e in dorma_entries if "restock" in e["memo"].lower()),
        2,
    )
    dorma_net_return_adj = round(dorma_gross_credits + dorma_restock, 2)
    dorma_net_funded = round(sum(e["amount"] for e in dorma_entries), 2)

    lockset_audit = {
        "authoritative_guestroom_count": len(auth_rooms),
        "draw_schedule_header_key_count": header_keys,
        "guestroom_key_count_variance": len(auth_rooms) - header_keys,
        "boh_locks_removed_in_latest_design_count": boh_removed_count,
        "lockset_vendor_gross_credit_memos_total": dorma_gross_credits,
        "lockset_vendor_restocking_fee_billed": dorma_restock,
        "lockset_vendor_net_return_adjustment": dorma_net_return_adj,
        "lockset_vendor_net_funded_to_date": dorma_net_funded,
    }

    # 3. Guest-Tek UnoNet Wi-Fi Exhibit 9 audit (compare Date Created serial in E1)
    ex9_files = sorted(DEAL_DIR.glob("PIP & Renovation/Additional Owner Buyout/Internet Service/*Exhibit9*.xlsx"))
    if len(ex9_files) < 2:
        raise RuntimeError("Expected draft and approved Guest-Tek Exhibit 9 workbooks")

    ex9_parsed: list[tuple[float, Path, dict[int, dict[str, tuple[str | None, str | None]]]]] = []
    for p in ex9_files:
        sh = read_xlsx_sheets(p)["Hotel Property - Proposal"]
        dt_serial = float(sh.get(1, {}).get("E", ("0", None))[0] or 0)
        ex9_parsed.append((dt_serial, p, sh))
    ex9_parsed.sort(key=lambda x: x[0])
    _, draft_ex9_path, draft_ex9 = ex9_parsed[0]
    _, appr_ex9_path, appr_ex9 = ex9_parsed[-1]

    def _parse_ex9_metrics(sh: dict[int, dict[str, tuple[str | None, str | None]]]) -> dict:
        term_mo = int(round(float(sh[21]["E"][0] or 0)))
        monthly_sup = 0.0
        total_sup_term = 0.0
        gr_aps = 0
        non_gr_aps = 0
        mr_licenses = 0
        in_ap_section = False
        for r in sorted(sh):
            b_txt = (sh[r].get("B", (None, None))[0] or "").strip()
            d_txt = (sh[r].get("D", (None, None))[0] or "").strip()
            e_val = sh[r].get("E", (None, None))[0]
            f_val = sh[r].get("F", (None, None))[0]
            if b_txt == "Access Points":
                in_ap_section = True
                continue
            if b_txt in ("Switches", "Mounting Brackets", "Indoor AP Antenna's", "Outdoor AP Antenna's", "Other") and "AP" not in d_txt:
                if b_txt in ("Switches", "Mounting Brackets"):
                    in_ap_section = False
            if b_txt == "TOTAL:  MONTHLY SUPPORT CHARGES" and f_val is not None:
                monthly_sup = round(float(f_val), 2)
            elif b_txt == "GRAND TOTAL:  SUPPORT CHARGES OVER TERM" and f_val is not None:
                total_sup_term = round(float(f_val), 2)
            elif b_txt == "AP Licenses" and "Meraki MR Enterprise License" in d_txt and e_val is not None:
                mr_licenses += int(round(float(e_val)))
            elif in_ap_section and "Cloud Managed" in d_txt and "AP" in d_txt and e_val is not None:
                qty = int(round(float(e_val)))
                if qty > 0 and "Spare" not in b_txt:
                    if b_txt.lower() == "guestrooms":
                        gr_aps += qty
                    else:
                        non_gr_aps += qty
        return {
            "term_mo": term_mo,
            "gr_aps": gr_aps,
            "non_gr_aps": non_gr_aps,
            "mr_licenses": mr_licenses,
            "monthly_sup": monthly_sup,
            "total_sup_term": total_sup_term,
        }

    draft_wifi = _parse_ex9_metrics(draft_ex9)
    appr_wifi = _parse_ex9_metrics(appr_ex9)
    hsia_funded = round(
        sum(
            e["amount"]
            for e in detail_entries
            if e["category"] == "IT/Technology" and e["payee"].lower() == "guesttek"
        ),
        2,
    )

    wifi_audit = {
        "contract_term_months": appr_wifi["term_mo"],
        "guestroom_ap_count": appr_wifi["gr_aps"],
        "non_guestroom_ap_count": appr_wifi["non_gr_aps"],
        "total_meraki_ap_license_count": appr_wifi["mr_licenses"],
        "monthly_support_charge": appr_wifi["monthly_sup"],
        "total_support_over_term": appr_wifi["total_sup_term"],
        "wifi_vendor_hsia_funded_to_date": hsia_funded,
    }

    # 4. Television, FTG & Connected Room audit
    tv_rev_pdf = DEAL_DIR / "PIP & Renovation/Additional Owner Buyout/TVs/#C-A07140-1_The Cumberland House - TV's REV EXECUTED.pdf"
    cr_bom_pdf = DEAL_DIR / "PIP & Renovation/Additional Owner Buyout/TV Service/Connected Room/TYSCH Connected Room Bill of Materials.pdf"
    pdf_texts = extract_pdf_pages([tv_rev_pdf, cr_bom_pdf])

    tv_rev_full = "\n".join(pdf_texts[tv_rev_pdf])
    m_tv_qty = re.search(r"Total\s+TVs\s+(\d+)", tv_rev_full)
    if not m_tv_qty:
        raise RuntimeError("Could not parse Total TVs from executed REV TV order")
    exec_tv_qty = int(m_tv_qty.group(1))

    # Extract pre-tax total from executed REV TV order (cross-verified with internal schedule / invoice)
    m_tv_tot = re.search(r"Total\s*\(TVs/Brackets\s+shipped\s+at\s+no\s+cost\)\s*\$?([0-9,]+(?:\.\d{2})?)", tv_rev_full)
    if m_tv_tot:
        exec_tv_pretax = round(float(m_tv_tot.group(1).replace(",", "")), 2)
    else:
        tv_int_xlsx = next(DEAL_DIR.glob("PIP & Renovation/Additional Owner Buyout/TVs/*Internal*.xlsx"))
        tv_sh = read_xlsx_sheets(tv_int_xlsx)["Sheet1"]
        exec_tv_pretax = 0.0
        for r in sorted(tv_sh):
            if "Total (TVs/Brackets shipped at no cost)" in (tv_sh[r].get("B", (None, None))[0] or ""):
                exec_tv_pretax = round(float(tv_sh[r]["F"][0] or 0), 2)
                break

    tv_entries = [e for e in detail_entries if e["category"] == "Televisions"]
    comm_tv_funded = round(sum(e["amount"] for e in tv_entries if e["payee"].lower() == "guesttek"), 2)
    retail_tv_funded = round(sum(e["amount"] for e in tv_entries if e["payee"].lower() != "guesttek"), 2)
    tv_line_total = round(sum(e["amount"] for e in tv_entries), 2)

    dtv_entries = [e for e in detail_entries if e["category"] == "DirecTV"]
    dtv_line_total = round(sum(e["amount"] for e in dtv_entries), 2)
    ftg_int_funded = round(sum(e["amount"] for e in dtv_entries if e["payee"].lower() == "guesttek"), 2)
    cr_vendor_funded = round(sum(e["amount"] for e in dtv_entries if e["payee"].lower() == "allbridge"), 2)

    cr_bom_full = "\n".join(pdf_texts[cr_bom_pdf])
    # Parse active and spare Edge Controller quantities by matching repeated positive unit prices across active & spare BOM lines
    price_qty_pairs = [
        (int(m.group(1)), m.group(2))
        for m in re.finditer(r"\b([1-9]\d*)\s+\$\s*([0-9]+\.\d{2})\s+\$\s*[0-9,]+\.\d{2}", cr_bom_full)
    ]
    by_unit_price: dict[str, list[int]] = defaultdict(list)
    for qty_v, up_s in price_qty_pairs:
        by_unit_price[up_s].append(qty_v)
    repeated_prices = [k for k, v in by_unit_price.items() if len(v) >= 2]
    if not repeated_prices:
        raise RuntimeError(f"Could not parse active/spare Edge Controller quantities from BOM: {by_unit_price}")
    ec_price = max(repeated_prices, key=lambda k: float(k))
    ec_qtys = by_unit_price[ec_price]
    active_ec_qty = max(ec_qtys)
    spare_ec_qty = min(ec_qtys)

    tv_ftg_audit = {
        "executed_commercial_tv_order_qty": exec_tv_qty,
        "executed_commercial_tv_pretax_total": exec_tv_pretax,
        "commercial_tv_vendor_funded_total": comm_tv_funded,
        "non_primary_vendor_tv_funded_total": retail_tv_funded,
        "televisions_line_funded_to_date": tv_line_total,
        "satellite_ftg_ledger_line_funded_to_date": dtv_line_total,
        "ftg_integrator_funded_subtotal": ftg_int_funded,
        "connected_room_vendor_funded_subtotal": cr_vendor_funded,
        "connected_room_active_controller_qty": active_ec_qty,
        "connected_room_spare_controller_qty": spare_ec_qty,
    }

    # 5. PMS, POS & Working Capital Offset audit
    pms_entries = [e for e in detail_entries if e["category"] == "Hotel PMS/MICROS"]
    pms_line_total = round(sum(e["amount"] for e in pms_entries), 2)
    hilton_pms_pos = round(sum(e["amount"] for e in pms_entries if e["payee"].lower() == "hilton" and e["amount"] > 0), 2)
    hilton_credit_entries = [e for e in pms_entries if e["payee"].lower() == "hilton" and e["amount"] < 0]
    if len(hilton_credit_entries) != 1:
        raise RuntimeError("Expected single franchisor PMS credit memo entry in Draw Detail")
    hilton_pms_cred = round(hilton_credit_entries[0]["amount"], 2)
    hilton_pms_net = round(hilton_pms_pos + hilton_pms_cred, 2)

    m_wc_draw = re.search(r"Draw\s*#?\s*(\d+)", hilton_credit_entries[0]["memo"], re.I)
    if not m_wc_draw:
        raise RuntimeError("Could not parse target Working Capital draw number from PMS credit memo note")
    target_wc_draw = m_wc_draw.group(1)
    wc_draw_gross = round(
        sum(
            e["amount"]
            for e in detail_entries
            if e["category"] == "Working Capital" and e["draw"] == target_wc_draw
        ),
        2,
    )
    wc_draw_net = round(wc_draw_gross + hilton_pms_cred, 2)
    pos_funded = round(sum(e["amount"] for e in pms_entries if e["payee"].lower() == "agilysys"), 2)

    pms_pos_wc_audit = {
        "hotel_pms_pos_line_funded_to_date": pms_line_total,
        "pms_franchisor_initial_invoice_amount": hilton_pms_pos,
        "pms_franchisor_credit_memo_amount": hilton_pms_cred,
        "pms_franchisor_net_funded_amount": hilton_pms_net,
        "offset_draw_gross_working_capital_request": wc_draw_gross,
        "offset_draw_net_working_capital_remittance": wc_draw_net,
        "pos_vendor_funded_to_date": pos_funded,
    }

    # Identify split lockset invoice dynamically from Draw Detail
    dorma_by_inv: dict[str, list[float]] = defaultdict(list)
    for e in dorma_entries:
        if e["invoice"]:
            dorma_by_inv[e["invoice"]].append(round(e["amount"], 2))
    split_invs = {inv: amts for inv, amts in dorma_by_inv.items() if len(amts) > 1}
    split_inv_id, split_amts = next(iter(split_invs.items()))
    split_amts_str = " and ".join(f"${a:,.2f}" for a in split_amts)

    # 6. Verified audit_flags (sorted alphabetically by code)
    wifi_term_variance = round(abs(draft_wifi["total_sup_term"] - appr_wifi["total_sup_term"]), 2)
    cr_inv_id = next((e["invoice"] for e in dtv_entries if e["payee"].lower() == "allbridge"), "")
    hilton_cred_id = hilton_credit_entries[0]["invoice"]
    restock_inv_id = next((e["invoice"] for e in dorma_entries if "restock" in e["memo"].lower()), "")

    audit_flags = sorted(
        [
            {
                "code": "CONNECTED_ROOM_COMMINGLED_IN_SATELLITE_LINE",
                "quantified_impact": cr_vendor_funded,
                "evidence_files": [
                    draw_sched_path.name,
                    next(DEAL_DIR.glob("PIP & Renovation/Additional Owner Buyout/TV Service/Connected Room/*INVOICE*.pdf")).name,
                    cr_bom_pdf.name,
                ],
                "explanation": (
                    f"Allbridge Connected Room edge-controller deployment invoice {cr_inv_id} (${cr_vendor_funded:,.2f}) "
                    f"is booked inside the Draw Schedule DirecTV line (${dtv_line_total:,.2f}) alongside "
                    f"Guest-Tek satellite FTG charges (${ftg_int_funded:,.2f})."
                ),
            },
            {
                "code": "DRAW_HEADER_GUESTROOM_KEY_COUNT_MISMATCH",
                "quantified_impact": float(abs(len(auth_rooms) - header_keys)),
                "evidence_files": [
                    draw_sched_path.name,
                    saflok_sorted[-1].name,
                    appr_ex9_path.name,
                    latest_cert.name,
                ],
                "explanation": (
                    f"Draw Schedule Summary header lists {header_keys} keys, whereas the post-conversion property "
                    f"has {len(auth_rooms)} guestrooms across Saflok System 6000, Guest-Tek Exhibit 9, and Fluke certifications."
                ),
            },
            {
                "code": "LOCKSET_SPLIT_INVOICE_AND_RETURN_RESTOCKING",
                "quantified_impact": round(abs(dorma_net_return_adj), 2),
                "evidence_files": [
                    draw_sched_path.name,
                    *[p.name for p in sorted(DEAL_DIR.glob("PIP & Renovation/Additional Owner Buyout/Locksets/*CM*.pdf"))],
                    *[p.name for p in sorted(DEAL_DIR.glob(f"PIP & Renovation/Additional Owner Buyout/Locksets/*{split_inv_id}*.pdf"))],
                    *[p.name for p in sorted(DEAL_DIR.glob(f"PIP & Renovation/Additional Owner Buyout/Locksets/*{restock_inv_id}*.pdf"))],
                ],
                "explanation": (
                    f"Dormakaba invoice {split_inv_id} was split across non-consecutive draws ({split_amts_str}), "
                    f"and hardware return credit memos ({dorma_gross_credits:,.2f}) were offset by restocking fee "
                    f"invoice {restock_inv_id} (${dorma_restock:,.2f}) for a net return credit of ${abs(dorma_net_return_adj):,.2f}."
                ),
            },
            {
                "code": "PMS_CREDIT_NETTED_AGAINST_WORKING_CAPITAL_WIRE",
                "quantified_impact": round(abs(hilton_pms_cred), 2),
                "evidence_files": [
                    draw_sched_path.name,
                    next(DEAL_DIR.glob(f"PIP & Renovation/Additional Owner Buyout/PMS/*{hilton_cred_id}*.PDF")).name,
                    next(DEAL_DIR.glob(f"PIP & Renovation/Draws/Draw #{target_wc_draw}/**/PHVIF II Knoxville*.pdf")).name,
                ],
                "explanation": (
                    f"Hilton OnQ deployment credit memo {hilton_cred_id} (${hilton_pms_cred:,.2f}) for unused travel "
                    f"and implementation days was netted against Draw #{target_wc_draw}'s ${wc_draw_gross:,.2f} "
                    f"working-capital request for a net remittance of ${wc_draw_net:,.2f}."
                ),
            },
            {
                "code": "PORT_MAP_FORMULA_AND_FLUKE_RECONCILIATION_GAPS",
                "quantified_impact": float(len(pm_audit["certified_cables_missing_from_port_map_sorted"])),
                "evidence_files": [
                    pm_src.name,
                    latest_cert.name,
                ],
                "explanation": (
                    f"Port map template contained #REF!, static-overwrite, and sort-dependent TV* formulas, "
                    f"{pm_audit['unassigned_spare_port_count']} spare ports ({ws_padded_spare_count} whitespace-padded), "
                    f"{pm_audit['fluke_to_room_mismatch_port_count']} Fluke-to-room mismatches, "
                    f"{pm_audit['duplicate_fluke_id_count']} duplicate Fluke IDs, and "
                    f"{len(pm_audit['certified_cables_missing_from_port_map_sorted'])} certified cables missing from the map."
                ),
            },
            {
                "code": "SUPERSEDED_WIFI_SCHEDULE_AP_AND_SUPPORT_VARIANCE",
                "quantified_impact": wifi_term_variance,
                "evidence_files": [
                    draft_ex9_path.name,
                    appr_ex9_path.name,
                    next(DEAL_DIR.glob("PIP & Renovation/Additional Owner Buyout/Internet Service/*Exhibit9*APPROVED*.pdf")).name,
                ],
                "explanation": (
                    f"Superseded draft Exhibit 9 specifies {draft_wifi['gr_aps']} guestroom APs and "
                    f"${draft_wifi['monthly_sup']:,.2f}/mo (${draft_wifi['total_sup_term']:,.2f} over term) versus "
                    f"{appr_wifi['gr_aps']} guestroom APs and ${appr_wifi['monthly_sup']:,.2f}/mo "
                    f"(${appr_wifi['total_sup_term']:,.2f} over term) in the approved schedule."
                ),
            },
        ],
        key=lambda x: x["code"],
    )

    payload = {
        "as_of_date": "2021-04-15",
        "port_map_audit": pm_audit,
        "lockset_and_key_count_audit": lockset_audit,
        "wifi_network_audit": wifi_audit,
        "television_and_ftg_audit": tv_ftg_audit,
        "pms_pos_and_working_capital_audit": pms_pos_wc_audit,
        "audit_flags": audit_flags,
    }

    out_json = DELIV_DIR / "hotel_tech_stack_audit.json"
    out_json.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
