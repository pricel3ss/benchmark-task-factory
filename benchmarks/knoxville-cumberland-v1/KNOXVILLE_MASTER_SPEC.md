# `knoxville-cumberland-v1` — Master Technical Specification & Verification Ledger

- **World ID:** `knoxville-cumberland-house`
- **Harbor Schema:** `1.3` (`[agent] network_mode = "no-network"`, `[verifier] environment_mode = "separate"`, single-line `artifacts = [...]`, SHA-256 input & output-mutation anti-tamper guard in every `tests/test.sh`)
- **Portfolio Composition:** `28` mutually value-disjoint step/domain tasks + `1` `long_horizon_synthesis` task (`29` total)

---

## 1. `100.00%` Headless LibreOffice `.xlsm` Emulation Engine

Live macro-enabled Excel underwriting models (`Closingv2.xlsm`, `Mitul Updated.xlsm`, `CBRE Model FourPoints.xlsm`, `TAP - Knoxville, TN - DST Model (2024 05 22).xlsm` / `(2024 09 16).xlsm`, and `PORT MAP.xlsm`) are NEVER saved through LibreOffice (which destroys VBA macros, charts, and formatting). Instead, [`_build/make_working_copy_knoxville.py`](_build/make_working_copy_knoxville.py) applies surgical OOXML-zip XML patches guided by [`_build/patches_knoxville_models.json`](_build/patches_knoxville_models.json) so `vbaProject.bin` survives SHA-256 bit-intact while achieving headless **LibreOffice `26.8.3.1`** recalculation parity:

