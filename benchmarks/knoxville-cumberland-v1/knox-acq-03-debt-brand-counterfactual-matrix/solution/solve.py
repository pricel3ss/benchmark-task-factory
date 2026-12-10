#!/usr/bin/env python3
"""Runtime-computing reference oracle for knox-acq-03-debt-brand-counterfactual-matrix.

Computes 100% of deliverable values dynamically from /workspace/dataroom/ files with zero
hardcoded answer literals.
"""
from __future__ import annotations

import ctypes
import ctypes.util
import json
import os
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
DATAROOM = WORKSPACE / "dataroom"
OUT_PATH = WORKSPACE / "output/counterfactual_matrix.json"

NS_MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
NS_REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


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
                return [p for p in proc.stdout.split("\x0c") if p.strip()]
        except Exception:
            pass

    lib_objc = ctypes.util.find_library("objc")
    if lib_objc:
        objc = ctypes.cdll.LoadLibrary(lib_objc)
        ctypes.cdll.LoadLibrary("/System/Library/Frameworks/Foundation.framework/Foundation")
        ctypes.cdll.LoadLibrary("/System/Library/Frameworks/Quartz.framework/Quartz")
        objc.objc_getClass.restype = ctypes.c_void_p
        objc.objc_getClass.argtypes = [ctypes.c_char_p]
        objc.sel_registerName.restype = ctypes.c_void_p
        objc.sel_registerName.argtypes = [ctypes.c_char_p]

        def msg(obj: Any, sel: str, argtypes: list[Any] | None = None, restype: Any = ctypes.c_void_p, *args: Any) -> Any:
            fn = ctypes.CFUNCTYPE(restype, ctypes.c_void_p, ctypes.c_void_p, *(argtypes or []))(("objc_msgSend", objc))
            return fn(obj, objc.sel_registerName(sel.encode("utf-8")), *args)

        ns_string = objc.objc_getClass(b"NSString")
        ns_url = objc.objc_getClass(b"NSURL")
        pdf_doc_cls = objc.objc_getClass(b"PDFDocument")
        s_path = msg(ns_string, "stringWithUTF8String:", [ctypes.c_char_p], ctypes.c_void_p, str(pdf_path).encode("utf-8"))
        url = msg(ns_url, "fileURLWithPath:", [ctypes.c_void_p], ctypes.c_void_p, s_path)
        doc = msg(msg(pdf_doc_cls, "alloc"), "initWithURL:", [ctypes.c_void_p], ctypes.c_void_p, url)
        if doc:
            cnt = int(msg(doc, "pageCount", [], ctypes.c_ulong))
            out_pages: list[str] = []
            for idx in range(cnt):
                pg = msg(doc, "pageAtIndex:", [ctypes.c_ulong], ctypes.c_void_p, idx)
                ns_txt = msg(pg, "string")
                raw_ptr = msg(ns_txt, "UTF8String", [], ctypes.c_char_p) if ns_txt else None
                out_pages.append(raw_ptr.decode("utf-8", "replace") if raw_ptr else "")
            if sum(len(x.strip()) for x in out_pages) > 80:
                return out_pages

    raise RuntimeError(f"Unable to extract text from PDF: {pdf_path}")


