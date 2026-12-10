# Anti-Saturation, Zero-Spoiler & Full-Dataroom Post-Mortem (Dec 7, 2026)

> **Purpose:** Permanent institutional memory of why our Dec 5–7, 2026 benchmark batches (CAD + Knoxville finance) repeatedly saturated at `100%` on frontier models (`GPT-6.2 Astra`, `Gemini 4 Neon`, `Grok 4.7`, `Claude Fable 5.2`), why we accidentally pruned an `8.59 GB` / `2,671`-file deal room down to `103` pre-selected files, and the **non-negotiable architectural laws** that prevent this from ever happening again.

---

## 1. Empirical Evidence: Why Our Tasks Saturated (Own-Repo Receipts + 2025–2026 Literature)

Across `runs/*/summary.json` (`Dec 5–7, 2026`), every task with an explicit recipe or pre-filtered context saturated at `100%`:
- `cad-pilot-md36271`: **5/5 models = 100%**
- `canary-vision-v1`: **6/6 models = 100%**
- `porter-01-daytona` (zero-text-layer PE-stamped PDF): **6/6 models = 100%**
- `projecta-03-modal` (25,031-entity DWG sprinkler layout with explicit rules): **6/6 models = 100%**
- `knoxville-finance-top5-v1` (all 6 non-402 rollouts across `exit-01`, `exit-05`, `exit-06`, `legal-01`): **6/6 = 100%** *(once our `$238` `CLEARING - DEPOSIT` key bug on `exit-05` was audited)*

By contrast, the **ONLY** tasks in this repo that actually broke frontier models were:
- `projecta-02-tower4-structure` (`Meta Muse` `0/1`, `2/7` sheets): **zero-spoiler prompt** + cross-sheet label drift (`200*900` in memo vs. `400x900` on 5 lower sheets).
- `cad-eco-door-bolting` (`Gemini 4 Neon` `0.25`, `Claude Sonnet 5.5` `0.50`): **complex multi-body 3D B-rep mutation** + **silent collateral damage** (Neon altered untouched `PRT-001` and falsely claimed zero unintended edits).
- `xpert-03-sheetmetal-pem-eco` (`Gemini 4 Neon` `4/6`): **378-face multi-body sheet-metal geometry** + orthographic dimension misread.
- `cad-ecn-td-36355-revb` (`xAI Grok 4.7` `89.77%`): **3D spatial handedness inversion**.
- `cyber-octave-03-hardened` (**50%–62% IN-BAND**): live iterative systems debugging under hidden runtime constraints.

---

## 2. The 7 Structural Root Causes (Academic Literature × Repo Forensics)

1. **The Verification Paradox (Over-Specification & Schema Spoilers)** *(Geng et al. JSONSchemaBench; Anthropic "Demystifying Evals"; Terminal-Bench authoring lessons)*:
   - Demanding 100% deterministic code grading caused builders to leak the grader's checklist into `instruction.md`: 1,100–1,565-word recipes, cell-by-cell fill-in tables (`C7:C53` in `knox-exit-06`), trap-naming JSON keys (`double_counted_asset_account_count`, `page3_transfer_tax_re_price_label_typo_usd` in `knox-exit-05`), and closed multiple-choice `allowed_flags` menus.
   - This removed the human expert's actual job (*discovering what is broken*) and left only **spec-following**.
2. **Catastrophic Dataroom Cherry-Picking (`250 MB` Cap Blunder):**
   - `docs/SWARM_DATAROOM_MEGA_PROMPT.md` imposed an arbitrary `<= 250 MB` per-task Docker size cap.
   - As a result, `knox-exit-05` pruned a **`4.27 GB` / `2,671`-file** business archive (25 folders across 7 years) down to **`103` files inside half of `Asset Sale/`**!
   - Pruning deleted the exact real-world distractors that force domain judgment: **two Closing Statements** (`2018` vs `2025`), **two PSAs**, **two KUB utility bills**, **two Waste Management files**, **71 `.xlsm` models**, **163 lender docs**, and wrong-property decoys (`Hillsboro OR.pdf`).
   - On Modal, a `1.0–1.5 GB` container image builds **once**, caches on Modal, and boots in seconds — **there is ZERO excuse to pre-filter business documents down to 100 files.**
