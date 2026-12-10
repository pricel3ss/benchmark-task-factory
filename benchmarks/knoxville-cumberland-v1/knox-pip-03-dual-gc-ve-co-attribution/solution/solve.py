#!/usr/bin/env python3
"""Runtime-computing reference solution for knox-pip-03-dual-gc-ve-co-attribution.

Parses staged Excel (.xlsx) and PDF documents under $WORKSPACE/deal/ to compute
/workspace/deliverables/dual_gc_co_attribution_audit.json with zero pre-baked values.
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
import zlib
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# Pure-stdlib .xlsx cell reader
# ---------------------------------------------------------------------------

def _col_row(cell_ref: str) -> tuple[str, int]:
    m = re.match(r"^([A-Z]+)(\d+)$", cell_ref)
    if not m:
        return "", 0
    return m.group(1), int(m.group(2))


def read_xlsx_sheets(path: Path) -> dict[str, dict[tuple[str, int], Any]]:
    """Return {sheet_name: {(col_letters, row_idx): value}} using cached values."""
    out: dict[str, dict[tuple[str, int], Any]] = {}
    with zipfile.ZipFile(path, "r") as zf:
        names = set(zf.namelist())
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in ss_root.iter():
                if si.tag.endswith("}si") or si.tag == "si":
                    parts = [
                        t.text or ""
                        for t in si.iter()
                        if t.tag.endswith("}t") or t.tag == "t"
                    ]
                    shared.append("".join(parts))

        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
        rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rid_to_target: dict[str, str] = {}
        for rel in rels_root.iter():
            if rel.tag.endswith("Relationship"):
                rid = rel.attrib.get("Id", "")
                target = rel.attrib.get("Target", "").lstrip("/")
                if not target.startswith("xl/"):
                    target = f"xl/{target}"
                rid_to_target[rid] = target

        for sh in wb_root.iter():
            if not (sh.tag.endswith("}sheet") or sh.tag == "sheet"):
                continue
            sname = sh.attrib.get("name", "")
            rid = ""
            for k, v in sh.attrib.items():
                if k.endswith("}id") or k == "r:id":
                    rid = v
                    break
            target = rid_to_target.get(rid, "")
            if target not in names:
                continue
            s_root = ET.fromstring(zf.read(target))
            cells: dict[tuple[str, int], Any] = {}
            for c in s_root.iter():
                if not (c.tag.endswith("}c") or c.tag == "c"):
                    continue
                ref = c.attrib.get("r", "")
                col, row = _col_row(ref)
                if not col:
                    continue
                ctype = c.attrib.get("t", "")
                v_text = None
                is_text = []
                for child in c:
                    if child.tag.endswith("}v") or child.tag == "v":
                        v_text = child.text
                    elif child.tag.endswith("}is") or child.tag == "is":
                        for t_el in child.iter():
                            if t_el.tag.endswith("}t") or t_el.tag == "t":
                                is_text.append(t_el.text or "")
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


# ---------------------------------------------------------------------------
# Multi-backend PDF text extractor (PyMuPDF -> pypdf -> pdftotext -> PDFKit/stdlib)
# ---------------------------------------------------------------------------

def _stdlib_pdf_text(path: Path) -> str:
    """Pure-Python stdlib fallback supporting /ToUnicode CMap + Procore 2-byte CID."""
    data = path.read_bytes()
    obj_streams: dict[int, bytes] = {}
    obj_dicts: dict[int, bytes] = {}
    for chunk in data.split(b"endobj"):
        hm = re.search(rb"(\d+)\s+0\s+obj\b", chunk)
        if not hm:
            continue
        oid = int(hm.group(1))
        body = chunk[hm.end() :]
        s_idx = body.find(b"stream")
        e_idx = body.rfind(b"endstream")
        if s_idx != -1 and e_idx != -1 and e_idx > s_idx:
            hdr = body[:s_idx]
            raw = body[s_idx + 6 : e_idx].strip(b"\r\n")
            obj_dicts[oid] = hdr
            if len(raw) > 1_800_000:
                continue
            for wb in (15, -15):
                try:
                    obj_streams[oid] = zlib.decompress(raw, wb)
                    break
                except Exception:
                    pass
            if oid not in obj_streams and b"/Filter" not in hdr:
                obj_streams[oid] = raw
        else:
            obj_dicts[oid] = body

    cmaps: dict[int, dict[int, str]] = {}
    for oid, stm in obj_streams.items():
        if b"beginbfchar" not in stm and b"beginbfrange" not in stm:
            continue
        txt = stm.decode("latin-1", errors="ignore")
        cm: dict[int, str] = {}
        for blk in re.findall(r"beginbfchar(.*?)endbfchar", txt, re.DOTALL):
            for src, dst in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", blk):
                cm[int(src, 16)] = bytes.fromhex(dst).decode("utf-16-be", errors="ignore")
        for blk in re.findall(r"beginbfrange(.*?)endbfrange", txt, re.DOTALL):
            for ln in blk.splitlines():
                m = re.search(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", ln)
                if m:
                    s0, e0, d0 = int(m.group(1), 16), int(m.group(2), 16), int(m.group(3), 16)
                    w = max(2, len(m.group(3)) // 2)
                    for off in range(min(e0 - s0 + 1, 1024)):
                        cm[s0 + off] = (d0 + off).to_bytes(w, "big").decode("utf-16-be", errors="ignore")
        if cm:
            cmaps[oid] = cm

    font_cmap: dict[int, tuple[dict[int, str], bool]] = {}
    for oid, dbytes in obj_dicts.items():
        tu = re.search(rb"/ToUnicode\s+(\d+)\s+0\s+R", dbytes)
        if tu and int(tu.group(1)) in cmaps:
            cm = cmaps[int(tu.group(1))]
            font_cmap[oid] = (cm, b"/Identity-H" in dbytes or any(k > 255 for k in cm))

    global_fonts: dict[str, tuple[dict[int, str], bool]] = {}
    for dbytes in obj_dicts.values():
        for fm in re.finditer(rb"/([A-Za-z0-9_.\-+]+)\s+(\d+)\s+0\s+R", dbytes):
            t_oid = int(fm.group(2))
            if t_oid in font_cmap:
                global_fonts[fm.group(1).decode("latin-1")] = font_cmap[t_oid]

    out_lines: list[str] = []
    for oid in sorted(obj_streams):
        if oid in cmaps:
            continue
        stm = obj_streams[oid]
        if b"BT" not in stm:
            continue
        cur_cm = None
        cur_2b = False
        buf: list[str] = []
        for et in stm.split(b"ET"):
            bp = et.find(b"BT")
            if bp == -1:
                continue
            for tok in re.finditer(
                rb"/([A-Za-z0-9_.\-+]+)\s+[\d.\-]+\s+Tf|\(([^()\\]*(?:\\.[^()\\]*)*)\)|<([0-9A-Fa-f]+)>|(Td|TD|T\*|')\b",
                et[bp + 2 :],
            ):
                if tok.group(1):
                    fn = tok.group(1).decode("latin-1")
                    cur_cm, cur_2b = global_fonts.get(fn, (None, False))
                elif tok.group(4):
                    buf.append("\n")
                elif tok.group(2) is not None:
                    raw_b = tok.group(2).replace(b"\\(", b"(").replace(b"\\)", b")")
                    if cur_cm:
                        buf.append("".join(cur_cm.get(b, chr(b) if 32 <= b < 127 else "") for b in raw_b))
                    else:
                        buf.append(raw_b.decode("latin-1", errors="ignore"))
                elif tok.group(3) is not None:
                    hx = tok.group(3).decode("ascii")
                    if len(hx) % 2:
                        hx += "0"
                    hb = bytes.fromhex(hx)
                    if cur_cm and cur_2b and len(hb) % 2 == 0:
                        buf.append("".join(cur_cm.get(int.from_bytes(hb[k : k + 2], "big"), "") for k in range(0, len(hb), 2)))
                    elif cur_cm:
                        buf.append("".join(cur_cm.get(b, "") for b in hb))
                    elif len(hb) % 2 == 0 and len(hb) >= 2:
                        gids = [int.from_bytes(hb[k : k + 2], "big") for k in range(0, len(hb), 2)]
                        if all(3 <= g <= 98 for g in gids):
                            buf.append("".join(chr(g + 29) for g in gids))
                        else:
                            buf.append(hb.decode("latin-1", errors="ignore"))
            buf.append("\n")
        s = "\n".join(ln.strip() for ln in "".join(buf).splitlines() if ln.strip())
        if s:
            out_lines.append(s)
    return "\n".join(out_lines)


def extract_pdf_batch(paths: list[Path]) -> dict[Path, str]:
    """Extract text for a batch of PDFs accurately on both Linux Docker and macOS."""
    res: dict[Path, str] = {}
    try:
        import fitz  # type: ignore

        for p in paths:
            doc = fitz.open(str(p))
            res[p] = "\n".join(page.get_text("text") for page in doc)
            doc.close()
        return res
    except Exception:
        pass

    try:
        from pypdf import PdfReader  # type: ignore

        for p in paths:
            reader = PdfReader(str(p))
            res[p] = "\n".join((pg.extract_text() or "") for pg in reader.pages)
        return res
    except Exception:
        pass

    pdftotext = shutil.which("pdftotext")
    if pdftotext:
        for p in paths:
            proc = subprocess.run(
                [pdftotext, "-layout", str(p), "-"],
                capture_output=True,
                text=True,
                check=False,
            )
            res[p] = proc.stdout
        return res

    swift_bin = shutil.which("swift")
    if swift_bin and Path("/System/Library/Frameworks/PDFKit.framework").exists():
        swift_code = (
            "import Foundation\nimport PDFKit\n"
            "for arg in CommandLine.arguments.dropFirst() {\n"
            "  print(\"<<<FILE:\\(arg)>>>\")\n"
            "  if let doc = PDFDocument(url: URL(fileURLWithPath: arg)) {\n"
            "    for i in 0..<doc.pageCount {\n"
            "      if let pg = doc.page(at: i), let s = pg.string { print(s) }\n"
            "    }\n"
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
                [swift_bin, "-module-cache-path", str(cache_dir), sp] + [str(p) for p in paths],
                capture_output=True,
                text=True,
                check=True,
            )
            cur_path: Path | None = None
            chunks: dict[Path, list[str]] = {}
            str_to_p = {str(p): p for p in paths}
            for ln in proc.stdout.splitlines():
                if ln.startswith("<<<FILE:") and ln.endswith(">>>"):
                    cur_path = str_to_p.get(ln[8:-3])
                    if cur_path is not None:
                        chunks[cur_path] = []
                elif cur_path is not None:
                    chunks[cur_path].append(ln)
            for p in paths:
                res[p] = "\n".join(chunks.get(p, []))
            return res
        finally:
            try:
                os.unlink(sp)
            except OSError:
                pass

    for p in paths:
        res[p] = _stdlib_pdf_text(p)
    return res


def _money(s: str) -> float:
    s = s.strip()
    neg = (s.startswith("(") and s.endswith(")")) or s.startswith("-")
    cleaned = re.sub(r"[^0-9.]", "", s)
    val = float(cleaned)
    return -val if neg else val


def main() -> None:
    workspace = Path(os.environ.get("WORKSPACE", os.environ.get("WORKSPACE_DIR", "/workspace")))
    deal = workspace / "deal"

    # 1. Pre-Loan-Mod Construction Progression
    bc_path = deal / "Lender/FP - Knoxville, TN - Budget Comparison (2019 12 03).xlsx"
    bc_sheets = read_xlsx_sheets(bc_path)
    comp = bc_sheets["Comparison"]
    acq_constr = 0.0
    dec19_constr = 0.0
    for (col, row), val in comp.items():
        if col == "A" and isinstance(val, str) and val.strip() == "Total Construction":
            acq_constr = round(float(comp[("B", row)]), 2)
            dec19_constr = round(float(comp[("C", row)]), 2)
            break
    pre_mod_var = round(dec19_constr - acq_constr, 2)

    feb20_path = deal / "PIP & Renovation/Estimates/Knoxville Tapestry Budget 20200221 - APPROVED.xlsx"
    feb20_budget = read_xlsx_sheets(feb20_path)["Budget"]
    feb20_constr = 0.0
    feb20_ext_ve = 0.0
    for (col, row), val in feb20_budget.items():
        if col == "B" and isinstance(val, str):
            label = val.strip()
            if label == "Total Construction":
                feb20_constr = round(float(feb20_budget[("C", row)]), 2)
            elif label == "GC - Exterior VE":
                feb20_ext_ve = round(float(feb20_budget[("E", row)]), 2)

    # 2. Batch-extract all required PDFs
    contract_pdf = deal / "PIP & Renovation/GC/Exterior/Contract/Owner_Contract_for_Approval_-_Tapestry EXECUTED.pdf"
    sov_pdf = deal / "PIP & Renovation/GC/Interior/Invoices/SOV Breakdown Pay App #1.pdf"
    phg_inv_pdf = deal / "PIP & Renovation/GC/Interior/Invoices/PHG Invoice Tapestry Hotel.pdf"
    coc_dir = deal / "PIP & Renovation/GC/Exterior/Contract/COC"
    co2_pdf = coc_dir / "Owner_Change_Order_2_for_Approval_20-001.pdf"

    # Select canonical PCO PDFs (#01..#25, preferring Revised_* over unrevised)
    pco_by_num: dict[int, Path] = {}
    for p in sorted(coc_dir.glob("*PCO*.pdf")):
        m = re.search(r"PCO_0*(\d+)", p.name, re.IGNORECASE)
        if not m:
            continue
        num = int(m.group(1))
        is_rev = "revised" in p.name.lower()
        if num not in pco_by_num or is_rev:
            pco_by_num[num] = p

    all_pdfs = [contract_pdf, sov_pdf, phg_inv_pdf, co2_pdf] + [
        pco_by_num[k] for k in sorted(pco_by_num)
    ]
    pdf_texts = extract_pdf_batch(all_pdfs)

    # 3. Parse RA-LIN Executed Contract & Exhibit C VE Summary
    c_txt = pdf_texts[contract_pdf]
    m_base = re.search(r"\(\$\s*([0-9,]+(?:\.\d{2})?)\)", c_txt)
    if not m_base:
        raise RuntimeError("Failed to parse Article 2.1 lump sum price from RA-LIN contract")
    ralin_base = round(float(m_base.group(1).replace(",", "")), 2)

    m_totals = re.search(
        r"Totals\s+0\s+0\s+0\s+(\([0-9,]+\)|-[0-9,]+)\s+(\([0-9,]+\)|-[0-9,]+)",
        c_txt,
    )
    if not m_totals:
        raise RuntimeError("Failed to parse Exhibit C Rejected/Accepted VE totals")
    rejected_ve = round(_money(m_totals.group(1)), 2)
    accepted_ve = round(_money(m_totals.group(2)), 2)

    m_orig = re.search(r"Construction Cost \(\$\):\s*([0-9,]+)", c_txt)
    if not m_orig:
        raise RuntimeError("Failed to parse Exhibit D Original Proposal Construction Cost")
    ralin_orig = round(float(m_orig.group(1).replace(",", "")), 2)

    # Parse GI.5 window VE delete credit from Exhibit C (amount immediately preceding first TBD row)
    m_gi5 = re.search(r"\(([0-9]{1,3}(?:,[0-9]{3})+)\)\s*\n\s*TBD", c_txt)
    if not m_gi5:
        m_gi5 = re.search(r"GI\.5.*?\(([0-9]{1,3}(?:,[0-9]{3})+)\)", c_txt, re.DOTALL)
    if not m_gi5:
        raise RuntimeError("Failed to parse GI.5 window deletion credit")
    ext_window_ve_credit = round(-float(m_gi5.group(1).replace(",", "")), 2)

    # 4. Parse ABI Pay App #1 SOV Breakdown (sum of top-level numbered divisions + alternates)
    sov_txt = pdf_texts[sov_pdf]
    sov_div_amounts: list[float] = []
    for raw_ln in sov_txt.splitlines():
        ln = raw_ln.strip()
        if not re.match(r"^\d+\??\s+[A-Za-z]", ln):
            continue
        # Strip division number prefix and find division total (first decimal amount before any "weeks"/"$" progress note)
        before_dollar = ln.split("$")[0]
        amts = re.findall(r"\b\d{1,3}(?:,\d{3})*\.\d{2}\b", before_dollar)
        if amts:
            sov_div_amounts.append(float(amts[0].replace(",", "")))
        else:
            # Handle lines where the division amount wraps onto a nearby line (e.g. Division 28)
            pass
    # Also check Division 28 if its amount wrapped after "Other - Please List"
    div28_m = re.search(
        r"28\s+Electronic Safety and Security.*?\n(?:Other[^\n]*\n)?\s*(\d{1,3}(?:,\d{3})*\.\d{2})",
        sov_txt,
        re.DOTALL,
    )
    if div28_m and not any(
        re.match(r"^28\s+", ln.strip()) and re.search(r"\d+\.\d{2}", ln.split("$")[0])
        for ln in sov_txt.splitlines()
    ):
        sov_div_amounts.append(float(div28_m.group(1).replace(",", "")))
    sov_sum = round(sum(sov_div_amounts), 2)

    # 5. Parse all RA-LIN PCOs (#01..#25, including PCO #004 inside Owner Change Order #2)
    pco_records: dict[int, dict[str, Any]] = {}
    for num, p in sorted(pco_by_num.items()):
        ptxt = pdf_texts[p]
        if "VOID" in p.name.upper() or re.search(r"\bVOID(?:ED)?\b", ptxt[:600], re.IGNORECASE):
            pco_records[num] = {"voided": True, "amount": 0.0, "reason": "VOIDED"}
            continue
        rm = re.search(
            r"CHANGE REASON:\s*(Owner Request|Unforeseen Condition|Existing Condition|Design Change)",
            ptxt,
            re.IGNORECASE,
        )
        reason = rm.group(1) if rm else "Owner Request"
        # Canonicalize casing
        for canon in ("Owner Request", "Unforeseen Condition", "Existing Condition", "Design Change"):
            if reason.lower() == canon.lower():
                reason = canon
                break
        gm = re.search(r"Grand Total:\s*(\(?\s*-?\$?\s*-?[0-9,]+\.\d{2}\)?)", ptxt)
        if not gm:
            raise RuntimeError(f"Missing Grand Total in PCO #{num} ({p.name})")
        amt = round(_money(gm.group(1)), 2)
        pco_records[num] = {"voided": False, "amount": amt, "reason": reason}

    # PCO #004 from Owner Change Order #2
    if 4 not in pco_records:
        co2_txt = pdf_texts[co2_pdf]
        m_pco4 = re.search(r"PCO\s*#?0*4\b.*?(\$?[0-9,]+\.\d{2})", co2_txt, re.DOTALL)
        if not m_pco4:
            raise RuntimeError("Failed to parse PCO #004 from Owner Change Order #2")
        pco_records[4] = {
            "voided": False,
            "amount": round(_money(m_pco4.group(1)), 2),
            "reason": "Owner Request",
        }

    executed_pcos = {k: v for k, v in pco_records.items() if not v["voided"]}
    voided_pcos = {k: v for k, v in pco_records.items() if v["voided"]}

    pco03_amt = executed_pcos[3]["amount"]
    pco25_amt = executed_pcos[25]["amount"]
    embedded_fee = round(pco03_amt - sov_sum, 2)

    reason_buckets: dict[str, dict[str, Any]] = {
        "Owner Request": {"pco_count": 0, "net_amount": 0.0},
        "Unforeseen Condition": {"pco_count": 0, "net_amount": 0.0},
        "Existing Condition": {"pco_count": 0, "net_amount": 0.0},
        "Design Change": {"pco_count": 0, "net_amount": 0.0},
    }
    non_interior_net = 0.0
    for num, rec in sorted(executed_pcos.items()):
        if num in (3, 25):
            continue
        rname = rec["reason"]
        reason_buckets[rname]["pco_count"] += 1
        reason_buckets[rname]["net_amount"] = round(
            reason_buckets[rname]["net_amount"] + rec["amount"], 2
        )
        non_interior_net = round(non_interior_net + rec["amount"], 2)

    all_pco_sum = round(sum(v["amount"] for v in executed_pcos.values()), 2)
    final_ralin_sum = round(ralin_base + all_pco_sum, 2)

    # 6. Parse ABI Direct Post-Closeout Invoice (PHG Invoice Tapestry Hotel.pdf)
    inv_txt = pdf_texts[phg_inv_pdf]
    m_inv_tot = re.search(r"\bTotal\s+\$?([0-9,]+(?:\.\d{2})?)", inv_txt, re.IGNORECASE)
    if not m_inv_tot:
        raise RuntimeError("Failed to parse Total on PHG Invoice Tapestry Hotel.pdf")
    direct_inv_total = round(float(m_inv_tot.group(1).replace(",", "")), 2)

    inv_descs = re.findall(
        r"(#\d+\s*-\s*[A-Za-z][^#\n]*?)(?=\s*#\d+\s*-|\s+1\s+[0-9,]+\.\d{2}|\n|$)",
        inv_txt,
    )
    inv_rates = [float(x.replace(",", "")) for x in re.findall(r"\b1\s+([0-9,]+\.\d{2})\b", inv_txt)]
    if len(inv_descs) != len(inv_rates) or not inv_descs:
        raise RuntimeError(f"PHG Invoice item alignment mismatch: {len(inv_descs)} descs vs {len(inv_rates)} rates")
    bimonthly_clawback = 0.0
    prime_co_surcharge = 0.0
    for d_str, amt_val in zip(inv_descs, inv_rates):
        dl = d_str.lower()
        if "bi-monthly" in dl:
            bimonthly_clawback = round(amt_val, 2)
        elif "extra ra-lin co" in dl:
            prime_co_surcharge = round(amt_val, 2)
    if bimonthly_clawback <= 0 or prime_co_surcharge <= 0:
        raise RuntimeError("Failed to locate bi-monthly clawback or Extra Ra-Lin CO charge on PHG Invoice")

    total_combined_gc = round(final_ralin_sum + direct_inv_total, 2)

    # 7. Parse ABI CO Logs (12-1-20.xlsx and 2020.12.21.xlsx)
    co_log_final = read_xlsx_sheets(
        deal / "PIP & Renovation/GC/Interior/Contract/COC/Knoxville CO Log 2020.12.21.xlsx"
    )["Sheet1"]
    approved_co_by_num: dict[int, tuple[str, float]] = {}
    co_rollup_sheet_total = 0.0
    for r in range(1, 120):
        b_val = co_log_final.get(("B", r))
        c_val = co_log_final.get(("C", r))
        d_val = co_log_final.get(("D", r))
        if isinstance(b_val, (int, float)) and isinstance(d_val, (int, float)):
            approved_co_by_num[int(b_val)] = (str(c_val or ""), round(float(d_val), 2))
        elif b_val is None and c_val is None and isinstance(d_val, (int, float)) and r > 70:
            co_rollup_sheet_total = round(float(d_val), 2)

    approved_co_count = len(approved_co_by_num)
    if abs(co_rollup_sheet_total - pco25_amt) > 0.05:
        raise RuntimeError(f"ABI CO Log total {co_rollup_sheet_total} != PCO #25 {pco25_amt}")

    co_log_dec01 = read_xlsx_sheets(
        deal / "PIP & Renovation/GC/Interior/Contract/COC/Knoxville CO Log 12-1-20.xlsx"
    )["CO Summary"]
    dec01_by_num: dict[int, float] = {}
    dec01_subtotal = 0.0
    for r in range(1, 130):
        b_val = co_log_dec01.get(("B", r))
        c_val = co_log_dec01.get(("C", r))
        d_val = co_log_dec01.get(("D", r))
        if isinstance(b_val, (int, float)) and isinstance(d_val, (int, float)):
            dec01_by_num[int(b_val)] = round(float(d_val), 2)
        elif b_val is None and c_val is None and isinstance(d_val, (int, float)) and r > 80:
            dec01_subtotal = round(float(d_val), 2)

    # Identify window replacement CO, window sills CO, VE credit CO, GPR scanning CO, and penultimate->final diffs dynamically
    co_windows_num = 0
    co_windows_amt = 0.0
    co_sills_amt = 0.0
    co_ve_amt = 0.0
    co_gpr_amt = 0.0
    for num, (desc, amt) in approved_co_by_num.items():
        dl = desc.lower()
        if "window" in dl and "sill" not in dl:
            co_windows_num = num
            co_windows_amt = amt
        elif "window sill" in dl:
            co_sills_amt = amt
        elif dl.startswith("ve") or "value engineering" in dl:
            co_ve_amt = amt
        elif "gpr" in dl or ("scan" in dl and "concrete" in dl):
            co_gpr_amt = amt

    # Dynamic penultimate-to-final CO log reconciliation (no hardcoded CO numbers or descriptions)
    modified_co_num = 0
    modified_co_delta = 0.0
    newly_added_co_num = 0
    newly_added_co_amt = 0.0
    for num, (_, amt) in sorted(approved_co_by_num.items()):
        if num in dec01_by_num:
            diff = round(amt - dec01_by_num[num], 2)
            if abs(diff) > 0.01:
                modified_co_num = num
                modified_co_delta = diff
        else:
            newly_added_co_num = num
            newly_added_co_amt = amt

    # 8. Latest staged Owner Archive Budget tracker window CO transposition
    arch_files = sorted(
        (deal / "PIP & Renovation/Estimates/Archive").glob("Knoxville Tapestry Budget *.xlsx")
    )
    dated_arch = []
    for p in arch_files:
        m = re.search(r"(\d{8})", p.name)
        if m:
            dated_arch.append((int(m.group(1)), p))
    latest_arch_path = max(dated_arch)[1]
    abi_coc_tracker = read_xlsx_sheets(latest_arch_path)["ABI COC"]
    tracker_window_amt = 0.0
    for (col, row), val in abi_coc_tracker.items():
        if col == "B" and isinstance(val, str) and "window replacement" in val.lower():
            tracker_window_amt = round(float(abi_coc_tracker[("C", row)]), 2)
            break
    transposition_overstatement = round(tracker_window_amt - co_windows_amt, 2)

    # 9. Official Interior VE Breakdown (6-25-20)
    ve_sheet = read_xlsx_sheets(
        deal / "PIP & Renovation/GC/Interior/Contract/Offical VE Breakdown 6-25-20.xlsx"
    )["VE BREAKDOWN"]
    gross_ve_sched = 0.0
    lender_ve_adj = 0.0
    for (col, row), val in ve_sheet.items():
        if isinstance(val, str):
            vl = val.strip().lower()
            if "ve totals" in vl:
                cand = ve_sheet.get(("C", row))
                if isinstance(cand, (int, float)):
                    gross_ve_sched = -abs(round(float(cand), 2))
            elif "adjusted contract amount per lender" in vl:
                cand = ve_sheet.get(("C", row))
                if isinstance(cand, (int, float)):
                    lender_ve_adj = abs(round(float(cand), 2))

    # Specific PCOs for window louvers (#16), post-tension cable repair (#07), column medallion EIFS (#18)
    pco_louvers_amt = 0.0
    pco_pt_repair_amt = 0.0
    pco_col_eifs_amt = 0.0
    for num, p in pco_by_num.items():
        if pco_records[num]["voided"]:
            continue
        ptxt_low = pdf_texts[p].lower()
        amt = pco_records[num]["amount"]
        if "window louver" in ptxt_low:
            pco_louvers_amt = amt
        elif "post tension" in ptxt_low or "juliet balcony" in ptxt_low:
            pco_pt_repair_amt = amt
        elif "15 concrete column" in ptxt_low or "eifs texture at 15" in ptxt_low:
            pco_col_eifs_amt = amt

    total_window_addbacks = round(co_windows_amt + co_sills_amt + pco_louvers_amt, 2)
    net_window_ve = round(ext_window_ve_credit + total_window_addbacks, 2)
    net_interior_ve = round(co_ve_amt + bimonthly_clawback, 2)
    pt_and_gpr_total = round(pco_pt_repair_amt + co_gpr_amt, 2)

    audit_output = {
        "as_of_date": "2021-03-15",
        "pre_loan_mod_construction_progression": {
            "acquisition_closing_construction_budget": acq_constr,
            "pre_mod_updated_construction_budget": dec19_constr,
            "pre_mod_construction_variance": pre_mod_var,
            "approved_pip_construction_budget": feb20_constr,
            "approved_budget_interim_exterior_ve_credit": feb20_ext_ve,
        },
        "exterior_prime_contract_and_ve": {
            "original_proposal_amount": ralin_orig,
            "accepted_ve_credit_total": accepted_ve,
            "rejected_ve_alternates_total": rejected_ve,
            "executed_base_contract_amount": ralin_base,
        },
        "interior_consolidation_and_fees": {
            "consolidated_interior_contract_amount": pco03_amt,
            "pay_app1_sov_divisions_sum": sov_sum,
            "embedded_consolidation_fee_amount": embedded_fee,
            "approved_co_count_in_prime_rollup": approved_co_count,
            "approved_co_rollup_amount": pco25_amt,
            "post_closeout_direct_invoice_total": direct_inv_total,
            "post_closeout_prime_co_surcharge_amount": prime_co_surcharge,
        },
        "prime_pco_and_total_gc_reconciliation": {
            "executed_prime_pco_count": len(executed_pcos),
            "voided_prime_pco_count": len(voided_pcos),
            "non_interior_prime_pco_net_total": non_interior_net,
            "non_interior_pco_by_procore_reason": reason_buckets,
            "final_prime_consolidated_contract_sum": final_ralin_sum,
            "total_combined_gc_spend": total_combined_gc,
        },
        "ve_backfire_and_discrepancy_bridges": {
            "window_ve_backfire_bridge": {
                "exterior_window_ve_delete_credit": ext_window_ve_credit,
                "interior_window_replacement_co_num": co_windows_num,
                "interior_window_replacement_co_log_amount": co_windows_amt,
                "latest_owner_tracker_window_co_amount": tracker_window_amt,
                "owner_tracker_window_co_overstatement": transposition_overstatement,
                "interior_window_sills_co_amount": co_sills_amt,
                "exterior_window_louvers_pco_amount": pco_louvers_amt,
                "total_window_addback_changes": total_window_addbacks,
                "net_realized_window_ve_impact": net_window_ve,
            },
            "interior_ve_and_clawback_bridge": {
                "interior_ve_schedule_gross_credit": gross_ve_sched,
                "lender_ve_credit_reduction": lender_ve_adj,
                "executed_interior_ve_co_credit": co_ve_amt,
                "post_closeout_ve_concession_clawback": bimonthly_clawback,
                "net_realized_interior_ve_credit": net_interior_ve,
            },
            "field_incidents_and_co_log_reconciliation": {
                "slab_cable_strike_and_scanning_total": pt_and_gpr_total,
                "exterior_column_eifs_remediation_pco_amount": pco_col_eifs_amt,
                "penultimate_interior_co_log_subtotal": dec01_subtotal,
                "modified_existing_co_num": modified_co_num,
                "modified_existing_co_delta": modified_co_delta,
                "newly_added_co_num": newly_added_co_num,
                "newly_added_co_amount": newly_added_co_amt,
            },
        },
        "audit_flags": [
            {
                "code": "OWNER_TRACKER_CO_TRANSPOSITION",
                "dollar_impact": transposition_overstatement,
                "primary_source": f"PIP & Renovation/Estimates/Archive/{latest_arch_path.name}",
            },
            {
                "code": "PRIME_GC_CONSOLIDATION_FEE_SPREAD",
                "dollar_impact": embedded_fee,
                "primary_source": "PIP & Renovation/GC/Interior/Invoices/SOV Breakdown Pay App #1.pdf",
            },
            {
                "code": "PRIME_GC_CO_SURCHARGE_PASS_THROUGH",
                "dollar_impact": prime_co_surcharge,
                "primary_source": "PIP & Renovation/GC/Interior/Invoices/PHG Invoice Tapestry Hotel.pdf",
            },
            {
                "code": "PAYMENT_SCHEDULE_VE_CLAWBACK",
                "dollar_impact": bimonthly_clawback,
                "primary_source": "PIP & Renovation/GC/Interior/Invoices/PHG Invoice Tapestry Hotel.pdf",
            },
            {
                "code": "WINDOW_VE_SCOPE_BACKFIRE",
                "dollar_impact": total_window_addbacks,
                "primary_source": "PIP & Renovation/GC/Interior/Contract/COC/Knoxville CO Log 2020.12.21.xlsx",
            },
            {
                "code": "STRUCTURAL_SLAB_STRIKE_AND_SCANNING",
                "dollar_impact": pt_and_gpr_total,
                "primary_source": "PIP & Renovation/GC/Exterior/Contract/COC/Owner_PCO_7_for_Approval_20-001.pdf",
            },
        ],
    }

    out_dir = workspace / "deliverables"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "dual_gc_co_attribution_audit.json"
    out_path.write_text(json.dumps(audit_output, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
