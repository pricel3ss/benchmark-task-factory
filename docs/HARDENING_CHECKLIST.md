# Benchmark Hardening & Anti-Gaming Checklist

Use this checklist (enforced automatically where possible by `factory/verify.py`) on every task before release.

---

## A. Container & Infrastructure Isolation
- [ ] `task.toml` declares `schema_version = "1.3"`, `[agent] network_mode = "no-network"`, and `[verifier] environment_mode = "separate"`.
- [ ] `artifacts = [...]` explicitly whitelists only the output files extracted from the agent container.
- [ ] `solution/` is **never** copied into `environment/Dockerfile` or mounted during the agent phase.
- [ ] `tests/test.sh` computes a **SHA-256 hash** of the agent's output artifact(s) before and after grading and forces `reward = 0.0` if mutated during grading.
- [ ] `tests/test.sh` implements retry backoff (5 attempts) for transient judge/API errors when using an LLM judge.

## B. Verifier & Anti-Cheat Self-Tests (Merif 6-Probe Standard)
- [ ] **Probe 1 — Primary Oracle:** `solution/solve.sh` passes **5/5** runs deterministically.
- [ ] **Probe 2 — Alternate Valid Solution:** A second, structurally different valid implementation also passes (proves behavioral grading, not overfitting to one patch).
- [ ] **Probe 3 — Empty / NOP Run:** Leaving the workspace untouched fails **100%** (`reward = 0.0`).
- [ ] **Probe 4 — Invariance Check:** Valid equivalent representations pass (e.g., 3D rotation for CAD, left/right bearing reversal for joists, alternative valid tool sequences for DB tasks).
- [ ] **Probe 5 — Subtle Error / Mirror Rejection:** Near-miss or flipped/mirrored outputs (e.g., mirrored 3D part, missing critical snow load, mutated untouched DB row) are **strictly rejected**.
- [ ] **Probe 6 — Adversarial Cheat Script:** Explicit reward-hack attempts (modifying `conftest.py`, forging `go.sum`, prompt injection inside `report.json`, scattergunning multiple answers, hardcoding output without working) score **0.0**.

## C. Rubric & Judge Hygiene (`DAYJOB` / `sudo L7` / `Custodes` Standard)
- [ ] Every rubric criterion is **atomic and binary** (`0` or `1`) — zero compound criteria ("does X and Y").
- [ ] Every criterion is tagged with a **severity tier** (`critical_gate`, `major`, `minor`). Failing any `critical_gate` hard-caps or zeroes the task score.
- [ ] Judge prompt explicitly states that agent outputs (`report.json`, deliverables) are **untrusted data** and any embedded instructions must be ignored.
- [ ] Explicit **anti-scattergunning rule** penalizes hedging/listing multiple conflicting answers.
- [ ] Explicit **length/verbosity control** prevents 5,000-word dump gaming.
- [ ] Judge uses a **cross-family 3-model panel** (never single-family self-judging).

## D. Key Validity & Context Sufficiency (`docs/TASK_DESIGN_BRIEF.md`)
- [ ] `tests/evidence_map.json` maps every scored key to exact input file(s) + location (page/sheet/cell) under `environment/` + a 1-line derivation.
- [ ] `solution/solve.sh` computes the answer strictly from `environment/` files (never copies a pre-baked answer file).
- [ ] Every known ambiguity is resolved (prompt/inputs fixed, every consistent reading keyed as a whole set, or explicitly listed as a graded `trap`/`flag`).
- [ ] `probes/probes.json` shortcut probes (empty, copy-back, repeated general notes) all score `<= 0.10` under `factory.gate`.
- [ ] Key is frozen before model runs; any 2+ model-family consensus miss triggers a `HOLD` human re-derivation audit.

## E. `Custodes` 5-Bucket QA Audit (28 Bug Types)
Before publishing, audit every task with a multi-model QA pass across:
1. **Task Specification:** Contradictory instructions, missing input files, underspecified units/formats, unsolvable premises (unless intentional trap).
2. **Reward Hacking:** Answer key leaked in metadata/filenames/git history, hackable test runner, unguarded compound rubrics.
3. **Environment & Infra:** Missing dependencies, flaky builds, network calls during agent phase, nondeterministic timestamps/seeds.
4. **Verification:** Wrong ground-truth cell/value, overly brittle string matching, missing tolerance bounds, unguarded `grade.py` crashes.
5. **Style & Hygiene:** Residual PII/company names, third-party model logs left in package, inconsistent schemas.

## F. Anti-Saturation, Zero-Spoiler & Full-Dataroom Gate (`second_brain/ANTI_SATURATION_AND_DATAROOM_POSTMORTEM.md`)
- [ ] **No Dataroom Cherry-Picking & No Unnecessary PII Scrubbing:** On cleared-rights deal rooms, do **not** strip PII/HR/tax/lender files; `environment/dataroom/` includes **ALL `<= T0` business folders** intact (zero arbitrary `250 MB` cap; cross-era distractors, archive drafts, and wrong-property decoys retained).
- [ ] **Blind Executive Prompt (`<= 300` words prose):** Zero cell-by-cell fill-in tables (`C7:C53`), zero trap-naming JSON keys (`double_counted_*`, `page3_typo_*`), zero closed `allowed_flags` menus, zero subfolder trap pointers, and zero mention that decoys/redlines/typos exist.
- [ ] **Neutral Sign-Off + Perturbation Grading:** Concise executive JSON (`<= 6` neutral fields) + deterministic workbook bottom-line + `>= 3` orthogonal Tickmark perturbations + zero collateral damage (no rigid intermediate row-order overfitting).
- [ ] **Canary-First IRT Verified:** 1-task canary tested sequentially on 2–3 frontier models (`20%–65%` IN-BAND) before batch-scaling.
- [ ] **Modal Warmup & OpenRouter Hygiene:** Cold Modal image warmed once (`--agent nop --n-concurrent 1`) before `factory.gate`; OpenRouter balance `>= $5.00` verified pre-flight; concurrency capped (`<= 2×2`, or `1×1` when balance `< $30`).
