#!/usr/bin/env python3
"""Computing oracle for knox-pip-06-ffe-carver-tax-bankruptcy-sofa-audit.

Parses legacy OLE2/BIFF8 .xls Carver procurement ledgers, OOXML .xlsx/.xlsm/.docx closeout and
tracking schedules, and PDFs strictly from /workspace/dataroom/ with zero hardcoded answer literals.
"""
from __future__ import annotations

import json
import os
import re
import struct
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
DATAROOM = WORKSPACE / "dataroom"
OUT_JSON = WORKSPACE / "output/ffe_closeout_and_tax_audit.json"


# ---------------------------------------------------------------------------
# Pure-Python + xlrd hybrid BIFF8 .xls reader
# ---------------------------------------------------------------------------
def _read_ole2_streams(data: bytes) -> dict[str, bytes]:
    if data[:8] != b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        raise ValueError("Not an OLE2 compound document")
    sector_shift = struct.unpack_from("<H", data, 30)[0]
    mini_shift = struct.unpack_from("<H", data, 32)[0]
    sec_size = 1 << sector_shift
    mini_size = 1 << mini_shift
    num_fat_secs = struct.unpack_from("<I", data, 44)[0]
    first_dir_sec = struct.unpack_from("<I", data, 48)[0]
    mini_cutoff = struct.unpack_from("<I", data, 56)[0]
    first_minifat_sec = struct.unpack_from("<I", data, 60)[0]
    num_minifat_secs = struct.unpack_from("<I", data, 64)[0]
    first_difat_sec = struct.unpack_from("<I", data, 68)[0]
    num_difat_secs = struct.unpack_from("<I", data, 72)[0]

    difat = list(struct.unpack_from("<109I", data, 76))
    curr_difat = first_difat_sec
    for _ in range(num_difat_secs):
        if curr_difat >= 0xFFFFFFFE:
            break
        off = 512 + curr_difat * sec_size
        entries = struct.unpack_from(f"<{sec_size // 4}I", data, off)
        difat.extend(entries[:-1])
        curr_difat = entries[-1]
    difat = [s for s in difat if s < 0xFFFFFFFE][:num_fat_secs]

    fat: list[int] = []
    for s in difat:
        off = 512 + s * sec_size
        fat.extend(struct.unpack_from(f"<{sec_size // 4}I", data, off))

    def read_chain(start_sec: int) -> bytes:
        out = bytearray()
        s = start_sec
        seen: set[int] = set()
        while s < 0xFFFFFFFE and s not in seen and s < len(fat):
            seen.add(s)
            off = 512 + s * sec_size
            out.extend(data[off : off + sec_size])
            s = fat[s]
        return bytes(out)

    dir_bytes = read_chain(first_dir_sec)
    minifat: list[int] = []
    if num_minifat_secs > 0 and first_minifat_sec < 0xFFFFFFFE:
        mf_bytes = read_chain(first_minifat_sec)
        minifat = list(struct.unpack_from(f"<{len(mf_bytes) // 4}I", mf_bytes, 0))

    root_mini = b""
    entries_list: list[tuple[str, int, int]] = []
    for i in range(0, len(dir_bytes), 128):
        chunk = dir_bytes[i : i + 128]
        if len(chunk) < 128:
            break
        name_len = struct.unpack_from("<H", chunk, 64)[0]
        obj_type = chunk[66]
        if obj_type == 0 or name_len < 2:
            continue
        name = chunk[: name_len - 2].decode("utf-16le", errors="ignore")
        start_sec = struct.unpack_from("<I", chunk, 116)[0]
        stream_size = struct.unpack_from("<Q", chunk, 120)[0]
        if sec_size == 512:
            stream_size &= 0xFFFFFFFF
        if obj_type == 5 and start_sec < 0xFFFFFFFE:
            root_mini = read_chain(start_sec)
        elif obj_type == 2:
            entries_list.append((name, start_sec, stream_size))

    def read_mini_chain(start_sec: int, size: int) -> bytes:
        out = bytearray()
        s = start_sec
        seen: set[int] = set()
        while s < 0xFFFFFFFE and s not in seen and len(out) < size:
            seen.add(s)
            off = s * mini_size
            out.extend(root_mini[off : off + mini_size])
            s = minifat[s] if s < len(minifat) else 0xFFFFFFFF
        return bytes(out[:size])

    streams: dict[str, bytes] = {}
    for name, start_sec, size in entries_list:
        if size < mini_cutoff and root_mini:
            streams[name] = read_mini_chain(start_sec, size)
        else:
            streams[name] = read_chain(start_sec)[:size]
    return streams


