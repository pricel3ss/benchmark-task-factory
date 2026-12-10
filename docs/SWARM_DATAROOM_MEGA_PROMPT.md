# Swarm Mega-Prompt (v3): `KNOXVILLE, TN - CUMBERLAND HOUSE` (`8.59 GB`) — Open Forensic Discovery → Uncapped Frontier Harbor v1.3+ Factory

> **Overnight Mission:** Excavate the entire `8.59 GB` (`9.28 GB` uncompressed, `3,033`-file) `KNOXVILLE, TN - CUMBERLAND HOUSE.zip` archive from the bottom up, discover **every genuinely elite, frontier-breaking task** the real records support (whether that is 10, 12, or 16+ tasks—**zero artificial cap on task count, and zero tolerance for filler**), build them as self-contained Harbor v1.3+ packages under `benchmarks/knoxville-cumberland-v1/`, attack every grader with an independent Red-Team Verifier, verify them **100% locally** (`0` Modal calls, `0` OpenRouter calls), and compile a complete Morning Analysis & Buyer Showcase Dossier.

---

## 1. Philosophy: Constrain the *Physics*, Liberate the *Task Discovery*

Do **not** force-fit tasks into pre-guessed filenames, and do **not** merely clone one repetitive "update an Excel sheet" template 10 times. Instead:
- **What is completely open:** Task archetypes, professional personas (PE Acquisition VP, Construction Asset Manager, Real Estate / Franchise Counsel, Special Servicer, Architectural/MEP Scope Auditor, Disposition Director, LP Waterfall Accountant), input modalities (`.xlsm` live macro models, `.xlsx/.xls` ledgers, executed/redlined `.pdf/.docx` contracts, `.msg` emails, `.dwg`/PDF architectural drawings, third-party PCA/mechanical/environmental reports, nested draw invoice zips), and deliverable shapes (repaired/updated live `.xlsm` models, structured JSON audit/settlement ledgers, or hybrid `.xlsm` + structured decision/flag reports).
- **What is rigid and non-negotiable:** Every single task built MUST clear **all 5 Shark-Tank Invariants** below before a single line of `Dockerfile` is written. If 15 tasks clear all 5 invariants, **build all 15**. If a pitch fails even 1 invariant, **kill or redesign it**.

---

## 2. The 5 Non-Negotiable Shark-Tank Invariants ("What Makes a Task Worth \$1,000+ to a Lab")

### Invariant 1 — The 3-Question Economic Value Gate (`.agents/rules/task-spec-gate.md`)
1. **Not solved by 1-click deterministic software:** If standard software or a trivial 10-line aggregation script solves it without domain judgment, **kill it** (fold its traps into a deeper decision/reconciliation task).
2. **Requires domain judgment over distributed, messy, conflicting context:** Must synthesize `>= 5` distinct authoritative documents across `>= 3` folders/formats where records use different schemas, dates, or assumptions.
3. **Real six- or seven-figure economic, legal, or physical stakes:** Getting it wrong misprices an acquisition, misses a loan default, overpays a contractor draw, botches a franchise termination, or misallocates investor waterfall proceeds.

### Invariant 2 — 100% Context Sufficiency & Zero Time-Travel (`docs/TASK_DESIGN_BRIEF.md`)
1. **Every scored value is strictly determined by `≤ T0` files in `environment/`:**
   - Map every scored field in `tests/evidence_map.json` (`schema: "evidence_map_v1"`) to exact `environment/` file(s) + page/sheet/cell + 1-line derivation.
   - Never ask an agent to guess unsourced negotiated terms—freeze unsourced inputs in the baseline artifact or state policy parameters explicitly as IC/lender guidelines.
2. **Temporal Causality (`≤ T0` Firewall):** Check *both* filenames and internal document/workbook metadata timestamps. If a task takes place at `T0` (e.g., `2018-08-05` pre-close, `2019-10-31` franchise exit, `2020-07-09` COVID workout, `2024-09-16` DST review), **zero post-`T0` files or withheld answer models** may exist anywhere in `environment/`.
3. **100% Computing Oracle (`solution/solve.sh`):** Must parse the raw `/workspace/` documents and compute every output and `.xlsm` edit at runtime—never copy pre-baked files or hardcode answer tables in `solution/` unless derived programmatically from `/workspace/`.

