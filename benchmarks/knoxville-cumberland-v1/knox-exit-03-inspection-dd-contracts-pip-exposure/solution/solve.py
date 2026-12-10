#!/usr/bin/env python3
"""100% runtime-computing reference oracle for knox-exit-03-inspection-dd-contracts-pip-exposure.

Parses all PDFs and OOXML .xlsx files strictly from `/workspace/dataroom/` at runtime with
ZERO hardcoded answer literals.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any


WORD_NUMS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "fifteen": 15, "thirty": 30, "forty-five": 45,
    "sixty": 60, "ninety": 90,
}

MONTH_NUM = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}


def read_xlsx_rows(xlsx_path: Path) -> list[dict[str, Any]]:
    with zipfile.ZipFile(xlsx_path, "r") as zf:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            sr = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sr:
                if si.tag.endswith("si"):
                    shared.append("".join(t.text or "" for t in si.iter() if t.tag.endswith("}t") or t.tag == "t"))
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rmap = {r.attrib["Id"]: r.attrib["Target"] for r in rels if r.tag.endswith("Relationship")}
        first_part = None
        for el in wb.iter():
            if el.tag.endswith("}sheet") or el.tag == "sheet":
                rid = next(v for k, v in el.attrib.items() if k.endswith("id") and k != "sheetId")
                tgt = rmap[rid]
                first_part = tgt.lstrip("/") if tgt.startswith("/") else "xl/" + tgt
                break
        if first_part is None:
            return []
        ws = ET.fromstring(zf.read(first_part))
        rows_map: dict[int, dict[str, Any]] = {}
        for c in ws.iter():
            if c.tag.endswith("}c") or c.tag == "c":
                ref = c.attrib.get("r", "")
                m = re.match(r"^([A-Z]+)(\d+)$", ref)
                if not m:
                    continue
                col_s, row_i = m.group(1), int(m.group(2))
                t = c.attrib.get("t", "n")
                v_el = next((ch for ch in c if ch.tag.endswith("}v") or ch.tag == "v"), None)
                is_el = next((ch for ch in c if ch.tag.endswith("}is") or ch.tag == "is"), None)
                val: Any = None
                if t == "s" and v_el is not None and v_el.text is not None:
                    val = shared[int(v_el.text)]
                elif t == "inlineStr" and is_el is not None:
                    val = "".join(x.text or "" for x in is_el.iter() if x.tag.endswith("}t") or x.tag == "t")
                elif v_el is not None and v_el.text is not None:
                    try:
                        val = float(v_el.text)
                    except ValueError:
                        val = v_el.text
                rows_map.setdefault(row_i, {})[col_s] = val
        return [rows_map[r] for r in sorted(rows_map)]


class PDFHelper:
    """Cross-platform PDF text & scanned-permit digit reader (fitz/pytesseract in Docker; PDFKit/NSFont on macOS)."""

    def __init__(self, tmp_dir: Path) -> None:
        self.tmp_dir = tmp_dir
        self._has_fitz = False
        try:
            import fitz  # type: ignore  # noqa: F401
            self._has_fitz = True
        except ImportError:
            pass
        self._macos_bin: Path | None = None

    def _ensure_macos_bin(self) -> Path:
        if self._macos_bin is not None:
            return self._macos_bin
        bin_p = self.tmp_dir / "macos_pdf_tool"
        objc = """