def _rk_to_num(rk: int) -> float:
    is_mul100 = bool(rk & 1)
    is_int = bool(rk & 2)
    if is_int:
        val = float(rk >> 2)
        if rk & 0x80000000:
            val = float((rk - 0x100000000) >> 2)
    else:
        raw64 = (rk & 0xFFFFFFFC) << 32
        val = struct.unpack("<d", struct.pack("<Q", raw64))[0]
    if is_mul100:
        val /= 100.0
    return val


def _parse_biff8_sst(chunks: list[bytes]) -> list[str]:
    if not chunks or len(chunks[0]) < 8:
        return []
    unique = struct.unpack_from("<I", chunks[0], 4)[0]
    ci = 0
    off = 8

    def ensure() -> bool:
        nonlocal ci, off
        while ci < len(chunks) and off >= len(chunks[ci]):
            ci += 1
            off = 0
        return ci < len(chunks)

    def read_u8() -> int:
        nonlocal off
        ensure()
        v = chunks[ci][off]
        off += 1
        return v

    def read_u16() -> int:
        return read_u8() | (read_u8() << 8)

    def read_u32() -> int:
        return read_u16() | (read_u16() << 16)

    def skip_bytes(cnt: int) -> None:
        nonlocal off
        rem = cnt
        while rem > 0 and ensure():
            take = min(len(chunks[ci]) - off, rem)
            off += take
            rem -= take

    out: list[str] = []
    for _ in range(unique):
        if not ensure():
            break
        cch = read_u16()
        flags = read_u8()
        is_16 = bool(flags & 0x01)
        has_ext = bool(flags & 0x04)
        has_rich = bool(flags & 0x08)
        rich_runs = read_u16() if has_rich else 0
        ext_size = read_u32() if has_ext else 0
        chars: list[str] = []
        rem_chars = cch
        while rem_chars > 0 and ensure():
            if off == 0 and rem_chars < cch:
                is_16 = bool(read_u8() & 0x01)
            step = 2 if is_16 else 1
            avail_chars = (len(chunks[ci]) - off) // step
            if avail_chars == 0:
                ci += 1
                off = 0
                continue
            take_chars = min(rem_chars, avail_chars)
            raw_slice = chunks[ci][off : off + take_chars * step]
            off += take_chars * step
            chars.append(raw_slice.decode("utf-16le", "ignore") if is_16 else raw_slice.decode("latin1", "ignore"))
            rem_chars -= take_chars
        if rich_runs:
            skip_bytes(4 * rich_runs)
        if ext_size:
            skip_bytes(ext_size)
        out.append("".join(chars))
    return out