3. **Coding Agent + Bash + Python Annihilates Algorithmic Complexity Disguised as Finance** *(MBABench, BlueFin, SpreadsheetBench 2, RLVR Saturation)*:
   - To a late-2026 coding agent with bash + Python + `effort=high`, reading 100 clean PDFs and computing a clearly specified formula is a 40-line ETL script with instant traceback self-correction.
4. **Generator–Solver Survivorship Bias** *(LLM-Authored Benchmarks, ABC NeurIPS 2025)*:
   - Having LLMs author tasks *and* require a clean regex `solve.py` first causes silent survivorship bias: LLMs subconsciously reject messy judgment traps and only build tasks that Python scripts solve cleanly in one pass.
5. **Horizon Destruction by Over-Slicing** *(METR Time-Horizon TH1.1, Vending-Bench, PaperBench, SWE-Lancer)*:
   - Frontier models' 50% human-time horizon doubles every 4–7 months. Slicing one 7-year deal into 29 neat 2-hour tasks pushes every slice below the 2026 saturation floor.
6. **Zero Canary-First IRT Calibration Before Batch-Building** *(ATLAS, RIDE, ICML/EMNLP 2025–2026)*:
   - Batch-building 29 tasks from one template before running **1 canary task** on 2–3 models replicated the exact same saturation defect 29 times.
7. **Infrastructure & OpenRouter Failure Modes:**
   - Launching 5 parallel `factory.gate` runs (`25` simultaneous cold Modal LibreOffice builds) caused gRPC `StreamTerminatedError`.
   - Launching 6 models × 5 tasks (`30` simultaneous OpenRouter calls) tripped `HTTP 402 in_flight_budget_exhausted` across 21/28 trials, and `opencode` Bun/Node shutdown `EPIPE` caused clean `1.0` completions to be misclassified as `INVALID`.

---

## 3. The 7 Non-Negotiable Ironclad Laws (Effective Immediately)

1. **NEVER Pre-Filter, Cherry-Pick, or Unnecessarily Scrub Cleared-Rights Datarooms (Ban Artificial `250 MB` Caps):**
   - On cleared-rights deal rooms (`raw_data/private_investing_deals/`), **do NOT strip/scrub PII, HR, tax, or lender files** — we have full rights to the raw data.
   - Strip **ONLY** strictly post-`T0` files (`> T0` for temporal causality) and optionally zero-signal photo/video dumps (`.jpg`, `.tif`, `.psd`, `.mp4`, `.bmp`).
   - Stage **ALL `<= T0` business folders intact** (all 24–25 folders, `1,000–2,600+` files on Modal). Never delete cross-era distractors (`2018` vs `2025` Closing Statements, PSAs, utility bills, stale `.xlsm` drafts, wrong-property decoys) to save MBs.
2. **Blind Executive Prompt Law (`<= 300` Words Prose, Zero Spoilers):**
   - `instruction.md` MUST read like a realistic VP / MD / Controller email (`<= 300` words prose).
   - **STRICTLY BANNED** in `instruction.md`: cell-by-cell fill-in tables (`C7:C53`), subfolder/filename pointers to hidden traps, trap-naming JSON keys (`double_counted_asset_account_count`, `page3_typo_usd`), closed multiple-choice `allowed_flags` menus, rigid intermediate row-order instructions, or any announcement that decoys/redlines/typos/stale drafts exist.
3. **Separate Hidden Verification from Agent Prompt:**
   - Keep grading **100% automated (zero humans needed in the loop)** via deterministic Python + LibreOffice `26.8.3.1` on: (a) bottom-line economic outcomes (with fair CPA convention tolerances where minor day-count conventions exist), (b) live XML `<f>` formula integrity & VBA preservation, (c) `>= 3` orthogonal Tickmark invariance & cascade perturbations, (d) zero collateral damage on untouched tabs/cells/parts, and (e) a concise neutral sign-off JSON (`<= 6` non-spoiling executive fields) + free-form `memo.md`.
