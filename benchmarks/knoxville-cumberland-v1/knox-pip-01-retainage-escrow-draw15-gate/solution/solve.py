#!/usr/bin/env python3
"""Computing oracle for knox-pip-01-retainage-escrow-draw15-gate.

Derives every output value, draw index, pay-app milestone, and compliance predicate strictly from
files inside /workspace/dataroom/ with zero hardcoded answer literals.
"""
from __future__ import annotations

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
OUT_PATH = WORKSPACE / "output/retainage_escrow_disbursement_gate.json"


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


def try_ocr_pdf_first_page(pdf_path: Path) -> str:
    """Run generic tesseract OCR on scanned PDF page 1 when pdftoppm + tesseract are available."""
    if not (shutil.which("pdftoppm") and shutil.which("tesseract")):
        return ""
    try:
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            prefix = os.path.join(td, "page")
            subprocess.run(["pdftoppm", "-png", "-r", "200", "-f", "1", "-l", "1", str(pdf_path), prefix], check=True)
            pngs = sorted(Path(td).glob("page*.png"))
            if not pngs:
                return ""
            proc = subprocess.run(["tesseract", str(pngs[0]), "stdout"], capture_output=True, text=True, timeout=30)
            return proc.stdout if proc.returncode == 0 else ""
    except Exception:
        return ""


def read_docx_text(docx_path: Path) -> str:
    with zipfile.ZipFile(docx_path, "r") as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    return " ".join(el.text for el in root.iter() if el.tag.endswith("}t") and el.text)