def read_xls(xls_path: Path) -> dict[str, dict[tuple[int, int], object]]:
    try:
        import xlrd  # type: ignore

        wb = xlrd.open_workbook(str(xls_path))
        out: dict[str, dict[tuple[int, int], object]] = {}
        for sh in wb.sheets():
            cells: dict[tuple[int, int], object] = {}
            for r in range(sh.nrows):
                for c in range(sh.ncols):
                    v = sh.cell_value(r, c)
                    if v != "":
                        cells[(c, r)] = v
            out[sh.name] = cells
        return out
    except Exception:
        pass

    streams = _read_ole2_streams(xls_path.read_bytes())
    wb_bytes = streams.get("Workbook") or streams.get("Book")
    if not wb_bytes:
        raise ValueError(f"Missing Workbook stream in {xls_path}")
    recs: list[tuple[int, bytes]] = []
    pos = 0
    n = len(wb_bytes)
    while pos + 4 <= n:
        rid, rlen = struct.unpack_from("<HH", wb_bytes, pos)
        pos += 4
        recs.append((rid, wb_bytes[pos : pos + rlen]))
        pos += rlen

    sheets_meta: list[tuple[str, int]] = []
    sst: list[str] = []
    i = 0
    in_globals = False
    while i < len(recs):
        rid, pay = recs[i]
        if rid == 0x0809:
            sub_type = struct.unpack_from("<H", pay, 2)[0] if len(pay) >= 4 else 0
            in_globals = sub_type == 0x0005
        elif rid == 0x000A and in_globals:
            break
        elif in_globals and rid == 0x0085:
            bof_pos = struct.unpack_from("<I", pay, 0)[0]
            slen, flags = pay[6], pay[7]
            sname = (
                pay[8 : 8 + slen * 2].decode("utf-16le", "ignore")
                if (flags & 1)
                else pay[8 : 8 + slen].decode("latin1", "ignore")
            )
            sheets_meta.append((sname, bof_pos))
        elif in_globals and rid == 0x00FC:
            chunks = [pay]
            j = i + 1
            while j < len(recs) and recs[j][0] == 0x003C:
                chunks.append(recs[j][1])
                j += 1
            sst = _parse_biff8_sst(chunks)
            i = j - 1
        i += 1

    result: dict[str, dict[tuple[int, int], object]] = {}
    for sname, bof_off in sheets_meta:
        cells = {}
        pos = bof_off
        last_f: tuple[int, int] | None = None
        while pos + 4 <= n:
            rid, rlen = struct.unpack_from("<HH", wb_bytes, pos)
            pay = wb_bytes[pos + 4 : pos + 4 + rlen]
            pos += 4 + rlen
            if rid == 0x000A:
                break
            if rid == 0x00FD and len(pay) >= 10:
                r, c, _, idx = struct.unpack_from("<HHHI", pay, 0)
                cells[(c, r)] = sst[idx] if idx < len(sst) else ""
            elif rid == 0x0204 and len(pay) >= 9:
                r, c, _, slen = struct.unpack_from("<HHHH", pay, 0)
                fl = pay[8]
                cells[(c, r)] = (
                    pay[9 : 9 + slen * 2].decode("utf-16le", "ignore")
                    if (fl & 1)
                    else pay[9 : 9 + slen].decode("latin1", "ignore")
                )
            elif rid == 0x0203 and len(pay) >= 14:
                r, c, _, val = struct.unpack_from("<HHHd", pay, 0)
                cells[(c, r)] = val
            elif rid == 0x027E and len(pay) >= 10:
                r, c, _, rk = struct.unpack_from("<HHHI", pay, 0)
                cells[(c, r)] = _rk_to_num(rk)
            elif rid == 0x00BD and len(pay) >= 6:
                r, c_first = struct.unpack_from("<HH", pay, 0)
                c_last = struct.unpack_from("<H", pay, len(pay) - 2)[0]
                off = 4
                for c in range(c_first, c_last + 1):
                    if off + 6 <= len(pay) - 2:
                        _, rk = struct.unpack_from("<HI", pay, off)
                        cells[(c, r)] = _rk_to_num(rk)
                        off += 6
            elif rid == 0x0006 and len(pay) >= 14:
                r, c, _ = struct.unpack_from("<HHH", pay, 0)
                res = pay[6:14]
                if res[6:8] == b"\xff\xff":
                    if res[0] == 0:
                        last_f = (c, r)
                    elif res[0] == 1:
                        cells[(c, r)] = bool(res[2])
                else:
                    cells[(c, r)] = struct.unpack("<d", res)[0]
                    last_f = None
            elif rid == 0x0207 and last_f is not None and len(pay) >= 3:
                slen, fl = struct.unpack_from("<HB", pay, 0)
                cells[last_f] = (
                    pay[3 : 3 + slen * 2].decode("utf-16le", "ignore")
                    if (fl & 1)
                    else pay[3 : 3 + slen].decode("latin1", "ignore")
                )
                last_f = None
        result[sname] = cells
    return result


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


