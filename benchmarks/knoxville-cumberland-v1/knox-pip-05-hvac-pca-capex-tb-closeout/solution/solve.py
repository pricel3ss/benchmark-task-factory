#!/usr/bin/env python3
"""Runtime-computing reference solution for knox-pip-05-hvac-pca-capex-tb-closeout.

Parses staged Excel (.xlsx) and PDF documents under $WORKSPACE/deal/ to compute
/workspace/deliverables/hvac_pca_to_closeout_audit.json with zero pre-baked values.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any


def _col_row(cell_ref: str) -> tuple[str, int]:
    m = re.match(r"^([A-Z]+)(\d+)$", cell_ref)
    if not m:
        return "", 0
    return m.group(1), int(m.group(2))


def read_xlsx_sheets(path: Path) -> dict[str, dict[tuple[str, int], Any]]:
    out: dict[str, dict[tuple[str, int], Any]] = {}
    with zipfile.ZipFile(path, "r") as zf:
        names = set(zf.namelist())
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in ss_root.iter():
                if si.tag.endswith("}si") or si.tag == "si":
                    shared.append(
                        "".join(
                            t.text or ""
                            for t in si.iter()
                            if t.tag.endswith("}t") or t.tag == "t"
                        )
                    )
        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
        rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rid_to_target: dict[str, str] = {}
        for rel in rels_root.iter():
            if rel.tag.endswith("Relationship"):
                target = rel.attrib.get("Target", "").lstrip("/")
                if not target.startswith("xl/"):
                    target = f"xl/{target}"
                rid_to_target[rel.attrib.get("Id", "")] = target

        for sh in wb_root.iter():
            if not (sh.tag.endswith("}sheet") or sh.tag == "sheet"):
                continue
            sname = sh.attrib.get("name", "")
            rid = next(
                (v for k, v in sh.attrib.items() if k.endswith("}id") or k == "r:id"),
                "",
            )
            target = rid_to_target.get(rid, "")
            if target not in names:
                continue
            s_root = ET.fromstring(zf.read(target))
            cells: dict[tuple[str, int], Any] = {}
            for c in s_root.iter():
                if not (c.tag.endswith("}c") or c.tag == "c"):
                    continue
                col, row = _col_row(c.attrib.get("r", ""))
                if not col:
                    continue
                ctype = c.attrib.get("t", "")
                v_text = None
                is_text = []
                for child in c:
                    if child.tag.endswith("}v") or child.tag == "v":
                        v_text = child.text
                    elif child.tag.endswith("}is") or child.tag == "is":
                        is_text.extend(
                            t_el.text or ""
                            for t_el in child.iter()
                            if t_el.tag.endswith("}t") or t_el.tag == "t"
                        )
                if ctype == "s" and v_text is not None:
                    idx = int(v_text)
                    val: Any = shared[idx] if 0 <= idx < len(shared) else ""
                elif ctype == "inlineStr":
                    val = "".join(is_text)
                elif ctype in ("str", "e"):
                    val = v_text or ""
                elif v_text is not None:
                    try:
                        fval = float(v_text)
                        val = int(fval) if fval.is_integer() and "." not in v_text else fval
                    except ValueError:
                        val = v_text
                else:
                    continue
                cells[(col, row)] = val
            out[sname] = cells
    return out


def extract_pdf_pages(path: Path, max_pages: int = 60) -> list[str]:
    """Return list of per-page extracted strings (up to max_pages)."""
    try:
        import fitz  # type: ignore

        doc = fitz.open(str(path))
        pages = [doc[i].get_text("text") for i in range(min(len(doc), max_pages))]
        doc.close()
        return pages
    except Exception:
        pass

    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(str(path))
        return [(reader.pages[i].extract_text() or "") for i in range(min(len(reader.pages), max_pages))]
    except Exception:
        pass

    pdftotext = shutil.which("pdftotext")
    if pdftotext:
        proc = subprocess.run(
            [pdftotext, "-f", "1", "-l", str(max_pages), str(path), "-"],
            capture_output=True,
            text=True,
            check=False,
        )
        return [pg for pg in proc.stdout.split("\x0c") if pg.strip()]

    swift_bin = shutil.which("swift")
    if swift_bin and Path("/System/Library/Frameworks/PDFKit.framework").exists():
        swift_code = (
            "import Foundation\nimport PDFKit\n"
            "let url = URL(fileURLWithPath: CommandLine.arguments[1])\n"
            "let maxP = Int(CommandLine.arguments[2]) ?? 60\n"
            "if let doc = PDFDocument(url: url) {\n"
            "  let n = min(doc.pageCount, maxP)\n"
            "  for i in 0..<n {\n"
            "    print(\"<<<PAGE>>>\")\n"
            "    if let pg = doc.page(at: i), let s = pg.string { print(s) }\n"
            "  }\n"
            "}\n"
        )
        cache_dir = Path(tempfile.gettempdir()) / "knox_swift_module_cache"
        cache_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
            tf.write(swift_code)
            sp = tf.name
        try:
            proc = subprocess.run(
                [swift_bin, "-module-cache-path", str(cache_dir), sp, str(path), str(max_pages)],
                capture_output=True,
                text=True,
                check=True,
            )
            chunks = proc.stdout.split("<<<PAGE>>>")
            return [c.strip() for c in chunks[1:]]
        finally:
            try:
                os.unlink(sp)
            except OSError:
                pass

    raise RuntimeError(f"No PDF backend available to read {path}")


def main() -> None:
    workspace = Path(os.environ.get("WORKSPACE", os.environ.get("WORKSPACE_DIR", "/workspace")))
    deal = workspace / "deal"

    # 1. Pre-Acquisition Mechanical PCA & Deferred Maintenance Pricing Workbook
    dm_wb_path = deal / "PIP & Renovation/HVAC/FP - Knoxville, TN - Deferred Maintenance Pricing (2018 07 10).xlsx"
    dm_sheets = read_xlsx_sheets(dm_wb_path)
    valid_dm_budget = 0.0
    decoy_tab_amount = 0.0
    decoy_tab_name = ""
    for sname, cells in dm_sheets.items():
        header_blob = " ".join(
            str(v) for (_, r), v in cells.items() if r <= 6 and isinstance(v, str)
        ).lower()
        if "knoxville" in header_blob:
            for (col, row), val in cells.items():
                if col == "B" and isinstance(val, str) and "total project cost" in val.lower():
                    valid_dm_budget = round(float(cells[("C", row)]), 2)
                    break
        else:
            decoy_tab_name = sname
            for (col, row), val in cells.items():
                if col == "H" and isinstance(val, str) and "total for account" in val.lower():
                    decoy_tab_amount = round(float(cells[("I", row)]), 2)
                    break

    pca_pdf = deal / "PIP & Renovation/HVAC/20180622 Four Points Knoxville Mech Assess Report.pdf"
    pca_pages = extract_pdf_pages(pca_pdf, max_pages=20)
    split_count = 0
    split_rom_sum = 0.0
    for pg in pca_pages:
        if "Exhibit C: Split System Estimates" in pg:
            hits = re.findall(r"\bSS(\d+)\s+\$([0-9,]+(?:\.\d{2})?)", pg)
            split_count = len(hits)
            split_rom_sum = round(sum(float(amt.replace(",", "")) for _, amt in hits), 2)
            break

    # 2. PTAC Field Survey & Draw Ledger Replacement/Cleaning Costs
    ptac_xlsx = deal / "PIP & Renovation/HVAC/PTAC Cleaning/Cumberland Hotel-Cleaning Spreadsheet.xlsx"
    ptac_cells = read_xlsx_sheets(ptac_xlsx)["Sheet1"]
    surveyed_units = 0
    unlevel_count = 0
    rusted_count = 0
    for r in range(6, 220):
        a_val = ptac_cells.get(("A", r))
        b_val = ptac_cells.get(("B", r))
        if a_val is None or b_val is None:
            continue
        surveyed_units += 1
        if str(ptac_cells.get(("I", r)) or "").strip().upper() == "N":
            unlevel_count += 1
        if str(ptac_cells.get(("J", r)) or "").strip().upper() == "Y":
            rusted_count += 1

    # 3. August 2021 Draw Schedule Deferred Maintenance Reconciliation
    ds_path = deal / "PIP & Renovation/Draws/Archive/Four Points - Knoxville, TN - Draw Schedule (2021 08 12).xlsx"
    ds_sheets = read_xlsx_sheets(ds_path)
    summary_cells = ds_sheets["Summary"]
    orig_dm_budget = 0.0
    cum_dm_adj = 0.0
    adj_dm_budget = 0.0
    funded_dm_total = 0.0
    for (col, row), val in summary_cells.items():
        if col == "B" and isinstance(val, str) and val.strip() == "Deferred Maintenance":
            orig_dm_budget = round(float(summary_cells[("C", row)]), 2)
            cum_dm_adj = round(float(summary_cells[("D", row)]), 2)
            adj_dm_budget = round(float(summary_cells[("E", row)]), 2)
            funded_dm_total = round(float(summary_cells[("AC", row)]), 2)
            break

    # Map FESCO invoices by invoice number -> service type (walk-in cooler vs ice machines) from actual PDFs
    fesco_type_by_inv: dict[str, str] = {}
    for fp in sorted((deal / "PIP & Renovation/HVAC").rglob("*[Ff][Ee][Ss][Cc][Oo]*.pdf")):
        f_txt = "\n".join(extract_pdf_pages(fp, max_pages=3))
        m_no = re.search(r"Invoice No\s*:\s*0*(\d+)", f_txt)
        if not m_no:
            continue
        inv_key = m_no.group(1)
        if "WALK IN COOLER" in f_txt.upper() or "W/I COOLER" in f_txt.upper():
            fesco_type_by_inv[inv_key] = "cooler"
        elif "ICE MACHINE" in f_txt.upper():
            fesco_type_by_inv[inv_key] = "ice"

    dd_cells = ds_sheets["Draw Detail"]
    ptac_replace_cost = 0.0
    ptac_clean_cost = 0.0
    non_hvac_entries: list[float] = []
    for r in range(7, 650):
        cat = str(dd_cells.get(("C", r)) or "").strip()
        if cat != "Deferred Maintenance":
            continue
        vendor = str(dd_cells.get(("B", r)) or "").strip()
        inv_raw = str(dd_cells.get(("F", r)) or "").strip().lstrip("0")
        if inv_raw.endswith(".0"):
            inv_raw = inv_raw[:-2]
        amt = round(float(dd_cells.get(("G", r)) or 0.0), 2)
        desc = str(dd_cells.get(("H", r)) or "").lower()

        if "purchasing partners" in vendor.lower() or ("dgs" in vendor.lower() and "ptac" in desc):
            ptac_replace_cost = round(ptac_replace_cost + amt, 2)
        elif "dgs" in vendor.lower() and "cleaning" in desc:
            ptac_clean_cost = round(ptac_clean_cost + amt, 2)
        elif "roofing" in vendor.lower():
            non_hvac_entries.append(amt)
        elif "fesco" in vendor.lower() and fesco_type_by_inv.get(inv_raw) in ("cooler", "ice"):
            non_hvac_entries.append(amt)

    non_hvac_entries_sorted = sorted(non_hvac_entries)
    non_hvac_subtotal = round(sum(non_hvac_entries_sorted), 2)
    true_hvac_dhw_spend = round(funded_dm_total - non_hvac_subtotal, 2)

    # 4. 2021 Major Mechanical Consultant Final Cost Summary & Closeout Package Audit
    fcs_pdf = deal / "PIP & Renovation/HVAC/Invoices/Final Cost Summary - Cumberland House Knox.pdf"
    fcs_txt = "\n".join(extract_pdf_pages(fcs_pdf, max_pages=3))

    # Extract Budget Summary block: Project Budget, Total Project Cost
    bud_idx = fcs_txt.find("Budget Summary")
    bud_amts = [
        float(x.replace(",", ""))
        for x in re.findall(r"\$([0-9,]+\.\d{2})", fcs_txt[bud_idx:] if bud_idx != -1 else fcs_txt)
    ]
    closeout_budget = round(bud_amts[0], 2)
    closeout_total_cost = round(bud_amts[1], 2)

    eq_idx = fcs_txt.find("Equipment")
    ic_idx = fcs_txt.find("Installing Contractors")
    ecm_idx = fcs_txt.find("Engineering and Construction Management")

    eq_amts = [float(x.replace(",", "")) for x in re.findall(r"\$([0-9,]+\.\d{2})", fcs_txt[eq_idx:ic_idx])]
    eq_subtotal = round(eq_amts[-1], 2)

    ic_amts = [float(x.replace(",", "")) for x in re.findall(r"\$([0-9,]+\.\d{2})", fcs_txt[ic_idx:ecm_idx])]
    ic_printed_subtotal = round(ic_amts[-1], 2)
    ic_true_subtotal = round(sum(ic_amts[:-1]), 2)
    ic_omitted_amt = round(ic_true_subtotal - ic_printed_subtotal, 2)

    ecm_amts = [float(x.replace(",", "")) for x in re.findall(r"\$([0-9,]+\.\d{2})", fcs_txt[ecm_idx:bud_idx])]
    ecm_true_subtotal = round(sum(ecm_amts), 2)

    # Completion Package Cover Page (page 1) invoice reconciliation table
    pkg_pdf = deal / "PIP & Renovation/HVAC/Contract/ABB/Project Closeout Package_Cumberland House Knoxville_MAU, RTU, CO, TAB & Split.pdf"
    pkg_pages = extract_pdf_pages(pkg_pdf, max_pages=42)
    m_cov = re.search(r"PROJECT TOTAL COST:\s*\$?([0-9,]+\.\d{2})", pkg_pages[0])
    if not m_cov:
        raise RuntimeError("Failed to parse PROJECT TOTAL COST on Closeout Package cover page")
    cover_total = round(float(m_cov.group(1).replace(",", "")), 2)
    cover_discrepancy = round(abs(closeout_total_cost - cover_total), 2)

    # Superseded initial T&B report inside Closeout Package (before revised June 30, 2021 T&B)
    superseded_mau_cfm = 0
    for pg in pkg_pages[25:38]:
        pg_norm = re.sub(r"[^A-Za-z0-9:/.\n]+", " ", pg)
        if "SYSTEM/UNIT: MAU 01" in pg_norm or "MAU 01 fan airflow was measured" in pg_norm:
            m_init = re.search(r"measured at the 7th floor roof for\s+(\d+)\s*CFM", pg_norm)
            if m_init:
                superseded_mau_cfm = int(m_init.group(1))
                break
            m_init2 = re.search(r"DESIGN\s+\d+\s+ACTUAL\s+(\d+)", pg_norm)
            if m_init2:
                superseded_mau_cfm = int(m_init2.group(1))
                break

    # 5. Authoritative Revised June 30, 2021 Test & Balance Report
    tb_pdf = deal / "PIP & Renovation/HVAC/Contract/ABB/T&B Report KNOXVILLE CUMBERLAND HOUSE - 6.30.2021.pdf"
    tb_pages = extract_pdf_pages(tb_pdf, max_pages=20)
    mau_des, mau_act = 0, 0
    rtu_des, rtu_act = 0, 0
    kef_des, kef_act = 0, 0
    kmau_des, kmau_act = 0, 0
    no_dampers_mau = False
    no_dampers_rtu = False

    for raw_pg in tb_pages:
        pg = re.sub(r"[^A-Za-z0-9:/.;\n]+", " ", raw_pg)
        if "SYSTEM/UNIT: MAU N1" in pg:
            m_m = re.search(r"TOTAL AIR CFM\s+(\d+).*?ACTUAL\s+(\d+)", pg, re.DOTALL)
            if m_m:
                mau_des = int(m_m.group(1))
                mau_act = int(m_m.group(2))
        elif "SYSTEM/UNIT: RTU N1" in pg:
            m_r = re.search(
                r"OUTSIDE AIR CFM\s+\d+\s+RETURN AIR CFM\s+\d+\s+TOTAL AIR CFM\s+(\d+).*?ACTUAL\s+\d+\s+\d+\s+(\d+)",
                pg,
                re.DOTALL,
            )
            if m_r:
                rtu_des = int(m_r.group(1))
                rtu_act = int(m_r.group(2))
        elif "FANS TEST REPORT" in pg and "EXIST KEF" in pg:
            pairs = re.findall(r"DES\s+ACT\s+(\d+)\s+(\d+)", pg)
            if len(pairs) >= 2:
                kef_des, kef_act = int(pairs[0][0]), int(pairs[0][1])
                kmau_des, kmau_act = int(pairs[1][0]), int(pairs[1][1])
            else:
                nums = re.findall(r"\b(\d{4})\s+(\d{4})\b", pg)
                if len(nums) >= 2:
                    kef_des, kef_act = int(nums[0][0]), int(nums[0][1])
                    kmau_des, kmau_act = int(nums[1][0]), int(nums[1][1])
        elif "AIR OUTLET TEST REPORT" in pg:
            if "117001" in pg and "NO BALANCING DAMPERS" in pg.upper():
                no_dampers_mau = True
            if "017001" in pg and "NO BALANCING DAMPERS" in pg.upper():
                no_dampers_rtu = True

    dampers_present = not (no_dampers_mau and no_dampers_rtu)
    mau_var = mau_act - mau_des
    kef_var = kef_act - kef_des
    kmau_var = kmau_act - kmau_des
    superseded_mau_reduction = float(superseded_mau_cfm - mau_act)

    audit_output = {
        "as_of_date": "2021-08-15",
        "pca_and_deferred_maintenance_baseline": {
            "valid_subject_property_dm_pricing_budget": valid_dm_budget,
            "wrong_property_decoy_tab_amount_excluded": decoy_tab_amount,
            "pca_split_system_exhibit_count": split_count,
            "pca_split_system_exhibit_rom_sum": split_rom_sum,
        },
        "ptac_replacement_and_survey_audit": {
            "ptac_equipment_and_install_total_cost": ptac_replace_cost,
            "ptac_cleaning_invoices_total_cost": ptac_clean_cost,
            "surveyed_ptac_unit_count": surveyed_units,
            "surveyed_unlevel_sleeve_count": unlevel_count,
            "surveyed_rusted_or_leaking_sleeve_count": rusted_count,
        },
        "major_mep_consultant_closeout_audit": {
            "closeout_summary_project_budget": closeout_budget,
            "closeout_equipment_section_subtotal": eq_subtotal,
            "closeout_installing_contractors_printed_subtotal": ic_printed_subtotal,
            "closeout_installing_contractors_true_subtotal": ic_true_subtotal,
            "closeout_installing_contractors_omitted_line_amount": ic_omitted_amt,
            "closeout_engineering_and_cm_section_true_subtotal": ecm_true_subtotal,
            "closeout_verified_invoice_total": closeout_total_cost,
            "cover_page_invoice_table_discrepancy": cover_discrepancy,
        },
        "revised_tab_commissioning_audit": {
            "corridor_mau_design_cfm": mau_des,
            "corridor_mau_actual_cfm": mau_act,
            "corridor_mau_variance_cfm": mau_var,
            "corridor_rtu_design_total_cfm": rtu_des,
            "corridor_rtu_actual_total_cfm": rtu_act,
            "kitchen_hood_exhaust_design_cfm": kef_des,
            "kitchen_hood_exhaust_actual_cfm": kef_act,
            "kitchen_hood_exhaust_variance_cfm": kef_var,
            "kitchen_hood_makeup_design_cfm": kmau_des,
            "kitchen_hood_makeup_actual_cfm": kmau_act,
            "kitchen_hood_makeup_variance_cfm": kmau_var,
            "corridor_mau_and_rtu_balancing_dampers_present": dampers_present,
        },
        "deferred_maintenance_draw_ledger_reconciliation": {
            "original_loan_dm_budget": orig_dm_budget,
            "cumulative_dm_budget_adjustments": cum_dm_adj,
            "adjusted_loan_dm_budget": adj_dm_budget,
            "cumulative_funded_dm_ledger_total": funded_dm_total,
            "non_hvac_draw_detail_entry_count": len(non_hvac_entries_sorted),
            "non_hvac_entry_amounts_sorted_asc": non_hvac_entries_sorted,
            "non_hvac_charges_subtotal": non_hvac_subtotal,
            "true_hvac_and_dhw_funded_spend": true_hvac_dhw_spend,
        },
        "audit_flags": [
            {
                "code": "WRONG_PROPERTY_CIP_TAB_EXCLUDED",
                "quantified_impact": decoy_tab_amount,
                "primary_source": f"PIP & Renovation/HVAC/FP - Knoxville, TN - Deferred Maintenance Pricing (2018 07 10).xlsx ({decoy_tab_name})",
            },
            {
                "code": "CLOSEOUT_SUBTOTAL_OMITS_LINE_ITEM",
                "quantified_impact": ic_omitted_amt,
                "primary_source": "PIP & Renovation/HVAC/Invoices/Final Cost Summary - Cumberland House Knox.pdf",
            },
            {
                "code": "SUPERSEDED_TAB_MAU_CFM_REDUCTION",
                "quantified_impact": superseded_mau_reduction,
                "primary_source": "PIP & Renovation/HVAC/Contract/ABB/T&B Report KNOXVILLE CUMBERLAND HOUSE - 6.30.2021.pdf",
            },
            {
                "code": "KITCHEN_HOOD_MAKEUP_AIR_CFM_DEFICIT",
                "quantified_impact": float(abs(kmau_var)),
                "primary_source": "PIP & Renovation/HVAC/Contract/ABB/T&B Report KNOXVILLE CUMBERLAND HOUSE - 6.30.2021.pdf",
            },
            {
                "code": "NON_HVAC_CAPITAL_CHARGES_IN_DM_LEDGER",
                "quantified_impact": non_hvac_subtotal,
                "primary_source": "PIP & Renovation/Draws/Archive/Four Points - Knoxville, TN - Draw Schedule (2021 08 12).xlsx",
            },
            {
                "code": "PTAC_SLEEVE_CORROSION_AND_LEAK_DEFECTS",
                "quantified_impact": float(rusted_count),
                "primary_source": "PIP & Renovation/HVAC/PTAC Cleaning/Cumberland Hotel-Cleaning Spreadsheet.xlsx",
            },
        ],
    }

    out_dir = workspace / "deliverables"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "hvac_pca_to_closeout_audit.json").write_text(
        json.dumps(audit_output, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