4. **Mutate Real Messy Artifacts — Never Hand Out Pre-Labeled Templates:**
   - Give the agent the real messy `.xlsm`/`.xlsx`/`.step`/`.dwg` artifact from the archive rather than a clean template with `"Live formula"` helper columns.
5. **Consolidate Into High-Horizon Multi-Era Flagships (Stop Over-Slicing):**
   - Prefer **3–5 brutal, multi-document, full-dataroom flagships** over 25 bite-sized single-issue slices.
6. **Mandatory Canary-First IRT Gate (`1` Task → `2–3` Models Before Scaling):**
   - Build **1** task, gate it on Modal, run **2–3** frontier models sequentially (`\$2–\$5`), inspect trajectories, and confirm **20%–65% IN-BAND** pass rates **before** authoring task #2 from the same pattern.
7. **Modal Warmup & OpenRouter Credit/Concurrency Hygiene:**
   - Warm cold Modal images once with `harbor run --agent nop --env modal --n-samples 1 --n-concurrent 1` before running `factory.gate` (`oracle x5`).
   - Enforce pre-flight OpenRouter credit check (`>= \$5.00` hard floor in `factory/calibrate.py`), cap concurrency (`--max-parallel-models 2 --n-concurrent 2`, or `1×1` when balance `< \$30`), and treat clean `"reason":"stop"` + shutdown `EPIPE` as valid scored trials.


---

## 4. Hugging Face Public Benchmark Teardown (`mercor/apex-accounting-harbor` & `FinWorkBench/Finch`, Dec 7, 2026)

Direct inspection of 10 Harbor tasks from `mercor/apex-accounting-harbor`, 8 enterprise workflows from `FinWorkBench/Finch`, and `vals-ai/finance_agent` revealed **why** Mercor/Finch break `Gemini 4` & `Claude Fable` (`25%–50%` pass rate, `2.6% Pass^8`) while our `knox-acq-05-blind-xlsm-audit` saturated (`4/4` once the brittle cell-whitelist was removed):

1. **Ultra-Short Zero-Shopping-List Prompts (`40–100` words):** Mercor prompts name **zero** tabs, **zero** cell ranges, **zero** specific line-item fixes, and **zero** giant JSON schemas. By contrast, `knox-acq-05-blind-xlsm-audit` named the 4 tabs + 4 line items on 4 clean digital `.xls`/`.pdf` files — causing all 4 labs (`Google`, `Anthropic`, `xAI`, `Meta`) to solve it in 8–16 minutes.
2. **Flawed Human Draft vs. 10–50+ Messy Source Records:** Mercor's hardest tasks hand the agent a **flawed staff workpaper** with 5–12 hidden item-level discrepancies (misclassified write-offs, false variances, already-posted entries that must *not* be double-booked) across messy multi-source records. Getting 11/12 right fails All-Pass.
3. **Zero Brittle Cell Whitelists (Accept Harmless/Helpful Edits):** Never fail a model with `len(altered_unauth_formulas) == 0` across 33 tabs (which falsely flunked Grok for updating `Cover Page!B10` from `6/25/2018` to `8/6/2018` and Anthropic/Meta for cleaning up legacy broken links!). Enforce VBA preservation, `>= 99.5%` formula/input preservation, live `<f>` formulas on key output/driver cells, zero new/core formula errors, exact bottom-line truth, and orthogonal Tickmark perturbations.
4. **Dual Metrics (`Criteria Pass %` + `Strict All-Pass`):** Report both smooth atomic criteria pass rate (`partial_score`) and strict all-pass (`reward = 1.0` iff all must-pass criteria succeed) — matching the exact format labs buy from Mercor while leveraging our **uncontaminated, private, cleared-rights PE deal rooms**.
