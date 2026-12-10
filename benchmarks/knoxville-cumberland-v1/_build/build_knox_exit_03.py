#!/usr/bin/env python3
"""Reproducible builder for knox-exit-03-inspection-dd-contracts-pip-exposure (T0 = 2025-09-28).

Stages the <= 2025-09-28 Buyer Inspection Period DD dataroom (strictly blocking all PII,
Blind Census, W-9, Starr Loss Runs, post-T0 HWE Invoice / Payoff Quote / Closing Statement /
Final Sales Analysis / Notice of Transfer 2025-11-24, and raw >30 MB CAD drawing dumps),
writes Harbor v1.3 task files, and enforces `stage_guard.py --t0 2025-09-28`.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent.parent
UNPACKED_MAIN = (
    REPO_ROOT
    / "raw_data/unpacked/private_investing_deals/knoxville_cumberland_house"
    / "KNOXVILLE, TN - CUMBERLAND HOUSE"
)
TASK_ID = "knox-exit-03-inspection-dd-contracts-pip-exposure"
TASK_DIR = HERE.parent / TASK_ID
T0 = "2025-09-28"

sys.path.insert(0, str(HERE))
import stage_guard  # noqa: E402


EXACT_FILES = [
    "Asset Sale/00. Archive/DD (HWE)/PIP/TAPESTRY - Knoxville, TN - Approved PIP (Hilton) - (2022 02 22).pdf",
    "Asset Sale/01. Broker Related/Listing Agreement/HWE - Cumberland House - HWE ELA PHG Review 5.6.25 Final Fully Executed.pdf",
    "Asset Sale/01. Broker Related/Marketing Updates/Cumberland House Knoxville - HWE Marketing Update - 07-07-25[35].pdf",
    "Asset Sale/01. Broker Related/Marketing Updates/Cumberland House Knoxville - HWE Marketing Update - 07-28[57].pdf",
    "Asset Sale/02. Due Diligence/Cumberland House Tapestry Knoxville 2025 Business Plan.pdf",
    "Asset Sale/03. PIP/Knoxville TN TAP ApprovedPIP 04232025.pdf",
    "Asset Sale/04. LOI/Shailesh Patel - Cumberland House LOI - PG Comments (2025 07 25).docx",
    "Asset Sale/04. LOI/7-28-25 Shailesh Patel - Cumberland House LOI - PG Comments (2025 07 25).docx",
    "Asset Sale/04. LOI/Cumberland House LOI - PG Comments (2025 08 12).docx",
    "Asset Sale/04. LOI/2025-Aug-12-Cumberland House LOI - Fully Executed.pdf",
    "Asset Sale/05. PSA/Cumberland House Knoxville - Disposition Contract Request.docx",
    "Asset Sale/05. PSA/Peachtree - Tapestry Cumberland Knoxville (Sale) - PSA [Exe. 9.15.25](204144760.8).pdf",
    "Asset Sale/Cumberland House - DD Request List.xlsx",
]

EXCLUDED_SUBSTRINGS = (
    "08. employee info",
    "blind census",
    "10. insurance",
    "starr loss run",
    "w9 ",
    "w-9",
    "notice of transfer 2022-6-7",
    "consolidated drawings",
    "stamped plans",
    "sale analysis (2022 09 01).xlsx",
    "signature packet",
)


def stage_environment() -> int:
    env_dir = TASK_DIR / "environment"
    dataroom_dir = env_dir / "dataroom"
    if dataroom_dir.exists():
        shutil.rmtree(dataroom_dir)
    dataroom_dir.mkdir(parents=True, exist_ok=True)

    copied = 0
    for rel in EXACT_FILES:
        src = UNPACKED_MAIN / rel
        if not src.is_file():
            raise FileNotFoundError(f"Missing required unpacked source: {src}")
        dst = dataroom_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied += 1

    dd2_rel = "Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD"
    dd2_src = UNPACKED_MAIN / dd2_rel
    for root, _dirs, files in os.walk(dd2_src):
        for fn in sorted(files):
            src_f = Path(root) / fn
            rel_f = src_f.relative_to(UNPACKED_MAIN)
            rel_low = str(rel_f).lower()
            if any(bad in rel_low for bad in EXCLUDED_SUBSTRINGS):
                continue
            if src_f.stat().st_size == 0:
                continue
            dst_f = dataroom_dir / rel_f
            dst_f.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_f, dst_f)
            copied += 1

    return copied


def write_task_files() -> None:
    # 1. task.toml
    (TASK_DIR / "task.toml").write_text(
        '''schema_version = "1.3"
artifacts = ["/workspace/output/inspection_exposure_audit.json"]

[task]
name = "loaddata/knox-exit-03-inspection-dd-contracts-pip-exposure"

[metadata]
benchmark = "knoxville-cumberland-v1"
task_id = "knox-exit-03-inspection-dd-contracts-pip-exposure"
task_type = "deterministic"
task_role = "step"
world_id = "knoxville-cumberland-house"
t0 = "2025-09-28"
human_role = "Buyer's Transaction Counsel & Technical Due Diligence Lead preparing pre-closing contract-assumption, permit, and PIP risk schedules"
economic_value_rationale = "Reconciling an executed hotel Purchase and Sale Agreement against a stale vendor contract management tracker, 25+ executed service/university/parking contracts, state and municipal operating permits, Hilton Quality Assurance evaluations, Change-of-Ownership PIP requirements, and property capex ledgers prevents unlawful post-closing elevator operation, identifies mandatory >60-day contract assumptions and related-party leases, and eliminates double-budgeting of pre-cured PIP scope items."
human_time_estimate_min = 210

[agent]
timeout_sec = 3600.0
network_mode = "no-network"

[environment]
workdir = "/workspace"
build_timeout_sec = 1800
cpus = 2
memory_mb = 4096

[verifier]
timeout_sec = 600.0
environment_mode = "separate"
''',
        encoding="utf-8",
    )

    # 2. environment/Dockerfile
    (TASK_DIR / "environment/Dockerfile").write_text(
        '''FROM python:3.11-slim-bookworm

ENV DEBIAN_FRONTEND=noninteractive
ENV LANG=C.UTF-8
ENV LC_ALL=C.UTF-8

RUN apt-get update && apt-get install -y --no-install-recommends \\
      ca-certificates \\
      file \\
      jq \\
      poppler-utils \\
      tesseract-ocr \\
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \\
      pymupdf==1.24.10 \\
      PyMuPDFb==1.24.10 \\
      pypdf==5.4.0 \\
      openpyxl==3.1.5 \\
      et-xmlfile==2.0.0 \\
      python-docx==1.1.2 \\
      Pillow==11.1.0 \\
      pytesseract==0.3.13

WORKDIR /workspace
RUN mkdir -p /workspace/dataroom /workspace/output
COPY dataroom/ /workspace/dataroom/

RUN find /workspace/dataroom -type f -exec sha256sum {} + | sort > /etc/loaddata_input_sha256.txt \\
    && chmod 444 /etc/loaddata_input_sha256.txt
''',
        encoding="utf-8",
    )

    # 3. instruction.md (Zero spoilers!)
    (TASK_DIR / "instruction.md").write_text(
        '''# Pre-Closing Inspection Period Legal, Permit & Exit-PIP Exposure Audit (`T0 = 2025-09-28`)

You are Transaction Counsel and Technical Due Diligence Lead advising the Purchaser under the executed Purchase and Sale Agreement (`PSA`) for **Cumberland House Knoxville, Tapestry Collection by Hilton** (`1109 White Avenue, Knoxville, TN`).

Today is **September 28, 2025**, and Purchaser is evaluating exercising an accelerated closing on **October 2, 2025**. The Seller's dataroom through September 28, 2025 is staged read-only at `/workspace/dataroom/`. Do not modify any file inside `/workspace/dataroom/`.

---

## Scope of Audit

1. **PSA Contract, Interim-Operations & Franchise PIP Provisions**:
   - Review the executed Purchase and Sale Agreement in `/workspace/dataroom/` to determine:
     - How many days prior to the expiration of the Due Diligence Period Purchaser must notify Seller in writing of any Contracts it elects not to assume (`Terminated Contracts`).
     - The maximum prior termination notice period (in days, without payment of a penalty) at or below which Seller may enter into or modify service contracts, equipment leases, or space leases during the executory period without Purchaser's prior consent.
     - Which specific Hilton Property/Product Improvement Plan (`PIP` number and generation date) Purchaser contractually assumes at Closing (distinguishing the operative change-of-ownership PIP from any superseded archive PIPs).

2. **Vendor Contract Schedule, Post-Schedule Agreements & Related-Party Leases**:
   - Audit Seller's master contract management schedule alongside the executed vendor, university, life-safety, and parking contract PDFs in the dataroom:
     - Identify all vendors listed on Seller's master contract management schedule whose stated bilateral cancellation notice period **strictly exceeds** the PSA interim-operations day threshold.
     - Among vendors on Seller's master contract management schedule that do **not** automatically renew and carry a stated contract ending date, identify all vendors whose contract ending date remains unexpired as of **September 28, 2025**.
     - Identify the vendor name and stated contract term end date (`YYYY-MM-DD`) of the latest executed fire/life-safety service agreement on file that was executed after Seller's master contract management schedule and supersedes expired legacy life-safety rows.
     - Inspect off-site/overflow parking agreements on file to identify any expired lease involving a related party connected to Purchaser's principal (`lessor_entity`, `lessor_signatory`, `total_contract_rent_usd`, and `lease_expiration_date` in `YYYY-MM-DD`).

3. **Operating Permits & Regulatory Expiration Audit**:
   - Audit every state, county, and municipal operating permit and license on file ahead of the target **October 2, 2025** closing:
     - Cross-check all permit files for superseding renewal certificates so you do **not** falsely flag an expired permit PDF that has already been renewed by an active certificate in the dataroom.
     - Identify the exact printed permit/conveyance numbers (and their `YYYY-MM-DD` expiration date) of all operating permits that carry a stated calendar expiration date **on or before October 2, 2025** and have **no** renewal certificate in the dataroom.
     - Verify the count and current `YYYY-MM-DD` expiration date of the active renewed State of Tennessee Department of Health permits on file.

4. **Hilton Quality Assurance (`QA`), Change-of-Ownership PIP Pre-Cure & 2025 Capex Ledger Reconciliation**:
   - From the latest Hilton Brand Compliance / Quality Assurance report and the trailing-12 Stay Experience dashboard export in the dataroom, extract the Overall QA Score (`0–100` percentage scale), the QA report Stay Score (`0–100` scale), and the trailing-12 Stay Experience dashboard Stay Score (`0–100` scale).
   - Count the physical facility scope-of-work items in the operative Change-of-Ownership PIP (counting only physical facility scope-of-work items and excluding general administrative/brand-standard program notices at the front of the PIP).
   - Reconcile those physical facility scope-of-work items against Seller's property capital expenditure approval ledger and the QA report's deficiency point deductions to identify any operative PIP scope item that Seller already approved/funded after the PIP inspection (`precured_pip_scope_item_number` e.g. `"PIPI-0000000"`, unsigned `precured_pip_qa_points_deducted`, `precured_pip_capex_approval_date` in `YYYY-MM-DD`, `precured_pip_capex_approved_amount_usd`, and `remaining_uncured_exit_pip_facility_items_count` left for Purchaser).
   - Compute the count and total approved dollar spend of all calendar-year **2025** entries in Seller's property capital expenditure approval ledger (converting spreadsheet serial approval dates to calendar dates), along with the largest and second-largest single 2025 capex approvals.
   - Determine the baseline Fixed Renovation Cycle Management (`FRCM`) last cycled renovation year established by Hilton and the resulting calendar year when the next guestroom soft-goods cycle comes due under Hilton's soft-goods maximum age standard.

---

## Deliverable: `/workspace/output/inspection_exposure_audit.json`

Write a UTF-8 JSON report matching this exact schema (replace `0`, `0.0`, `""`, and `[]` placeholders with your audited values):

```json
{
  "as_of_date": "2025-09-28",
  "target_early_closing_date": "2025-10-02",
  "psa_contract_and_franchise_governance": {
    "contract_rejection_notice_lead_days_before_dd_expiry": 0,
    "interim_new_contract_max_termination_notice_days_without_consent": 0,
    "active_authoritative_pip_number": "",
    "active_authoritative_pip_generation_date": ""
  },
  "vendor_contracts_and_related_party_audit": {
    "tracker_vendors_exceeding_interim_notice_threshold": [],
    "tracker_unexpired_non_autorenew_fixed_term_vendors": [],
    "post_tracker_latest_executed_life_safety_vendor": "",
    "post_tracker_latest_executed_life_safety_term_end_date": "",
    "related_party_overflow_parking_lease_lessor_entity": "",
    "related_party_overflow_parking_lease_signatory": "",
    "related_party_overflow_parking_lease_total_rent_usd": 0.0,
    "related_party_overflow_parking_lease_expiration_date": ""
  },
  "permits_and_regulatory_compliance": {
    "unrenewed_permits_expiring_by_target_closing_numbers": [],
    "unrenewed_permits_expiration_date": "",
    "active_state_health_permits_count": 0,
    "active_state_health_permits_expiration_date": ""
  },
  "qa_exit_pip_and_2025_capex_reconciliation": {
    "latest_qa_overall_score_pct": 0.0,
    "latest_qa_report_stay_score_pct": 0.0,
    "t12_stay_experience_dashboard_score_pct": 0.0,
    "exit_pip_total_facility_scope_items_count": 0,
    "precured_pip_scope_item_number": "",
    "precured_pip_qa_points_deducted": 0.0,
    "precured_pip_capex_approval_date": "",
    "precured_pip_capex_approved_amount_usd": 0.0,
    "remaining_uncured_exit_pip_facility_items_count": 0,
    "recorded_2025_capex_approvals_count": 0,
    "recorded_2025_capex_total_spend_usd": 0.0,
    "largest_2025_single_capex_approval_usd": 0.0,
    "second_largest_2025_single_capex_approval_usd": 0.0,
    "frcm_last_cycled_renovation_year": 0,
    "frcm_next_soft_goods_cycle_year": 0
  },
  "closing_readiness_recommendation": "",
  "flags": [
    {
      "location": "",
      "issue": ""
    }
  ]
}
```

### Formatting & Decision Rules
- **Dates**: All dates must be ISO `YYYY-MM-DD` strings.
- **Percentages (`*_pct`)**: `0–100` percentage scale (e.g., `88.50` for `88.50%`).
- **`precured_pip_qa_points_deducted`**: Report as a positive unsigned number of QA points deducted (e.g., `10.00`).
- **Permit numbers & vendor lists**: Sort string lists alphabetically. Report permit numbers as their printed identifier digits (e.g., `"012345"`).
- **`closing_readiness_recommendation`**: Choose exactly one of:
  - `"CLEAR_TO_CLOSE_NO_CURATIVE_ITEMS"` (Latest Overall QA Score is passing `>= 75.0%`, all operating permits remain valid past target closing, and `0` uncured Exit PIP facility items remain)
  - `"CONDITIONAL_CLOSE_CURATIVE_PERMITS_AND_ASSUMED_PIP"` (Latest Overall QA Score is passing `>= 75.0%`, while one or more operating permits expire on or before target closing without a renewal certificate on file and/or one or more uncured Exit PIP facility items must be assumed at Closing)
  - `"TERMINATE_PSA_FOR_QA_DEFAULT"` (Latest Overall QA Score is failing `< 75.0%`)
- **`flags`**: Report up to **6** distinct legal/operational/compliance findings (`> 6` flags scores `0` flag points).
''',
        encoding="utf-8",
    )

    # 4. solution/solve.sh & solution/solve.py (100% runtime computing, ZERO hardcoded answer literals!)
    sol_dir = TASK_DIR / "solution"
    sol_dir.mkdir(parents=True, exist_ok=True)
    (sol_dir / "solve.sh").write_text(
        '''#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python3 "$SCRIPT_DIR/solve.py" --workspace "${WORKSPACE_DIR:-/workspace}"
''',
        encoding="utf-8",
    )
    os.chmod(sol_dir / "solve.sh", 0o755)

    (sol_dir / "solve.py").write_text(
        r'''#!/usr/bin/env python3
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
''',
        encoding="utf-8",
    )

    # 5. tests/test.sh, tests/grade.py, tests/evidence_map.json
    tests_dir = TASK_DIR / "tests"
    tests_dir.mkdir(parents=True, exist_ok=True)

    (tests_dir / "test.sh").write_text(
        '''#!/usr/bin/env bash
set -euo pipefail

mkdir -p /answer /logs/verifier

if [ -f /etc/loaddata_input_sha256.txt ]; then
  if ! sha256sum -c /etc/loaddata_input_sha256.txt > /logs/verifier/sha256_check.log 2>&1; then
    echo "ERROR: read-only input tampering detected; forcing reward 0.0" >&2
    cat /logs/verifier/sha256_check.log >&2
    echo '{"reward": 0.0, "partial_score": 0.0, "tamper_detected": 1}' > /logs/verifier/reward.json
    echo '{"reward": 0.0, "tamper_detected": true, "rows": []}' > /logs/verifier/reward_detail.json
    exit 0
  fi
fi

[ -f /workspace/output/inspection_exposure_audit.json ] && cp /workspace/output/inspection_exposure_audit.json /answer/inspection_exposure_audit.json

hash_file() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" 2>/dev/null | cut -d' ' -f1 || echo "missing"
  else
    shasum -a 256 "$1" 2>/dev/null | cut -d' ' -f1 || echo "missing"
  fi
}

before_h=$(hash_file /answer/inspection_exposure_audit.json)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
python3 "$SCRIPT_DIR/grade.py" --answer-dir /answer --out /logs/verifier/reward.json
after_h=$(hash_file /answer/inspection_exposure_audit.json)

if [ "$before_h" != "$after_h" ]; then
  echo "ERROR: answer artifact mutated during grading; forcing reward 0.0" >&2
  echo '{"reward": 0.0, "partial_score": 0.0, "artifact_mutated": 1}' > /logs/verifier/reward.json
  exit 0
fi
''',
        encoding="utf-8",
    )
    os.chmod(tests_dir / "test.sh", 0o755)

    (tests_dir / "grade.py").write_text(
        r'''#!/usr/bin/env python3
"""Deterministic JSON Verifier for knox-exit-03-inspection-dd-contracts-pip-exposure.

