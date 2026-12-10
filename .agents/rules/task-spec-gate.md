---
trigger: always_on
description: Enforces Load Data's Economic Value Gate and Context-Sufficiency / Key-Validity rules whenever evaluating datasets or authoring Harbor benchmark tasks.
---

# Load Data Task Design & Economic Value Gate

Whenever you inspect a new dataset in `raw_data/` or design/author any Harbor task in `benchmarks/`, you MUST verify these two gates BEFORE scaffolding or spending calibration tokens:

## 1. The 3-Question Economic Value Gate
Every task (and every individual slice of a multi-slice world) must pass all three:
1. **Not already solved by deterministic software:** Existing tools cannot do this in 1 click or a fixed formula—a paid professional currently does this work.
2. **Requires domain judgment over distributed, imperfect context:** The answer is not sitting in one clean field; the worker must reconcile multiple sources, apply domain conventions/exceptions, catch missing or conflicting premises, and leave untouched work intact.
3. **Real-world economic or safety stakes:** Getting it wrong has a measurable cost (bad underwrite, missed breach, failed bid, clashing part, legal/safety liability).

## 2. Context-Sufficiency & Key-Validity Gate (`docs/TASK_DESIGN_BRIEF.md`)
Score ONLY what the agent-visible inputs in `environment/` strictly determine:
1. **Prefer verifiable change topologies** in order: (1) Real revision (`vN + RFI/ECN → vN+1`), (2) Posed change / what-if with script-computed key, (3) Planted errors, (4) Cross-document reconciliation, (5) Reproduction *only* if every scored value has a traceable source.
2. **Every scored value must have a source (`tests/evidence_map.json`):** Map every scored key to exact input file(s) + location (page/sheet/cell) under `environment/` + 1-line derivation. Drop any unsourced value to `unscored`.
3. **Computing Oracle (`solution/solve.sh`):** Must compute the deliverable strictly from `environment/` files (never copy a pre-baked answer).
4. **One reading, or every reading:** Resolve ambiguities by fixing the prompt/inputs, keying every consistent reading as a whole set, or listing it as an explicit graded `trap`/`flag`.
5. **Code decides the reward** for structured/numeric answers, with shortcut-cap probes (`<= 0.10`) and cross-family consensus `HOLD` audits when 2+ model families agree against the key.
6. **Split & count by world:** Public/private splits and headline counts are always by world, never by overlapping task slices.

## 3. Anti-Saturation & Blind-Executive Prompt Gate (Zero-Spoiler Law)
Never write benchmark tasks like helpful prompts — deterministic code grading lives in `tests/grade.py`, NEVER as a procedural checklist inside `instruction.md`:
1. **Blind Executive Email (`<= 300` words prose):** Write `instruction.md` as a realistic VP / MD / Controller assignment memo. **Strictly ban** cell-by-cell fill-in tables (`C7:C53`), subfolder/filename pointers to hidden traps, trap-naming JSON keys (e.g., `double_counted_asset_account_count`, `page3_typo_usd`), and closed multiple-choice `allowed_flags` menus that telegraph what is broken.
2. **Separate Hidden Verification from Agent Prompt (Non-Brittle Rubrics — Mercor/Finch Lesson):** Keep `tests/evidence_map.json` and `tests/grade.py` strictly deterministic on bottom-line model outcomes, live formula integrity (required output/driver cells remain `<f>` formulas), orthogonal Tickmark input perturbations, zero new formula errors, and core untouched-input protection (`>= 99.5%`) — **NEVER** use zero-tolerance 33-tab exact-formula whitelists (`len(altered_unauth_formulas) == 0`) that flunk harmless/helpful edits like updating a Cover Page date or cleaning up equivalent formula links! Prefer short `50–120` word plain-English prompts auditing a flawed human draft against 10–50+ messy raw records (Mercor `APEX-Accounting` / `Finch` pattern), and report both smooth atomic criteria % (`partial_score`) and strict all-pass (`reward`).
3. **Full Unpruned `<= T0` Dataroom (NEVER Cherry-Pick, NEVER Scrub Cleared-Rights Data, NEVER Impose `250 MB` Caps):** On cleared-rights deal rooms (e.g., `raw_data/private_investing_deals/`), do **NOT** scrub/strip PII, HR, tax, or lender files — we have full rights to the raw data. Strip **ONLY** strictly post-`T0` files (`> T0`, temporal causality) and optionally zero-signal `.jpg`/`.mp4`/`.psd` photo/video dumps if needed for build speed. **NEVER** pre-filter a multi-GB deal room down to 1 folder / 100 files to meet an artificial `250 MB` Docker cap — Modal caches multi-GB images once and boots in seconds. Every `<= T0` business folder (cross-era Closing Statements, PSAs, utility bills, stale `.xlsm` drafts, archive redlines, wrong-property decoys) MUST remain intact — and **never announce in `instruction.md` that decoys, redlines, typos, or stale drafts exist**.
4. **Real Live Artifacts Over Pre-Built Templates:** Prefer mutating the real messy `.xlsm`/`.xlsx`/`.step`/`.dwg` artifact over filling in a pre-labeled starter template.
5. **Canary-First IRT Gate (`1` Task → `2–3` Models Before Scaling):** Never batch-build 5+ tasks from a single template before running a **1-task canary** sequentially on 2–3 frontier models (`$2–$5`) to confirm pass rates land in the **20%–65% IN-BAND frontier zone** (`0` saturation) and inspect failure trajectories.
6. **Modal Warmup & OpenRouter Concurrency/Credit Hygiene:** Always warm a cold Modal image with `--agent nop --n-samples 1 --n-concurrent 1` before running `factory.gate` (`oracle x5`) to prevent gRPC `StreamTerminatedError`. Always check remaining OpenRouter credits pre-flight (`>= $5.00` hard floor) and cap concurrency (`--max-parallel-models 2 --n-concurrent 2`, or `1×1` when balance `< $30`) so runs never trip `HTTP 402 in_flight_budget_exhausted`.