def read_xlsm_sheet_values(xlsm_path: Path, sheet_name: str) -> dict[str, Any]:
    """Read cached cell values from a worksheet inside an .xlsm/.xlsx workbook via stdlib XML."""
    with zipfile.ZipFile(xlsm_path, "r") as zf:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            sroot = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sroot.findall(f"{NS_MAIN}si"):
                shared.append("".join((t.text or "") for t in si.iter(f"{NS_MAIN}t")))

        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rel_map = {r.attrib["Id"]: r.attrib["Target"] for r in rels}
        target_xml = None
        for sh in wb.iter(f"{NS_MAIN}sheet"):
            if sh.attrib.get("name") == sheet_name:
                rid = sh.attrib[f"{NS_REL}id"]
                tgt = rel_map[rid].lstrip("/")
                if not tgt.startswith("xl/"):
                    tgt = "xl/" + tgt
                target_xml = tgt
                break
        if target_xml is None:
            raise KeyError(f"Worksheet {sheet_name!r} not found in {xlsm_path}")

        sroot = ET.fromstring(zf.read(target_xml))
        cells: dict[str, Any] = {}
        for c in sroot.iter(f"{NS_MAIN}c"):
            ref = c.attrib.get("r", "")
            ctype = c.attrib.get("t", "")
            vel = c.find(f"{NS_MAIN}v")
            if vel is None or vel.text is None:
                continue
            raw_v = vel.text
            if ctype == "s":
                cells[ref] = shared[int(raw_v)]
            else:
                try:
                    cells[ref] = float(raw_v)
                except ValueError:
                    cells[ref] = raw_v
        return cells


def level_monthly_pmt(annual_rate_dec: float, amort_years: int, principal: float) -> float:
    """Compute level monthly mortgage payment PMT(rate/12, years*12, principal)."""
    r = annual_rate_dec / 12.0
    n = int(round(amort_years * 12))
    factor = (1.0 + r) ** n
    return principal * (r * factor) / (factor - 1.0)


def parse_money(s: str) -> float:
    return float(s.replace(",", "").replace("$", "").strip())


def parse_cbre_appraisal(appraisal_pdf: Path) -> dict[str, float]:
    """Parse the four Fee Simple market value conclusions from CBRE's appraisal report."""
    pages = extract_pdf_pages(appraisal_pdf)
    joined_exec = "\n".join(pages[:18])

    m_asis = re.search(
        r"AS\s+IS\s+VALUE\s+ALLOCATION[\s\S]{0,220}?As\s+Is\s+Value\s+\$([\d,]+)",
        joined_exec,
        re.I,
    )
    m_fp_stab = re.search(
        r"AS\s+COMPLETE\s*&\s*STABILIZED\s+VALUE\s+ALLOCATION\s*\(Four\s+Points[^)]*\)[\s\S]{0,240}?"
        r"As\s+Complete\s*&\s*Stabilized\s+Value\s+\$([\d,]+)",
        joined_exec,
        re.I,
    )
    m_tap_comp = re.search(
        r"AS\s+COMPLETE\s+VALUE\s+ALLOCATION\s*\(Tapestry[^)]*\)[\s\S]{0,220}?"
        r"As\s+Complete\s+Value\s+\$([\d,]+)",
        joined_exec,
        re.I,
    )
    m_tap_stab = re.search(
        r"AS\s+STABILIZED\s+VALUE\s+ALLOCATION\s*\(Tapestry[^)]*\)[\s\S]{0,220}?"
        r"As\s+Stabilized\s+Value\s+\$([\d,]+)",
        joined_exec,
        re.I,
    )
    if not (m_asis and m_fp_stab and m_tap_comp and m_tap_stab):
        raise RuntimeError("Failed to parse all 4 value allocation blocks from CBRE Appraisal")

    return {
        "as_is": parse_money(m_asis.group(1)),
        "fp_stabilized": parse_money(m_fp_stab.group(1)),
        "tap_complete": parse_money(m_tap_comp.group(1)),
        "tap_stabilized": parse_money(m_tap_stab.group(1)),
    }