### Invariant 3 — Proven Cognitive Failure Mechanics (What Actually Breaks `GPT-6.2 Astra`, `Claude Fable 5.2`, `Gemini 4 Neon`, `Muse` & `Grok`)
Empirical post-mortems across 15 calibrated tasks in this repo prove **what saturates (`100%` pass in 10 min)** vs. **what breaks frontier models (`15%–60%` pass)**:
- **STRICTLY BANNED (Guaranteed Saturation / Bad Eval):**
  - *Checklist prompts* naming which tabs/cells/files to edit or handing over intermediate dollar plugs (`charlotte-01` mistake → finished in 6–17 min).
  - *Pre-tabulated CSVs* supplying `>50%` of changed inputs (`charlotte-01` 94% CSV mistake).
  - *Pure visual Q&A on small 3-file bundles* (`porter-01` went `6/6` pass via `pdftoppm`+PIL).
  - *Fake difficulty from path/identifier formatting nits* (`octave-02` v1 path-string mistake—always normalize paths/identifiers generously and key every valid professional convention in `tests/variants.json`!).
- **REQUIRED (Combine `>= 3` of These 6 Cognitive Traps in Every Task):**
  1. **Unfiltered In-Period Haystacks + Superseding Chains + Real Decoys:** Stage the real `≤ T0` folder structure **intact**—retaining `Archive/` drafts, redlines, unexecuted agreements, competing `.xlsm` branches, `.msg` emails, and real wrong-property decoys (`Hillsboro OR.pdf`, `SPRINGHILL SUITES...pdf`, `Inn at the University...pdf`) so the agent must prove **document authority** (executed + latest amendment > base executed > redline/draft > decoy).
  2. **Silent Identity, Brand, Account & Index Drift:** Leverage real shifts across the 2018–2025 archive without explaining them in `instruction.md` (e.g., `Sponsor Draw #4 = Lender Draw #1` + `Draw #3 - Loan Mod`; `Four Points / STR 3038 / TYSFP / White Avenue` → `PHVIF II Knoxville` → `Cumberland House Tapestry / TYSCH`; Seller P&L vs. GL Detail vs. USALI vs. CBRE/Peachtree/DST model lines).
  3. **Cross-Discipline & Cross-Modal Coupling:** Couple physical/engineering/legal artifacts (`.dwg` CAD drawings, `106 MB` consolidated drawings, `Terracon` PCA/ESA, `ABB` mechanical assessment, signage variances, scanned AIA G702/G703 pay apps, scanned closing statements/lien waivers) directly into financial calculations or `.xlsm` updates.
  4. **Sequential Contract State-Machines:** Force traversal of base agreements modified by chains of 2–5 amendments, deferrals, escrow agreements, side letters, or change orders where reading only the base doc or only the last amendment gives the wrong number.
  5. **Exact Cutover, Day-Count & Conditional Threshold Math:** `11:59 PM` closing proration cutoffs, `Actual/360` vs `Actual/365` per-diem payoff accruals, retainage step-down thresholds, tiered waterfall hurdles, and Debt Yield / DSCR covenant cure/paydown formulas.
  6. **Surgical State Mutation + Strict Non-Regression + Companion-Gated Decisions:** Require preserving 30,000+ untouched `.xlsm` formulas/cells while gating 100% of any strategic decision score on getting every underlying branch metric right!

