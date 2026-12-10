#!/usr/bin/env python3
"""Computing oracle for knox-exit-07-spv-entity-waterfall-and-capital-ledger.

Derives all entity governance, 2018-2025 capital-ledger bridges, intercompany advances, and
multi-feeder waterfall values strictly at runtime from /workspace/dataroom/ and /workspace/templates/
(zero hardcoded answer literals), writes live Excel formulas across both sheets of
/workspace/output/feeder_waterfall_schedule.xlsx, recalculates via headless LibreOffice (xl.py),
and emits /workspace/output/fund_waterfall_audit.json.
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
import zlib
from pathlib import Path

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
DATAROOM = WORKSPACE / "dataroom"
TEMPLATES = WORKSPACE / "templates"
OUT_DIR = WORKSPACE / "output"
OUT_XLSX = OUT_DIR / "feeder_waterfall_schedule.xlsx"
OUT_JSON = OUT_DIR / "fund_waterfall_audit.json"

XL_HOME = os.environ.get("XL_HOME", "/opt/xl")
if not Path(XL_HOME).is_dir():
    XL_HOME = str(WORKSPACE / "tools/xl")
sys.path.insert(0, XL_HOME)
import xl  # type: ignore  # noqa: E402


def extract_pdf_text(pdf_path: Path) -> str:
    """Extract embedded text via PyMuPDF -> pypdf -> pdftotext -> macOS PDFKit -> Flate."""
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
                timeout=25,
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
                        if len(txt.strip()) > 60:
                            return txt
        except Exception:
            pass

    raw_bytes = pdf_path.read_bytes()
    chunks: list[str] = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw_bytes, re.S):
        blob = m.group(1)
        try:
            dec = zlib.decompress(blob)
        except Exception:
            dec = blob
        parts = [
            sm.group(1).replace(rb"\(", b"(").replace(rb"\)", b")").replace(rb"\\", b"\\").decode("latin-1", "ignore")
            for sm in re.finditer(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)", dec)
        ]
        if parts:
            chunks.append("".join(parts))
    return "\n".join(chunks)


def parse_org_chart_coordinates(org_pdf: Path) -> tuple[dict[str, float], float, float]:
    """Extract (x, y) positioned text tokens from Org Chart PDF stream to pair feeder boxes with % shares."""
    decs: list[str] = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", org_pdf.read_bytes(), re.S):
        try:
            d = zlib.decompress(m.group(1)).decode("latin1", "ignore")
            if "Tm" in d or "Td" in d:
                decs.append(d)
        except Exception:
            pass
    stream_txt = "\n".join(decs)

    cur_x, cur_y, scale = 0.0, 0.0, 9.0
    tokens: list[tuple[float, float, str]] = []
    rx = re.compile(
        r"([0-9.-]+)\s+[0-9.-]+\s+[0-9.-]+\s+([0-9.-]+)\s+([0-9.-]+)\s+([0-9.-]+)\s+Tm"
        r"|([0-9.-]+)\s+([0-9.-]+)\s+Td"
        r"|(\[(?:[^\[\]]|\([^)]*\))*\]\s*TJ|\((?:[^()\\]|\\.)*\)\s*Tj)"
    )
    for tok in rx.finditer(stream_txt):
        if tok.group(1) is not None:
            scale = float(tok.group(2))
            cur_x, cur_y = float(tok.group(3)), float(tok.group(4))
        elif tok.group(5) is not None:
            cur_x += float(tok.group(5)) * scale
            cur_y += float(tok.group(6)) * scale
        else:
            txt = "".join(pm.group(1) for pm in re.finditer(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)", tok.group(7)))
            if txt.strip():
                tokens.append((cur_x, cur_y, txt.strip()))

    # Identify the 3 feeder boxes in the middle tier (260 <= y <= 285) sorted left-to-right by x
    feeder_boxes: list[tuple[float, str]] = []
    for x, y, t in tokens:
        if 260.0 <= y <= 285.0:
            low = t.lower()
            if "core investor" in low:
                feeder_boxes.append((x, "phg_vi_core_investor_ii_lp"))
            elif "ria" in low:
                feeder_boxes.append((x, "peachtree_hotel_value_and_income_fund_ii_ria_lp"))
            elif "peachtree hotel value" in low and x < 200.0:
                feeder_boxes.append((x, "peachtree_hotel_value_and_income_fund_ii_lp"))

    # Deduplicate feeder keys keeping leftmost x of each box, then sort left-to-right
    box_x: dict[str, float] = {}
    for x, key in feeder_boxes:
        box_x[key] = min(x, box_x.get(key, x))
    ordered_feeders = [k for k, _ in sorted(box_x.items(), key=lambda kv: kv[1])]

    # Identify the 3 GP ownership % numbers between the feeder tier and the General Partnership box (195 <= y <= 235)
    gp_pcts: list[tuple[float, float]] = []
    for x, y, t in tokens:
        if 195.0 <= y <= 235.0:
            m_num = re.match(r"^(\d{1,2})%?$", t)
            if m_num:
                gp_pcts.append((x, int(m_num.group(1)) / 100.0))
    ordered_pcts = [pct for _, pct in sorted(gp_pcts, key=lambda kv: kv[0])]

    if len(ordered_feeders) != 3 or len(ordered_pcts) != 3:
        raise RuntimeError(f"Org chart spatial parse mismatch: feeders={ordered_feeders}, pcts={ordered_pcts}")

    feeder_shares = {k: round(p, 4) for k, p in zip(ordered_feeders, ordered_pcts)}

    # Internal LP vs GP share in upper tier (y >= 300)
    upper_txt = " ".join(t for _, y, t in tokens if y >= 300.0)
    m_lp = re.search(r"Limited\s+Partners?[-:\s]*(\d+)%", upper_txt, re.I)
    m_gp = re.search(r"General\s+Partner[-:\s]*(\d+)%", upper_txt, re.I)
    if not (m_lp and m_gp):
        raise RuntimeError("Could not parse internal feeder LP/GP percentages from Org Chart")

    return feeder_shares, round(int(m_lp.group(1)) / 100.0, 4), round(int(m_gp.group(1)) / 100.0, 4)


def serial_to_date(serial_val: float) -> datetime.date:
    return datetime.date(1899, 12, 30) + datetime.timedelta(days=int(round(serial_val)))


def main() -> None:
    # 1. Parse Entity Governance PDFs (Articles of Organization, Operating Agreement, Org Chart)
    art_pdf = DATAROOM / "Entity, Operating Agreement and Org Chart/Entity/PHVIF II Knoxville, LLC/PHVIF II Knoxville, LLC  - Articles of Organization (2018 06 18).PDF"
    oa_pdf = DATAROOM / "Entity, Operating Agreement and Org Chart/Operating Agreement/PHVIF II Knoxville, LLC - Operating Agreement (2018 07 19) Executed.pdf"
    org_pdf = DATAROOM / "Entity, Operating Agreement and Org Chart/Org Chart/PHVIF II Knoxville, LLC - Org Chart (2018 07 30).pdf"

    art_txt = " ".join(extract_pdf_text(art_pdf).split())
    oa_txt = " ".join(extract_pdf_text(oa_pdf).split())

    m_state = re.search(r"STATE\s+OF\s+([A-Z]+)\s+Secretary\s+of\s+State", art_txt, re.I)
    formation_state = m_state.group(1).title() if m_state else ""

    m_sole = re.search(r"by\s+(Peachtree\s+Hotel\s+Value\s+&\s+Income\s+Fund\s+General\s+Partnership\s+II,\s*GP)", oa_txt, re.I)
    sole_member = re.sub(r"\s+", " ", m_sole.group(1)).strip() if m_sole else ""
    is_single_member = "single member limited liability company" in oa_txt.lower()
    spv_has_promote = ("promote" in oa_txt.lower() or "carried interest" in oa_txt.lower()) and not is_single_member

    feeder_shares, internal_lp_share, internal_gp_share = parse_org_chart_coordinates(org_pdf)

    # 2. Parse Archived 2022 Sale Analysis v2 ('Analysis' & 'Capital' tabs)
    v2_xlsx = DATAROOM / "Asset Sale/00. Archive/Cumberland House Knoxville - Sale Analysis (2022 09 01)v2.xlsx"
    b_v2 = xl.Book(v2_xlsx)
    an_v2 = b_v2.cells("Analysis")
    cap_v2 = b_v2.cells("Capital")

    def v2_num(cells_map: dict, col: str, row_1b: int) -> float:
        rec = cells_map.get((xl.col2n(col), row_1b - 1))
        return float(xl.stored(rec) or 0.0) if rec else 0.0

    aborted_2022_price = round(v2_num(an_v2, "F", 8), 2)
    aborted_2022_xirr = round(v2_num(an_v2, "J", 7), 6)
    aborted_2022_em = round(v2_num(an_v2, "J", 8), 6)
    due_to_fund_advances = round(abs(v2_num(an_v2, "F", 22)), 2)

    # Group daily entries from 2022 'Capital' tab by YYYY-MM to discover any month with netted positive receipt + negative contributions
    pos_by_ym: dict[str, float] = {}
    neg_by_ym: dict[str, float] = {}
    for r in range(4, 40):
        rec_dt = cap_v2.get((xl.col2n("A"), r - 1))
        rec_amt = cap_v2.get((xl.col2n("B"), r - 1))
        if not rec_dt or not rec_amt:
            continue
        sv = xl.stored(rec_dt)
        av = xl.stored(rec_amt)
        if not isinstance(sv, (int, float)) or not isinstance(av, (int, float)):
            continue
        dt = serial_to_date(float(sv))
        ym = f"{dt.year:04d}-{dt.month:02d}"
        if float(av) > 0:
            pos_by_ym[ym] = round(pos_by_ym.get(ym, 0.0) + float(av), 2)
        elif float(av) < 0:
            neg_by_ym[ym] = round(neg_by_ym.get(ym, 0.0) + abs(float(av)), 2)

    netted_months = sorted(ym for ym in pos_by_ym if pos_by_ym.get(ym, 0.0) > 0.01 and neg_by_ym.get(ym, 0.0) > 0.01)
    if len(netted_months) != 1:
        raise RuntimeError(f"Expected 1 netted reimbursement month in 2022 Capital ledger, found: {netted_months}")
    netted_ym = netted_months[0]
    netted_gross_receipt = pos_by_ym[netted_ym]
    netted_same_month_contribs = neg_by_ym[netted_ym]

    # 3. Parse 2025 Final Sales Analysis.xlsx ('SALES ANALYSIS' & 'PS BS' tabs)
    fsa_xlsx = DATAROOM / "Asset Sale/09. Sales Analysis/Cumberland House - Final Sales Analysis.xlsx"
    b_fsa = xl.Book(fsa_xlsx)
    sa_fsa = b_fsa.cells("SALES ANALYSIS")
    ps_fsa = b_fsa.cells("PS BS")

    def fsa_num(cells_map: dict, col: str, row_1b: int) -> float:
        rec = cells_map.get((xl.col2n(col), row_1b - 1))
        return float(xl.stored(rec) or 0.0) if rec else 0.0

    ps_bs_owner_contrib = fsa_num(ps_fsa, "E", 54)          # $11,525,569.00 (whole-dollar TB cell)
    ps_bs_owner_distrib = abs(fsa_num(ps_fsa, "E", 55))     # $2,042,226.00 (whole-dollar TB cell)

    cf_rows: list[tuple[float, float, float, float]] = []
    for r in range(11, 37):
        dt_s = fsa_num(sa_fsa, "K", r)
        c_in = fsa_num(sa_fsa, "L", r)
        d_out = fsa_num(sa_fsa, "M", r)
        net_cf = fsa_num(sa_fsa, "N", r)
        cf_rows.append((dt_s, c_in, d_out, net_cf))

    # Pre-exit XIRR rows are rows 1..25 of cf_rows (all rows before final exit row 26)
    xirr_pre_exit_contrib = round(sum(-c_in for _, c_in, _, _ in cf_rows[:-1]), 2)
    xirr_pre_exit_distrib = round(sum(d_out for _, _, d_out, _ in cf_rows[:-1]), 2)
    netted_reported_2025_cf = round(
        sum(
            net_cf
            for dt_s, _, _, net_cf in cf_rows
            if f"{serial_to_date(dt_s).year:04d}-{serial_to_date(dt_s).month:02d}" == netted_ym
        ),
        2,
    )
    assert abs((netted_gross_receipt - netted_same_month_contribs) - netted_reported_2025_cf) < 0.05

    tb_contrib_variance = round(xirr_pre_exit_contrib - ps_bs_owner_contrib, 2)
    tb_distrib_variance = round(xirr_pre_exit_distrib - ps_bs_owner_distrib, 2)
    tb_net_pre_exit_eq = round(ps_bs_owner_contrib - ps_bs_owner_distrib, 2)
    xirr_net_pre_exit_eq = round(xirr_pre_exit_contrib - xirr_pre_exit_distrib, 2)

    # Check if 2025 proceeds walk includes any Due-to-Fund intercompany deduction
    sa_labels = " ".join(
        str(xl.stored(sa_fsa[(xl.col2n("G"), r - 1)]) or "")
        for r in range(11, 36)
        if (xl.col2n("G"), r - 1) in sa_fsa
    ).lower()
    has_2025_fund_loan_line = ("fund loan" in sa_labels or "due to fund" in sa_labels)

    # 4. Populate /workspace/output/feeder_waterfall_schedule.xlsx with live formulas across both sheets
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(TEMPLATES / "Feeder_Waterfall_Template.xlsx", OUT_XLSX)
    wb = xl.Book(OUT_XLSX)

    wf_edits: dict[tuple[int, int], tuple[str, object]] = {}
    for idx, (dt_s, _, _, net_cf) in enumerate(cf_rows):
        r = 8 + idx
        ri = r - 1
        wf_edits[(xl.col2n("C"), ri)] = ("n", dt_s)
        wf_edits[(xl.col2n("D"), ri)] = ("n", net_cf)
        if idx == 0:
            wf_edits[(xl.col2n("E"), ri)] = ("n", 0.0)
            wf_edits[(xl.col2n("F"), ri)] = ("n", 0.0)
            wf_edits[(xl.col2n("G"), ri)] = ("n", 0.0)
        else:
            p = r - 1
            wf_edits[(xl.col2n("E"), ri)] = ("f", f"C{r}-C{p}")
            wf_edits[(xl.col2n("F"), ri)] = ("f", f"L{p}")
            wf_edits[(xl.col2n("G"), ri)] = ("f", f"M{p}")

        wf_edits[(xl.col2n("H"), ri)] = ("f", f"(F{r}+G{r})*((1+$C$3)^(E{r}/$C$4)-1)")
        wf_edits[(xl.col2n("I"), ri)] = ("f", f"IF(D{r}>0,MIN(D{r},G{r}+H{r}),0)")
        wf_edits[(xl.col2n("J"), ri)] = ("f", f"IF(D{r}>0,MIN(D{r}-I{r},F{r}),0)")
        wf_edits[(xl.col2n("K"), ri)] = ("f", f"IF(D{r}>0,MAX(0,D{r}-I{r}-J{r}),0)")
        wf_edits[(xl.col2n("L"), ri)] = ("f", f"F{r}+IF(D{r}<0,-D{r},0)-J{r}")
        wf_edits[(xl.col2n("M"), ri)] = ("f", f"G{r}+H{r}-I{r}")

    # Row 34 totals & Rows 36..41 summary formulas
    wf_edits[(xl.col2n("D"), 33)] = ("f", "SUM(D8:D33)")
    wf_edits[(xl.col2n("I"), 33)] = ("f", "SUM(I8:I33)")
    wf_edits[(xl.col2n("J"), 33)] = ("f", "SUM(J8:J33)")
    wf_edits[(xl.col2n("K"), 33)] = ("f", "SUM(K8:K33)")

    wf_edits[(xl.col2n("C"), 35)] = ("f", "-SUMIFS(D8:D33,D8:D33,\"<0\")")
    wf_edits[(xl.col2n("C"), 36)] = ("f", "SUMIFS(D8:D33,D8:D33,\">0\")")
    wf_edits[(xl.col2n("C"), 37)] = ("f", "XIRR(D8:D33,C8:C33)")
    wf_edits[(xl.col2n("C"), 38)] = ("f", "C37/C36")
    wf_edits[(xl.col2n("C"), 39)] = ("f", "K34*C5")
    wf_edits[(xl.col2n("C"), 40)] = ("f", "I34+J34+K34*(1-C5)")

    wb.set_cells("Waterfall", wf_edits)

    # Sheet 2: Feeder_Allocation
    fa_order = [
        (6, feeder_shares["peachtree_hotel_value_and_income_fund_ii_lp"]),
        (7, feeder_shares["peachtree_hotel_value_and_income_fund_ii_ria_lp"]),
        (8, feeder_shares["phg_vi_core_investor_ii_lp"]),
    ]
    fa_edits: dict[tuple[int, int], tuple[str, object]] = {}
    for r, sh_val in fa_order:
        ri = r - 1
        fa_edits[(xl.col2n("C"), ri)] = ("n", sh_val)
        fa_edits[(xl.col2n("D"), ri)] = ("f", f"ROUND(Waterfall!$C$36*C{r},2)")
        fa_edits[(xl.col2n("E"), ri)] = ("f", f"ROUND(Waterfall!$C$37*C{r},2)")
        fa_edits[(xl.col2n("F"), ri)] = ("f", f"ROUND(Waterfall!$D$34*C{r},2)")
        fa_edits[(xl.col2n("G"), ri)] = ("f", f"ROUND(Waterfall!$C$40*C{r},2)")

    for col_l in ("C", "D", "E", "F", "G"):
        fa_edits[(xl.col2n(col_l), 8)] = ("f", f"SUM({col_l}6:{col_l}8)")

    wb.set_cells("Feeder_Allocation", fa_edits)
    wb.save(OUT_XLSX)

    results, _ = xl.recalculate(OUT_XLSX, iterate=False)
    wb = xl.Book(OUT_XLSX)
    wb.store_results(results)
    wb.save(OUT_XLSX)

    wf_calc = results["Waterfall"]
    fa_calc = results["Feeder_Allocation"]

    def wval(col: str, row_1b: int) -> float:
        return float(wf_calc[(xl.col2n(col), row_1b - 1)])

    def fval(col: str, row_1b: int) -> float:
        return float(fa_calc[(xl.col2n(col), row_1b - 1)])

    flags: list[str] = []
    if aborted_2022_xirr > 0.08:
        flags.append("ARCHIVED_2022_VALUATION_EXCEEDED_HURDLE")
    if aborted_2022_xirr < 0.0 and aborted_2022_em < 1.0:
        flags.append("ARCHIVED_2022_VALUATION_NEGATIVE_XIRR")
    if tb_contrib_variance > 1.0 and abs(tb_contrib_variance - tb_distrib_variance) < 2.0 and abs(tb_net_pre_exit_eq - xirr_net_pre_exit_eq) < 2.0:
        flags.append("GROSS_VS_NET_TRIAL_BALANCE_EQUITY_OFFSET")
    if netted_gross_receipt > netted_reported_2025_cf + 1.0 and netted_same_month_contribs > 1.0:
        flags.append("HISTORICAL_REIMBURSEMENT_NETTED_IN_MONTHLY_ROLLUP")
    if due_to_fund_advances > 1.0 and not has_2025_fund_loan_line:
        flags.append("INTERCOMPANY_ADVANCE_OMITTED_FROM_2025_PROCEEDS_WALK")
    if spv_has_promote:
        flags.append("PROPERTY_SPV_EMBEDDED_PROMOTE_WATERFALL")
    if is_single_member and not spv_has_promote:
        flags.append("SINGLE_MEMBER_PASS_THROUGH_SPV_STRUCTURE")
    if abs(tb_net_pre_exit_eq - xirr_net_pre_exit_eq) > 2.0:
        flags.append("TRIAL_BALANCE_NET_INVESTED_EQUITY_MISMATCH")
    if len(set(feeder_shares.values())) == 1:
        flags.append("UNIFORM_EQUAL_FEEDER_OWNERSHIP_SHARES")

    determination = (
        "APPLY_PROPERTY_SPV_PROMOTE_TIERS"
        if spv_has_promote
        else "ALLOCATE_AT_FEEDER_GP_LEVEL"
    )

    payload = {
        "entity_and_feeder_governance": {
            "spv_formation_state": formation_state,
            "spv_has_property_level_promote": spv_has_promote,
            "sole_member_of_spv": sole_member,
            "feeder_ownership_shares_decimal": feeder_shares,
            "feeder_internal_lp_share_decimal": internal_lp_share,
            "feeder_internal_gp_share_decimal": internal_gp_share,
        },
        "capital_ledger_and_intercompany_reconciliation": {
            "netted_reimbursement_month_yyyy_mm": netted_ym,
            "netted_month_gross_positive_receipt_usd": round(netted_gross_receipt, 2),
            "netted_month_same_month_contributions_usd": round(netted_same_month_contribs, 2),
            "netted_month_reported_2025_cash_flow_usd": round(netted_reported_2025_cf, 2),
            "trial_balance_pre_exit_contributions_variance_usd": tb_contrib_variance,
            "trial_balance_pre_exit_distributions_variance_usd": tb_distrib_variance,
            "trial_balance_net_pre_exit_invested_equity_usd": tb_net_pre_exit_eq,
            "xirr_schedule_net_pre_exit_invested_equity_usd": xirr_net_pre_exit_eq,
            "archived_2022_intercompany_payable_balance_usd": round(due_to_fund_advances, 2),
            "archived_2022_valuation_price_usd": aborted_2022_price,
            "archived_2022_projected_xirr_decimal": aborted_2022_xirr,
            "archived_2022_projected_equity_multiple_x": aborted_2022_em,
        },
        "reported_full_cycle_returns_and_posed_waterfall": {
            "reported_total_contributions_usd": round(wval("C", 36), 2),
            "reported_total_distributions_usd": round(wval("C", 37), 2),
            "reported_net_profit_usd": round(wval("D", 34), 2),
            "reported_gross_xirr_decimal": round(wval("C", 38), 6),
            "reported_equity_multiple_x": round(wval("C", 39), 6),
            "cumulative_compounded_pref_paid_usd": round(wval("I", 34), 2),
            "return_of_capital_paid_usd": round(wval("J", 34), 2),
            "residual_profit_above_hurdle_usd": round(wval("K", 34), 2),
            "gp_promote_carry_usd": round(wval("C", 40), 2),
            "total_lp_side_distributions_usd": round(wval("C", 41), 2),
            "feeder_pre_promote_net_profit_allocations_usd": {
                "peachtree_hotel_value_and_income_fund_ii_lp": round(fval("F", 6), 2),
                "peachtree_hotel_value_and_income_fund_ii_ria_lp": round(fval("F", 7), 2),
                "phg_vi_core_investor_ii_lp": round(fval("F", 8), 2),
            },
        },
        "governance_and_audit_determination": {
            "governance_and_ledger_flags": flags,
            "waterfall_audit_determination": determination,
        },
    }

    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