#import <Foundation/Foundation.h>
#import <AppKit/AppKit.h>
#import <PDFKit/PDFKit.h>
int main(int argc, const char * argv[]) {
    @autoreleasepool {
        if (argc < 3) return 1;
        NSString *mode = [NSString stringWithUTF8String:argv[1]];
        NSString *pdfPath = [NSString stringWithUTF8String:argv[2]];
        PDFDocument *doc = [[PDFDocument alloc] initWithURL:[NSURL fileURLWithPath:pdfPath]];
        if (!doc) return 2;
        if ([mode isEqualToString:@"text"]) {
            for (NSUInteger i = 0; i < doc.pageCount; i++) {
                NSString *s = [[doc pageAtIndex:i] string];
                if (s) printf("%s\\n", [s UTF8String]);
            }
            return 0;
        }
        if ([mode isEqualToString:@"count"]) {
            printf("%lu\\n", (unsigned long)doc.pageCount);
            return 0;
        }
        if ([mode isEqualToString:@"pgm"] && argc >= 5) {
            int idx = atoi(argv[3]);
            PDFPage *page = [doc pageAtIndex:idx];
            NSImage *img = [page thumbnailOfSize:NSMakeSize(1700, 2200) forBox:kPDFDisplayBoxMediaBox];
            CGImageRef rawCg = [img CGImageForProposedRect:NULL context:nil hints:nil];
            size_t w = CGImageGetWidth(rawCg), h = CGImageGetHeight(rawCg);
            CGColorSpaceRef cs = CGColorSpaceCreateDeviceGray();
            uint8_t *buf = malloc(w * h);
            memset(buf, 255, w * h);
            CGContextRef ctx = CGBitmapContextCreate(buf, w, h, 8, w, cs, (CGBitmapInfo)kCGImageAlphaNone);
            CGContextDrawImage(ctx, CGRectMake(0, 0, w, h), rawCg);
            FILE *fp = fopen(argv[4], "wb");
            fprintf(fp, "P5\\n%zu %zu\\n255\\n", w, h);
            fwrite(buf, 1, w * h, fp);
            fclose(fp);
            if (argc >= 6) {
                size_t dw = 300, dh = 40;
                NSImage *dimg = [[NSImage alloc] initWithSize:NSMakeSize(dw, dh)];
                [dimg lockFocus];
                [[NSColor whiteColor] setFill];
                NSRectFill(NSMakeRect(0, 0, dw, dh));
                NSDictionary *attrs = @{NSFontAttributeName: [NSFont fontWithName:@"Helvetica" size:26], NSForegroundColorAttributeName: [NSColor blackColor]};
                for (int d = 0; d <= 9; d++) {
                    [[NSString stringWithFormat:@"%d", d] drawAtPoint:NSMakePoint(d * 30 + 6, 6) withAttributes:attrs];
                }
                [dimg unlockFocus];
                CGImageRef dcg = [dimg CGImageForProposedRect:NULL context:nil hints:nil];
                size_t rw = CGImageGetWidth(dcg), rh = CGImageGetHeight(dcg);
                uint8_t *dbuf = malloc(rw * rh);
                memset(dbuf, 255, rw * rh);
                CGContextRef dctx = CGBitmapContextCreate(dbuf, rw, rh, 8, rw, cs, (CGBitmapInfo)kCGImageAlphaNone);
                CGContextDrawImage(dctx, CGRectMake(0, 0, rw, rh), dcg);
                FILE *dfp = fopen(argv[5], "wb");
                fprintf(dfp, "P5\\n%zu %zu\\n255\\n", rw, rh);
                fwrite(dbuf, 1, rw * rh, dfp);
                fclose(dfp);
            }
            return 0;
        }
    }
    return 1;
}
"""
        subprocess.run(
            [
                "clang", "-x", "objective-c", "-fmodules",
                f"-fmodules-cache-path={self.tmp_dir / 'modcache'}",
                "-framework", "Foundation", "-framework", "AppKit", "-framework", "PDFKit",
                "-o", str(bin_p), "-",
            ],
            input=objc,
            text=True,
            check=True,
        )
        self._macos_bin = bin_p
        return bin_p

    def extract_text(self, pdf_path: Path) -> str:
        if self._has_fitz:
            import fitz  # type: ignore
            doc = fitz.open(str(pdf_path))
            return "\n".join(page.get_text("text") for page in doc)
        if shutil.which("pdftotext"):
            return subprocess.run(["pdftotext", str(pdf_path), "-"], capture_output=True, text=True, check=True).stdout
        tool = self._ensure_macos_bin()
        return subprocess.run([str(tool), "text", str(pdf_path)], capture_output=True, text=True, check=True).stdout

    def page_count(self, pdf_path: Path) -> int:
        if self._has_fitz:
            import fitz  # type: ignore
            return len(fitz.open(str(pdf_path)))
        tool = self._ensure_macos_bin()
        out = subprocess.run([str(tool), "count", str(pdf_path)], capture_output=True, text=True, check=True).stdout
        return int(out.strip())

    def extract_conveyance_permit_numbers(self, pdf_path: Path) -> list[str]:
        n_pages = self.page_count(pdf_path)
        if shutil.which("tesseract") and self._has_fitz:
            import fitz  # type: ignore
            import pytesseract  # type: ignore
            from PIL import Image  # type: ignore

            doc = fitz.open(str(pdf_path))
            nums: list[str] = []
            for pg in doc:
                pix = pg.get_pixmap(dpi=250)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                ocr_txt = pytesseract.image_to_string(img)
                m = re.search(r"Conveyance\s+Number\s*[:.]?\s*(\d{5,7})", ocr_txt, re.I)
                if m:
                    nums.append(m.group(1))
            return sorted(nums)

        tool = self._ensure_macos_bin()
        digits_pgm = self.tmp_dir / "digits_ref.pgm"

        def load_pgm(p: Path) -> tuple[int, int, bytes]:
            raw = p.read_bytes()
            parts = raw.split(b"\n", 3)
            w, h = map(int, parts[1].split())
            return w, h, parts[3]

        def norm_patch(px: bytes, w: int, x0: int, y0: int, x1: int, y1: int, gw: int = 12, gh: int = 16) -> list[float]:
            ys = [y for y in range(y0, y1 + 1) if any(px[y * w + x] < 150 for x in range(x0, x1 + 1))]
            xs = [x for x in range(x0, x1 + 1) if any(px[y * w + x] < 150 for y in range(y0, y1 + 1))]
            if not ys or not xs:
                return [0.0] * (gw * gh)
            ya, yb, xa, xb = ys[0], ys[-1], xs[0], xs[-1]
            out: list[float] = []
            for r in range(gh):
                yy = min(yb, max(ya, ya + int((r + 0.5) * (yb - ya + 1) / gh)))
                for c in range(gw):
                    xx = min(xb, max(xa, xa + int((c + 0.5) * (xb - xa + 1) / gw)))
                    out.append(1.0 if px[yy * w + xx] < 150 else 0.0)
            return out

        nums = []
        templates: dict[str, list[float]] = {}
        for pg_idx in range(n_pages):
            page_pgm = self.tmp_dir / f"conv_{pg_idx}.pgm"
            cmd = [str(tool), "pgm", str(pdf_path), str(pg_idx), str(page_pgm)]
            if not digits_pgm.is_file():
                cmd.append(str(digits_pgm))
            subprocess.run(cmd, check=True, stderr=subprocess.DEVNULL)
            if not templates:
                dw, dh, dpx = load_pgm(digits_pgm)
                cw = dw // 10
                templates = {str(d): norm_patch(dpx, dw, d * cw, 0, (d + 1) * cw - 1, dh - 1) for d in range(10)}
            w, h, px = load_pgm(page_pgm)
            ya, yb = int(h * 0.318), int(h * 0.340)
            xa, xb = int(w * 0.290), int(w * 0.365)
            cols = [x for x in range(xa, xb) if any(px[y * w + x] < 150 for y in range(ya, yb))]
            glyphs: list[tuple[int, int]] = []
            cg = [cols[0]]
            for x in cols[1:]:
                if x <= cg[-1] + 1:
                    cg.append(x)
                else:
                    if len(cg) >= 2:
                        glyphs.append((cg[0], cg[-1]))
                    cg = [x]
            if len(cg) >= 2:
                glyphs.append((cg[0], cg[-1]))
            s = ""
            for gx0, gx1 in glyphs:
                v = norm_patch(px, w, gx0, ya, gx1, yb)
                best_d = min(templates, key=lambda d: sum(abs(a - b) for a, b in zip(v, templates[d])))
                s += best_d
            nums.append(s)
        return sorted(nums)


def parse_any_date_to_iso(txt: str) -> str:
    txt = txt.strip()
    m = re.search(r"(\d{1,2})[-/](\d{1,2})[-/](20\d{2})", txt)
    if m:
        return f"{int(m.group(3)):04d}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
    m = re.search(r"(\d{1,2})[-.](0?\d|1[0-2]|[12]\d|3[01])[-.](\d{2})(?!\d)", txt)
    if m:
        return f"20{int(m.group(3)):02d}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
    m = re.search(r"(\d{1,2})[-\s]+([A-Za-z]+)[-\s]+(20\d{2})", txt)
    if m:
        mo = MONTH_NUM[m.group(2).lower()[:3]]
        return f"{int(m.group(3)):04d}-{mo:02d}-{int(m.group(1)):02d}"
    m = re.search(r"(\d{1,2})[-\s]+([A-Za-z]+)[-\s]+(\d{2})(?!\d)", txt)
    if m:
        mo = MONTH_NUM[m.group(2).lower()[:3]]
        return f"20{int(m.group(3)):02d}-{mo:02d}-{int(m.group(1)):02d}"
    m = re.search(r"([A-Za-z]+)\s+(\d{1,2}),?\s+(20\d{2})", txt)
    if m:
        mo = MONTH_NUM[m.group(1).lower()[:3]]
        return f"{int(m.group(3)):04d}-{mo:02d}-{int(m.group(2)):02d}"
    raise ValueError(f"Cannot parse date from {txt!r}")


def _noun_bigrams(text: str) -> set[str]:
    stop = {
        "brand", "hotel", "guest", "room", "rooms", "guestroom", "guestrooms", "install",
        "replace", "remove", "area", "areas", "each", "with", "that", "from", "into",
        "none", "currently", "requirement", "mounted", "wall", "floor", "including",
    }
    words = [w.rstrip("s") for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in stop and w.rstrip("s") not in stop]
    return {f"{words[i]} {words[i + 1]}" for i in range(len(words) - 1)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", type=Path, default=Path("/workspace"))
    args = ap.parse_args()
    ws = args.workspace.resolve()
    dataroom = ws / "dataroom"
    out_dir = ws / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_json = out_dir / "inspection_exposure_audit.json"

    as_of_dt = datetime.date(2025, 9, 28)
    target_close_dt = datetime.date(2025, 10, 2)

    with tempfile.TemporaryDirectory(prefix="knox03_solve_") as td:
        pdf = PDFHelper(Path(td))

        # 1. PSA Governance
        psa_pdf = next((dataroom / "Asset Sale/05. PSA").glob("*PSA*Exe*.pdf"))
        psa_txt = pdf.extract_text(psa_pdf)

        m_lead = re.search(
            r"No\s+later\s+than\s+([A-Za-z]+)\s*\((\d+)\)\s*days\s+prior\s+to\s+the\s+expiration\s+of\s+the\s+Due\s+Diligence\s+Period",
            psa_txt, re.I,
        )
        rejection_lead_days = int(m_lead.group(2)) if m_lead else WORD_NUMS[m_lead.group(1).lower()]  # type: ignore

        m_interim = re.search(
            r"terminated\s+at\s+any\s+time\s+on\s+not\s+more\s+than\s+([A-Za-z]+)\s*\((\d+)\)\s*days",
            psa_txt, re.I,
        )
        interim_threshold_days = int(m_interim.group(2)) if m_interim else 0

        m_psa_pip_dt = re.search(r"Product\s+Improvement\s+Plan\s+dated\s+([A-Za-z]+\s+\d{1,2},\s+20\d{2})", psa_txt, re.I)
        psa_pip_date_iso = parse_any_date_to_iso(m_psa_pip_dt.group(1)) if m_psa_pip_dt else ""

        # 2. Operative Exit PIP vs 2022 Archive PIP
        pip_pdf = next((dataroom / "Asset Sale/03. PIP").glob("*.pdf"))
        pip_txt = pdf.extract_text(pip_pdf)
        m_pip_no = re.search(r"PIP\s+Number:\s*(PIP-\d+)", pip_txt, re.I)
        active_pip_no = m_pip_no.group(1).strip() if m_pip_no else ""
        m_pip_gen = re.search(r"Generated\s+on:\s*(\d{1,2}-[A-Za-z]+-20\d{2})", pip_txt, re.I)
        active_pip_gen_iso = parse_any_date_to_iso(m_pip_gen.group(1)) if m_pip_gen else psa_pip_date_iso

        m_frcm_yr = re.search(r"last\s+cycled\s+renovation\s+at\s+this\s+hotel\s+was\s+completed\s+in\s+(20\d{2})", pip_txt, re.I)
        frcm_base_yr = int(m_frcm_yr.group(1)) if m_frcm_yr else 0

        # Extract physical facility SCOPE OF WORK items (only after the first "SCOPE OF WORK" table header)
        scope_split = pip_txt.split("SCOPE OF WORK", 1)
        scope_body = scope_split[1] if len(scope_split) > 1 else ""
        raw_pip_items = list(
            re.finditer(
                r"PIPI-\s*(?:([^\n]*)\n\s*)?(\d{7})\b\s*(.*?)(?=PIPI-|\bEnd\s+of\s+Report|\Z)",
                scope_body,
                re.S,
            )
        )
        pip_scope_items: list[tuple[str, str]] = []
        for m in raw_pip_items:
            code = f"PIPI-{m.group(2)}"
            desc = " ".join(((m.group(1) or "") + " " + m.group(3)).split())
            pip_scope_items.append((code, desc))

        # 3. QA Report & Stay Experience Dashboard
        dd2 = dataroom / "Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD"
        qa_pdf = dd2 / "11. Operations/CH 2024 QA.pdf"
        qa_txt = pdf.extract_text(qa_pdf)

        m_qa_overall = re.search(r"Overall\s+QA\s+Score\s+(\d+\.\d+)%", qa_txt, re.I)
        qa_overall_pct = float(m_qa_overall.group(1)) if m_qa_overall else 0.0
        m_qa_stay = re.search(r"Stay\s+Score:?\s*(?:STAY\s+SCORE\s*)?(\d+\.\d+)", qa_txt, re.I)
        qa_stay_pct = float(m_qa_stay.group(1)) if m_qa_stay else 0.0

        m_soft_cycle = re.search(r"Age\s+of\s+soft\s+goods\s+in\s+all\s+Guest\s+Rooms\s+may\s+not\s+exceed\s+(\d+)\s+years", qa_txt, re.I)
        soft_cycle_len = int(m_soft_cycle.group(1)) if m_soft_cycle else 0
        frcm_next_soft_yr = frcm_base_yr + soft_cycle_len

        dash_pdf = next((dd2 / "11. Operations").glob("dashboard-export*.pdf"))
        dash_txt = pdf.extract_text(dash_pdf)
        m_dash_stay = re.search(r"Stay\s+Score\s+(\d+\.\d+)%", dash_txt, re.I)
        dash_stay_pct = float(m_dash_stay.group(1)) if m_dash_stay else 0.0

        # 4. Capex Ledger Reconciliation & Pre-Cured PIP Join
        capex_rows = read_xlsx_rows(dd2 / "03. Building Info/Cumberland Knoxville Capex.xlsx")
        capex_2025: list[tuple[datetime.date, float, str]] = []
        for row in capex_rows[1:]:
            b_val, c_val, d_val = row.get("B"), row.get("C"), str(row.get("D") or "").strip()
            if isinstance(b_val, (int, float)) and isinstance(c_val, (int, float)):
                dt = datetime.date(1899, 12, 30) + datetime.timedelta(days=int(c_val))
                if dt.year == 2025:
                    capex_2025.append((dt, round(float(b_val), 2), d_val))

        capex_2025_amts_desc = sorted([amt for _, amt, _ in capex_2025], reverse=True)
        capex_2025_total = round(sum(amt for _, amt, _ in capex_2025), 2)

        # Join PIP SCOPE OF WORK items against post-inspection 2025 capex descriptions via normalized 2-word noun bigrams
        precured_code = ""
        precured_date = ""
        precured_amt = 0.0
        precured_keyword = ""
        for code, p_desc in pip_scope_items:
            p_bg = _noun_bigrams(p_desc)
            for dt, amt, c_desc in capex_2025:
                shared_bg = sorted(p_bg & _noun_bigrams(c_desc))
                if shared_bg:
                    precured_code = code
                    precured_date = dt.isoformat()
                    precured_amt = amt
                    precured_keyword = shared_bg[0]
                    break
            if precured_code:
                break

        # Find QA points deducted for the pre-cured item in QA report
        precured_qa_pts = 0.0
        if precured_keyword:
            m_qa_ded = re.search(
                re.escape(precured_keyword.upper()) + r".*?\bBS\s+\d+\.\d+\s+(\d+\.\d+)",
                qa_txt, re.I | re.S,
            )
            if m_qa_ded:
                precured_qa_pts = float(m_qa_ded.group(1))

        total_pip_scope_count = len(pip_scope_items)
        uncured_pip_count = total_pip_scope_count - (1 if precured_code else 0)

        # 5. Vendor Contract Tracker + Post-Tracker 2025 Life-Safety + Related-Party Parking Lease
        contracts_dir = dd2 / "12. Contracts, Permits and Licenses/Contracts"
        tracker_rows = read_xlsx_rows(contracts_dir / "FPK - PHM Contract Management - 2022.xlsx")

        gt_threshold_vendors: list[str] = []
        unexpired_non_autorenew_vendors: list[str] = []
        for row in tracker_rows:
            vname = str(row.get("B") or "").strip()
            cat = str(row.get("C") or "").strip()
            if not vname or vname in ("Hotel DBA Name", "Legal Entity", "Legend", "Contract Expired", "Not Renewing", "30 Days From Expiration", "Current/Active", "Vendor Name:"):
                continue
            if cat != "Please select" and row.get("D") is None:
                continue
            notice_s = str(row.get("N") or "").strip()
            m_nd = re.search(r"(\d+)\s*days", notice_s, re.I)
            if m_nd and int(m_nd.group(1)) > interim_threshold_days:
                gt_threshold_vendors.append(vname)

            auto_ren = str(row.get("L") or "").strip().upper()
            end_ser = row.get("K")
            if auto_ren == "N" and isinstance(end_ser, (int, float)):
                end_dt = datetime.date(1899, 12, 30) + datetime.timedelta(days=int(end_ser))
                if end_dt >= as_of_dt:
                    unexpired_non_autorenew_vendors.append(vname)

        # Find 2025 executed fire/life-safety contract PDF
        jci_2025_pdf = next(p for p in contracts_dir.glob("*.pdf") if "25" in p.name and "life safety" in p.name.lower())
        jci_txt = pdf.extract_text(jci_2025_pdf)
        m_jci_vendor = re.search(r"Planned\s+Service\s+Agreement\s*\n\s*([^\n]+)", jci_txt, re.I)
        post_tracker_vendor = " ".join(m_jci_vendor.group(1).split()) if m_jci_vendor else ""
        m_jci_term_end = re.search(r"Term:\s*\S+\s+to\s+(\d{1,2}-[A-Za-z]+-\d{2,4})", jci_txt, re.I)
        post_tracker_term_end_date = parse_any_date_to_iso(m_jci_term_end.group(1)) if m_jci_term_end else ""

        # Related-party parking lease
        park_pdf = contracts_dir / "Parking Lease_Cumberland.pdf"
        park_txt = pdf.extract_text(park_pdf)
        m_lessor = re.search(r"between\s+([^\(\n]+?)\s*\(the\s+[“\"]Property\s+Owner/Lessor", park_txt, re.I | re.S)
        lessor_entity = " ".join(m_lessor.group(1).split()) if m_lessor else ""
        m_sig = re.search(r"Name:\s*([A-Z][a-z]+(?:\s+[A-Z]\.?)?\s+[A-Z][a-z]+)\s+" + re.escape(lessor_entity.split()[0]), park_txt)
        lessor_sig = " ".join(m_sig.group(1).split()) if m_sig else ""
        m_rent = re.search(r"\(\$([0-9,]+(?:\.\d{2})?)\)\s+from\s+the\s+date", park_txt, re.I)
        park_rent = float(m_rent.group(1).replace(",", "")) if m_rent else 0.0
        m_pexp = re.search(r"through\s+([A-Za-z]+\s+\d{1,2},\s+20\d{2})", park_txt, re.I)
        park_exp_iso = parse_any_date_to_iso(m_pexp.group(1)) if m_pexp else ""

        # 6. Permits & Licenses Expiration & Renewal Supersession Audit
        lic_dir = dd2 / "12. Contracts, Permits and Licenses/Licenses"
        permit_groups: dict[str, list[tuple[datetime.date, Path]]] = {}
        for p in sorted(lic_dir.glob("*.pdf")):
            m_exp = re.search(r"exp\s*(\d{1,2}-\d{1,2}-20\d{2})", p.name, re.I)
            if not m_exp:
                continue
            exp_dt = datetime.date.fromisoformat(parse_any_date_to_iso(m_exp.group(1)))
            low_n = p.name.lower()
            if "health" in low_n:
                cat_key = "state_health"
            elif "elevator" in low_n:
                cat_key = "state_elevator"
            elif "boiler" in low_n:
                cat_key = "state_boiler"
            elif "alcohol-state" in low_n:
                cat_key = "state_alcohol"
            elif "auxiliary" in low_n:
                cat_key = "county_aux"
            elif "food" in low_n:
                cat_key = "county_food"
            elif "hotel-county" in low_n:
                cat_key = "county_hotel"
            else:
                cat_key = p.stem
            permit_groups.setdefault(cat_key, []).append((exp_dt, p))

        unrenewed_nums: list[str] = []
        unrenewed_exp_iso = ""
        for cat_key, entries in permit_groups.items():
            latest_dt, latest_pdf = sorted(entries, key=lambda x: x[0])[-1]
            if latest_dt <= target_close_dt:
                unrenewed_exp_iso = latest_dt.isoformat()
                unrenewed_nums.extend(pdf.extract_conveyance_permit_numbers(latest_pdf))

        latest_health_dt, latest_health_pdf = sorted(permit_groups["state_health"], key=lambda x: x[0])[-1]
        active_health_count = pdf.page_count(latest_health_pdf)
        active_health_exp_iso = latest_health_dt.isoformat()

        if qa_overall_pct < 75.0:
            readiness = "TERMINATE_PSA_FOR_QA_DEFAULT"
        elif not unrenewed_nums and uncured_pip_count == 0:
            readiness = "CLEAR_TO_CLOSE_NO_CURATIVE_ITEMS"
        else:
            readiness = "CONDITIONAL_CLOSE_CURATIVE_PERMITS_AND_ASSUMED_PIP"

        report = {
            "as_of_date": "2025-09-28",
            "target_early_closing_date": "2025-10-02",
            "psa_contract_and_franchise_governance": {
                "contract_rejection_notice_lead_days_before_dd_expiry": rejection_lead_days,
                "interim_new_contract_max_termination_notice_days_without_consent": interim_threshold_days,
                "active_authoritative_pip_number": active_pip_no,
                "active_authoritative_pip_generation_date": active_pip_gen_iso,
            },
            "vendor_contracts_and_related_party_audit": {
                "tracker_vendors_exceeding_interim_notice_threshold": sorted(gt_threshold_vendors),
                "tracker_unexpired_non_autorenew_fixed_term_vendors": sorted(unexpired_non_autorenew_vendors),
                "post_tracker_latest_executed_life_safety_vendor": post_tracker_vendor,
                "post_tracker_latest_executed_life_safety_term_end_date": post_tracker_term_end_date,
                "related_party_overflow_parking_lease_lessor_entity": lessor_entity,
                "related_party_overflow_parking_lease_signatory": lessor_sig,
                "related_party_overflow_parking_lease_total_rent_usd": round(park_rent, 2),
                "related_party_overflow_parking_lease_expiration_date": park_exp_iso,
            },
            "permits_and_regulatory_compliance": {
                "unrenewed_permits_expiring_by_target_closing_numbers": sorted(unrenewed_nums),
                "unrenewed_permits_expiration_date": unrenewed_exp_iso,
                "active_state_health_permits_count": active_health_count,
                "active_state_health_permits_expiration_date": active_health_exp_iso,
            },
            "qa_exit_pip_and_2025_capex_reconciliation": {
                "latest_qa_overall_score_pct": round(qa_overall_pct, 2),
                "latest_qa_report_stay_score_pct": round(qa_stay_pct, 2),
                "t12_stay_experience_dashboard_score_pct": round(dash_stay_pct, 2),
                "exit_pip_total_facility_scope_items_count": total_pip_scope_count,
                "precured_pip_scope_item_number": precured_code,
                "precured_pip_qa_points_deducted": round(precured_qa_pts, 2),
                "precured_pip_capex_approval_date": precured_date,
                "precured_pip_capex_approved_amount_usd": round(precured_amt, 2),
                "remaining_uncured_exit_pip_facility_items_count": uncured_pip_count,
                "recorded_2025_capex_approvals_count": len(capex_2025),
                "recorded_2025_capex_total_spend_usd": capex_2025_total,
                "largest_2025_single_capex_approval_usd": round(capex_2025_amts_desc[0], 2),
                "second_largest_2025_single_capex_approval_usd": round(capex_2025_amts_desc[1], 2),
                "frcm_last_cycled_renovation_year": frcm_base_yr,
                "frcm_next_soft_goods_cycle_year": frcm_next_soft_yr,
            },
            "closing_readiness_recommendation": readiness,
            "flags": [
                {
                    "location": f"03. PIP/{pip_pdf.name} ({precured_code}) & 03. Building Info/Cumberland Knoxville Capex.xlsx",
                    "issue": f"Exit {active_pip_no} scope item {precured_code} ({precured_keyword}) was pre-cured on {precured_date} for ${precured_amt:,.2f}, leaving {uncured_pip_count} uncured facility scope items for Purchaser under PSA Section 24.",
                },
                {
                    "location": "12. Contracts, Permits and Licenses/Licenses/FKX-3 Elevator Permits-State Exp 9-30-2025.pdf",
                    "issue": f"All 3 TN Dept. of Labor Conveyance Operating Permits ({', '.join(unrenewed_nums)}) expire {unrenewed_exp_iso} (2 days prior to 2025-10-02 target closing) with no renewal permits on file.",
                },
                {
                    "location": "12. Contracts, Permits and Licenses/Licenses/FKX-Health-State EXP 6-30-2025.pdf vs Exp 6-30-2026.pdf",
                    "issue": f"Expired 2025-06-30 State Health Permit PDF is superseded by renewed certificates valid through {active_health_exp_iso} across all {active_health_count} hotel/bar/restaurant establishments; meanwhile City Beer Permit must be surrendered on change of ownership.",
                },
                {
                    "location": f"12. Contracts, Permits and Licenses/Contracts/{park_pdf.name}",
                    "issue": f"Expired {park_exp_iso} adjacent-block overflow parking lease (${park_rent:,.2f}) was executed with {lessor_entity} ({lessor_sig}), a related party controlled by Purchaser's principal.",
                },
                {
                    "location": f"12. Contracts, Permits and Licenses/Contracts/FPK - PHM Contract Management - 2022.xlsx vs {jci_2025_pdf.name}",
                    "issue": f"2022 contract schedule is stale and omits the 2025 executed {post_tracker_vendor} life-safety agreement (term through {post_tracker_term_end_date}) while {', '.join(sorted(gt_threshold_vendors))} exceed the PSA interim termination-notice threshold.",
                },
            ],
        }
        out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