### Invariant 4 — Full Unpruned `<= T0` Dataroom & Temporal Causality Firewall
- **Full Unpruned `<= T0` Dataroom (NEVER Prune Business Docs or Scrub Cleared-Rights Data!):** On cleared-rights deal rooms (`raw_data/private_investing_deals/`), do **NOT** strip PII/HR/tax/lender files — we have full rights to the raw data. Exclude **ONLY** strictly `> T0` future files (and optionally zero-signal `.jpg/.tif/.psd/.mp4/.bmp` photo/video dumps if needed for build speed). **STRICTLY BANNED:** never impose an artificial `250 MB` cap or cherry-pick a single subfolder (`103` files out of `2,738`) — keep **ALL `<= T0` business folders intact** so cross-era distractors (`2018` vs `2025` Closing Statements, PSAs, utility bills, stale `.xlsm` drafts, wrong-property decoys) remain real!
- **Canary-First IRT Gate (NEVER Batch-Build 29 Tasks Blind!):** Build **1** zero-spoiler blind flagship (`instruction.md <= 300` words prose, zero schema spoilers / cell maps / flag menus), warm & ship-gate on Modal, and run a **2–3 model sequential canary (`$2–$5`)** to verify `20%–65%` IN-BAND failure rate BEFORE scaling to additional tasks.
- **Automated Gate:** Every task build script MUST verify `<= T0` temporal causality (zero post-`T0` future files and zero withheld answer-key files).

### Invariant 5 — Ungameable Verifier Architecture (`All Shortcuts <= 0.10`)
- **For any task delivering a `.xlsm` / `.xlsx` workbook:** Reuse `benchmarks/lender-deals-v1/_shared/xl/` + pinned **LibreOffice `26.8.3.1`** (never saving working `.xlsm`s through LibreOffice; achieve `100.00%` formula parity first via `make_working_copy_knoxville.py`) and enforce all 6 layers in `tests/grade.py`:
  1. Poisoned-cache fresh recalculation in LibreOffice `26.8.3.1` (multi-pass convergence for circular models).
  2. Direct XML `<f>` formula-preservation & untouched-cell check across the entire workbook (defeats partial formula-paste exploits) + zero new `#REF!/#NAME?/#VALUE!/#N/A` errors.
  3. `>= 3` orthogonal Tickmark input-perturbation passes verifying dynamic formula linkage.
  4. `100%` all-or-nothing `critical_gate` on Executive Summary, Sizing, Settlement, Payoff, Waterfall, and Decision cells (zero unweighted `0.5%` miss loophole!).
  5. Companion-gated decisions + capped location-keyed `flags` (`> cap` → `0` flag points) + pre-keyed `tests/variants.json` for any genuine dual convention.
  6. Numeric-only `/logs/verifier/reward.json` (explicit `int`/`float` casts) + full per-value `/logs/verifier/reward_detail.json`.
- **For structured JSON forensic / legal-financial / draw-audit tasks:** Score exact set/numeric precision with companion gates (e.g., an audit finding or covenant call only scores if its exact dollar variance, invoice/contract join, and effective date also match), length caps against scattergunning, and **5 mandatory `probes/*.sh` (`empty`, `unchanged`, `partial_paste_or_defaults`, `headline_corrupt`, `naive_first_file_or_flag_spam`) all scoring `<= 0.10`!**
- **Portfolio Orthogonality (`world_id = "knoxville-cumberland-house"`):** Every step/domain task must have a **mutually disjoint answer key** (no task's key is a subset of another's); any end-to-end multi-era synthesis flagship is explicitly tagged `task_role = "long_horizon_synthesis"`.

---

## 3. Lean, High-Throughput Overnight Swarm Execution Plan (`6–9` Active Workers Peak, Uncapped Task Yield)

**Workspace & Quota Discipline:** All workers run on `workspace: "inherit"` with **strictly disjoint file ownership**. Never spawn 30 simultaneous agents: use **5 specialists in Wave 0**, kill finished excavators once the Shark-Tank slate is locked, and run a **rolling pool of `5–6` Task Builders + `2–3` Adversarial Red-Team Verifiers** in Waves 1–2 (each builder constructs 2–3 winning tasks sequentially in disjoint `benchmarks/knoxville-cumberland-v1/<task-id>/` directories, handing each completed task immediately to `@redteam-X`). **100% local execution—ZERO Modal, ZERO OpenRouter.**