def read_docx_text(docx_path: Path) -> str:
    with zipfile.ZipFile(docx_path, "r") as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    return " ".join(el.text for el in root.iter() if el.tag.endswith("}t") and el.text)


def parse_money(s: str) -> float:
    return float(s.replace(",", "").replace("$", "").replace(" ", "").strip())


def extract_xls_tail_metrics(xls_path: Path) -> dict[str, float]:
    ws = read_xls(xls_path)["WorkSheet1"]
    max_r = max(r for _, r in ws)
    out: dict[str, float] = {}
    # Find category subtotals (blank col 0/1/2, numeric col 7)
    subtotals: list[tuple[int, float]] = []
    for r in range(max_r + 1):
        c0 = str(ws.get((0, r), "")).strip()
        c1 = str(ws.get((1, r), "")).strip()
        c2 = str(ws.get((2, r), "")).strip()
        v7 = ws.get((7, r))
        if isinstance(v7, (int, float)):
            if not c0 and not c1 and not c2 and v7 > 50_000:
                subtotals.append((r, float(v7)))
            lbl = f"{c0} {c2}".upper()
            if "FREIGHT" in c0.upper():
                out["freight_usd"] = float(v7)
                m_pct = re.search(r"(\d+(?:\.\d+)?)\s*%", lbl)
                if m_pct:
                    out["freight_pct"] = float(m_pct.group(1))
            elif "SALES TAX" in c0.upper() and "ACCRU" not in lbl:
                out["tax_primary_usd"] = float(v7)
                m_pct = re.search(r"(\d+(?:\.\d+)?)\s*%", lbl)
                if m_pct:
                    out["tax_pct"] = float(m_pct.group(1))
            elif "ACCRU" in lbl and "TAX" in lbl:
                out["tax_accrued_usd"] = float(v7)
                m_pct = re.search(r"(\d+(?:\.\d+)?)\s*%", lbl)
                if m_pct:
                    out["tax_pct"] = float(m_pct.group(1))
    # Subtotals order in WorkSheet1: [Guestrooms/Bath subtotal, Corridors subtotal, Public Space subtotal, Total Merchandise]
    if len(subtotals) >= 4:
        out["guestrooms_and_corridors_usd"] = round(subtotals[0][1] + subtotals[1][1], 2)
        out["public_space_usd"] = round(subtotals[2][1], 2)
        out["total_merchandise_usd"] = round(subtotals[3][1], 2)
    return out


