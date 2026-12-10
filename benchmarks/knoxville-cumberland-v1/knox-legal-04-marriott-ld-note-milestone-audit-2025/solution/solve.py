#!/usr/bin/env python3
"""Computing oracle for knox-legal-04-marriott-ld-note-milestone-audit-2025.

Parses the executed Oct 31, 2019 Termination Agreement & Promissory Note, the unexecuted
Oct 24, 2019 Legal/ draft decoys, the 2018-08-16 Executed Assignment & Assumption (Exhibit I
Guarantee), the Senior Deed of Trust, and the staged Sponsor Pipeline Schedule (.xlsx)
to compute every deliverable value dynamically at runtime.
"""
from __future__ import annotations

import calendar
import ctypes
import datetime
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
OUT_JSON = WORKSPACE / "deliverables/marriott_note_payoff_audit.json"
OUT_MD = WORKSPACE / "deliverables/guarantor_liability_memo.md"
T0_DATE = datetime.date(2025, 8, 15)

MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
}

WORD_NUMS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eighteen": 18,
}


def extract_pdf_text(pdf_path: Path) -> str:
    """Universal PDF text extractor (PyMuPDF -> pypdf -> pdftotext -> macOS PDFKit -> stdlib Flate)."""
    try:
        import fitz  # type: ignore

        doc = fitz.open(str(pdf_path))
        txt = "\n".join(page.get_text("text") for page in doc)
        if len(txt.strip()) > 60:
            return txt
    except Exception:
        pass

    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(str(pdf_path))
        txt = "\n".join((p.extract_text() or "") for p in reader.pages)
        if len(txt.strip()) > 60:
            return txt
    except Exception:
        pass

    if shutil.which("pdftotext"):
        try:
            proc = subprocess.run(
                ["pdftotext", "-layout", str(pdf_path), "-"],
                capture_output=True,
                text=True,
                timeout=20,
            )
            if proc.returncode == 0 and len(proc.stdout.strip()) > 60:
                return proc.stdout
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
                        txt = raw.decode("utf-8", "ignore")
                        if len(txt.strip()) > 40:
                            return txt
        except Exception:
            pass

    data = pdf_path.read_bytes()
    chunks: list[str] = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S):
        raw = m.group(1)
        try:
            dec = zlib.decompress(raw)
        except Exception:
            dec = raw
        parts = [
            sm.group(1).replace(rb"\(", b"(").replace(rb"\)", b")").replace(rb"\\", b"\\").decode("latin-1", "ignore")
            for sm in re.finditer(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)", dec)
        ]
        if parts:
            chunks.append("".join(parts))
    return "\n".join(chunks)


def col_to_idx(col_str: str) -> int:
    idx = 0
    for ch in col_str:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def read_xlsx_rows(xlsx_path: Path) -> dict[str, list[dict[str, object]]]:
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
        out: dict[str, list[dict[str, object]]] = {}
        for sh in wb.findall(f".//{ns}sheet"):
            name = sh.attrib["name"]
            target = rid_map[sh.attrib[f"{rel_ns}id"]]
            if not target.startswith("xl/"):
                target = f"xl/{target}"
            sxml = ET.fromstring(zf.read(target))
            grid: dict[int, dict[int, object]] = {}
            for c in sxml.findall(f".//{ns}c"):
                m = re.match(r"^([A-Z]+)(\d+)$", c.attrib["r"])
                if not m:
                    continue
                ci = col_to_idx(m.group(1))
                ri = int(m.group(2))
                ctype = c.attrib.get("t", "")
                vel = c.find(f"{ns}v")
                iel = c.find(f"{ns}is")
                val: object = ""
                if ctype == "s" and vel is not None and vel.text is not None:
                    val = shared[int(vel.text)]
                elif ctype == "inlineStr" and iel is not None:
                    val = "".join(t.text or "" for t in iel.iter(f"{ns}t"))
                elif vel is not None and vel.text is not None:
                    try:
                        fval = float(vel.text)
                        val = int(fval) if fval.is_integer() else fval
                    except ValueError:
                        val = vel.text
                grid.setdefault(ri, {})[ci] = val
            if not grid:
                out[name] = []
                continue
            headers = {ci: str(v).strip() for ci, v in grid[min(grid)].items()}
            records: list[dict[str, object]] = []
            for ri in sorted(grid):
                if ri == min(grid):
                    continue
                rec = {headers[ci]: grid[ri].get(ci, "") for ci in headers}
                if any(str(v).strip() for v in rec.values()):
                    records.append(rec)
            out[name] = records
    return out