### Wave 0 — Single Unpack, `.xlsm` Parity & 4-Shard Open Forensic Excavation
1. **`knox-infra` (owns `raw_data/unpacked/private_investing_deals/knoxville_cumberland_house/` & `benchmarks/knoxville-cumberland-v1/_build/stage_guard.py`, `knoxville_pii_blocklist.json`, `make_working_copy_knoxville.py`, `patches_knoxville_models.json`):**
   - Unpack `KNOXVILLE, TN - CUMBERLAND HOUSE.zip` once (excluding `.jpg/.tif/.psd/.mp4/.bmp` photo bloat to save disk I/O, AND unpacking all `24` nested `PIP & Renovation/Draws/**/*.zip` invoice archives into `unpacked_draws/`).
   - Build and test `knoxville_pii_blocklist.json` + `stage_guard.py`.
   - Run `lo_fidelity.py` across every distinct `.xlsm` template family in Knoxville (`2018` Peachtree Assume/Defease/Brand models, `2018` CBRE Closing models, `2019-07-31` Mitul Updated model, `2024` DST models, plus any `Operations` / `FFE` `.xlsm`s) and build `make_working_copy_knoxville.py` + `patches_knoxville_models.json` to lock **100.00% headless LibreOffice `26.8.3.1` parity**.
2. **`excavator-acq` (Shard 1 — 2018 Acquisition, 61 `.xlsm` Matrix, 411-File DD, PSA & Aug 10 Closing; owns `_build/pitches_shard1_acq.json`):**
   - Open the actual `.xlsm` models, Committee/Debt Memos, DD financials/STR/contracts/taxes/utilities, third-party engineering/PCA/appraisal reports (`CBRE`, `Terracon`, `ABB`, `Partner`, `POER`), Seller 2014 CMBS + AST Defeasance docs, SBT Loan Commitment/Agreement, PSA + 2 Amendments, and Aug 10 Closing & Proration files.
   - Excavate real discrepancies, model-version jumps, re-trades, proration traps, and cross-discipline engineering-to-underwriting links. Pitch **5–8 concrete, source-verified tasks** (with exact numbers/cells already checked!).