def parse_poer_schedule(poer_pdf: Path) -> dict[str, Any]:
    """Parse POER 5-year Most Probable tax schedule (2018-2022) and internal CapEx premise."""
    p1 = extract_pdf_pages(poer_pdf)[0]
    has_capex = bool(re.search(r"Capital\s+Expenditures\s*:\s*\$?\s*[\d,]+", p1, re.I))
    taxes: list[float] = []
    tuple_re = re.compile(r"\$([\d,]+)\s+\$([\d,]+)\s+(\d+\.\d{4})\s+\$([\d,]+)\s+\$([\d,]+)")
    for line in p1.splitlines():
        if re.match(r"^\s*Most\s+Probable\b", line, re.I):
            for tm in tuple_re.finditer(line):
                taxes.append(parse_money(tm.group(4)))
    if len(taxes) != 5:
        raise RuntimeError(f"Expected 5 annual Most Probable tax values in {poer_pdf}, got {taxes}")
    return {
        "path": poer_pdf,
        "has_conversion_capex": has_capex,
        "annual_taxes_2018_2022": taxes,
        "five_year_total": sum(taxes),
        "tax_2021": taxes[3],
    }


def parse_sbt_executed_commitment(sbt_pdf: Path) -> dict[str, float]:
    """Extract sizing caps, loan pricing, covenant, DM draw cap, and Exhibit B cost from SBT Executed Commitment."""
    pages = extract_pdf_pages(sbt_pdf)
    full = "\n".join(pages)

    m_cost = re.search(r"TOTAL\s+PROJECT\s+COST\s*:\s*\$([\d,]+)", full, re.I)
    m_loan = re.search(
        r"LOAN\s+AMOUNT\s*:\s*The\s+lesser\s+of\s+\$([\d,]+)\s*,\s*(\d+(?:\.\d+)?)%\s*Loan\s+to\s+Cost\s+or\s+(\d+(?:\.\d+)?)%\s*Loan\s+to\s+Stabilized\s+Value",
        full,
        re.I,
    )
    m_dm = re.search(r"Deferred\s+Mainten\w*\s+Costs[\s\S]{0,600}?Total\s+Project\s+Cost\s+([\d,]+)", full, re.I)
    m_dscr = re.search(r"achieve\s+a\s+(\d+\.\d+)x\s+DSCR", full, re.I)
    m_rate = re.search(r"FIXED\s+RATE\s+INTEREST\s+RATE\s*:\s*(\d+(?:\.\d+)?)%", full, re.I)
    m_repay = re.search(
        r"(\d+)\s+months\s+interest\s+only\s+followed\s+by\s+monthly\s+principal\s+and\s+interest\s+payments\s+based\s+on\s+a\s+(\d+)\s+year\s+amortization",
        full,
        re.I,
    )
    m_orig = re.search(
        r"Loan\s+Origination\s+Fee[\s\S]{0,220}?\$([\d,]+)\s*\(\s*(\d+(?:\.\d+)?)%\s*\)",
        full,
        re.I,
    )
    if not (m_cost and m_loan and m_dm and m_dscr and m_rate and m_repay and m_orig):
        raise RuntimeError("Failed to parse required terms from executed SBT Commitment Letter")

    return {
        "approved_total_cost_usd": parse_money(m_cost.group(1)),
        "facility_dollar_cap_usd": parse_money(m_loan.group(1)),
        "max_ltc_dec": float(m_loan.group(2)) / 100.0,
        "max_ltv_dec": float(m_loan.group(3)) / 100.0,
        "pre_fa_dm_draw_cap_usd": parse_money(m_dm.group(1)),
        "dscr_covenant_min": float(m_dscr.group(1)),
        "fixed_rate_dec": float(m_rate.group(1)) / 100.0,
        "io_months": float(m_repay.group(1)),
        "amort_years": int(m_repay.group(2)),
        "orig_fee_on_max_loan_usd": parse_money(m_orig.group(1)),
        "orig_fee_dec": float(m_orig.group(2)) / 100.0,
    }