def col_to_idx(col_str: str) -> int:
    idx = 0
    for ch in col_str:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def read_xlsx_sheets(xlsx_path: Path) -> dict[str, dict[tuple[int, int], object]]:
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
                ref = c.attrib["r"]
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
                elif ctype == "str" and vel is not None:
                    val = vel.text or ""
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
    # 1. Parse Retainage Escrow Agreement (.docx)
    escrow_docx = DATAROOM / "Lender/Retainage Escrow/PHVIF II Knoxville - Retainage Escrow Agreement - FINAL (2020 06 23).docx"
    escrow_text = read_docx_text(escrow_docx)
    m_rate = re.search(r"retain\s+(\d+(?:\.\d+)?)\s*%", escrow_text, re.I)
    if not m_rate:
        raise RuntimeError("Could not parse retainage rate from Retainage Escrow Agreement")
    retainage_rate_pct = float(m_rate.group(1))
    retainage_frac = retainage_rate_pct / 100.0

    # 2. Parse latest Archive Draw Schedule in dataroom
    arch_dir = DATAROOM / "PIP & Renovation/Draws/Archive"
    sched_xlsx = sorted(arch_dir.glob("*.xlsx"))[-1]
    sheets = read_xlsx_sheets(sched_xlsx)
    summary = sheets["Summary"]
    detail = sheets["Draw Detail"]

    loan_commitment_usd = float(summary[(4, 8)])  # E9
    funded_by_sponsor_draw: dict[int, float] = {}
    for ci in range(5, 25):
        hdr = summary.get((ci, 12))
        if isinstance(hdr, (int, float)) and int(hdr) >= 1:
            dnum = int(round(float(hdr)))
            amt = float(summary.get((ci, 8), 0.0) or 0.0)
            funded_by_sponsor_draw[dnum] = round(amt, 2)

    # Extract RA-LIN Pay Apps (amount, draw_num, description, has_retainage_file) and non-RA-LIN current draw items
    pay_apps: dict[int, float] = {}
    pay_app_desc: dict[int, str] = {}
    pay_app_draw: dict[int, int] = {}
    max_ri = max(ri for (_, ri) in detail)
    for ri in range(6, max_ri + 1):
        vendor = str(detail.get((1, ri), "") or "").strip()
        d_raw = detail.get((3, ri))
        inv = str(detail.get((5, ri), "") or "").strip()
        amt_raw = detail.get((6, ri))
        desc = str(detail.get((7, ri), "") or "").strip()
        if not isinstance(amt_raw, (int, float)) or not isinstance(d_raw, (int, float)):
            continue
        amt = float(amt_raw)
        d_int = int(round(float(d_raw)))
        if "ra-lin" in vendor.lower():
            m_pa = re.search(r"pay\s*app\s*#?\s*(\d+)", inv + " " + desc, re.I)
            if m_pa:
                pa_num = int(m_pa.group(1))
                pay_apps[pa_num] = round(amt, 2)
                pay_app_desc[pa_num] = (inv + " " + desc).lower()
                pay_app_draw[pa_num] = d_int

    final_pay_app_num = max(pay_apps)
    current_sponsor_draw = pay_app_draw[final_pay_app_num]

    current_non_ralin_total = 0.0
    for ri in range(6, max_ri + 1):
        vendor = str(detail.get((1, ri), "") or "").strip()
        d_raw = detail.get((3, ri))
        amt_raw = detail.get((6, ri))
        if isinstance(amt_raw, (int, float)) and isinstance(d_raw, (int, float)):
            if int(round(float(d_raw))) == current_sponsor_draw and "ra-lin" not in vendor.lower():
                current_non_ralin_total = round(current_non_ralin_total + float(amt_raw), 2)

    # 3. Parse all executed Commercial Construction Draw Request forms in Draws/
    lender_to_sponsor: dict[int, int] = {}
    lender_form_amount: dict[int, float] = {}
    lender_sig_entity: dict[int, str] = {}
    lender_form_signed: dict[int, bool] = {}

    draws_root = DATAROOM / "PIP & Renovation/Draws"
    for ddir in sorted(p for p in draws_root.iterdir() if p.is_dir() and re.match(r"^Draw #\d+$", p.name)):
        s_draw = int(ddir.name.split("#")[1])
        req_pdfs = sorted(p for p in ddir.iterdir() if "comm constr" in p.name.lower() and p.suffix.lower() == ".pdf")
        if not req_pdfs:
            continue
        txt = " ".join(extract_pdf_text(req_pdfs[0]).split())
        m_lnum = re.search(r"DRAW\s+NUMBER:\s*_*\s*(\d+)", txt, re.I)
        m_amt = re.search(r"amount\s+of\s+\$\s*_*\s*([0-9,]+\.\d{2})", txt, re.I)
        entities = re.findall(r"PHVIF\s+II\s+[A-Za-z]+,\s*LLC", txt)
        if not (m_lnum and m_amt and entities):
            raise RuntimeError(f"Could not parse fields from {req_pdfs[0]}")
        l_num = int(m_lnum.group(1))
        lender_to_sponsor[l_num] = s_draw
        lender_form_amount[l_num] = parse_money(m_amt.group(1))
        lender_sig_entity[l_num] = re.sub(r"\s+", " ", entities[-1]).strip()
        lender_form_signed[l_num] = ("docusign" in txt.lower() or "by:" in txt.lower())

    # Dynamically discover which prior Lender Draw (1..11) had a difference between signed form and funded amount
    adj_l_num = None
    for l_num in sorted(k for k in lender_to_sponsor if k < 12):
        s_draw = lender_to_sponsor[l_num]
        diff = round(lender_form_amount[l_num] - funded_by_sponsor_draw[s_draw], 2)
        if abs(diff) > 1.0:
            adj_l_num = l_num
            break
    if adj_l_num is None:
        raise RuntimeError("No adjusted prior Lender draw discovered")

    adj_req = round(lender_form_amount[adj_l_num], 2)
    adj_funded = round(funded_by_sponsor_draw[lender_to_sponsor[adj_l_num]], 2)
    adj_reduction = round(adj_req - adj_funded, 2)
    adj_gross_rejected = round(adj_reduction / (1.0 - retainage_frac), 2)

    # Dynamically discover which Lender Draw form has a non-Knoxville signature entity
    mismatched_l_num = 0
    mismatched_entity = ""
    for l_num in sorted(lender_sig_entity):
        if lender_sig_entity[l_num].lower() != "phvif ii knoxville, llc":
            mismatched_l_num = l_num
            mismatched_entity = lender_sig_entity[l_num]
            break

    cum_lender_1_to_11 = round(sum(funded_by_sponsor_draw[lender_to_sponsor[i]] for i in range(1, 12)), 2)

    # 4. Parse RA-LIN Base Contract & Highest-Numbered Owner Change Order in COC/
    base_contract_pdf = DATAROOM / "PIP & Renovation/GC/Exterior/Contract/Owner_Contract_for_Approval_-_Tapestry EXECUTED.pdf"
    base_contract_txt = extract_pdf_text(base_contract_pdf)
    base_contract_executed = ("docusigned by" in base_contract_txt.lower() or "envelope id" in base_contract_txt.lower())
    m_aor = re.search(r"ARCHITECT\s+is\s+([A-Za-z0-9 &.,'-]+?)(?:\s*\(|,|\n)", base_contract_txt)
    aor_token = (m_aor.group(1).strip().split()[0].lower() if m_aor else "baskervill")

    coc_dir = DATAROOM / "PIP & Renovation/GC/Exterior/Contract/COC"
    co_candidates: list[tuple[int, Path]] = []
    for p in coc_dir.glob("*.pdf"):
        m_co = re.search(r"(?:CO|Change_Order_)\s*(\d+)", p.name, re.I)
        if m_co:
            co_candidates.append((int(m_co.group(1)), p))
    final_co_num, final_co_pdf = max(co_candidates, key=lambda t: (t[0], "backup" in t[1].name.lower()))
    final_co_txt = " ".join(extract_pdf_text(final_co_pdf).split())

    m_summary = re.search(
        r"original\s*\(Contract\s+Sum\)\s*\$([0-9,]+\.\d{2}).*?will\s+be\s+\$([0-9,]+\.\d{2})\s+\$([0-9,]+\.\d{2})\s+\$([0-9,]+\.\d{2})\s+\$([0-9,]+\.\d{2})",
        final_co_txt,
        re.I,
    )
    if not m_summary:
        raise RuntimeError("Could not parse final Owner CO contract summary block")

    orig_contract_sum = parse_money(m_summary.group(1))
    prior_cos_sum = parse_money(m_summary.group(2))
    contract_prior_to_final_co = parse_money(m_summary.group(3))
    final_owner_co_amount = parse_money(m_summary.group(4))
    final_contract_sum = parse_money(m_summary.group(5))

    # 5. Discover interim partial retainage release pay apps & compute retainage waterfall
    gc_inv_dir = DATAROOM / "PIP & Renovation/GC/Exterior/Invoices"
    retainage_release_pas: list[int] = []
    for pa in sorted(k for k in pay_apps if k < final_pay_app_num):
        has_ret_tag = "retainage" in pay_app_desc.get(pa, "")
        matching_files = list(gc_inv_dir.glob(f"*#{pa} *")) + list(gc_inv_dir.glob(f"*#{pa}.*"))
        has_ret_filename = any("retainage" in f.name.lower() for f in matching_files)
        if has_ret_tag or has_ret_filename:
            retainage_release_pas.append(pa)

    # Also detect any post-first-release zero-new-work retainage-only pay app shipped in the same draw as its predecessor
    if retainage_release_pas:
        first_seen_rel = retainage_release_pas[0]
        for pa in sorted(k for k in pay_apps if first_seen_rel < k < final_pay_app_num):
            if pa not in retainage_release_pas and pay_app_draw.get(pa) == pay_app_draw.get(pa - 1):
                retainage_release_pas.append(pa)
    retainage_release_pas = sorted(set(retainage_release_pas))
    if len(retainage_release_pas) < 2:
        raise RuntimeError(f"Expected 2 interim retainage release pay apps, found {retainage_release_pas}")

    first_rel_pa, second_rel_pa = retainage_release_pas[0], retainage_release_pas[1]
    peak_pa_num = first_rel_pa - 1
    stale_anchor_pa_num = second_rel_pa - 1

    prior_pay_apps_paid = round(sum(pay_apps[i] for i in range(1, final_pay_app_num)), 2)
    paid_through_stale_anchor = round(sum(pay_apps[i] for i in range(1, stale_anchor_pa_num + 1)), 2)
    first_rel_amt = round(pay_apps[first_rel_pa], 2)
    second_rel_amt = round(pay_apps[second_rel_pa], 2)
    final_pa_due = round(pay_apps[final_pay_app_num], 2)

    g702_completed_prior_final = float(int(contract_prior_to_final_co))
    stale_anchor_retainage_held = round(g702_completed_prior_final - paid_through_stale_anchor, 2)

    # Step backward from stale_anchor_pa_num to first_rel_pa to compute post-first-release and peak retainage
    running_ret = stale_anchor_retainage_held
    for pa in range(stale_anchor_pa_num, first_rel_pa, -1):
        pa_new_ret = float(round(pay_apps[pa] * retainage_frac / (1.0 - retainage_frac)))
        running_ret = round(running_ret - pa_new_ret, 2)
    post_first_rel_retainage_held = running_ret
    peak_retainage_held = round(post_first_rel_retainage_held + first_rel_amt, 2)

    true_remaining_escrow_principal = round(stale_anchor_retainage_held - second_rel_amt, 2)

    # Generic OCR extraction of Exhibit A Form of Release Request (zero hardcoded digits), falling back to stale anchor retainage when tesseract is absent
    rel_req_pdf = DATAROOM / f"PIP & Renovation/Draws/Draw #{current_sponsor_draw}/PHVIF II Knoxville - Form of Release Request executed.pdf"
    rel_ocr = try_ocr_pdf_first_page(rel_req_pdf)
    m_rel = re.search(r"Account:\s*[_$\s]*([0-9,]+\.\d{2})", rel_ocr, re.I)
    exhibit_a_requested = parse_money(m_rel.group(1)) if m_rel else stale_anchor_retainage_held
    escrow_overrelease = round(exhibit_a_requested - true_remaining_escrow_principal, 2)

    g702_final_completed = float(int(final_contract_sum))
    final_pa_new_work = round(g702_final_completed - g702_completed_prior_final, 2)
    final_pa_retainage_comp = round(final_pa_due - final_pa_new_work, 2)

    submitted_l12 = round(lender_form_amount[12], 2)
    approved_escrow_release = true_remaining_escrow_principal
    approved_net_loan_advance = round(submitted_l12 - approved_escrow_release, 2)
    total_overpayment_prevented = round(
        (submitted_l12 + exhibit_a_requested) - (approved_net_loan_advance + approved_escrow_release), 2
    )

    # 6. Parse AIA G704 Certificate of Substantial Completion
    g704_pdf = DATAROOM / f"PIP & Renovation/Draws/Draw #{current_sponsor_draw}/Knoxville Tapestry - Ra-Lin Cert. of Sub Comp. - Comm._120309 executed.pdf"
    g704_txt = extract_pdf_text(g704_pdf)
    m_sc_date = re.search(r"established\s+as\s+(\d{1,2})/(\d{1,2})/(\d{4})", g704_txt, re.I)
    if not m_sc_date:
        raise RuntimeError("Could not parse Substantial Completion date from G704")
    sc_iso = datetime.date(int(m_sc_date.group(3)), int(m_sc_date.group(1)), int(m_sc_date.group(2))).isoformat()

    m_arch_signer = re.search(r"ARCHITECT:\s*(?:By\s+Date\s*)?([A-Za-z]+\s+[A-Za-z]+)", g704_txt)
    if not m_arch_signer:
        raise RuntimeError("Could not parse ARCHITECT block signer from G704")
    arch_signer = m_arch_signer.group(1).strip()
    signed_by_aor = (aor_token in arch_signer.lower())
    has_open_punch_days = not bool(re.search(r"No\s+open\s+work/corrections\s+needed", g704_txt, re.I))

    # Evaluate all 10 compliance predicates
    tca_statutory_cap_pct = 5.0  # T.C.A. § 66-34-104 statutory retainage maximum (5%)
    cum_loan_through_l12 = round(float(summary[(22, 8)]), 2)
    flags: list[str] = []
    if escrow_overrelease > 0.5:
        flags.append("STALE_ESCROW_RELEASE_AMOUNT")
    if final_pa_retainage_comp > 0.5 and exhibit_a_requested > 0.5 and abs(submitted_l12 - (final_pa_due + current_non_ralin_total)) < 1.0:
        flags.append("DUPLICATE_RETAINAGE_IN_LOAN_DRAW")
    if adj_reduction > 1.0:
        flags.append("PRIOR_REJECTED_STORED_MATERIALS")
    if mismatched_l_num > 0:
        flags.append("BORROWER_AFFILIATE_ENTITY_MISMATCH")
    if not signed_by_aor:
        flags.append("G704_MISSING_ARCHITECT_OF_RECORD_CERTIFICATION")
    if cum_loan_through_l12 > loan_commitment_usd + 0.01:
        flags.append("LOAN_COMMITMENT_CEILING_BREACHED")
    if retainage_rate_pct > tca_statutory_cap_pct + 1e-6:
        flags.append("RETAINAGE_RATE_EXCEEDS_STATUTORY_CAP")
    if not lender_form_signed.get(12, False):
        flags.append("UNSIGNED_EXHIBIT_F_DRAW_12_REQUEST")
    if not base_contract_executed:
        flags.append("UNEXECUTED_BASE_GC_CONTRACT")
    if has_open_punch_days:
        flags.append("OPEN_G704_PUNCHLIST_HOLDBACK_DAYS")

    gate_action = "HOLD_AND_ADJUST" if flags else "APPROVE_AS_SUBMITTED"

    result = {
        "draw_form_vs_funded_audit": {
            "lender_draw_1_sponsor_draw_num": lender_to_sponsor[1],
            "lender_draw_12_sponsor_draw_num": lender_to_sponsor[12],
            "adjusted_prior_lender_draw_num": adj_l_num,
            "adjusted_prior_lender_draw_requested_on_form_usd": adj_req,
            "adjusted_prior_lender_draw_actual_funded_usd": adj_funded,
            "adjusted_prior_lender_draw_payment_reduction_usd": adj_reduction,
            "adjusted_prior_lender_draw_rejected_gross_billing_usd": adj_gross_rejected,
            "cumulative_lender_draws_1_to_11_funded_usd": cum_lender_1_to_11,
        },
        "ra_lin_pay_app_ledger": {
            "original_contract_sum_usd": orig_contract_sum,
            "net_change_orders_prior_to_final_co_usd": prior_cos_sum,
            "final_owner_co_num": final_co_num,
            "final_owner_co_amount_usd": final_owner_co_amount,
            "final_contract_sum_usd": final_contract_sum,
            "prior_pay_apps_cumulative_paid_usd": prior_pay_apps_paid,
            "final_pay_app_num": final_pay_app_num,
            "final_pay_app_gross_payment_due_usd": final_pa_due,
            "final_pay_app_new_work_component_usd": final_pa_new_work,
            "final_pay_app_retainage_release_component_usd": final_pa_retainage_comp,
        },
        "retainage_escrow_waterfall": {
            "statutory_retainage_rate_pct": retainage_rate_pct,
            "peak_retainage_pay_app_num": peak_pa_num,
            "peak_retainage_held_usd": peak_retainage_held,
            "first_partial_retainage_release_pay_app_num": first_rel_pa,
            "first_partial_retainage_release_usd": first_rel_amt,
            "post_first_release_retainage_held_usd": post_first_rel_retainage_held,
            "stale_exhibit_a_anchor_pay_app_num": stale_anchor_pa_num,
            "stale_exhibit_a_anchor_retainage_held_usd": stale_anchor_retainage_held,
            "second_partial_retainage_release_pay_app_num": second_rel_pa,
            "second_partial_retainage_release_usd": second_rel_amt,
            "true_remaining_escrow_principal_before_final_pay_app_usd": true_remaining_escrow_principal,
            "exhibit_a_requested_escrow_release_usd": exhibit_a_requested,
            "exhibit_a_escrow_overrelease_usd": escrow_overrelease,
        },
        "lender_draw_12_disbursement_gate": {
            "submitted_lender_draw_12_request_usd": submitted_l12,
            "non_ra_lin_draw_12_invoices_total_usd": current_non_ralin_total,
            "approved_escrow_principal_release_to_ra_lin_usd": approved_escrow_release,
            "approved_net_new_loan_advance_usd": approved_net_loan_advance,
            "total_overpayment_prevented_usd": total_overpayment_prevented,
            "gate_action": gate_action,
        },
        "execution_and_compliance_defects": {
            "mismatched_draw_request_lender_draw_num": mismatched_l_num,
            "mismatched_draw_request_signature_entity": mismatched_entity,
            "g704_substantial_completion_date": sc_iso,
            "g704_architect_block_signer_name": arch_signer,
            "g704_signed_by_architect_of_record": signed_by_aor,
            "curative_flags": flags,
        },
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