3. **`excavator-legal` (Shard 2 — Franchise Exit/Rebrand, Legal/Title/Permits & 2020–2023 COVID Loan Mods #1–#4; owns `_build/pitches_shard2_legal.json`):**
   - Open `Franchise/` (Marriott Franchise & Comfort Letter, `Marriott LD Memo` drafts, Restricted Area Map, Oct 2019 Executed Termination & Promissory Note, duplicate fee refund, Hilton Tapestry PIP `54762`), `Legal/` (Title Objections & Seller Response, `White Avenue` litigation, TVA Note, 2025 McMurry Easement, Jackson subpoena), `Title/`, `Licenses and Permits/`, `Management Agreement/`, `PPP Note`, `Repeat Violation`, and `Lender/Corona/` + `Lender/Loan Mod/` (`2020` Deferrals #1 & #2, TN Grant, `Retainage Escrow`, `Amendment 1`, `Loan Extension`, `2023 Loan Mod #4`).
   - Pitch **5–8 concrete, source-verified tasks** spanning legal-financial state machines, franchise/rebrand economics, title/easement/permit traps, and multi-mod debt workouts.
4. **`excavator-pip` (Shard 3 — 1,795-File PIP Renovation, Draws #1–#22, Nested Invoices, `.dwg` Plans & 20 Owner-Buyout Trades; owns `_build/pitches_shard3_pip.json`):**
   - Open `PIP & Renovation/`: `Draws #1–#22` (+ unpacked nested invoice zips & `Draw #3 - Loan Mod`), `9` `Knoxville GC CO` change orders, `Estimates/` (`2019-12-03` → `2020-02-21 APPROVED` → `2022-02-01 FINAL`), `2022-01-28` Draw Schedules, `Architectural/` specs/schedules/`.dwg` plans, `FFE/` budgets/receiving/outstanding trackers, `HVAC/` mechanical closeout & deferred maintenance, `Additional Owner Buyout/` (Signage city variances, F&B, Locksets, OS&E, Roof, Low Voltage), and `Reports/` status reports.
   - Pitch **5–8 concrete, source-verified tasks** (including construction draw forensics, `.dwg`/PCA/spec-to-change-order audits, FF&E/buyout variance reconciliation, and retainage escrow accounting).
5. **`excavator-exit` (Shard 4 — 2022–2025 Operations, 2024 DST Syndication `.xlsm`s, 180-File Buyer DD, Nov 2025 Sale Closing & Full-Cycle Waterfall; owns `_build/pitches_shard4_exit.json`):**
   - Open `Asset Sale/` (`2022` Sale Analysis, `2024-05-22` & `2024-09-16` `DST Model.xlsm`s, `2021–2025` P&Ls/T12s, `2019–2025 TYSCH STR`, `2025-04-23` Approved Exit PIP, `2025 Business Plan`, `Listing Agreement`, `2025` LOIs, `2025-09-15` Executed Sale PSA, `2025-10-02` Loan Payoff Quote, `2025-11-23` Executed Closing Statement, `Cumberland House - Final Sales Analysis.xlsx`) + `Entity, Operating Agreement and Org Chart/`.
   - Pitch **5–8 concrete, source-verified tasks** spanning `T0` DST-vs-Sale counterfactuals, buyer DD inspection re-trades, exact Nov 23, 2025 payoff/closing settlement, full-cycle 2018–2025 GP/LP waterfall accounting, and cross-era synthesis.

### Shark-Tank Selection Gate (`Coordinator` — Zero Artificial Cap!)
- Read all `20–30` bottom-up pitches across `_build/pitches_shard*.json`.
- Audit every pitch against **Invariants 1–5**. Kill anything clerical, 1-click, unsourced, ambiguous, or key-overlapping; **approve EVERY genuinely awesome, orthogonal, frontier-breaking task** (whether 10, 12, or 16+ tasks!) and publish `benchmarks/knoxville-cumberland-v1/KNOXVILLE_MASTER_SPEC.md`.
- Kill finished Wave-0 excavators to free swarm capacity immediately.

### Wave 1 & Wave 2 — Rolling Parallel Build (`5–6` Builders) + Independent Red-Team Attack (`2–3` Verifiers)
- Assign the approved task slate across `builder-1` .. `builder-6` (2–3 disjoint tasks per builder under `benchmarks/knoxville-cumberland-v1/<task-id>/`).
- As soon as a builder finishes a task, it hands off directly to its assigned Red-Team Verifier (`@redteam-1` / `@redteam-2` / `@redteam-3`) and immediately starts its next task!
- **Red-Team Verifier Protocol (Never Edits Author Files):**
  1. Run `stage_guard.py` (0 PII/Tax/HR/CIP, 0 post-`T0` time-travel files, 0 withheld models) + `factory.verify --strict-evidence-map` (`0` errors, `0` warnings).
  2. Audit `instruction.md` for zero checklist/coordinate/plug spoilers and blind-check `tests/evidence_map.json` derivations against `environment/`.
  3. Execute `solution/solve.sh` (`1.000`), `NOP` (`0.000`), all `5` task `probes/*.sh` (`<= 0.10`), **PLUS write at least 2 custom adversarial exploit scripts in `/tmp/redteam_<task-id>/`** attempting to game `tests/grade.py` (partial formula paste, headline-cell corruption, spam flags, heuristic draft/first-row scraping). If any exploit scores `> 0.10` or `solve.sh` fails determinism across repeated local runs, send a fix ticket `@builder-N` and re-verify until 100% airtight!

### Wave 3 — Morning Executive Analysis & Buyer Showcase Report
Once every approved task passes `factory.verify` + local Oracle/NOP/Red-Team gates (`100%` local, `$0` Modal/OpenRouter), kill all remaining workers, post `[done]` to silence `monitor-2`, and deliver:
1. `benchmarks/knoxville-cumberland-v1/README.md` — Complete technical manifest & local gate ledger for every built task.
2. `benchmarks/knoxville-cumberland-v1/MORNING_REVIEW_AND_LAB_PITCH.md` (and user-facing artifact) — Deep analysis of every task built overnight, the exact real-world disputes/numbers/traps discovered inside Knoxville, why each task breaks frontier models, and how to package both the task suite and the 8.6 GB multi-era archive to close lab buyers.