def parse_august_cmbs_schedule(defeasance_june_pdf: Path) -> dict[str, float]:
    """Extract post-August-payment 2014 CMBS OPB and monthly debt service from the June 2018 defeasance calculation."""
    txt = "\n".join(extract_pdf_pages(defeasance_june_pdf))
    m_opb = re.search(r"Outstanding\s+Principal\s+Balance\s*\(OPB\)\s*\$([\d,]+\.\d{2})", txt, re.I)
    m_mds = re.search(r"Monthly\s+Debt\s+Service\s*:\s*\$([\d,]+\.\d{2})", txt, re.I)
    if not (m_opb and m_mds):
        raise RuntimeError(f"Failed to parse OPB and Monthly Debt Service from {defeasance_june_pdf}")
    return {
        "opb_aug_usd": parse_money(m_opb.group(1)),
        "monthly_ds_pdf_usd": parse_money(m_mds.group(1)),
    }


def parse_psa_purchase_price(psa_pdf: Path) -> float:
    """Verify executed PSA contract purchase price dynamically."""
    pages = extract_pdf_pages(psa_pdf)
    joined = "\n".join(pages)
    m = re.search(
        r"Section\s+\d+\.\d+\s+Purchase\s+Price[\s\S]{0,400}?\(\$([\d,]+(?:\.\d{2})?)\)",
        joined,
        re.I,
    )
    if not m:
        raise RuntimeError("Unable to extract Purchase Price from executed PSA")
    return parse_money(m.group(1))


def find_latest_workbook(archive_dir: Path, predicate: Any) -> Path:
    """Find the chronologically latest .xlsm workbook in Model/Archive matching predicate(filename)."""
    matches: list[tuple[tuple[int, int, int], str, Path]] = []
    for p in sorted(archive_dir.glob("*.xlsm")) + sorted(archive_dir.glob("*.XLSM")):
        name = p.name
        if not predicate(name):
            continue
        dm = re.search(r"\((\d{4})\s+(\d{2})\s+(\d{2})\)", name)
        dt_key = (int(dm.group(1)), int(dm.group(2)), int(dm.group(3))) if dm else (0, 0, 0)
        matches.append((dt_key, name, p))
    if not matches:
        raise FileNotFoundError("No matching workbook found in Model/Archive")
    matches.sort(key=lambda x: (x[0], x[1]))
    return matches[-1][2]


