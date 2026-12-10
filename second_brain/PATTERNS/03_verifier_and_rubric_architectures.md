# 03 — Verifier & Rubric Architectures

**"A benchmark is only as good as its verifier."** Across 2025–2026, naive unit tests and naive single-LLM judges both broke down. Here are the 7 proven verification architectures in late 2026:

## 1. Behavioral Unit Tests (Agnostic to Implementation)
- **Used by:** `DeepSWE` (0.3% FP / 1.1% FN), `Terminal-Bench`, `LoLBench`.
- **How:** Write `f2p` and `p2p` tests strictly against observable public behavior from `instruction.md`—never asserting private helper names, internal class layouts, or exact patch structure.

## 2. End-State DB Hash + Collateral-Damage Checks
- **Used by:** `τ²-bench` (hash comparison against replayed gold trajectory), `AppWorld` (primary assertions + negative side-effect checks), `Cooperation Bench` (final company system state only).
- **How:** Replay a reference trajectory on a fresh DB to obtain the target end-state, OR write explicit positive assertions AND **negative assertions** verifying untouched records were not corrupted. Allows any valid tool sequence.

## 3. Atomic Binary Rubrics + Severity-Tier Gating
- **Used by:** `Surge DAYJOB` (median 47.5–57.5 binary criteria/task, all-pass), `Surge sudo L7` (1,287 criteria across 8 behavioral dimensions; all-pass on top 2 severity tiers, >50% non-functional!), `Mercor APEX-Agents 1.1` (954 binary criteria), `Vals AI` (zero partial credit unless required gating checks pass).
- **Rules:**
  - **1 criterion = 1 atomic binary check.** Never write compound criteria ("does X and Y"), which weak judges reward on partial satisfaction.
  - **Tag by severity** (`critical_gate`, `major`, `minor`) and **dimension** (correctness, premise-checking, risk detection, truthful reporting).
  - **Include anti-scattergunning & length penalties** (e.g., HealthBench's `-2.94 pts / 1k chars above 2k`).

## 4. Agentic Judges (Inspect Files, Transcripts & Run Code)
- **Used by:** `Surge sudo L7`, `Surge DAYJOB`, `Halluminate Westworld Diligence`.
- **How:** Instead of feeding a static text dump to an LLM judge, give the **grader itself** read-only tools to inspect the agent's transcript, open delivered Excel/Word/PDF files, and execute verification scripts, treating test output as evidence. Achieved 85–86% human-engineer agreement on `sudo L7` (matching human-human inter-annotator agreement).

## 5. Cross-Family Multi-Judge Panels
- **Used by:** `RedlineBench` (3-LLM judge panel), `Scale AI Rubric RL` (cross-family panel of 3 frontier judges), `Vals AI` (3-vote judge).
- **How:** Never grade a model solely with a judge from its own lab family. Use a 3-family majority vote (e.g., Gemini + Claude + GPT) and audit judge-human agreement on a gold slice.

## 6. Staged / Checkpoint-Sliced & Continuous Gap-Closure Verification
- **Used by:** `OSWorld 2.0` (mean 27.25 checkpoints/task), `Halluminate DealTrace` (5 sequential stages), `Scale RSI Bench` (% of gap closed between baseline and theoretical best on hidden test), `PaperBench` (8,316 hierarchical rubric nodes).
- **How:** On 100–300 step tasks, binary 0/1 scoring is too sparse for RL and diagnostics. Slice long workflows into ordered checkpoints or continuous improvement metrics.

## 7. Process Verification (Anti-Soft-Hacking)
- **Used by:** `Halluminate` (shown financial working), `Surge sudo L7` (truthful reporting of what was/wasn't checked), `ClawBench` (HTTP request interception before execution).
- **How:** Check *how* the deliverable was derived (e.g., live Excel formulas vs. hardcoded pasted numbers; honest reporting of untested edge cases).

---

## Differential B-Rep & Topological Verifier Framework (Load Data CAD Pattern, Dec 2026)

When grading real-world 2D DXF and 3D STEP deliverables, naive static assertions create false negatives on factory features or false positives on corrupted geometry. Always apply these 5 verifier rules:

1. **Differential `orig` vs. `rev` Point-in-Solid Checks (Untouched-Wall Hygiene):**
   - Never assume an untouched wall in a real industrial STEP file is 100% solid at a single test point (real chassis walls have factory slots/vents).
   - Assert `if pt_in_solid(orig, x, y, z): assert pt_in_solid(rev, x, y, z)` across a grid of untouched-wall points so you catch wrong-wall cuts without false-failing on pre-existing factory openings.
2. **Exact Analytical Volume-Delta Gate (`0.000 mm³` Precision):**
   - Compute `expected_vol = orig_vol - exact_analytical_removed_vol` (e.g., `4×π(R_new² - R_old²)t + W·H·t + ...`) and verify `abs(actual_vol - expected_vol) <= tol` alongside `isValid()` and preserved feature counts (e.g., `>= 48` vent cylinders). This instantaneously catches silent collateral damage (like shaving 6.62 kg off an untouched vault part) or rebuilding a part from scratch.
3. **Topological Connected-Component Graph Verification (2D MEP / Piping):**
   - For routed 2D networks (sprinklers, piping, conduits), don't just count lines: build a segment adjacency graph (`seg_seg_dist <= tol`), assert **1 single connected component**, verify tie-in distance to the existing header, and verify every new fixture (`INSERT`) lies within `tol` of the connected graph while clearing structural shafts/columns.
4. **Multi-Reading Engineering Tolerance ("One Reading, or Every Reading"):**
   - When real as-built geometry has a minor drafting offset (e.g., `ΔY = +50 mm` vs pure `ΔY = 0` bay shift in `projecta-03`), set spatial tolerance (`±150 mm`) to accept *every* engineering-valid reading while still rejecting wrong bays, disconnected pipes, or shaft clashes.
5. **Strict JSON Type Casting & All-or-Nothing + Partial Telemetry:**
   - Always cast `bool(...)`, `int(...)`, `float(...)` explicitly before `json.dumps` (never leak `numpy.bool_` into `reward_detail.json`). Emit binary all-or-nothing `reward` (`1.0` iff all gates pass) **plus** `partial_score` and per-gate `0/1` keys for forensic failure diagnosis.

---

## Recalculating-Workbook Verifier Rules (Lender-Deals Field Findings, Dec 2026)

From one built task whose grader passed its builder's 23-case self-test and was then fooled two ways by an independent reviewing agent in about twenty minutes. Full notes: [../DEAL_ROOM_FIELD_NOTES.md](../DEAL_ROOM_FIELD_NOTES.md) §4.

1. **Recalculate the submission yourself.** Never trust stored results in the submitted file. Use the same pinned engine and cell tool the agent had.
2. **No unweighted percentage allowance on moved cells.** Allowing 0.5% of 1,524 cells to be wrong let seven wrong headline figures score 1.0. Compare every scored cell, or weight the headline cells.
3. **A liveness check must cover the formulas, not one path through them.** Changing one input and watching 264 cells let a workbook with about three quarters of its formulas pasted over as numbers score 1.0. Perturb several inputs and require the formula cells themselves to exist.
4. **Match error values by kind,** and decide in advance what happens to defined names, charts and macros.
5. **Score the flags.** A written report that is collected and never scored pays nothing for catching a real problem in the inputs.
6. **Do not key on the source's own inconsistencies.** A lender's real "final" file carried stale labels and skipped reconciliations, and defensible work failed against it. Compute the key from the documents the agent is given.
7. **One reading or every reading, decided before the first model run.** Each alternative accepted after seeing an attempt makes a new task version, and pass rates under the changed grader are not results (`docs/TASK_DESIGN_BRIEF.md` rule 7).
8. **An engine failure in the verifier is an ungraded trial,** not a model failure.
9. **Keep the exploit files** as regression cases for the next grader.