def main() -> None:
    ffe_dir = DATAROOM / "PIP & Renovation/FFE"
    closeout_dir = ffe_dir / "CLOSE OUT"
    budget_dir = ffe_dir / "Budget"

    # 1. Parse Carver 9.22.21 BIFF8 .xls & closeout summaries
    final_xls = next(p for p in sorted(closeout_dir.glob("*ACTUALS AND ACCRUALS*.xls")))
    m_final = extract_xls_tail_metrics(final_xls)
    ws_final = read_xls(final_xls)["WorkSheet1"]

    # Parse Project Accounting Summary Sheet (9.22.21) & Project Reconciliation Summary (9.22.21)
    acct_922 = read_xlsx(next(p for p in sorted(closeout_dir.glob("Project Accounting Summary Sheet*9.22*.xlsx"))))["Summary"]
    recon_922 = read_xlsx(next(p for p in sorted(closeout_dir.glob("*Project Reconciliation Summary*9.22*.xlsx"))))["Summary"]
    acct_413 = read_xlsx(next(p for p in sorted(closeout_dir.glob("Project Accounting Summary Sheet*4.13*.xlsx"))))["Summary"]

    proc_fee = 0.0
    acct_summary_accrued_tax = 0.0
    total_paid_vendors = 0.0
    for (ci, ri), rec in acct_922.items():
        if ci == 0 and isinstance(rec.get("v"), str):
            lbl = rec["v"].strip().lower()
            v = acct_922.get((2, ri), {}).get("v")
            if isinstance(v, (int, float)):
                if "procurement fee" in lbl:
                    proc_fee = round(float(v), 2)
                elif "estimated accrued sales tax" in lbl:
                    acct_summary_accrued_tax = round(float(v), 2)
                elif "total invoiced by vendors" in lbl:
                    total_paid_vendors = round(float(v), 2)

    apr_2021_accrued_tax = 0.0
    for (ci, ri), rec in acct_413.items():
        if ci == 0 and isinstance(rec.get("v"), str) and "estimated accrued sales tax" in rec["v"].lower():
            apr_2021_accrued_tax = round(float(acct_413[(2, ri)]["v"]), 2)

    draw_count = 0
    total_draws_received = 0.0
    refund_due = 0.0
    for (ci, ri), rec in recon_922.items():
        if ci == 0 and isinstance(rec.get("v"), str):
            lbl = rec["v"].strip()
            v = recon_922.get((2, ri), {}).get("v")
            if re.match(r"^DRAW\s+\d+$", lbl, re.I) and isinstance(v, (int, float)):
                draw_count += 1
            elif lbl.lower() == "total amount requested/received" and isinstance(v, (int, float)):
                total_draws_received = round(float(v), 2)
            elif lbl.lower() == "total refund" and isinstance(v, (int, float)):
                refund_due = round(float(v), 2)

    # Identify manufacturer credit matching refund_due in final_xls
    refund_mfr = ""
    for r in range(max(rr for _, rr in ws_final) + 1):
        v7 = ws_final.get((7, r))
        if isinstance(v7, (int, float)) and abs(float(v7) + refund_due) < 0.05:
            raw_mfr = str(ws_final.get((2, r), "")).strip()
            refund_mfr = raw_mfr.title()
            break

    # Sales Tax Statement 9.22.21 (.docx)
    tax_stmt_922 = read_docx_text(next(p for p in sorted(closeout_dir.glob("*Sales Tax Statement*9.22*.docx"))))
    m_stmt_tax = re.search(r"Accrued\s+Sales\s+Tax[^$]*\$\s*([0-9,\s]+\.\d{2})", tax_stmt_922, re.I)
    stmt_accrued_tax = parse_money(m_stmt_tax.group(1))
    tax_discrepancy = round(abs(acct_summary_accrued_tax - stmt_accrued_tax), 2)

    # 2. Freight & Tax Drift across 2.17.20 and 11.23.20 .xls budgets
    m_feb20 = extract_xls_tail_metrics(next(p for p in sorted(budget_dir.glob("*2.17.20*.xls"))))
    m_nov20 = extract_xls_tail_metrics(next(p for p in sorted(budget_dir.glob("*11.23.20*.xls"))))

    final_tax_rate_pct = m_final["tax_pct"]
    theoretical_total_tax = round(
        (m_final["total_merchandise_usd"] + m_final["freight_usd"]) * (final_tax_rate_pct / 100.0),
        2,
    )

    # 3. Bankrupt lighting vendor & replacement lamp vendor from final_xls
    bankrupt_rows = [
        r
        for r in range(max(rr for _, rr in ws_final) + 1)
        if "bankrup" in (str(ws_final.get((2, r), "")) + " " + str(ws_final.get((3, r), ""))).lower()
    ]
    bankrupt_credit_sum = round(sum(abs(float(ws_final[(7, r)])) for r in bankrupt_rows), 2)
    bankrupt_vendor_tok = str(ws_final.get((2, bankrupt_rows[0]), "")).split()[0].split("-")[0].strip()
    bankrupt_vendor_name = bankrupt_vendor_tok.title()

    bankrupt_orig_po_total = 0.0
    affected_tags: set[str] = set()
    for r in range(max(rr for _, rr in ws_final) + 1):
        v_str = str(ws_final.get((2, r), "")).strip()
        v7 = ws_final.get((7, r))
        if bankrupt_vendor_tok.lower() in v_str.lower() and isinstance(v7, (int, float)) and float(v7) > 0:
            bankrupt_orig_po_total = round(bankrupt_orig_po_total + float(v7), 2)
            affected_tags.add(str(ws_final.get((1, r), "")).strip())

    # Sum replacement lamp vendor fixture lines on affected tags (excluding bulb lines)
    replacement_fixture_cost = 0.0
    for r in range(max(rr for _, rr in ws_final) + 1):
        tag = str(ws_final.get((1, r), "")).strip()
        desc = str(ws_final.get((3, r), "")).strip()
        v7 = ws_final.get((7, r))
        if tag in affected_tags and "alternate" in desc.lower() and isinstance(v7, (int, float)) and float(v7) > 0:
            replacement_fixture_cost = round(replacement_fixture_cost + float(v7), 2)

    forfeited_deposit = round(bankrupt_orig_po_total - bankrupt_credit_sum, 2)
    bankruptcy_net_overrun = round(forfeited_deposit + replacement_fixture_cost - bankrupt_orig_po_total, 2)

    # Multi-ledger 15-unit guestroom sleeper-sofa sizing error
    latest_interim_bud = sorted((DATAROOM / "PIP & Renovation/Estimates/Archive").glob("*.xlsx"))[-1]
    bud_sheets = read_xlsx(latest_interim_bud)
    bud_inv = bud_sheets["Invoices"]

    sofa_qty = 0
    sofa_ffe_cost = 0.0
    for rec in bud_inv.values():
        s = str(rec.get("v") or "")
        m_s = re.search(r"\$([0-9,]+(?:\.\d+)?)\s+increase.*?sofa\s*\(Qty\.\s*(\d+)\)", s, re.I)
        if m_s:
            sofa_ffe_cost = parse_money(m_s.group(1))
            sofa_qty = int(m_s.group(2))
            break

    # Interior GC CO Log for sofa swap (select the most complete / latest CO Log by populated cell count)
    latest_co_log = max(
        (DATAROOM / "PIP & Renovation/GC/Interior/Contract/COC").glob("*CO Log*.xlsx"),
        key=lambda p: len(next(iter(read_xlsx(p).values()))),
    )
    co_cells = next(iter(read_xlsx(latest_co_log).values()))
    sofa_gc_co = 0.0
    for (ci, ri), rec in co_cells.items():
        if ci == 2 and "sofa swap" in str(rec.get("v") or "").lower():
            sofa_gc_co = round(float(co_cells[(3, ri)]["v"]), 2)
            break

    # Architect refund credit in latest in-period Draw Schedule
    latest_ds = sorted((DATAROOM / "PIP & Renovation/Draws/Archive").glob("*Draw Schedule*.xlsx"))[-1]
    ds_sheets = read_xlsx(latest_ds)
    ds_dd = ds_sheets["Draw Detail"]
    sofa_arch_refund = 0.0
    for ri in range(6, max(r for _, r in ds_dd) + 1):
        v = str(ds_dd.get((1, ri), {}).get("v") or "")
        amt = ds_dd.get((6, ri), {}).get("v")
        if "baskervill" in v.lower() and isinstance(amt, (int, float)) and float(amt) < 0:
            sofa_arch_refund = round(abs(float(amt)), 2)
            break

    sofa_gross_cost = round(sofa_ffe_cost + sofa_gc_co, 2)
    sofa_net_loss = round(sofa_gross_cost - sofa_arch_refund, 2)

    # Running D&L log ('Not reported as D&L') & latest Outstanding FFE (11.30.21)
    dl_xlsx = next(p for p in sorted((ffe_dir / "D&L").glob("Running Damage and Loss*.xlsx")))
    dl_cells = next(iter(read_xlsx(dl_xlsx).values()))
    unrep_code = ""
    unrep_qty = 0
    for (ci, ri), rec in dl_cells.items():
        if ci == 2 and "not reported as d&l" in str(rec.get("v") or "").lower():
            unrep_code = str(dl_cells[(6, ri)]["v"]).strip()
            unrep_qty = int(round(float(dl_cells[(10, ri)]["v"])))
            break

    out_ffe_1130 = next(p for p in sorted(ffe_dir.glob("*Outstanding FFE*11.30.21*.xlsx")))
    out_cells = next(iter(read_xlsx(out_ffe_1130).values()))
    undeliv_code = ""
    undeliv_rem_qty = 0
    for (ci, ri), rec in out_cells.items():
        s = str(rec.get("v") or "")
        m_need = re.search(r"(\d+)\s+more\s+still\s+needed", s, re.I)
        if m_need:
            undeliv_rem_qty = int(m_need.group(1))
            undeliv_code = str(out_cells[(1, ri)]["v"]).strip()
            break

    # 4. Shaw Flooring Estimating .xlsm & 3PL Warehouse Overrun
    carpet_xlsm = next(p for p in sorted((ffe_dir / "Specs/Carpet").glob("*.xlsm")))
    eq_cover = read_xlsx(carpet_xlsm)["EQ-Cover"]
    carpet_sy = 0.0
    lvt_sf = 0.0
    lvt_ovg_pct = 0.0
    for (ci, ri), rec in eq_cover.items():
        s = str(rec.get("v") or "").strip()
        if s == "Net Square Yards:":
            carpet_sy = round(float(eq_cover[(3, ri)]["v"]), 2)
        elif s == "Net Square Feet:":
            lvt_sf = round(float(eq_cover[(3, ri)]["v"]), 2)
        elif "includes additional" in s.lower():
            m_ov = re.search(r"additional\s+(\d+(?:\.\d+)?)\s*%", s, re.I)
            if m_ov:
                lvt_ovg_pct = float(m_ov.group(1))

    app_bud = read_xlsx(DATAROOM / "PIP & Renovation/Estimates/Knoxville Tapestry Budget 20200221 - APPROVED.xlsx")["Budget"]
    wh_approved = 0.0
    for (ci, ri), rec in app_bud.items():
        if ci == 1 and str(rec.get("v") or "").strip() == "Warehouse":
            wh_approved = round(float(app_bud[(4, ri)]["v"]), 2)
            break

    ds_sum = ds_sheets["Summary"]
    spent_col = next(ci for (ci, r0), rec in ds_sum.items() if r0 == 12 and str(rec.get("v") or "").strip() == "Spent to Date")
    wh_actual = 0.0
    for (ci, ri), rec in ds_sum.items():
        if ci == 1 and str(rec.get("v") or "").strip() == "Warehouse":
            wh_actual = round(float(ds_sum[(spent_col, ri)]["v"]), 2)
            break

    wh_vendor = ""
    for ri in range(6, max(r for _, r in ds_dd) + 1):
        if str(ds_dd.get((2, ri), {}).get("v") or "").strip() == "Warehouse":
            wh_vendor = str(ds_dd.get((1, ri), {}).get("v") or "").strip()
            if wh_vendor:
                break

    result = {
        "purchasing_agent_closeout_and_cash_reconciliation": {
            "final_guestrooms_and_corridors_merchandise_usd": m_final["guestrooms_and_corridors_usd"],
            "final_public_space_and_boh_merchandise_usd": m_final["public_space_usd"],
            "final_total_ffe_merchandise_usd": m_final["total_merchandise_usd"],
            "final_actual_taxable_freight_usd": round(m_final["freight_usd"], 2),
            "final_vendor_invoiced_sales_tax_paid_usd": round(m_final["tax_primary_usd"], 2),
            "final_total_paid_to_vendors_usd": total_paid_vendors,
            "purchasing_agent_contract_fee_total_usd": proc_fee,
            "purchasing_agent_draw_count": draw_count,
            "purchasing_agent_total_cash_draws_received_usd": total_draws_received,
            "purchasing_agent_cash_refund_due_owner_usd": refund_due,
            "refund_source_vendor_credit_manufacturer": refund_mfr,
        },
        "freight_and_tennessee_use_tax_drift_audit": {
            "baseline_feb_2020_estimated_freight_rate_pct": m_feb20["freight_pct"],
            "baseline_feb_2020_estimated_freight_usd": round(m_feb20["freight_usd"], 2),
            "baseline_feb_2020_estimated_sales_tax_rate_pct": m_feb20["tax_pct"],
            "baseline_feb_2020_estimated_sales_tax_usd": round(m_feb20["tax_primary_usd"], 2),
            "year_end_2020_revised_freight_rate_pct": m_nov20["freight_pct"],
            "year_end_2020_revised_freight_usd": round(m_nov20["freight_usd"], 2),
            "year_end_2020_revised_sales_tax_rate_pct": m_nov20["tax_pct"],
            "year_end_2020_revised_sales_tax_usd": round(m_nov20["tax_primary_usd"], 2),
            "preliminary_2021_closeout_accrued_use_tax_usd": apr_2021_accrued_tax,
            "final_2021_accounting_summary_accrued_use_tax_usd": acct_summary_accrued_tax,
            "final_2021_sales_tax_statement_accrued_use_tax_usd": round(stmt_accrued_tax, 2),
            "internal_accrued_use_tax_discrepancy_usd": tax_discrepancy,
            "theoretical_statutory_total_tax_on_merchandise_plus_freight_usd": theoretical_total_tax,
        },
        "casualty_bankruptcy_and_architect_error_audit": {
            "bankrupt_lighting_vendor_name": bankrupt_vendor_name,
            "bankrupt_lighting_vendor_original_po_total_usd": bankrupt_orig_po_total,
            "bankrupt_lighting_vendor_unpaid_balance_credit_usd": bankrupt_credit_sum,
            "bankrupt_lighting_vendor_forfeited_deposit_usd": forfeited_deposit,
            "replacement_lighting_vendor_fixture_cost_usd": replacement_fixture_cost,
            "lighting_bankruptcy_net_incremental_overrun_usd": bankruptcy_net_overrun,
            "sofa_error_reorder_qty": sofa_qty,
            "sofa_error_ffe_replacement_cost_usd": round(sofa_ffe_cost, 2),
            "sofa_error_interior_gc_swap_co_usd": sofa_gc_co,
            "sofa_error_gross_cost_usd": sofa_gross_cost,
            "sofa_error_architect_refund_credit_usd": sofa_arch_refund,
            "sofa_error_net_unrecovered_owner_loss_usd": sofa_net_loss,
            "unreported_dl_item_spec_code": unrep_code,
            "unreported_dl_item_qty": unrep_qty,
            "undelivered_ffe_item_spec_code": undeliv_code,
            "undelivered_ffe_item_remaining_needed_qty": undeliv_rem_qty,
        },
        "flooring_takeoff_and_warehouse_overrun_audit": {
            "field_carpet_net_square_yards": carpet_sy,
            "guestroom_lvt_net_square_feet": lvt_sf,
            "guestroom_lvt_embedded_overage_pct": lvt_ovg_pct,
            "warehouse_3pl_vendor_name": wh_vendor,
            "warehouse_approved_feb_2020_budget_usd": wh_approved,
            "warehouse_actual_cumulative_paid_usd": wh_actual,
            "warehouse_cost_overrun_usd": round(wh_actual - wh_approved, 2),
        },
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