def parse_long_date(text: str) -> datetime.date:
    m = re.search(
        r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s*(\d{4})",
        text,
        re.I,
    )
    if not m:
        raise RuntimeError(f"Could not parse long date from: {text!r}")
    return datetime.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2)))


def add_calendar_months(dt: datetime.date, months: int) -> datetime.date:
    y = dt.year + (dt.month - 1 + months) // 12
    m = (dt.month - 1 + months) % 12 + 1
    d = min(dt.day, calendar.monthrange(y, m)[1])
    return datetime.date(y, m, d)


def parse_money(s: str) -> float:
    return float(s.replace(",", "").replace("$", "").strip())


def main() -> None:
    # 1. Parse Executed Termination Agreement (2019-10-31)
    ta_pdf = DATAROOM / "Franchise/Marriott/Termination/FP Knoxville Cumberland House, TN - TA (Executed) - 2019_10_31.pdf"
    ta_txt = " ".join(extract_pdf_text(ta_pdf).split())

    m_exec = re.search(r'entered into as of\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})\s*\(the\s*[“"]Execution Date[”"]\)', ta_txt, re.I)
    m_dep = re.search(r'terminated as of 11:59 p\.m\. on\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})\s*\(the\s*[“"]Termination Date[”"]\)', ta_txt, re.I)
    m_def_fee = re.search(
        r'\$([0-9,]+)\s*\(the\s*[“"]Deferred Fee[”"]\)\s*on or before\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})\s*\(the\s*[“"]Outside Due Date[”"]\)',
        ta_txt,
        re.I,
    )
    # Note: PDF layout sometimes places "(1) 2021 (the Milestone 1 Date): Each Qualifying Application must be submitted no later than by December 2,"
    m_m1_std = re.search(r'submitted no later than by\s+([A-Za-z]+\s+\d{1,2},\s*\d{4})\s*\(the\s*[“"]Milestone 1 Date[”"]\)', ta_txt, re.I)
    m_m1_split = re.search(r'(\d{4})\s*\(the\s*[“"]Milestone 1 Date[”"]\).*?submitted no later than by\s+([A-Za-z]+)\s+(\d{1,2})', ta_txt, re.I)
    m_44 = re.search(r'[“"]Milestone 2 Date[”"].*?earlier of\s*\(i\)\s*(\d+)\s*months after submission', ta_txt, re.I)
    if not (m_exec and m_dep and m_def_fee and (m_m1_std or m_m1_split) and m_44):
        raise RuntimeError("Failed to parse core dates/parameters from Executed Termination Agreement")

    exec_date = parse_long_date(m_exec.group(1))
    dep_date = parse_long_date(m_dep.group(1))
    note_face_usd = parse_money(m_def_fee.group(1))
    outside_due_date = parse_long_date(m_def_fee.group(2))
    if m_m1_std:
        milestone_1_date = parse_long_date(m_m1_std.group(1))
    else:
        assert m_m1_split is not None
        milestone_1_date = datetime.date(int(m_m1_split.group(1)), MONTHS[m_m1_split.group(2).lower()], int(m_m1_split.group(3)))
    max_months_to_open = int(m_44.group(1))

    # Extract explicit step-down dollar figures from Section 4(b)(1)(B), 4(b)(1)(C), and 4(b)(2)(C)
    m_b1b = re.search(r"only one Qualifying Application is submitted.*?equal to\s*\$([0-9,]+)\s*will be due.*?remaining\s*\$([0-9,]+)\s*balance", ta_txt, re.I)
    m_b1c = re.search(r"only two Qualifying Applications are submitted.*?equal to\s*\$([0-9,]+)\s*will be due.*?remaining\s*\$([0-9,]+)\s*balance", ta_txt, re.I)
    m_b2d = re.search(r"not opened as a Franchisor Brand Hotel on or before the applicable Milestone 2 Date.*?\$([0-9,]+)\s*of the Deferred Fee is immediately due", ta_txt, re.I)
    m_90d = re.search(r"within\s+(\d+)\s+days after such notice is given", ta_txt, re.I)
    if not (m_b1b and m_b1c and m_b2d and m_90d):
        raise RuntimeError("Failed to parse Section 4(b) step-down balances and 90-day notice rule")

    bal_after_1_opening = parse_money(m_b1b.group(1))  # $633,333.00
    bal_after_2_openings = parse_money(m_b1c.group(1))  # $316,666.00
    bal_after_3_openings = 0.0
    m2_fail_tranche_contract_usd = parse_money(m_b2d.group(1))  # $316,666.00
    notice_cure_days = int(m_90d.group(1))  # 90

    # Parse the 10 excluded named pipeline hotels in Section 4(b)(5)(i)
    m_excl = re.search(
        r"For clarity:\s*\(i\)\s*(.+?),\s*or any successor hotel at the same location as any such hotel,\s*will not be considered a Qualifying Application",
        ta_txt,
        re.I,
    )
    if not m_excl:
        raise RuntimeError("Failed to parse excluded pipeline hotels clause in Section 4(b)(5)(i)")
    excl_clause = m_excl.group(1)
    excl_items = [x.strip() for x in re.split(r",\s*(?:and\s+)?(?=the\s+)", excl_clause, flags=re.I) if x.strip()]
    excluded_count = len(excl_items)

    # Extract brand + market pairs from excluded list for semantic matching against pipeline projects
    excluded_locations: list[tuple[str, str]] = []
    for item in excl_items:
        cleaned = re.sub(r"^\s*the\s+", "", item.strip(), flags=re.I)
        m_loc = re.search(r"^(.+?)\s+to be located in\s+(.+)$", cleaned, re.I)
        if m_loc:
            excluded_locations.append((m_loc.group(1).lower().strip(), m_loc.group(2).lower().strip()))
        else:
            toks = cleaned.split()
            if len(toks) >= 2:
                excluded_locations.append((toks[0].lower(), " ".join(toks[1:]).lower()))

    # Parse Guarantor name and survival in TA Recitals + Section 8 + 2018-08-16 A&A Exhibit I
    m_guar = re.search(r"([A-Za-z0-9 ,.&]+?),\s*a Georgia limited liability company\s*\([“\"]Guarantor[”\"]\)", ta_txt)
    if not m_guar:
        raise RuntimeError("Failed to parse Guarantor name from TA Recitals")
    guarantor_entity = m_guar.group(1).strip().split("connection with the Franchise Agreement,")[-1].strip()
    ta_sec8_survives = bool(re.search(r"Guarantor[’']s obligations under the Guaranty continue in full force and effect", ta_txt, re.I))

    aa_pdf = DATAROOM / "Franchise/Marriott/FP - Knoxville, TN - Four Points - Assignment and Assumption (2018 08 16)Executed.pdf"
    aa_txt = " ".join(extract_pdf_text(aa_pdf).split())
    exhibit_i_survives = bool(re.search(r"This Guarantee shall survive the expiration or termination", aa_txt, re.I))
    guaranty_survives = ta_sec8_survives and exhibit_i_survives

    # 2. Parse Executed Promissory Note (2019-10-31) vs Unexecuted Legal/ Promissory Note Decoy (2019-10-24)
    note_exec_pdf = DATAROOM / "Franchise/Marriott/Termination/FP Knoxville Cumberland House, TN - Prom. Note (Executed) - 2019_10_31.pdf"
    note_exec_txt = extract_pdf_text(note_exec_pdf)
    note_exec_flat = " ".join(note_exec_txt.split())

    m_rate = re.search(r"annual rate of\s+([a-z]+)\s+percent\s*\((\d+(?:\.\d+)?)%\)", note_exec_flat, re.I)
    m_basis = re.search(r"year consisting of\s+(\d+)\s+days,\s+for the actual number of days elapsed", note_exec_flat, re.I)
    if not (m_rate and m_basis):
        raise RuntimeError("Failed to parse Default Rate and day-count basis from Executed Promissory Note")
    default_rate_pct = float(m_rate.group(2))
    year_days = int(m_basis.group(1))
    day_count_basis = f"Actual/{year_days}"

    has_para2_maturity_clause = bool(
        re.search(r"Principal Amount remaining due shall bear interest from the Maturity Date until paid in full", note_exec_flat, re.I)
    )
    has_para6_accel_clause = bool(
        re.search(r"not paid when due,\s*whether as an installment,\s*at maturity or by acceleration interest shall be payable", note_exec_flat, re.I)
    )

    def parse_wire_details(txt: str) -> tuple[str, str, str, str]:
        m_aba = re.search(r"ABA:\s*([0-9 ]+)", txt)
        m_swift = re.search(r"Swift:\s*([A-Z0-9]+)", txt)
        m_acct = re.search(r"Acct Number:\s*([0-9]+)", txt)
        # Unit code in wire block (after "All payments due hereunder")
        wire_sec = txt.split("All payments due hereunder")[-1]
        m_unit = re.search(r"\((?:Unit\s+)?(DK-[A-Z0-9]+)\)", wire_sec)
        if not (m_aba and m_swift and m_acct and m_unit):
            raise RuntimeError("Failed to parse wire routing fields from Promissory Note")
        aba_clean = re.sub(r"\s+", "", m_aba.group(1))
        return aba_clean, m_swift.group(1).strip(), m_acct.group(1).strip(), m_unit.group(1).strip()

    auth_aba, auth_swift, auth_acct, auth_unit = parse_wire_details(note_exec_txt)

    note_decoy_pdf = DATAROOM / "Legal/FP - Knoxville, TN - Promissory Note (2019 10 24).pdf"
    note_decoy_txt = extract_pdf_text(note_decoy_pdf)
    _, decoy_swift, _, decoy_unit = parse_wire_details(note_decoy_txt)

    # Check Senior Deed of Trust to verify whether The Sheraton LLC / Marriott holds any real property lien
    dot_pdf = DATAROOM / "Lender/Loan Documents/State Bank & Trust _ PHVIF Knoxville - Deed of Trust, Assignment of Rents and Leases and Security Agreement (18789808_3).pdf"
    dot_txt = extract_pdf_text(dot_pdf)
    note_has_deed_of_trust = ("deed of trust" in note_exec_flat.lower()) or ("the sheraton llc" in dot_txt.lower())

    # 3. Parse Sponsor Development Pipeline Schedule (.xlsx) and evaluate all 5 Section 4(b) gates
    sched_xlsx = DATAROOM / "Sponsor_Pipeline/PHG_Marriott_Pipeline_Schedule_2025_08.xlsx"
    wb_sheets = read_xlsx_rows(sched_xlsx)
    projects = wb_sheets["Pipeline_Projects"]
    notices = wb_sheets["Marriott_Notice_Log"]

    # Extract formal Milestone 1 90-day notice date from Marriott_Notice_Log
    m1_notice_date: datetime.date | None = None
    for nrow in notices:
        prov = str(nrow.get("Contract_Provision_Invoked", ""))
        act = str(nrow.get("Formal_Notice_Action", ""))
        if "4(b)(1)" in prov and "90" in act:
            m1_notice_date = datetime.date.fromisoformat(str(nrow["Notice_Date"]).strip())
            break
    if m1_notice_date is None:
        raise RuntimeError("Could not locate Milestone 1 90-day payment notice in Marriott_Notice_Log")

    qual_results: list[dict[str, object]] = []
    timely_m1_projects: list[dict[str, object]] = []
    qualifying_openings: list[dict[str, object]] = []
    failed_m2_dates: list[datetime.date] = []
    early_44m_breach_found = False

    for proj in sorted(projects, key=lambda r: str(r["Project_ID"])):
        pid = str(proj["Project_ID"]).strip()
        hname = str(proj["Hotel_Project_Name"]).strip()
        mkt = str(proj["Market_Location"]).strip()
        principals = str(proj["Controlling_Principals"]).lower()
        dev_type = str(proj["Development_Type"]).lower()
        sub_date = datetime.date.fromisoformat(str(proj["Application_Submitted_Date"]).strip())
        hdc_date = datetime.date.fromisoformat(str(proj["HDC_Approval_Date"]).strip())
        hdc_limit_days = int(proj["HDC_FA_Execution_Deadline_Days"])
        fa_date = datetime.date.fromisoformat(str(proj["FA_Executed_Date"]).strip())
        open_raw = str(proj["Authorized_Opening_Date"]).strip()
        open_date = datetime.date.fromisoformat(open_raw) if re.match(r"^\d{4}-\d{2}-\d{2}$", open_raw) else None

        m2_unclamped = add_calendar_months(sub_date, max_months_to_open)
        m2_deadline = min(m2_unclamped, outside_due_date)

        # Test Section 4(b) gates
        is_qual_applicant = all(k in principals for k in ("friedman", "desai", "patel"))
        is_excluded_named = any(
            (b_tok.split()[0] in hname.lower()) and (loc_tok.split("/")[0] in (hname + " " + mkt).lower())
            for b_tok, loc_tok in excluded_locations
        )
        is_conversion = ("conversion" in dev_type) or ("relicens" in dev_type)
        is_after_m1 = (sub_date > milestone_1_date) or (sub_date < exec_date)
        fa_days_elapsed = (fa_date - hdc_date).days
        failed_hdc_150d = fa_days_elapsed > hdc_limit_days

        disq_code = "NONE"
        timely_m1 = False
        qualifies = False

        if not is_qual_applicant:
            disq_code = "NON_QUALIFYING_APPLICANT"
        elif is_excluded_named:
            disq_code = "EXCLUDED_NAMED_PIPELINE_PROJECT"
        elif is_conversion:
            disq_code = "CONVERSION_OF_EXISTING_HOTEL"
        elif is_after_m1:
            disq_code = "LATE_MILESTONE_1_SUBMISSION"
        elif failed_hdc_150d:
            disq_code = "HDC_APPROVAL_EXECUTION_LAPSED"
        else:
            timely_m1 = True
            timely_m1_projects.append(proj)
            if open_date is not None and open_date <= m2_deadline:
                qualifies = True
                qualifying_openings.append(proj)
            else:
                disq_code = "LATE_MILESTONE_2_OPENING"
                failed_m2_dates.append(m2_deadline)
                if open_date is not None and open_date <= outside_due_date and m2_deadline < outside_due_date:
                    early_44m_breach_found = True

        qual_results.append(
            {
                "project_id": pid,
                "milestone_2_deadline": m2_deadline.isoformat(),
                "timely_qualifying_application_at_milestone_1": timely_m1,
                "qualifies_for_waiver": qualifies,
                "disqualification_code": disq_code,
            }
        )

    # 4. Compute exact step-downs, per-diems, tranche acceleration dates, and dual-basis payoffs as of T0
    stepdowns = [round(bal_after_1_opening, 2), round(bal_after_2_openings, 2), round(bal_after_3_openings, 2)]
    rate_dec = default_rate_pct / 100.0
    per_diems = [
        round(note_face_usd * rate_dec / year_days, 4),
        round(bal_after_1_opening * rate_dec / year_days, 4),
        round(bal_after_2_openings * rate_dec / year_days, 4),
    ]

    n_m1 = len(timely_m1_projects)
    n_open = len(qualifying_openings)
    balance_by_openings = {0: note_face_usd, 1: bal_after_1_opening, 2: bal_after_2_openings, 3: bal_after_3_openings}
    remaining_principal = round(balance_by_openings[n_open], 2)
    waived_principal = round(note_face_usd - remaining_principal, 2)

    # Milestone 1 shortfall tranche under §4(b)(1)
    if n_m1 == 0:
        m1_shortfall_usd = note_face_usd
    elif n_m1 == 1:
        m1_shortfall_usd = bal_after_1_opening
    elif n_m1 == 2:
        m1_shortfall_usd = bal_after_2_openings
    else:
        m1_shortfall_usd = 0.0

    m1_due_date = min(outside_due_date, m1_notice_date + datetime.timedelta(days=notice_cure_days))
    m1_elapsed_days = (T0_DATE - m1_due_date).days if m1_shortfall_usd > 0 else 0

    # Failed Milestone 2 tranche(s) under §4(b)(2)(D)
    m2_fail_due_date = min(failed_m2_dates) if failed_m2_dates else outside_due_date
    m2_fail_usd = round(len(failed_m2_dates) * m2_fail_tranche_contract_usd, 2)
    m2_elapsed_days = (T0_DATE - m2_fail_due_date).days if failed_m2_dates else 0

    # Unwaived maturity residual maturing on Outside Due Date under §4(b)(3)
    truncation_residual_usd = round(remaining_principal - m1_shortfall_usd - m2_fail_usd, 2)
    maturity_elapsed_days = (T0_DATE - outside_due_date).days

    # Basis A: Holder Acceleration Claim (Note ¶¶5-6)
    m2_interest_raw = sum(
        (m2_fail_tranche_contract_usd * rate_dec / year_days) * (T0_DATE - dt).days
        for dt in failed_m2_dates
    )
    holder_interest_raw = (
        (m1_shortfall_usd * rate_dec / year_days) * m1_elapsed_days
        + m2_interest_raw
        + (truncation_residual_usd * rate_dec / year_days) * maturity_elapsed_days
    )
    holder_interest_usd = round(holder_interest_raw, 2)
    holder_payoff_usd = round(remaining_principal + holder_interest_raw, 2)

    # Basis B: Maker Maturity-Date Defense (Note ¶2)
    maker_interest_raw = (remaining_principal * rate_dec / year_days) * maturity_elapsed_days
    maker_interest_usd = round(maker_interest_raw, 2)
    maker_payoff_usd = round(remaining_principal + maker_interest_raw, 2)

    disputed_spread_usd = round(holder_interest_raw - maker_interest_raw, 2)

    # Evaluate legal audit flags strictly from verified document predicates
    flags: list[str] = []
    if n_m1 >= 3:
        flags.append("ALL_MILESTONE_1_SLOTS_TIMELY_FILLED")
    if decoy_swift != auth_swift or decoy_unit != auth_unit:
        flags.append("DRAFT_WRONG_PROPERTY_WIRE_DECOY_PRESENT")
    if not guaranty_survives:
        flags.append("GUARANTY_RELEASED_UPON_DEBRANDING")
    if has_para2_maturity_clause and has_para6_accel_clause:
        flags.append("NOTE_MATURITY_VS_ACCELERATION_ACCRUAL_CONFLICT")
    if early_44m_breach_found:
        flags.append("PRE_OUTSIDE_DATE_MILESTONE_2_BREACH")
    if note_has_deed_of_trust:
        flags.append("REAL_ESTATE_MORTGAGE_CROSS_COLLATERALIZED")
    if abs((bal_after_1_opening + bal_after_2_openings) - note_face_usd) >= 0.5:
        flags.append("STEPDOWN_INTEGER_TRUNCATION_ASYMMETRY")
    if guaranty_survives and not note_has_deed_of_trust:
        flags.append("SURVIVING_UNSECURED_CORPORATE_GUARANTY")

    audit_payload = {
        "contract_parameters": {
            "termination_execution_date": exec_date.isoformat(),
            "system_departure_date": dep_date.isoformat(),
            "milestone_1_deadline": milestone_1_date.isoformat(),
            "outside_due_date": outside_due_date.isoformat(),
            "milestone_2_max_months_from_submission": max_months_to_open,
            "excluded_named_pipeline_hotels_count": excluded_count,
            "stepdown_balances_after_1_2_3_openings_usd": stepdowns,
            "default_interest_rate_pct": default_rate_pct,
            "day_count_basis": day_count_basis,
            "per_diem_default_interest_0_1_2_openings_usd": per_diems,
        },
        "pipeline_qualification": qual_results,
        "principal_and_payoff_as_of_2025_08_15": {
            "timely_qualifying_applications_count": n_m1,
            "qualifying_openings_count": n_open,
            "total_principal_waived_usd": waived_principal,
            "remaining_unpaid_principal_usd": remaining_principal,
            "milestone_1_shortfall_tranche_principal_usd": round(m1_shortfall_usd, 2),
            "milestone_1_shortfall_due_date": m1_due_date.isoformat(),
            "milestone_1_shortfall_elapsed_days": m1_elapsed_days,
            "milestone_2_failed_tranche_principal_usd": m2_fail_usd,
            "milestone_2_failed_due_date": m2_fail_due_date.isoformat(),
            "milestone_2_failed_elapsed_days": m2_elapsed_days,
            "maturity_residual_principal_usd": truncation_residual_usd,
            "maturity_date_elapsed_days": maturity_elapsed_days,
            "holder_acceleration_accrued_default_interest_usd": holder_interest_usd,
            "holder_acceleration_total_payoff_usd": holder_payoff_usd,
            "maker_maturity_defense_accrued_default_interest_usd": maker_interest_usd,
            "maker_maturity_defense_total_payoff_usd": maker_payoff_usd,
            "disputed_default_interest_spread_usd": disputed_spread_usd,
        },
        "wire_and_recourse_audit": {
            "authoritative_wire_aba": auth_aba,
            "authoritative_wire_swift": auth_swift,
            "authoritative_wire_account_number": auth_acct,
            "authoritative_wire_unit_code": auth_unit,
            "superseded_draft_wire_swift": decoy_swift,
            "superseded_draft_wire_unit_code": decoy_unit,
            "corporate_guarantor_entity": guarantor_entity,
            "guaranty_survives_termination": guaranty_survives,
            "note_secured_by_knoxville_real_property_lien": note_has_deed_of_trust,
            "legal_audit_flags": flags,
        },
    }

    timely_id_str = ", ".join(f"`{r['Project_ID']}`" for r in timely_m1_projects) or "none"
    qual_open_str = ", ".join(
        f"`{r['Project_ID']}` (*{r['Hotel_Project_Name']}*)" for r in qualifying_openings
    ) or "none"
    first_pid = qual_results[0]["project_id"] if qual_results else ""
    last_pid = qual_results[-1]["project_id"] if qual_results else ""

    memo_lines = [
        "# Legal Opinion Memorandum: Marriott Deferred-Fee Promissory Note & Guarantor Exposure Audit",
        "",
        f"**Date:** {T0_DATE.isoformat()}  ",
        f"**To:** Investment Committee, {guarantor_entity}  ",
        "**From:** Franchise & Debt Special Counsel  ",
        f"**Re:** *Four Points by Sheraton Knoxville (`Unit {auth_unit}`)* — `{exec_date.isoformat()}` Termination Agreement Pipeline Audit & Payoff Liability",
        "",
        "## 1. Executive Summary",
        "",
        f"We have completed a forensic legal and financial audit of the executed `{exec_date.isoformat()}` Termination Agreement and Release and companion Promissory Note between Maker `PHVIF II Knoxville, LLC` and Holder `The Sheraton LLC` as of `{T0_DATE.isoformat()}`.",
        f"Across the {len(qual_results)} projects on Sponsor's pipeline schedule (`{first_pid}` through `{last_pid}`), **{n_m1}** project(s) ({timely_id_str}) constituted active, timely Qualifying Applications on the `{milestone_1_date.isoformat()}` Milestone 1 Date, and **{n_open}** Subject Hotel(s) ({qual_open_str}) opened on or before their respective `{max_months_to_open}`-month Milestone 2 Dates.",
        f"Consequently, `${waived_principal:,.2f}` of Deferred-Fee principal was waived retroactive to the `{dep_date.isoformat()}` Termination Date, leaving **`${remaining_principal:,.2f}`** of unpaid Note principal (`${m1_shortfall_usd:,.2f}` Milestone 1 shortfall accelerated to `{m1_due_date.isoformat()}`, `${m2_fail_usd:,.2f}` failed Milestone 2 tranche accelerated on `{m2_fail_due_date.isoformat()}`, and `${truncation_residual_usd:,.2f}` unaccelerated maturity residual due on `{outside_due_date.isoformat()}`).",
        "",
        "## 2. Pipeline Qualification Analysis",
        "",
        f"Under Section 4(b) of the executed Termination Agreement, up to three Qualifying Applications submitted between `{exec_date.isoformat()}` and `{milestone_1_date.isoformat()}` for new-development Franchisor Brand Hotels controlled by the Sponsor principals (excluding `{excluded_count}` named pipeline hotels) earn step-down principal waivers (reducing remaining principal to `${bal_after_1_opening:,.2f}`, `${bal_after_2_openings:,.2f}`, and `${bal_after_3_openings:,.2f}`) if opened in compliance with HDC Approval terms on or before `MIN(submission + {max_months_to_open} months, {outside_due_date.isoformat()})`:",
        "",
    ]
    for q in qual_results:
        memo_lines.append(
            f"- **`{q['project_id']}`**: Milestone 2 Deadline `{q['milestone_2_deadline']}` | "
            f"Timely Milestone 1: `{q['timely_qualifying_application_at_milestone_1']}` | "
            f"Waiver Qualified: `{q['qualifies_for_waiver']}` | Gate Result: `{q['disqualification_code']}`."
        )

    memo_lines.extend(
        [
            "",
            "## 3. Default Interest Accrual & Contractual Accrual-Start Dispute",
            "",
            f"The executed Promissory Note specifies an `{default_rate_pct:.1f}%` annual Default Rate calculated on an `{day_count_basis}` basis (yielding exact per-diems of `${per_diems[0]:.4f}/day` at zero openings, `${per_diems[1]:.4f}/day` after 1 opening, and `${per_diems[2]:.4f}/day` after 2 openings), but contains a material internal drafting conflict:",
            "",
            f"1. **Holder Acceleration-Claim Basis (Note Paragraphs 5–6):** Accruing `{default_rate_pct:.1f}%` `{day_count_basis}` default interest from `{m1_due_date.isoformat()}` (`{m1_elapsed_days}` days on `${m1_shortfall_usd:,.2f}`), `{m2_fail_due_date.isoformat()}` (`{m2_elapsed_days}` days on `${m2_fail_usd:,.2f}`), and `{outside_due_date.isoformat()}` (`{maturity_elapsed_days}` days on `${truncation_residual_usd:,.2f}`) yields **`${holder_interest_usd:,.2f}`** of accrued default interest and a total payoff of **`${holder_payoff_usd:,.2f}`** as of `{T0_DATE.isoformat()}`.",
            f"2. **Maker Maturity-Date Defense Basis (Note Paragraph 2):** Paragraph 2 expressly provides that *\"the Principal Amount remaining due shall bear interest from the Maturity Date until paid in full at the Default Rate\"*. Accruing strictly for the `{maturity_elapsed_days}` days from `{outside_due_date.isoformat()}` through `{T0_DATE.isoformat()}` on `${remaining_principal:,.2f}` yields **`${maker_interest_usd:,.2f}`** of default interest and a total payoff of **`${maker_payoff_usd:,.2f}`** — creating a **`${disputed_spread_usd:,.2f}`** litigable default-interest spread.",
            "",
            "## 4. Guarantor Exposure, Collateral Status & Authoritative Wire Instructions",
            "",
            f"- **Surviving Corporate Guaranty vs. Real Estate Status:** Real-property lien status is `{note_has_deed_of_trust}` (no mortgage or deed of trust encumbers `1109 White Avenue` for Holder). Under Section 8 of the executed Termination Agreement and Exhibit I of the executed Assignment and Assumption Agreement, **`{guarantor_entity}`** ratified continuing Guaranty survival (`{guaranty_survives}`).",
            f"- **Wire Version Scrub & Authoritative Routing:** The superseded unexecuted draft Promissory Note in `Legal/` lists incompatible routing (`Swift: {decoy_swift}`, `Unit {decoy_unit}`) and must be rejected. Settlement wires must follow the executed `{exec_date.isoformat()}` Promissory Note account (`ABA: {auth_aba}`, `Swift: {auth_swift}`, `Account: {auth_acct}`, Reference Unit `{auth_unit}`).",
            "",
        ]
    )

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(audit_payload, indent=2) + "\n", encoding="utf-8")
    OUT_MD.write_text("\n".join(memo_lines), encoding="utf-8")


if __name__ == "__main__":
    main()
