#!/usr/bin/env python3
"""Computing oracle for knox-pip-04-signage-cad-zoning-buyout-audit.

Derives every output metric strictly from raw CAD/PDF drawings, Sign Code .xlsx, BZA .docx,
architectural ASC#04, vendor quotes/invoices, interim budget .xlsx, and Draw Schedule .xlsx.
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
from pathlib import Path

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
DATAROOM = WORKSPACE / "dataroom"
OUT_JSON = WORKSPACE / "output/signage_zoning_and_buyout_audit.json"


def extract_pdf_text(pdf_path: Path) -> str:
    try:
        import fitz  # type: ignore

        doc = fitz.open(str(pdf_path))
        txt = "\n".join(p.get_text("text") for p in doc)
        if len(txt.strip()) > 40:
            return txt
    except Exception:
        pass
    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(str(pdf_path))
        txt = "\n".join((p.extract_text() or "") for p in reader.pages)
        if len(txt.strip()) > 40:
            return txt
    except Exception:
        pass
    if shutil.which("pdftotext"):
        proc = subprocess.run(["pdftotext", "-layout", str(pdf_path), "-"], capture_output=True, text=True, timeout=20)
        if proc.returncode == 0 and len(proc.stdout.strip()) > 40:
            return proc.stdout
    if sys.platform == "darwin":
        objc = ctypes.cdll.LoadLibrary("/usr/lib/libobjc.A.dylib")
        ctypes.cdll.LoadLibrary("/System/Library/Frameworks/Foundation.framework/Foundation")
        ctypes.cdll.LoadLibrary("/System/Library/Frameworks/PDFKit.framework/PDFKit")
        objc.objc_getClass.restype = ctypes.c_void_p
        objc.objc_getClass.argtypes = [ctypes.c_char_p]
        objc.sel_registerName.restype = ctypes.c_void_p
        objc.sel_registerName.argtypes = [ctypes.c_char_p]
        msg0 = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
        msg1 = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)(("objc_msgSend", objc))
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
            s = msg0(doc, objc.sel_registerName(b"string"))
            if s:
                raw = msg_utf8(s, objc.sel_registerName(b"UTF8String"))
                if raw:
                    return raw.decode("utf-8", "ignore")
    raise RuntimeError(f"Unable to extract text from {pdf_path}")


def read_docx_text(docx_path: Path) -> str:
    with zipfile.ZipFile(docx_path, "r") as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    return " ".join(el.text for el in root.iter() if el.tag.endswith("}t") and el.text)


def col_to_idx(col_str: str) -> int:
    idx = 0
    for ch in col_str:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def read_xlsx(xlsx_path: Path) -> dict[str, dict[tuple[int, int], dict[str, object]]]:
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
        out: dict[str, dict[tuple[int, int], dict[str, object]]] = {}
        for sh in wb.findall(f".//{ns}sheet"):
            name = sh.attrib["name"]
            target = rid_map[sh.attrib[f"{rel_ns}id"]]
            if not target.startswith("xl/"):
                target = f"xl/{target}"
            sxml = ET.fromstring(zf.read(target))
            cells: dict[tuple[int, int], dict[str, object]] = {}
            for c in sxml.findall(f".//{ns}c"):
                m = re.match(r"^([A-Z]+)(\d+)$", c.attrib["r"])
                if not m:
                    continue
                ci, ri = col_to_idx(m.group(1)), int(m.group(2)) - 1
                ctype = c.attrib.get("t", "")
                vel = c.find(f"{ns}v")
                iel = c.find(f"{ns}is")
                fel = c.find(f"{ns}f")
                val: object = None
                if ctype == "s" and vel is not None and vel.text is not None:
                    val = shared[int(vel.text)]
                elif ctype == "inlineStr" and iel is not None:
                    val = "".join(t.text or "" for t in iel.iter(f"{ns}t"))
                elif ctype == "str" and vel is not None:
                    val = vel.text or ""
                elif vel is not None and vel.text is not None:
                    try:
                        val = float(vel.text)
                    except ValueError:
                        val = vel.text
                f_txt = fel.text if fel is not None and fel.text else None
                if val is not None or f_txt is not None:
                    cells[(ci, ri)] = {"v": val, "f": f_txt}
            out[name] = cells
    return out


def parse_money(s: str) -> float:
    return float(s.replace(",", "").replace("$", "").strip())


def main() -> None:
    ext_dir = DATAROOM / "PIP & Renovation/Additional Owner Buyout/Exterior Signage"

    # 1. Dynamically discover and parse Knoxville Sign Code workbook
    sign_code_xlsx = next(p for p in sorted(ext_dir.glob("*.xlsx")) if "Sign Code" in read_xlsx(p))
    sc = read_xlsx(sign_code_xlsx)["Sign Code"]
    sc_texts = [str(rec.get("v") or "") for rec in sc.values() if isinstance(rec.get("v"), str)]

    zoning_raw = next(t for t in sc_texts if "/" in t and "zone" in t.lower())
    zoning_code = zoning_raw.split("/")[0].strip()

    attached_rule = next(t for t in sc_texts if "individual sign may exceed" in t.lower())
    max_wall_pct = float(re.search(r"exceed\s+(\d+(?:\.\d+)?)\s*%", attached_rule, re.I).group(1))
    max_ind_sf = float(re.search(r"individual\s+sign\s+may\s+exceed\s+(\d+(?:\.\d+)?)\s*sf", attached_rule, re.I).group(1))

    fs_rule = next(t for t in sc_texts if "internally illuminated" in t.lower())
    fs_qty_txt = next(t for t in sc_texts if "per parcel" in t.lower())
    fs_ht_txt = next(t for t in sc_texts if re.match(r"^\s*\d+(?:\.\d+)?\s*ft\b", t, re.I))
    max_fs_sf = float(re.search(r"Max\s+(\d+(?:\.\d+)?)\s*sf", fs_rule, re.I).group(1))
    fs_internal_permitted = not bool(re.search(r"shall\s+not\s+be\s+internally\s+illuminated", fs_rule, re.I))
    max_fs_qty = int(re.search(r"(\d+)\s+per\s+parcel", fs_qty_txt, re.I).group(1))
    max_fs_ht = float(re.search(r"(\d+(?:\.\d+)?)\s*ft", fs_ht_txt, re.I).group(1))

    # 2. Parse latest BZA Variance Letter (.docx) & Blade Sign geometry
    var_docx = sorted((ext_dir / "Variance").glob("*.docx"))[-1]
    var_txt = read_docx_text(var_docx)
    wall_area_sf = parse_money(
        re.search(r"wall\s+area\s+of\s+the\s+primary\s+building\s+elevation\s+is[^()]*\(\s*([0-9,]+)\s*SF\s*\)", var_txt, re.I).group(1)
    )
    max_total_attached_sf = round(wall_area_sf * (max_wall_pct / 100.0), 2)
    stated_pct = float(re.search(r"\(\s*(\.\d+|\d+\.\d+)\s*%\s+to\s+be\s+exact\s*\)", var_txt, re.I).group(1))

    blade_prop_pdf = next(p for p in sorted(ext_dir.glob("*BLADE SIGN*executed*.pdf")))
    prop_blade_txt = " ".join(extract_pdf_text(blade_prop_pdf).split())
    m_dim = re.search(r"(\d+)'(\d+)\"\s*x\s*(\d+)'(\d+)\"\s*Blade\s+Sign", prop_blade_txt, re.I)
    blade_h_ft = int(m_dim.group(1)) + int(m_dim.group(2)) / 12.0
    blade_w_ft = int(m_dim.group(3)) + int(m_dim.group(4)) / 12.0
    blade_exact_sf = blade_h_ft * blade_w_ft
    blade_excess_sf = blade_exact_sf - max_ind_sf
    true_elev_pct = (blade_exact_sf / wall_area_sf) * 100.0

    # 3. Parse Architectural Blade Sign structural hoist check & Outdated initial contract
    asc_pdf = next(p for p in sorted((DATAROOM / "PIP & Renovation/Architectural/Contract").glob("*Blade Sign*executed*.pdf")))
    asc_txt = " ".join(extract_pdf_text(asc_pdf).split())
    hoist_lbs = parse_money(re.search(r"material\s+hoist\s*\(approximately\s*([0-9,]+)\s*pounds\)", asc_txt, re.I).group(1))
    sign_lbs = parse_money(re.search(r"blade\s+sign\s*\(approximately\s*([0-9,]+)\s*pounds\)", asc_txt, re.I).group(1))

    outdated_pdf = next(p for p in sorted(ext_dir.glob("*OUTDATED*.pdf")))
    outdated_txt = " ".join(extract_pdf_text(outdated_pdf).split())
    outdated_quote_num = re.search(r"Quote\s+(\d+)", outdated_pdf.name, re.I).group(1)
    superseded_total = parse_money(re.search(r"Total\s+Estimated\s+Project\s+Costs:\s*\$([0-9,]+\.\d{2})", outdated_txt, re.I).group(1))
    m_mon = re.search(
        r"(\d+)\s+Cumberland\s+House\s+(\d+)'(\d+)\"\s*x\s*(\d+)'(\d+)\"\s*Monument\s+Sign\s+with\s+(Contour\s+Lighting).*?@\s*(\d+)'\s*OAH",
        outdated_txt,
        re.I,
    )
    prop_mon_qty = int(m_mon.group(1))
    prop_mon_area = (int(m_mon.group(2)) + int(m_mon.group(3)) / 12.0) * (int(m_mon.group(4)) + int(m_mon.group(5)) / 12.0)
    prop_mon_internal_lit = bool(m_mon.group(6))
    prop_mon_ht = float(m_mon.group(7))

    mon_violations = sum(
        [
            int(prop_mon_qty > max_fs_qty),
            int(prop_mon_area > max_fs_sf + 1e-6),
            int(prop_mon_ht > max_fs_ht + 1e-6),
            int(prop_mon_internal_lit and not fs_internal_permitted),
        ]
    )

    # 4. Parse latest in-period Draw Schedule, Interim Budget, Final Blade Sign Invoices, and GC direct invoice
    ds_xlsx = sorted(DATAROOM.glob("PIP & Renovation/Draws/**/*Draw Schedule*.xlsx"))[-1]
    ds_sheets = read_xlsx(ds_xlsx)
    ds_sum = ds_sheets["Summary"]
    ds_dd = ds_sheets["Draw Detail"]

    spent_col = next(ci for (ci, r0), rec in ds_sum.items() if r0 == 12 and str(rec.get("v") or "").strip() == "Spent to Date")
    ext_paid_ds = 0.0
    int_paid_ds = 0.0
    for ri in range(14, 50):
        lbl = str(ds_sum.get((1, ri), {}).get("v") or "").strip()
        if lbl == "Exterior Signage":
            ext_paid_ds = round(float(ds_sum[(spent_col, ri)]["v"]), 2)
        elif lbl == "Interior Signage":
            int_paid_ds = round(float(ds_sum[(spent_col, ri)]["v"]), 2)

    blade_prop_num = re.search(r"Proposal\s+(\d+)", blade_prop_pdf.name, re.I).group(1)
    blade_initial_contract = parse_money(
        re.search(r"Total\s+Estimated\s+Project\s+Costs:\s*\$([0-9,]+\.\d{2})", prop_blade_txt, re.I).group(1)
    )

    superseded_deposit_paid = 0.0
    blade_actual_deposit_paid = 0.0
    gobo_paid = 0.0
    demo_paid = 0.0
    for ri in range(6, max(r for _, r in ds_dd) + 1):
        vend = str(ds_dd.get((1, ri), {}).get("v") or "").strip()
        cat = str(ds_dd.get((2, ri), {}).get("v") or "").strip()
        inv = str(ds_dd.get((5, ri), {}).get("v") or "").strip()
        amt_v = ds_dd.get((6, ri), {}).get("v")
        if not isinstance(amt_v, (int, float)):
            continue
        amt = float(amt_v)
        if "signage" in cat.lower():
            if outdated_quote_num in inv:
                superseded_deposit_paid = round(amt, 2)
            elif blade_prop_num in inv or abs(amt - blade_initial_contract / 2.0) < 0.05:
                blade_actual_deposit_paid = round(amt, 2)
            if "bandit" in vend.lower():
                gobo_paid = round(gobo_paid + amt, 2)
            if "neon" in vend.lower():
                demo_paid = round(demo_paid + amt, 2)

    blade_invoices = sorted(ext_dir.glob("*Invoice.pdf"))
    blade_final_co_total = 0.0
    blade_vendor_credited_deposit = 0.0
    blade_final_invoices_sum = 0.0
    for inv_pdf in blade_invoices:
        itxt = " ".join(extract_pdf_text(inv_pdf).split())
        m_tot = re.search(r"Total\s+Project\s+Costs:\s*\$([0-9,]+\.\d{2})", itxt, re.I)
        m_pay = re.search(r"\(less\)\s*Payment\s+Received:\s*\$([0-9,]+\.\d{2})", itxt, re.I)
        m_bal = re.search(r"Balance\s+Due:\s*\$([0-9,]+\.\d{2})", itxt, re.I)
        if not (m_tot and m_pay and m_bal):
            continue
        blade_final_co_total = round(blade_final_co_total + parse_money(m_tot.group(1)), 2)
        blade_vendor_credited_deposit = round(blade_vendor_credited_deposit + parse_money(m_pay.group(1)), 2)
        blade_final_invoices_sum = round(blade_final_invoices_sum + parse_money(m_bal.group(1)), 2)
    phantom_deposit_overcredit = round(blade_vendor_credited_deposit - blade_actual_deposit_paid, 2)

    # Parse latest in-period Interim Budget :: Invoices
    bud_xlsx = sorted(DATAROOM.glob("PIP & Renovation/Estimates/Archive/*.xlsx"))[-1]
    bud_inv = read_xlsx(bud_xlsx)["Invoices"]

    ext_row = next(ri for (ci, ri), rec in bud_inv.items() if ci == 0 and str(rec.get("v") or "").strip() == "Exterior Signage")
    brand_row = next(ri for (ci, ri), rec in bud_inv.items() if ci == 0 and "brand verve" in str(rec.get("v") or "").lower())

    interim_ext_invoiced = round(float(bud_inv[(9, ext_row)]["v"]), 2)
    contracted_ext_total = round(float(bud_inv[(11, ext_row)]["v"]), 2)
    l_formula = str(bud_inv[(11, ext_row)]["f"] or "")

    # Generically parse all (A + B - C) parenthesized expressions in the contracted formula
    by_right_co_total = 0.0
    by_right_waived = 0.0
    uncollected_temp_credit = 0.0
    for a_s, b_s, c_s in re.findall(r"\(\s*([0-9.]+)\s*\+\s*([0-9.]+)\s*-\s*([0-9.]+)\s*\)", l_formula):
        a_v, b_v, c_v = float(a_s), float(b_s), float(c_s)
        if abs(a_v - blade_final_co_total) < 0.05:
            by_right_co_total = b_v
            by_right_waived = c_v
        elif abs(a_v - demo_paid) < 0.05:
            uncollected_temp_credit = c_v
    by_right_deposit_applied = round(by_right_co_total - by_right_waived, 2)

    brand_note = str(bud_inv[(12, brand_row)]["v"] or "")
    brand_sign_co = float(re.search(r"CO2\s*\((\d+(?:\.\d+)?)\)\s*for\s*exterior\s*signage", brand_note, re.I).group(1))

    # Dynamically parse GC direct invoice containing front desk sign
    abi_front_desk_sign = 0.0
    for gc_pdf in sorted(DATAROOM.glob("PIP & Renovation/Draws/**/*American Building Interior*.pdf")):
        abi_txt = extract_pdf_text(gc_pdf)
        if "front desk sign" in abi_txt.lower():
            descs = re.findall(r"#\d+\s*-\s*([^#\n]+)", abi_txt)
            qtys_rates = re.findall(r"\b1\s+([0-9,]+\.\d{2})\b", abi_txt)
            for d_lbl, amt_s in zip(descs, qtys_rates):
                if "front desk sign" in d_lbl.lower():
                    abi_front_desk_sign = parse_money(amt_s)
                    break

    result = {
        "geometry_and_zoning_audit": {
            "zoning_district_code": zoning_code,
            "primary_elevation_wall_area_sf": round(wall_area_sf, 2),
            "max_total_attached_sign_wall_pct": round(max_wall_pct, 2),
            "max_total_attached_sign_area_sf": max_total_attached_sf,
            "max_individual_attached_sign_area_sf": round(max_ind_sf, 2),
            "max_freestanding_monument_signs_per_parcel": max_fs_qty,
            "max_freestanding_monument_area_sf": round(max_fs_sf, 2),
            "max_freestanding_monument_height_ft": round(max_fs_ht, 2),
            "freestanding_internal_illumination_permitted": fs_internal_permitted,
            "blade_sign_height_ft": round(blade_h_ft, 2),
            "blade_sign_width_ft": round(blade_w_ft, 4),
            "blade_sign_exact_area_sf": round(blade_exact_sf, 2),
            "blade_sign_excess_over_individual_cap_sf": round(blade_excess_sf, 2),
            "variance_letter_stated_elevation_pct": round(stated_pct, 3),
            "true_blade_sign_elevation_pct": round(true_elev_pct, 3),
        },
        "structural_hoist_and_outdated_contract_audit": {
            "material_hoist_design_weight_lbs": round(hoist_lbs, 2),
            "blade_sign_design_weight_lbs": round(sign_lbs, 2),
            "combined_hoist_and_sign_weight_lbs": round(hoist_lbs + sign_lbs, 2),
            "superseded_initial_sign_contract_total_usd": round(superseded_total, 2),
            "superseded_initial_deposit_paid_usd": superseded_deposit_paid,
            "superseded_contract_proposed_monument_qty": prop_mon_qty,
            "superseded_contract_monument_violation_count": mon_violations,
        },
        "primary_sign_vendor_split_and_deposit_audit": {
            "by_right_order_executed_co_total_usd": round(by_right_co_total, 2),
            "by_right_order_deposit_applied_usd": by_right_deposit_applied,
            "by_right_order_waived_residual_balance_usd": round(by_right_waived, 2),
            "variance_blade_order_initial_contract_usd": round(blade_initial_contract, 2),
            "variance_blade_order_actual_deposit_paid_usd": blade_actual_deposit_paid,
            "variance_blade_order_final_co_total_usd": blade_final_co_total,
            "variance_blade_order_vendor_credited_deposit_usd": blade_vendor_credited_deposit,
            "variance_blade_order_final_invoices_billed_sum_usd": blade_final_invoices_sum,
            "phantom_overcredited_deposit_underbilling_usd": phantom_deposit_overcredit,
        },
        "multi_ledger_signage_spend_reconciliation": {
            "exterior_signage_draw_ledger_paid_total_usd": ext_paid_ds,
            "exterior_signage_interim_budget_invoiced_total_usd": interim_ext_invoiced,
            "exterior_signage_interim_budget_overstatement_usd": round(interim_ext_invoiced - ext_paid_ds, 2),
            "exterior_signage_interim_budget_contracted_total_usd": contracted_ext_total,
            "exterior_signage_contracted_minus_paid_gap_usd": round(contracted_ext_total - ext_paid_ds, 2),
            "temporary_gobo_projection_total_paid_usd": gobo_paid,
            "signage_demolition_vendor_paid_usd": demo_paid,
            "uncollected_temporary_signage_credit_usd": round(uncollected_temp_credit, 2),
            "interior_signage_draw_ledger_paid_total_usd": int_paid_ds,
            "cross_ledger_gc_front_desk_sign_install_usd": round(abi_front_desk_sign, 2),
            "cross_ledger_branding_consultant_signage_co_usd": round(brand_sign_co, 2),
        },
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