1. Freezes `_xll.` / `_xludf.` database add-in calls to Excel's stored cached values.
2. Guards Lotus `transitionEvaluation=1` unary negation (`-IF(ISERROR(a/b),"N/A",a/b)` → `-N(IF(...))`).
3. Rewrites negative-width/height `OFFSET(..., 1, -W)` into positive-dimension `OFFSET(..., -W+1, 1, W)` and expands array-constant `SUM(OFFSET(..., {c1,c2,...}))` expressions.
4. Normalizes `NUMBERVALUE("4.90%")`, `TEXT(x,"yyy")`/`TEXT(x,"mmmmmmmmm")`, and locale-dependent `EOMONTH("M/D/YYYY", k)` text dates into `DATE(Y,M,D)`.
5. Guards circular cold-start divide-by-zero traps in `patches_knoxville_models.json` (e.g., `Ameris Carry!I14:I21` `IF($H$13=0,0,H14/$H$13*$I$9)` and `Carry!I18:I25` `IF($H$17=0,0,...)`, preventing cold-start `#DIV/0!` from poisoning `8,493` downstream cells and converging to Excel's exact `$42,838,931.01` fixed point on passes 2+).
6. Pins volatile `TODAY()`/`NOW()` formulas to `--as-of YYYY-MM-DD`, drops `xl/calcChain.xml`, sets `fullCalcOnLoad="1"` and `iterate="1"`, and optionally runs `--sync-cache` via `_shared/xl/xl.py` on a poisoned temp copy to write fresh cached `<v>` values back into XML without ever saving through LibreOffice.

---

## 2. Six-Layer Verifier & Anti-Gaming Architecture

Every task verifier (`tests/grade.py`) enforces numeric-only finite `/logs/verifier/reward.json`, full diagnostic `/logs/verifier/reward_detail.json`, `200 KB` JSON anti-dump limits, `bool`/`NaN`/`Inf` type rejection, `probes/probes.json` (`5` shortcut probes per task, all `probes/`-prefixed and verified `<= 0.10`), and SHA-256 input-tamper + post-grade output-mutation locks in `tests/test.sh`.

- **Workbook-Deliverable Tasks (`12` tasks delivering live `.xlsm` or `.xlsx` models):**
  1. **Poisoned-Cache Fresh Recalculation:** Strips cached `<v>` values and recalculates from scratch in headless LibreOffice `26.8.3.1` (multi-pass iterative convergence for circular DST/Peachtree models).
  2. **Direct XML `<f>` Preservation & Non-Regression:** Verifies formula preservation across untouched cells/sheets (e.g., `>= 99.9%` across `33` tabs / `71,076` formulas in `knox-acq-05`, `vbaProject.bin` SHA-256 bit-identity on `.xlsm` tasks, zero new `#REF!/#NAME?/#VALUE!/#N/A` errors, and strict `AVERAGE(` / `SUMIFS` syntax guards against dummy constant formulas like `=value+0*ref`).
  3. **Orthogonal Tickmark Driver Perturbations (`>= 3` passes):** Mutates upstream drivers across independent columns/rows and verifies every scored formula rollup moves dynamically to exact theoretical deltas (defeating hardcoded constant-formula exploits caught during Red-Team rounds `#90`, `#97`, `#128`).
  4. **All-or-Nothing `critical_gate`:** Every headline valuation, sizing, settlement, payoff, covenant, waterfall, or reconciliation metric must pass before full reward is granted.
  5. **Companion-Gated Decisions & Capped 1-to-1 Audit Flags:** Strategic decisions only score if every underlying numeric branch matches; `audit_flags` enforce strict length caps (`MAX_FLAGS`), `used_indices` 1-to-1 matching, numeric impact anchors, and zero-tolerance decoy suppression.
  6. **Pre-Keyed Whole-Set `tests/variants.json`:** Keys every genuinely defensible accounting convention as a coherent whole set (e.g., 5 coherent Carver/ABI sofa-error sets in `knox-pip-06`; 4 fee-rerolled vs circular-LTC sets in `knox-acq-03`; 2 STR precision sets in `knox-exit-08`; Actual/360 vs Actual/365 in `knox-legal-01`; Draw #10 split `$843.52` vs L0012 PDF `$843.51` in `knox-pip-08`).

---

## 3. PII, Bloat & Temporal Firewall Enforcement

Enforced uniformly by [`_build/stage_guard.py`](_build/stage_guard.py) + [`_build/knoxville_pii_blocklist.json`](_build/knoxville_pii_blocklist.json) (`17` path rules, `3` content rules, `93` exact archive paths):
- **29/29 tasks PASS** `stage_guard.py --require-t0` (`0` violations, `0` PII/KYC/HR/Tax/W-9/EIN/guest-folio/loss-run/personal-receipt leaks, all environments `5.51–202.96 MiB <= 250 MiB`).
- **Authorized `mtime` / Metadata Normalizations** (for authoritative `<= T0` documents carrying post-`T0` archive zip save dates):
  - `Asset Sale/08. Closing/PHVIF Knoxville - Payoff Quote eff. 10.02.2025.pdf` (letter dated `2025-09-29`, zip mtime `2026-08-28`) → normalized to `2025-09-29`.
  - `Asset Sale/08. Closing/Fully Executed Closing Statement 251123.pdf` (executed `2025-10-02`, Title File `#251123`, zip mtime `2025-11-06`) → staged as `Fully Executed Closing Statement_251123.pdf` with metadata/mtime normalized to `2025-10-02`.
  - `Title/Knoxville Policy.pdf` (`2018-08-28` policy with `2025` save tag) → normalized to `2018-08-28`; `CBRE Appraisal` → `2018-08-01`; `POER UPDATED.pdf` → `2018-05-07`.

---

## 4. Cross-Task Value-Disjointness Ownership Matrix

Per `docs/TASK_DESIGN_BRIEF.md` Rule 9 and coordinator rulings `#91`, `#101`, `#128`, and `#131`, **zero scored values collide across the 29 tasks** (whole-pack `factory.verify --strict-evidence-map benchmarks/knoxville-cumberland-v1` → `Checked 29 task(s): ALL PASSED`, `0` errors, `0` warnings). Every shared boundary anchor is owned by exactly one task and explicitly moved to `unscored_values` in all other tasks:

| Shared Anchor / Concept | Exclusive Owner Task | Moved to `unscored_values` In |
|---|---|---|
| `$20,012,787.03` (5th Amend principal) & `$1,892,443.00` (Mod #1 loan upsize) | `knox-legal-03` (`#91`, `#131`) | `knox-exit-01`, `knox-exit-08` |
| `0.065` (5th Amend rate) | `knox-legal-01` (`#128`) | `knox-legal-03`, `knox-exit-08` |
| `2026-08-10` (5th Amend maturity), `2025-09-01` (open prepay), `0.01` / `2025-08-31` make-whole, & 8 Sept-2024 DST static anchors (`$33.85M`, `$42.84M`, `6.6803%`, etc.) | `knox-exit-06` (`#101`, `#128`) | `knox-exit-01` (JSON Gate 4; retains live circular `.xlsm` + 24 unique metrics), `knox-legal-03`, `knox-exit-08` |
| `$950,000` Marriott Note face & `2019-12-02` execution/milestone base | `knox-legal-02` | `knox-legal-04`, `knox-legal-07`, `knox-exit-08` |
| `O-1` zoning, `132` required spaces, `82` striped spaces | `knox-acq-04` (`#102`) | `knox-legal-05` (scores unique `52` ALTA Zoning Table deficit) |
| `54762` Hilton Facility ID | `knox-legal-02` (`#102`) | `knox-legal-05` |
| `130` active rooms, `47,450` room nights, `$7,999,568` T-12 rev, `$2,905,916` NOI | `knox-exit-02` (`#102`) | `knox-legal-05`, `knox-exit-08` |
| `$15.10M` acq price, `$976.9k` defeasance, `$8.88M` funded debt, `$8.33M` equity, `$452k` SBT DM cap | `knox-acq-01` / `03` | `knox-acq-04`, `knox-acq-05`, `knox-legal-05`, `knox-exit-08` |
| Draw #15 (`$630,399.86`), Pattison `$50.97`, Fesco individual invoices (`$995.81`, `$7,643.95`, `$1,830.50`) | `knox-pip-01`, `04`, `05` | `knox-pip-08` (scores strictly aggregate pre-opening tracker / Draw #14 OS&E metrics) |
| All raw single-era 2018–2025 scalars (`$37M`, `$19.13M`, `$17.50M`, `$12.57M`, `10.0065%`, `1.7436x`, `$29M`) | `knox-acq-01..06`, `knox-legal-01..07`, `knox-exit-01..07` | `knox-exit-08` (`long_horizon_synthesis` scores strictly `51` cross-era derived attribution deltas/spreads + `6` cross-era flags) |

---

## 5. Honest Verification & Deferred Docker Execution Disclosures (`#73` / `#87`)

- **100% Local Verification (`$0` Modal / `$0` OpenRouter):** Every task passed independent Red-Team checks 1–6 (raw-source dump of every native PDF/OOXML/BIFF8/CAD file, visual `read_file` inspection of every scanned PDF backing a scored value, isolated `/tmp/` Oracle x2 determinism, NOP = `0.0`, all `145/145` `probes/*.sh` <= `0.10`, SHA-256 tamper = `0.0`, and custom adversarial exploits = `0.0`).
- **Whole-Pack `harbor lint` Status:** Verified `Checked 29 task(s): ALL PASSED` via `.venv/bin/python -B -m factory.verify --strict-evidence-map benchmarks/knoxville-cumberland-v1` (with `harbor` on `PATH` outside the sandbox); note that sandboxed Red-Team runs used `--no-harbor-lint` due to macOS sandbox EPERM on `~/.local/bin/harbor`.
- **6 Tasks Queued for Consolidated Local Docker OCR Pass (+ `knox-pip-01`):** Because macOS host environments lack `pdftoppm`/`tesseract` and **all hardcoded host OCR fallbacks were strictly prohibited and removed (`#87` + post-run audit)**, the following 6 tasks (`knox-acq-02`, `knox-acq-06`, `knox-exit-04`, `knox-legal-03`, `knox-legal-05`, `knox-legal-06`) were verified to fail loudly (`rc=1`, `RuntimeError`) on the host without OCR binaries, had every scanned page visually verified via `read_file`, install `poppler-utils` + `tesseract-ocr` in their `environment/Dockerfile`, and require one final local Docker build + `solve.sh` + `test.sh` execution pass (alongside `knox-pip-01` for live container Tesseract coverage):
  1. `knox-acq-02-cutoff-prorations-trueup-audit` (`utilities.pdf` pp. 1, 3; `Prepaids.pdf` pp. 14–15)
  2. `knox-acq-06-vendor-contracts-transition-liability` (`printworks`, `Waste Management`, `Simplex 1`, `safetynet access` — 14 scanned pages)
  3. `knox-legal-03-syndicated-debt-state-machine-2023` (Executed Third Amendment `2020 07 09`, 7 pages)
  4. `knox-legal-05-title-survey-easement-compliance-dd` (`ALTA Survey`, `2025 Access Easement`, `Health Notice`, `Executed Subpoena`, `Interim Beverage`)
  5. `knox-legal-06-covid-deferral-relief-reforecast-2020` (Executed Third Amendment `2020 07 09`, 7 pages)