def main() -> None:
    # 1. Locate authoritative dataroom inputs dynamically
    psa_pdf = next((DATAROOM / "PSA").glob("*PSA*2018 05 29*Executed*.pdf"))
    appraisal_pdf = next((DATAROOM / "Due Diligence/Third Parties/Appraisal").glob("*.pdf"))
    sbt_exec_pdf = next((DATAROOM / "Lender/SBT Loan").glob("*Commitment Letter*Executed*.pdf"))
    defeasance_pdfs = sorted((DATAROOM / "Due Diligence/Sellers Debt").glob("*Defeasance (*).pdf"))
    defeasance_latest_pdf = defeasance_pdfs[-1]

    poer_dir = DATAROOM / "Due Diligence/Third Parties/POER"
    poer_parsed = [parse_poer_schedule(p) for p in sorted(poer_dir.glob("*.pdf"))]
    retain_poer = next(x for x in poer_parsed if not x["has_conversion_capex"])
    conv_poer_named = next(
        x for x in poer_parsed if x["has_conversion_capex"] and "tapestry" in x["path"].name.lower()
    )
    misnamed_poer = next(
        x for x in poer_parsed if x["has_conversion_capex"] and "four point" in x["path"].name.lower()
    )

    archive_dir = DATAROOM / "Model/Archive"
    wb_fp_assume = find_latest_workbook(
        archive_dir, lambda n: "four points assume" in n.lower()
    )
    wb_fp_cbre_def = find_latest_workbook(
        archive_dir, lambda n: "cbre model" in n.lower() and "four points defease" in n.lower()
    )
    wb_tap_cbre_def = find_latest_workbook(
        archive_dir, lambda n: "cbre model" in n.lower() and "tapestry" in n.lower()
    )

    # 2. Extract core parameters
    psa_pp = parse_psa_purchase_price(psa_pdf)
    cbre_vals = parse_cbre_appraisal(appraisal_pdf)
    sbt = parse_sbt_executed_commitment(sbt_exec_pdf)
    cmbs_aug = parse_august_cmbs_schedule(defeasance_latest_pdf)

    retain_ltv_cap = sbt["max_ltv_dec"] * cbre_vals["fp_stabilized"]
    conv_ltv_cap = sbt["max_ltv_dec"] * cbre_vals["tap_stabilized"]

    # 3. Extract baseline workbook sheets
    fp_assump_sh = read_xlsm_sheet_values(wb_fp_assume, "Assumptions")
    fp_cmbs_amort_sh = read_xlsm_sheet_values(wb_fp_assume, "CMBS Amort Table")

    fp_cbre_assump = read_xlsm_sheet_values(wb_fp_cbre_def, "Assumptions")
    fp_cbre_cf = read_xlsm_sheet_values(wb_fp_cbre_def, "CF Analysis - Input")

    tap_cbre_assump = read_xlsm_sheet_values(wb_tap_cbre_def, "Assumptions")
    tap_cbre_reno = read_xlsm_sheet_values(wb_tap_cbre_def, "Renovation & AP")
    tap_cbre_cf = read_xlsm_sheet_values(wb_tap_cbre_def, "CF Analysis - Input")
    tap_cbre_scen = read_xlsm_sheet_values(wb_tap_cbre_def, "Scenarios")

    # Verify contract purchase price alignment
    if abs(float(fp_cbre_assump["D8"]) - psa_pp) > 1.0:
        raise RuntimeError("Workbook purchase price mismatch against executed PSA")

    # CMBS exact monthly payment from CMBS Amort Table D10 (unrounded PMT) -> 12 months
    cmbs_monthly_pmt = float(fp_cmbs_amort_sh["D10"])
    cmbs_annual_ds = 12.0 * cmbs_monthly_pmt
    cmbs_locked_opb = cmbs_aug["opb_aug_usd"]

    # Operating Year-3 (AE column in CF Analysis - Input) EBITDA, Tax, and NOI
    fp_yr3_ebitda = float(fp_cbre_cf["AE61"])
    fp_yr3_wb_tax = float(fp_cbre_cf["AE65"])
    fp_yr3_wb_noi = float(fp_cbre_cf["AE67"])
    fp_yr3_poer_noi = fp_yr3_ebitda - retain_poer["tax_2021"]
    fp_yr3_tax_overstatement = fp_yr3_wb_tax - retain_poer["tax_2021"]

    tap_yr3_ebitda = float(tap_cbre_cf["AE61"])
    tap_yr3_wb_noi = float(tap_cbre_cf["AE67"])
    tap_yr3_poer_noi = tap_yr3_ebitda - conv_poer_named["tax_2021"]

    # 4. Branch 1: keep_fp_assume_cmbs
    fp_assume_non_loan_uses = sum(
        float(fp_assump_sh.get(f"D{r}", 0.0)) for r in range(8, 16)
    )
    fp_assume_fee_rate = float(fp_assump_sh["B16"]) + float(fp_assump_sh["B17"])
    b1_loan = cmbs_locked_opb
    b1_cost = fp_assume_non_loan_uses + fp_assume_fee_rate * b1_loan
    b1_equity = b1_cost - b1_loan
    b1_ltc = b1_loan / b1_cost
    b1_ds = cmbs_annual_ds
    b1_dscr = fp_yr3_poer_noi / b1_ds

    # 5. Branch 2: keep_fp_defease_sbt
    fp_def_non_loan_uses = sum(
        float(fp_cbre_assump.get(f"D{r}", 0.0)) for r in range(8, 16)
    )
    fp_def_placement_rate = float(fp_cbre_assump["B17"])
    sbt_total_fee_rate = sbt["orig_fee_dec"] + fp_def_placement_rate

    # Check which SBT prong binds on Keep Four Points
    # Prong 1: facility_dollar_cap_usd; Prong 2: 70% LTC; Prong 3: 65% As-Stabilized LTV
    naive_b2_circ_loan = (sbt["max_ltc_dec"] * fp_def_non_loan_uses) / (
        1.0 - sbt["max_ltc_dec"] * sbt_total_fee_rate
    )
    b2_prongs = {
        "facility_dollar_cap": sbt["facility_dollar_cap_usd"],
        "ltc_percentage_cap": naive_b2_circ_loan,
        "as_stabilized_ltv_cap": retain_ltv_cap,
    }
    b2_constraint = min(b2_prongs, key=lambda k: b2_prongs[k])
    b2_loan = b2_prongs[b2_constraint]
    b2_cost = fp_def_non_loan_uses + sbt_total_fee_rate * b2_loan
    b2_equity = b2_cost - b2_loan
    b2_ltc = b2_loan / b2_cost
    b2_ds = 12.0 * level_monthly_pmt(sbt["fixed_rate_dec"], sbt["amort_years"], b2_loan)
    b2_dscr = fp_yr3_poer_noi / b2_ds

    retain_naive_ltc_loan = sbt["max_ltc_dec"] * b2_cost
    retain_naive_ltc_variance = retain_naive_ltc_loan - b2_loan

    # 6. Branch 3: tapestry_assume_cmbs
    # Zero out CMBS Defeasance line item (C34) in June CBRE Tapestry Renovation & AP sheet and recompute contingency
    tap_const = float(tap_cbre_reno["C14"])
    tap_ffe = float(tap_cbre_reno["C29"])
    tap_prof_ex_def = (
        float(tap_cbre_reno["C31"])
        + float(tap_cbre_reno["C32"])
        + float(tap_cbre_reno["C33"])
        + float(tap_cbre_reno["C35"])
    )
    tap_cont_rate = float(tap_cbre_reno["B37"])
    tap_reno_assume = (tap_const + tap_ffe + tap_prof_ex_def) * (1.0 + tap_cont_rate)

    tap_other_fixed_uses = sum(
        float(tap_cbre_assump.get(f"D{r}", 0.0)) for r in (8, 10, 11, 12, 13, 14, 15)
    )
    tap_assume_fee_rate = float(fp_assump_sh["B16"]) + float(tap_cbre_assump["B17"])
    b3_loan = cmbs_locked_opb
    b3_cost = tap_other_fixed_uses + tap_reno_assume + tap_assume_fee_rate * b3_loan
    b3_equity = b3_cost - b3_loan
    b3_ltc = b3_loan / b3_cost
    b3_ds = cmbs_annual_ds
    b3_dscr = tap_yr3_poer_noi / b3_ds

    # 7. Branch 4: tapestry_defease_sbt (Bank-Approved Exhibit B Cost Budget)
    b4_cost = sbt["approved_total_cost_usd"]
    b4_prongs = {
        "facility_dollar_cap": sbt["facility_dollar_cap_usd"],
        "ltc_percentage_cap": sbt["max_ltc_dec"] * b4_cost,
        "as_stabilized_ltv_cap": conv_ltv_cap,
    }
    b4_constraint = min(b4_prongs, key=lambda k: b4_prongs[k])
    b4_loan = b4_prongs[b4_constraint]
    b4_equity = b4_cost - b4_loan
    b4_ltc = b4_loan / b4_cost
    b4_ds = 12.0 * level_monthly_pmt(sbt["fixed_rate_dec"], sbt["amort_years"], b4_loan)
    b4_dscr = tap_yr3_poer_noi / b4_ds

    # 8. Audit flag dollar impacts
    equity_starvation_delta = b3_equity - b4_equity
    poer_five_yr_delta = misnamed_poer["five_year_total"] - retain_poer["five_year_total"]
    june_wb_orig_fee_dec = float(tap_cbre_scen["D27"])
    orig_fee_variance_on_max_loan = (
        june_wb_orig_fee_dec * sbt["facility_dollar_cap_usd"] - sbt["orig_fee_on_max_loan_usd"]
    )

    rel = lambda p: p.relative_to(DATAROOM).as_posix()

    branch_metrics = {
        "keep_fp_assume_cmbs": (True, fp_yr3_poer_noi, b1_equity, b1_dscr),
        "keep_fp_defease_sbt": (b2_dscr >= sbt["dscr_covenant_min"], fp_yr3_poer_noi, b2_equity, b2_dscr),
        "tapestry_assume_cmbs": (True, tap_yr3_poer_noi, b3_equity, b3_dscr),
        "tapestry_defease_sbt": (b4_dscr >= sbt["dscr_covenant_min"], tap_yr3_poer_noi, b4_equity, b4_dscr),
    }
    eligible_branches = [k for k, (ok, _, _, _) in branch_metrics.items() if ok]
    selected_branch = max(
        eligible_branches,
        key=lambda k: (
            branch_metrics[k][1] / branch_metrics[k][2],
            branch_metrics[k][1],
            -branch_metrics[k][2],
        ),
    )
    selected_dscr = branch_metrics[selected_branch][3]

    output = {
        "appraisal_and_ltv_caps": {
            "as_is_value_usd": round(cbre_vals["as_is"], 2),
            "retain_flag_as_stabilized_value_usd": round(cbre_vals["fp_stabilized"], 2),
            "conversion_as_complete_value_usd": round(cbre_vals["tap_complete"], 2),
            "conversion_as_stabilized_value_usd": round(cbre_vals["tap_stabilized"], 2),
            "retain_flag_senior_ltv_cap_usd": round(retain_ltv_cap, 2),
            "conversion_senior_ltv_cap_usd": round(conv_ltv_cap, 2),
        },
        "poer_tax_reconciliation": {
            "retain_flag_five_year_tax_total_usd": round(retain_poer["five_year_total"], 2),
            "conversion_five_year_tax_total_usd": round(conv_poer_named["five_year_total"], 2),
            "five_year_conversion_tax_increase_usd": round(
                conv_poer_named["five_year_total"] - retain_poer["five_year_total"], 2
            ),
            "retain_flag_yr3_workbook_vs_consultant_tax_overstatement_usd": round(
                fp_yr3_tax_overstatement, 2
            ),
        },
        "branches": {
            "keep_fp_assume_cmbs": {
                "total_project_cost_usd": round(b1_cost, 2),
                "binding_sizing_constraint": "locked_cmbs_opb",
                "max_loan_usd": round(b1_loan, 2),
                "sponsor_equity_usd": round(b1_equity, 2),
                "effective_ltc_ratio_decimal": round(b1_ltc, 4),
                "yr3_cbre_model_noi_usd": round(fp_yr3_wb_noi, 2),
                "yr3_tax_normalized_noi_usd": round(fp_yr3_poer_noi, 2),
                "yr3_annual_debt_service_usd": round(b1_ds, 2),
                "yr3_dscr": round(b1_dscr, 4),
            },
            "keep_fp_defease_sbt": {
                "total_project_cost_usd": round(b2_cost, 2),
                "binding_sizing_constraint": b2_constraint,
                "max_loan_usd": round(b2_loan, 2),
                "sponsor_equity_usd": round(b2_equity, 2),
                "effective_ltc_ratio_decimal": round(b2_ltc, 4),
                "yr3_cbre_model_noi_usd": round(fp_yr3_wb_noi, 2),
                "yr3_tax_normalized_noi_usd": round(fp_yr3_poer_noi, 2),
                "yr3_annual_debt_service_usd": round(b2_ds, 2),
                "yr3_dscr": round(b2_dscr, 4),
            },
            "tapestry_assume_cmbs": {
                "total_project_cost_usd": round(b3_cost, 2),
                "binding_sizing_constraint": "locked_cmbs_opb",
                "max_loan_usd": round(b3_loan, 2),
                "sponsor_equity_usd": round(b3_equity, 2),
                "effective_ltc_ratio_decimal": round(b3_ltc, 4),
                "yr3_cbre_model_noi_usd": round(tap_yr3_wb_noi, 2),
                "yr3_tax_normalized_noi_usd": round(tap_yr3_poer_noi, 2),
                "yr3_annual_debt_service_usd": round(b3_ds, 2),
                "yr3_dscr": round(b3_dscr, 4),
            },
            "tapestry_defease_sbt": {
                "total_project_cost_usd": round(b4_cost, 2),
                "binding_sizing_constraint": b4_constraint,
                "max_loan_usd": round(b4_loan, 2),
                "sponsor_equity_usd": round(b4_equity, 2),
                "effective_ltc_ratio_decimal": round(b4_ltc, 4),
                "yr3_cbre_model_noi_usd": round(tap_yr3_wb_noi, 2),
                "yr3_tax_normalized_noi_usd": round(tap_yr3_poer_noi, 2),
                "yr3_annual_debt_service_usd": round(b4_ds, 2),
                "yr3_dscr": round(b4_dscr, 4),
            },
        },
        "ic_decision": {
            "selected_branch": selected_branch,
            "selected_branch_clears_amortizing_dscr_covenant": bool(
                selected_dscr >= sbt["dscr_covenant_min"]
            ),
            "pre_franchise_agreement_dm_draw_cap_usd": round(sbt["pre_fa_dm_draw_cap_usd"], 2),
            "retain_flag_naive_ltc_loan_usd": round(retain_naive_ltc_loan, 2),
            "retain_flag_naive_ltc_minus_binding_loan_usd": round(retain_naive_ltc_variance, 2),
        },
        "audit_flags": [
            {
                "flag_code": "cmbs_assumption_equity_starvation_on_conversion",
                "source_files": [
                    rel(defeasance_latest_pdf),
                    rel(wb_tap_cbre_def),
                    rel(sbt_exec_pdf),
                ],
                "dollar_impact_usd": round(equity_starvation_delta, 2),
                "explanation": (
                    "Assuming Seller's locked 2014 CMBS loan prohibits subordinate debt and caps senior proceeds "
                    "at the post-August-payment balance, requiring incremental sponsor equity on the conversion path "
                    "relative to the executed senior construction/bridge commitment."
                ),
            },
            {
                "flag_code": "misnamed_tax_forecast_applies_conversion_schedule",
                "source_files": [
                    rel(misnamed_poer["path"]),
                    rel(retain_poer["path"]),
                    rel(conv_poer_named["path"]),
                ],
                "dollar_impact_usd": round(poer_five_yr_delta, 2),
                "explanation": (
                    "The file named Four Point RE Tax Forecast - UPDATED embeds the conversion capital-expenditure "
                    "reassessment schedule rather than the retain-flag tax forecast, overstating five-year Most Probable "
                    "retain-flag real-estate taxes."
                ),
            },
            {
                "flag_code": "preliminary_workbook_vs_executed_commitment_fee_variance",
                "source_files": [
                    rel(wb_tap_cbre_def),
                    rel(sbt_exec_pdf),
                ],
                "dollar_impact_usd": round(orig_fee_variance_on_max_loan, 2),
                "explanation": (
                    "The late-June CBRE conversion workbook carries a stale higher loan-origination-fee percentage "
                    "and placeholder interest rate relative to the executed July senior commitment letter."
                ),
            },
            {
                "flag_code": "retain_flag_senior_ltv_cap_binds_below_ltc",
                "source_files": [
                    rel(appraisal_pdf),
                    rel(sbt_exec_pdf),
                    rel(wb_fp_cbre_def),
                ],
                "dollar_impact_usd": round(retain_naive_ltc_variance, 2),
                "explanation": (
                    "Under the executed senior commitment's three-prong sizing rule, the As-Stabilized LTV cap on "
                    "the appraised retain-flag value binds well below naive LTC percentage sizing."
                ),
            },
        ],
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