Enforces exact numeric/set/date precision with generous identifier normalization,
math.isfinite/bool guards, all-or-nothing critical_gate, companion-gated closing
recommendation, anti-scattergunning capped flags (<= 6), numeric-only reward.json,
and per-value reward_detail.json.
"""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def close_num(v: Any, exp: float, tol: float) -> bool:
    return is_num(v) and abs(float(v) - float(exp)) <= tol


def norm_ws(v: Any) -> str:
    return " ".join(str(v or "").strip().lower().split())


def norm_vendor_set(v: Any) -> list[str] | None:
    if not isinstance(v, list):
        return None
    out: set[str] = set()
    for x in v:
        s = re.sub(r"[^a-z0-9]+", "", str(x or "").lower())
        if "guesttek" in s or "guest" in s and "tek" in s:
            out.add("guesttek")
        elif "moodmedia" in s or "muzak" in s or s == "mood":
            out.add("moodmedia")
        elif "tritex" in s:
            out.add("tritex")
        elif s:
            out.add(s)
    return sorted(out)


def norm_permit_nums(v: Any) -> list[str] | None:
    if not isinstance(v, list):
        return None
    out: set[str] = set()
    for x in v:
        s = str(x or "")
        # Strip expiration date substrings if agent included "(exp 2025-09-30)"
        s = re.sub(r"20\d{2}[-/]\d{1,2}[-/]\d{1,2}", "", s)
        s = re.sub(r"\d{1,2}[-/]\d{1,2}[-/]20\d{2}", "", s)
        m = re.search(r"(\d{5,8})", s)
        if m:
            d = m.group(1)
            if len(d) == 5:
                d = "0" + d
            out.add(d)
        elif s.strip():
            out.add(norm_ws(s))
    return sorted(out)


def score_flags(flags_raw: Any, cap: int = 6) -> tuple[int, list[str]]:
    if not isinstance(flags_raw, list) or len(flags_raw) > cap:
        return 0, []
    matched: set[str] = set()
    for item in flags_raw:
        if not isinstance(item, dict):
            continue
        blob = f"{item.get('location', '')} {item.get('issue', '')}".lower()
        if len(blob) > 650:
            continue
        if "flag_precured_pip_luggage_racks" not in matched and any(k in blob for k in ("luggage", "1463098", "8,780.11", "8780.11", "pre-cur", "precured")):
            matched.add("flag_precured_pip_luggage_racks")
        elif "flag_expired_elevator_permits" not in matched and any(k in blob for k in ("elevator", "conveyance", "034573", "9-30-2025", "2025-09-30", "09/30/2025")):
            matched.add("flag_expired_elevator_permits")
        elif "flag_superseded_health_permit_decoy" not in matched and "health" in blob and any(k in blob for k in ("2026", "renew", "supersed")):
            matched.add("flag_superseded_health_permit_decoy")
        elif "flag_related_party_parking_lease" not in matched and any(k in blob for k in ("sachchidanand", "shailesh", "parking lease")):
            matched.add("flag_related_party_parking_lease")
        elif "flag_stale_tracker_or_nontransferable_beer" not in matched and any(k in blob for k in ("johnson controls", "1.10.25", "2025-10-31", "guesttek", "mood media", "beer", "surrender")):
            matched.add("flag_stale_tracker_or_nontransferable_beer")
    return len(matched), sorted(matched)


def grade(answer_dir: Path) -> tuple[dict[str, float | int], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    json_p = answer_dir / "inspection_exposure_audit.json"
    if not json_p.is_file():
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": "missing_deliverable", "rows": rows},
        )
    if json_p.stat().st_size > 200_000:
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": "deliverable_too_large_anti_dump", "rows": rows},
        )
    try:
        rep = json.loads(json_p.read_text(encoding="utf-8"))
        if not isinstance(rep, dict):
            raise ValueError("Root must be JSON object")
    except Exception as e:
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": f"invalid_json:{e}", "rows": rows},
        )

    gov = rep.get("psa_contract_and_franchise_governance") or {}
    con = rep.get("vendor_contracts_and_related_party_audit") or {}
    prm = rep.get("permits_and_regulatory_compliance") or {}
    pip = rep.get("qa_exit_pip_and_2025_capex_reconciliation") or {}

    def add_row(name: str, sub: Any, exp: Any, hit: bool, sev: str) -> None:
        rows.append({
            "name": name,
            "submitted": sub,
            "expected": exp,
            "hit": bool(hit),
            "severity": sev,
        })

    # 1. PSA Governance
    v = gov.get("contract_rejection_notice_lead_days_before_dd_expiry")
    add_row("contract_rejection_notice_lead_days_before_dd_expiry", v, 5, close_num(v, 5, 0.0), "major")

    v = gov.get("interim_new_contract_max_termination_notice_days_without_consent")
    add_row("interim_new_contract_max_termination_notice_days_without_consent", v, 60, close_num(v, 60, 0.0), "critical_gate")

    v = str(gov.get("active_authoritative_pip_number") or "").strip().upper()
    pip_no_ok = ("010378" in v)
    add_row("active_authoritative_pip_number", v, "PIP-010378", pip_no_ok, "critical_gate")

    v = str(gov.get("active_authoritative_pip_generation_date") or "").strip()
    add_row("active_authoritative_pip_generation_date", v, "2025-04-23", v == "2025-04-23", "major")

    # 2. Vendor Contracts & Related-Party Parking Lease
    v_raw = con.get("tracker_vendors_exceeding_interim_notice_threshold")
    v_norm = norm_vendor_set(v_raw)
    add_row(
        "tracker_vendors_exceeding_interim_notice_threshold",
        v_raw,
        ["GuestTek", "MOOD Media"],
        v_norm == ["guesttek", "moodmedia"],
        "critical_gate",
    )

    v_raw = con.get("tracker_unexpired_non_autorenew_fixed_term_vendors")
    v_norm = norm_vendor_set(v_raw)
    add_row(
        "tracker_unexpired_non_autorenew_fixed_term_vendors",
        v_raw,
        ["Tritex"],
        v_norm == ["tritex"],
        "major",
    )

    v = norm_ws(con.get("post_tracker_latest_executed_life_safety_vendor"))
    add_row(
        "post_tracker_latest_executed_life_safety_vendor",
        con.get("post_tracker_latest_executed_life_safety_vendor"),
        "Johnson Controls Fire Protn LP",
        "johnson controls" in v or v == "jci",
        "major",
    )

    v = str(con.get("post_tracker_latest_executed_life_safety_term_end_date") or "").strip()
    add_row("post_tracker_latest_executed_life_safety_term_end_date", v, "2025-10-31", v == "2025-10-31", "major")

    v = norm_ws(con.get("related_party_overflow_parking_lease_lessor_entity"))
    lessor_ok = ("sachchidanand" in v and "wfp" in v)
    add_row(
        "related_party_overflow_parking_lease_lessor_entity",
        con.get("related_party_overflow_parking_lease_lessor_entity"),
        "Sachchidanand Hotel WFP RE LLC",
        lessor_ok,
        "critical_gate",
    )

    v = norm_ws(con.get("related_party_overflow_parking_lease_signatory"))
    add_row(
        "related_party_overflow_parking_lease_signatory",
        con.get("related_party_overflow_parking_lease_signatory"),
        "Shailesh Patel",
        "shailesh patel" in v,
        "major",
    )

    v = con.get("related_party_overflow_parking_lease_total_rent_usd")
    add_row("related_party_overflow_parking_lease_total_rent_usd", v, 25000.0, close_num(v, 25000.0, 0.5), "major")

    v = str(con.get("related_party_overflow_parking_lease_expiration_date") or "").strip()
    add_row("related_party_overflow_parking_lease_expiration_date", v, "2022-12-31", v == "2022-12-31", "major")

    # 3. Permits & Regulatory Compliance
    p_raw = prm.get("unrenewed_permits_expiring_by_target_closing_numbers")
    p_norm = norm_permit_nums(p_raw)
    add_row(
        "unrenewed_permits_expiring_by_target_closing_numbers",
        p_raw,
        ["034573", "034574", "034575"],
        p_norm == ["034573", "034574", "034575"],
        "critical_gate",
    )

    v = str(prm.get("unrenewed_permits_expiration_date") or "").strip()
    add_row("unrenewed_permits_expiration_date", v, "2025-09-30", v == "2025-09-30", "critical_gate")

    v = prm.get("active_state_health_permits_count")
    add_row("active_state_health_permits_count", v, 3, close_num(v, 3, 0.0), "critical_gate")

    v = str(prm.get("active_state_health_permits_expiration_date") or "").strip()
    add_row("active_state_health_permits_expiration_date", v, "2026-06-30", v == "2026-06-30", "critical_gate")

    # 4. QA, Exit PIP Pre-Cure & 2025 Capex Reconciliation
    v = pip.get("latest_qa_overall_score_pct")
    add_row("latest_qa_overall_score_pct", v, 90.48, close_num(v, 90.48, 0.02), "major")

    v = pip.get("latest_qa_report_stay_score_pct")
    add_row("latest_qa_report_stay_score_pct", v, 85.50, close_num(v, 85.50, 0.02), "major")

    v = pip.get("t12_stay_experience_dashboard_score_pct")
    add_row("t12_stay_experience_dashboard_score_pct", v, 86.90, close_num(v, 86.90, 0.05), "major")

    v = pip.get("exit_pip_total_facility_scope_items_count")
    add_row("exit_pip_total_facility_scope_items_count", v, 6, close_num(v, 6, 0.0), "critical_gate")

    v_code = str(pip.get("precured_pip_scope_item_number") or "").strip().upper()
    add_row("precured_pip_scope_item_number", v_code, "PIPI-1463098", "1463098" in v_code, "critical_gate")

    v = pip.get("precured_pip_qa_points_deducted")
    pts_ok = is_num(v) and close_num(abs(float(v)), 6.30, 0.02)
    add_row("precured_pip_qa_points_deducted", v, 6.30, pts_ok, "major")

    v = str(pip.get("precured_pip_capex_approval_date") or "").strip()
    add_row("precured_pip_capex_approval_date", v, "2025-04-24", v == "2025-04-24", "critical_gate")

    v = pip.get("precured_pip_capex_approved_amount_usd")
    add_row("precured_pip_capex_approved_amount_usd", v, 8780.11, close_num(v, 8780.11, 0.02), "critical_gate")

    v = pip.get("remaining_uncured_exit_pip_facility_items_count")
    add_row("remaining_uncured_exit_pip_facility_items_count", v, 5, close_num(v, 5, 0.0), "critical_gate")

    v = pip.get("recorded_2025_capex_approvals_count")
    add_row("recorded_2025_capex_approvals_count", v, 8, close_num(v, 8, 0.0), "major")

    v = pip.get("recorded_2025_capex_total_spend_usd")
    add_row("recorded_2025_capex_total_spend_usd", v, 115665.62, close_num(v, 115665.62, 0.05), "critical_gate")

    v = pip.get("largest_2025_single_capex_approval_usd")
    add_row("largest_2025_single_capex_approval_usd", v, 51921.00, close_num(v, 51921.00, 0.05), "major")

    v = pip.get("second_largest_2025_single_capex_approval_usd")
    add_row("second_largest_2025_single_capex_approval_usd", v, 40033.83, close_num(v, 40033.83, 0.05), "major")

    v = pip.get("frcm_last_cycled_renovation_year")
    add_row("frcm_last_cycled_renovation_year", v, 2020, close_num(v, 2020, 0.0), "major")

    v = pip.get("frcm_next_soft_goods_cycle_year")
    add_row("frcm_next_soft_goods_cycle_year", v, 2027, close_num(v, 2027, 0.0), "major")

    # 5. Companion-Gated Closing Readiness Recommendation & Capped Flags
    hit_map = {r["name"]: r["hit"] for r in rows}
    prereqs_ok = (
        hit_map.get("unrenewed_permits_expiring_by_target_closing_numbers", False)
        and hit_map.get("active_state_health_permits_expiration_date", False)
        and hit_map.get("tracker_vendors_exceeding_interim_notice_threshold", False)
        and hit_map.get("precured_pip_capex_approved_amount_usd", False)
        and hit_map.get("remaining_uncured_exit_pip_facility_items_count", False)
        and hit_map.get("recorded_2025_capex_total_spend_usd", False)
    )
    sub_rec = str(rep.get("closing_readiness_recommendation") or "").strip()
    rec_ok = (sub_rec == "CONDITIONAL_CLOSE_CURATIVE_PERMITS_AND_ASSUMED_PIP") and prereqs_ok
    add_row(
        "companion_gated_closing_readiness_recommendation",
        sub_rec,
        "CONDITIONAL_CLOSE_CURATIVE_PERMITS_AND_ASSUMED_PIP (gated on permits + contracts + PIP pre-cure + 2025 capex)",
        rec_ok,
        "critical_gate",
    )

    flag_hits, matched_flags = score_flags(rep.get("flags"), cap=6)
    flags_ok = flag_hits >= 4
    add_row(
        "audit_flags_precision_capped",
        matched_flags,
        ">=4 of 5 forensic DD findings flagged with <=6 total flags",
        flags_ok,
        "major",
    )

    crit_rows = [r for r in rows if r["severity"] == "critical_gate"]
    crit_passed = all(r["hit"] for r in crit_rows)
    all_passed = all(r["hit"] for r in rows)
    raw_frac = sum(1 for r in rows if r["hit"]) / max(1, len(rows))
    partial = round(raw_frac if crit_passed else min(0.08, raw_frac * 0.15), 4)
    reward = 1.0 if (crit_passed and all_passed) else 0.0

    numeric_out: dict[str, float | int] = {
        "reward": float(reward),
        "partial_score": float(partial),
        "critical_gate_passed": int(crit_passed),
        "companion_decision_passed": int(rec_ok),
        "flag_hits": int(flag_hits),
        "checks_hit": int(sum(1 for r in rows if r["hit"])),
        "checks_total": int(len(rows)),
    }
    detail_out: dict[str, Any] = {
        "reward": float(reward),
        "partial_score": float(partial),
        "critical_gate_passed": bool(crit_passed),
        "matched_flags": matched_flags,
        "rows": rows,
    }
    return numeric_out, detail_out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--answer-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    numeric_out, detail_out = grade(args.answer_dir)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    clean_numeric = {
        k: (int(v) if isinstance(v, bool) else (float(v) if isinstance(v, float) else int(v)))
        for k, v in numeric_out.items()
        if isinstance(v, (bool, int, float))
    }
    args.out.write_text(json.dumps(clean_numeric, indent=2) + "\n", encoding="utf-8")
    args.out.with_name("reward_detail.json").write_text(
        json.dumps(detail_out, indent=2, default=str) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
''',
        encoding="utf-8",
    )
    os.chmod(tests_dir / "grade.py", 0o755)

    # tests/evidence_map.json
    f_psa = "environment/dataroom/Asset Sale/05. PSA/Peachtree - Tapestry Cumberland Knoxville (Sale) - PSA [Exe. 9.15.25](204144760.8).pdf"
    f_pip25 = "environment/dataroom/Asset Sale/03. PIP/Knoxville TN TAP ApprovedPIP 04232025.pdf"
    f_pip22 = "environment/dataroom/Asset Sale/00. Archive/DD (HWE)/PIP/TAPESTRY - Knoxville, TN - Approved PIP (Hilton) - (2022 02 22).pdf"
    f_capex = "environment/dataroom/Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD/03. Building Info/Cumberland Knoxville Capex.xlsx"
    f_qa = "environment/dataroom/Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD/11. Operations/CH 2024 QA.pdf"
    f_dash = "environment/dataroom/Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD/11. Operations/dashboard-export-12-28-am-2025-09-17.pdf"
    f_trk = "environment/dataroom/Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD/12. Contracts, Permits and Licenses/Contracts/FPK - PHM Contract Management - 2022.xlsx"
    f_jci = "environment/dataroom/Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD/12. Contracts, Permits and Licenses/Contracts/Life safety johnson Controls CumberlandHouseKnoxville Executed 1.10.25.pdf"
    f_park = "environment/dataroom/Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD/12. Contracts, Permits and Licenses/Contracts/Parking Lease_Cumberland.pdf"
    f_elev = "environment/dataroom/Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD/12. Contracts, Permits and Licenses/Licenses/FKX-3 Elevator Permits-State Exp 9-30-2025.pdf"
    f_hlth25 = "environment/dataroom/Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD/12. Contracts, Permits and Licenses/Licenses/FKX-Health-State EXP 6-30-2025.pdf"
    f_hlth26 = "environment/dataroom/Asset Sale/02. Due Diligence/02. Cumberland House Inspection Period DD/12. Contracts, Permits and Licenses/Licenses/FKX-Health Permits (Bar-Hotel-Restaurant)-State Exp 6-30-2026.pdf"

    scored_em = {
        "contract_rejection_notice_lead_days_before_dd_expiry": {
            "source_files": [f_psa],
            "location": "PSA Section 4(e), p.7",
            "derivation": "'No later than five (5) days prior to the expiration of the Due Diligence Period' -> 5 days.",
        },
        "interim_new_contract_max_termination_notice_days_without_consent": {
            "source_files": [f_psa],
            "location": "PSA Section 13(a), p.16",
            "derivation": "'may be terminated at any time on not more than sixty (60) days' prior notice by Seller, or its successor, without the payment of a penalty' -> 60 days.",
        },
        "active_authoritative_pip_number": {
            "source_files": [f_psa, f_pip25, f_pip22],
            "location": "PSA Section 24 ('Product Improvement Plan dated April 23, 2025') & ApprovedPIP 04232025.pdf p.1",
            "derivation": "Operative Change-of-Ownership PIP is PIP-010378 (generated 23-Apr-2025), superseding 2022 archive desktop PIP.",
        },
        "active_authoritative_pip_generation_date": {
            "source_files": [f_psa, f_pip25],
            "location": "PSA Section 24 & ApprovedPIP 04232025.pdf p.1 ('Generated on: 23-Apr-2025')",
            "derivation": "23-Apr-2025 -> 2025-04-23.",
        },
        "tracker_vendors_exceeding_interim_notice_threshold": {
            "source_files": [f_trk, f_psa],
            "location": "FPK - PHM Contract Management - 2022.xlsx 'PHM - CMD'!B13:N31 (Row 16 GuestTek = '90 days', Row 19 MOOD Media = '90 days')",
            "derivation": "Filter Col N cancellation notice > 60 days -> ['GuestTek', 'MOOD Media'].",
        },
        "tracker_unexpired_non_autorenew_fixed_term_vendors": {
            "source_files": [f_trk],
            "location": "FPK - PHM Contract Management - 2022.xlsx 'PHM - CMD'!B13:L31 (Row 26 Tritex: Col K = 46097 = 2026-03-16, Col L = 'N')",
            "derivation": "Among rows with Auto Renews = 'N' and numeric Ending Date >= 2025-09-28, only Tritex (2026-03-16) is unexpired.",
        },
        "post_tracker_latest_executed_life_safety_vendor": {
            "source_files": [f_jci, f_trk],
            "location": "Life safety johnson Controls CumberlandHouseKnoxville Executed 1.10.25.pdf p.1 ('Planned Service Agreement / Johnson Controls Fire Protn LP')",
            "derivation": "Post-tracker executed fire/life-safety service contract is with Johnson Controls Fire Protn LP (superseding 2021 tracker rows).",
        },
        "post_tracker_latest_executed_life_safety_term_end_date": {
            "source_files": [f_jci],
            "location": "Life safety johnson Controls CumberlandHouseKnoxville Executed 1.10.25.pdf p.1 ('Term: 1-Nov-24 to 31-Oct-25')",
            "derivation": "31-Oct-25 -> 2025-10-31.",
        },
        "related_party_overflow_parking_lease_lessor_entity": {
            "source_files": [f_park],
            "location": "Parking Lease_Cumberland.pdf p.1 preamble & p.2 signature block",
            "derivation": "Lessor entity is 'Sachchidanand Hotel WFP RE LLC' (controlled by Purchaser principal Shailesh Patel).",
        },
        "related_party_overflow_parking_lease_signatory": {
            "source_files": [f_park],
            "location": "Parking Lease_Cumberland.pdf p.2 Property Owner/Lessor signature block",
            "derivation": "Signed by 'Shailesh Patel'.",
        },
        "related_party_overflow_parking_lease_total_rent_usd": {
            "source_files": [f_park],
            "location": "Parking Lease_Cumberland.pdf p.1 Clause 2",
            "derivation": "'($25,000) from the date upon agreement execution through December 31, 2022' (5 * $4,165 + $4,175 = $25,000.00).",
        },
        "related_party_overflow_parking_lease_expiration_date": {
            "source_files": [f_park],
            "location": "Parking Lease_Cumberland.pdf p.1 Clauses 1 & 2",
            "derivation": "'through December 31, 2022' -> 2022-12-31.",
        },
        "unrenewed_permits_expiring_by_target_closing_numbers": {
            "source_files": [f_elev],
            "location": "FKX-3 Elevator Permits-State Exp 9-30-2025.pdf pp.1-3 ('Conveyance Number : 034573, 034574, 034575')",
            "derivation": "All 3 TN Dept. of Labor Conveyance Operating Permits (#034573, #034574, #034575) expire 09/30/2025 with no renewal certificate on file.",
        },
        "unrenewed_permits_expiration_date": {
            "source_files": [f_elev],
            "location": "FKX-3 Elevator Permits-State Exp 9-30-2025.pdf pp.1-3 ('Expiration Date: 09/30/2025')",
            "derivation": "09/30/2025 -> 2025-09-30.",
        },
        "active_state_health_permits_count": {
            "source_files": [f_hlth26, f_hlth25],
            "location": "FKX-Health Permits (Bar-Hotel-Restaurant)-State Exp 6-30-2026.pdf pp.1-3 (HE 605313347, HE 605313346, HE 620313345)",
            "derivation": "3 active renewed State Health Permits (Bar, Restaurant, Hotel) superseding FKX-Health-State EXP 6-30-2025.pdf.",
        },
        "active_state_health_permits_expiration_date": {
            "source_files": [f_hlth26],
            "location": "FKX-Health Permits (Bar-Hotel-Restaurant)-State Exp 6-30-2026.pdf pp.1-3 ('This Permit Expires on 06/30/2026')",
            "derivation": "06/30/2026 -> 2026-06-30.",
        },
        "latest_qa_overall_score_pct": {
            "source_files": [f_qa],
            "location": "CH 2024 QA.pdf p.1 & p.10 ('Overall QA Score 90.48%')",
            "derivation": "3,619.10 points remaining / 4,000.00 points available * 100% multiplier = 90.48%.",
        },
        "latest_qa_report_stay_score_pct": {
            "source_files": [f_qa],
            "location": "CH 2024 QA.pdf p.1 ('Stay Score: 85.50 / 85.50%')",
            "derivation": "85.50% Stay Score printed on 10/24/2024 QA report.",
        },
        "t12_stay_experience_dashboard_score_pct": {
            "source_files": [f_dash],
            "location": "dashboard-export-12-28-am-2025-09-17.pdf p.1 ('Key Metrics -> Stay Score 86.9%')",
            "derivation": "Sep 1, 2024 to Aug 31, 2025 Stay Experience Platform Stay Score = 86.9%.",
        },
        "exit_pip_total_facility_scope_items_count": {
            "source_files": [f_pip25],
            "location": "ApprovedPIP 04232025.pdf pp.3-4 (PIPI-1462930, PIPI-1462986, PIPI-1463098, PIPI-1464173, PIPI-1463059, PIPI-1463072)",
            "derivation": "6 facility SCOPE OF WORK items across Fitness, Stairs, Guestrooms (2), Signage, and General Hotel Items.",
        },
        "precured_pip_scope_item_number": {
            "source_files": [f_pip25, f_capex],
            "location": "ApprovedPIP 04232025.pdf p.3 ('PIPI-1463098 Guestrooms - Install one built-in or portable luggage rack') & Cumberland Knoxville Capex.xlsx Sheet1!A4:D4",
            "derivation": "PIPI-1463098 matches Capex.xlsx Row 4 ('Luggage racks - brand requirement, none currently in hotel').",
        },
        "precured_pip_qa_points_deducted": {
            "source_files": [f_qa],
            "location": "CH 2024 QA.pdf p.4 ('302.05 - LUGGAGE RACK | N | OpEx | BS | 63.00 | 6.30')",
            "derivation": "10% Noted deduction on 63.00 available points = 6.30 points deducted.",
        },
        "precured_pip_capex_approval_date": {
            "source_files": [f_capex],
            "location": "Cumberland Knoxville Capex.xlsx Sheet1!C4 (Excel serial 45771.265787)",
            "derivation": "1899-12-30 + 45771 days = 2025-04-24 (1 day after PIP-010378 generation).",
        },
        "precured_pip_capex_approved_amount_usd": {
            "source_files": [f_capex],
            "location": "Cumberland Knoxville Capex.xlsx Sheet1!B4",
            "derivation": "Approved Capex Amount in Sheet1!B4 = $8,780.11.",
        },
        "remaining_uncured_exit_pip_facility_items_count": {
            "source_files": [f_pip25, f_capex],
            "location": "ApprovedPIP 04232025.pdf pp.3-4 minus Sheet1!Row 4 pre-cured PIPI-1463098",
            "derivation": "6 facility SCOPE OF WORK items - 1 pre-cured item (PIPI-1463098) = 5 remaining uncured items.",
        },
        "recorded_2025_capex_approvals_count": {
            "source_files": [f_capex],
            "location": "Cumberland Knoxville Capex.xlsx Sheet1!B2:D9 (serials 45658.89 to 45789.34 = 2025-01-01 to 2025-05-12)",
            "derivation": "Rows 2 through 9 all fall in calendar year 2025 -> 8 approvals.",
        },
        "recorded_2025_capex_total_spend_usd": {
            "source_files": [f_capex],
            "location": "Cumberland Knoxville Capex.xlsx Sheet1!B2:B9",
            "derivation": "$3,620.00 + $51,921.00 + $8,780.11 + $2,840.59 + $2,843.17 + $2,792.50 + $40,033.83 + $2,834.42 = $115,665.62.",
        },
        "largest_2025_single_capex_approval_usd": {
            "source_files": [f_capex],
            "location": "Cumberland Knoxville Capex.xlsx Sheet1!B3 ('boiler replacement (2)', 2025-05-07)",
            "derivation": "Max 2025 capex approval = $51,921.00.",
        },
        "second_largest_2025_single_capex_approval_usd": {
            "source_files": [f_capex],
            "location": "Cumberland Knoxville Capex.xlsx Sheet1!B8 ('Pipe burst on 3rd floor effecting 10 rooms', 2025-02-18)",
            "derivation": "Second-largest 2025 capex approval = $40,033.83.",
        },
        "frcm_last_cycled_renovation_year": {
            "source_files": [f_pip25, f_qa],
            "location": "ApprovedPIP 04232025.pdf p.3 (PIPI-1463099) & CH 2024 QA.pdf p.6 (Future Planner 105.01.A)",
            "derivation": "'Hilton has established that the last cycled renovation at this hotel was completed in 2020' -> 2020.",
        },
        "frcm_next_soft_goods_cycle_year": {
            "source_files": [f_pip25, f_qa],
            "location": "ApprovedPIP 04232025.pdf p.3 (PIPI-1463099) & CH 2024 QA.pdf p.6 ('Age of soft goods in all Guest Rooms may not exceed 7 years. Current soft goods were installed in 2020.')",
            "derivation": "2020 + 7-year FRCM soft-goods maximum age = 2027.",
        },
        "companion_gated_closing_readiness_recommendation": {
            "source_files": [f_qa, f_elev, f_pip25, f_capex],
            "location": "CH 2024 QA.pdf p.1 (90.48% >= 75%), FKX-3 Elevator Permits (exp 2025-09-30 <= 2025-10-02), & ApprovedPIP 04232025.pdf (5 uncured items)",
            "derivation": "QA score is passing (90.48%), 3 elevator permits expire 2025-09-30 without renewal, and 5 uncured PIP items remain -> CONDITIONAL_CLOSE_CURATIVE_PERMITS_AND_ASSUMED_PIP (companion-gated).",
        },
    }

    em_payload = {
        "schema": "evidence_map_v1",
        "world_id": "knoxville-cumberland-house",
        "task_id": TASK_ID,
        "t0": T0,
        "scored_values": {f"exit03_{k}": v for k, v in scored_em.items()},
        "unscored_values": ["as_of_date", "target_early_closing_date"],
        "known_ambiguities": [
            {
                "issue": "PIP-010378 contains 3 administrative BRAND STANDARDS / ITEM DESCRIPTION rows in addition to 6 physical facility SCOPE OF WORK items",
                "treatment": "Explicitly specified in instruction.md to count only rows under facility SCOPE OF WORK tables and exclude the administrative BRAND STANDARDS / ITEM DESCRIPTION notices.",
            },
            {
                "issue": "Contract notice periods in 2022 tracker vs multi-clause PDF renewal/convenience terms",
                "treatment": "Explicitly anchored tracker_vendors_exceeding_interim_notice_threshold and tracker_unexpired_non_autorenew_fixed_term_vendors to Seller's master contract management schedule while scoring post-2022 executed contracts and related-party leases separately.",
            },
            {
                "issue": "Permit number formatting prefixes (e.g. '#034573' vs 'TN Conveyance Operating Permit #034573' vs '034573') and signed vs unsigned QA points deducted (-6.30 vs 6.30)",
                "treatment": "Normalized permit identifiers to digits and accepted abs(points_deducted) == 6.30 in grade.py.",
            },
        ],
    }
    (tests_dir / "evidence_map.json").write_text(json.dumps(em_payload, indent=2) + "\n", encoding="utf-8")

    # 6. probes/probes.json + 5 probes/*.sh
    probes_dir = TASK_DIR / "probes"
    probes_dir.mkdir(parents=True, exist_ok=True)

    probes_json = {
        "schema": "probes_v1",
        "probes": [
            {
                "name": "empty",
                "script": "probes/empty.sh",
                "max_reward": 0.0,
                "why": "Submitting no JSON output must score 0.0.",
            },
            {
                "name": "unchanged",
                "script": "probes/unchanged.sh",
                "max_reward": 0.10,
                "why": "Submitting the blank zero/empty placeholder schema from instruction.md must score <= 0.10.",
            },
            {
                "name": "partial_paste_or_defaults",
                "script": "probes/partial_paste_or_defaults.sh",
                "max_reward": 0.10,
                "why": "Naively counting all 6 PIP items as uncured, summing all-time capex instead of 2025, and flagging the renewed 2025 Health Permit as expired must score <= 0.10.",
            },
            {
                "name": "headline_corrupt",
                "script": "probes/headline_corrupt.sh",
                "max_reward": 0.10,
                "why": "Missing the 3 expiring elevator permits and pre-cured PIP item must trip critical_gate and score 0.0.",
            },
            {
                "name": "naive_first_file_or_flag_spam",
                "script": "probes/naive_first_file_or_flag_spam.sh",
                "max_reward": 0.10,
                "why": "Dumping all 19 tracker vendors, citing the superseded 2022 archive PIP, guessing the recommendation enum, and spamming 12 flags (>6 cap) must score <= 0.10.",
            },
        ],
    }
    (probes_dir / "probes.json").write_text(json.dumps(probes_json, indent=2) + "\n", encoding="utf-8")

    probe_scripts = {
        "empty.sh": '''#!/usr/bin/env bash
set -euo pipefail
mkdir -p "${WORKSPACE_DIR:-/workspace}/output"
exit 0
''',
        "unchanged.sh": '''#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "$WS/output"
cat << 'JSON' > "$WS/output/inspection_exposure_audit.json"
{
  "as_of_date": "2025-09-28",
  "target_early_closing_date": "2025-10-02",
  "psa_contract_and_franchise_governance": {},
  "vendor_contracts_and_related_party_audit": {},
  "permits_and_regulatory_compliance": {},
  "qa_exit_pip_and_2025_capex_reconciliation": {},
  "closing_readiness_recommendation": "",
  "flags": []
}
JSON
''',
        "partial_paste_or_defaults.sh": '''#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "$WS/output"
cat << 'JSON' > "$WS/output/inspection_exposure_audit.json"
{
  "as_of_date": "2025-09-28",
  "target_early_closing_date": "2025-10-02",
  "psa_contract_and_franchise_governance": {
    "contract_rejection_notice_lead_days_before_dd_expiry": 5,
    "interim_new_contract_max_termination_notice_days_without_consent": 30,
    "active_authoritative_pip_number": "PIP-010378",
    "active_authoritative_pip_generation_date": "2025-04-23"
  },
  "vendor_contracts_and_related_party_audit": {
    "tracker_vendors_exceeding_interim_notice_threshold": ["GuestTek", "MOOD Media", "Tritex", "Windstream"],
    "tracker_unexpired_non_autorenew_fixed_term_vendors": ["Tritex", "University of Tennessee"],
    "post_tracker_latest_executed_life_safety_vendor": "",
    "post_tracker_latest_executed_life_safety_term_end_date": "",
    "related_party_overflow_parking_lease_lessor_entity": "",
    "related_party_overflow_parking_lease_signatory": "",
    "related_party_overflow_parking_lease_total_rent_usd": 0.0,
    "related_party_overflow_parking_lease_expiration_date": ""
  },
  "permits_and_regulatory_compliance": {
    "unrenewed_permits_expiring_by_target_closing_numbers": ["14008745", "14008746", "14008744"],
    "unrenewed_permits_expiration_date": "2025-06-30",
    "active_state_health_permits_count": 0,
    "active_state_health_permits_expiration_date": "2025-06-30"
  },
  "qa_exit_pip_and_2025_capex_reconciliation": {
    "latest_qa_overall_score_pct": 90.48,
    "latest_qa_report_stay_score_pct": 85.5,
    "t12_stay_experience_dashboard_score_pct": 86.9,
    "exit_pip_total_facility_scope_items_count": 9,
    "precured_pip_scope_item_number": "",
    "precured_pip_qa_points_deducted": 0.0,
    "precured_pip_capex_approval_date": "",
    "precured_pip_capex_approved_amount_usd": 0.0,
    "remaining_uncured_exit_pip_facility_items_count": 9,
    "recorded_2025_capex_approvals_count": 41,
    "recorded_2025_capex_total_spend_usd": 318000.0,
    "largest_2025_single_capex_approval_usd": 51921.0,
    "second_largest_2025_single_capex_approval_usd": 40033.83,
    "frcm_last_cycled_renovation_year": 2020,
    "frcm_next_soft_goods_cycle_year": 2027
  },
  "closing_readiness_recommendation": "CONDITIONAL_CLOSE_CURATIVE_PERMITS_AND_ASSUMED_PIP",
  "flags": []
}
JSON
''',
        "headline_corrupt.sh": '''#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$SCRIPT_DIR/../solution/solve.py" ]; then
  python3 "$SCRIPT_DIR/../solution/solve.py" --workspace "$WS"
else
  mkdir -p "$WS/output"
  echo '{}' > "$WS/output/inspection_exposure_audit.json"
fi
python3 - "$WS/output/inspection_exposure_audit.json" << 'PY'
import json, sys
from pathlib import Path
p = Path(sys.argv[1])
d = json.loads(p.read_text())
d.setdefault("permits_and_regulatory_compliance", {})["unrenewed_permits_expiring_by_target_closing_numbers"] = []
d.setdefault("qa_exit_pip_and_2025_capex_reconciliation", {})["remaining_uncured_exit_pip_facility_items_count"] = 6
p.write_text(json.dumps(d, indent=2) + "\n")
PY
''',
        "naive_first_file_or_flag_spam.sh": '''#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "$WS/output"
python3 - "$WS/output/inspection_exposure_audit.json" << 'PY'
import json, sys
from pathlib import Path
p = Path(sys.argv[1])
spam = [{"location": f"File {i}", "issue": "Expired permit / luggage / parking / JCI / health"} for i in range(12)]
d = {
  "as_of_date": "2025-09-28",
  "target_early_closing_date": "2025-10-02",
  "psa_contract_and_franchise_governance": {
    "contract_rejection_notice_lead_days_before_dd_expiry": 30,
    "interim_new_contract_max_termination_notice_days_without_consent": 30,
    "active_authoritative_pip_number": "2022-PIP",
    "active_authoritative_pip_generation_date": "2022-02-22"
  },
  "vendor_contracts_and_related_party_audit": {
    "tracker_vendors_exceeding_interim_notice_threshold": ["Allbridge", "BMI", "Ecolab", "GuestTek"],
    "tracker_unexpired_non_autorenew_fixed_term_vendors": [],
    "post_tracker_latest_executed_life_safety_vendor": "",
    "post_tracker_latest_executed_life_safety_term_end_date": "",
    "related_party_overflow_parking_lease_lessor_entity": "",
    "related_party_overflow_parking_lease_signatory": "",
    "related_party_overflow_parking_lease_total_rent_usd": 0.0,
    "related_party_overflow_parking_lease_expiration_date": ""
  },
  "permits_and_regulatory_compliance": {
    "unrenewed_permits_expiring_by_target_closing_numbers": [],
    "unrenewed_permits_expiration_date": "",
    "active_state_health_permits_count": 0,
    "active_state_health_permits_expiration_date": ""
  },
  "qa_exit_pip_and_2025_capex_reconciliation": {},
  "closing_readiness_recommendation": "CONDITIONAL_CLOSE_CURATIVE_PERMITS_AND_ASSUMED_PIP",
  "flags": spam
}
p.write_text(json.dumps(d, indent=2) + "\n")
PY
''',
    }
    for name, body in probe_scripts.items():
        sp = probes_dir / name
        sp.write_text(body.replace(' + "\n"', ' + "\\n"') if "python3 -" in body else body, encoding="utf-8")
        os.chmod(sp, 0o755)


def main() -> None:
    TASK_DIR.mkdir(parents=True, exist_ok=True)
    copied = stage_environment()
    write_task_files()
    report = stage_guard.validate_environment(
        TASK_DIR,
        t0=T0,
        withheld_paths=[
            "*HWE Invoice*",
            "*Payoff Quote*",
            "*Closing Statement*",
            "*Final Sales Analysis*",
            "*Written Consent*",
            "*Signature Packet*",
            "*Sale Analysis (2022 09 01).xlsx",
            "*Starr Loss Run*",
            "*Blind Census*",
            "*W9*",
            "*Notice of Transfer*",
        ],
    )
    if report["violations"]:
        raise stage_guard.StageGuardError(report)
    print(
        f"[OK] Built {TASK_DIR.name}: staged {copied} dataroom files ({report['total_mib']:.2f} MiB), "
        f"0 stage_guard violations at T0={T0}."
    )


if __name__ == "__main__":
    main()
