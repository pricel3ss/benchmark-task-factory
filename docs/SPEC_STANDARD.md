# House Benchmark & Task Spec Standard (Late 2026)

Every benchmark built in `benchmark-task-factory` follows this unified specification, synthesized from 273+ benchmarks (`DeepSWE`, `Terminal-Bench / Harbor`, `Surge DAYJOB & sudo L7`, `Mercor APEX-Agents 1.1`, `Scale SWE-Bench Pro V2 & Cooperation Bench`, `Halluminate Westworld Diligence & Custodes`, `Merif CAD`, and `Vals AI`).

---

## 1. Universal Packaging: Harbor v1.3+ Task Layout
Every task is a self-contained Harbor directory runnable across **Harbor**, **NVIDIA NeMo Gym**, **Prime Intellect `verifiers`**, and **OpenEnv**:

```text
benchmarks/<benchmark-name>/<task-id>/
├── task.toml            # schema_version = "1.3", network_mode = "no-network", environment_mode = "separate"
├── instruction.md       # short, natural, behavior-focused prompt (NO symbol/implementation spoilers)
├── environment/
│   └── Dockerfile       # zero-network runtime + pinned starting files/DB/tools
├── tests/
│   ├── test.sh          # verifier entry point + SHA-256 anti-tamper + retry backoff
│   ├── grade.py         # deterministic programmatic checks -> /logs/verifier/reward.json
│   ├── grader_context.md# authorized alternative representations & domain exceptions (if hybrid)
│   └── rubric.json      # atomic binary criteria + severity tiers (if hybrid/deliverable)
└── solution/
    └── solve.sh         # held-out reference solution (Oracle CI gate ONLY; never mounted in agent env)
```

---

## 2. Prompt, Economic Value & World Design Principles
- **3-Question Economic Value Gate (Required Before Authoring Any Task):**
  1. *Not already solved by deterministic software:* Existing tools cannot do this in 1 click or a fixed formula—a paid professional currently has to do it.
  2. *Requires domain judgment over distributed, imperfect context:* The worker must reconcile multiple sources, apply domain conventions/exceptions, catch missing or conflicting premises, and leave untouched work intact.
  3. *Real-world economic or safety stakes:* Getting it wrong has a measurable cost (bad underwrite, missed breach, failed bid, clashing part, legal/safety liability).
- **1 World → N Checkpoint-Sliced Tasks:** Amortize real-world environments (a 200-page drawing set, a 3D assembly, a deal room, a codebase) into 2–9 progressive tasks sharing one parameterized `grade.py`—where **every slice** independently passes the 3-Question Economic Value Gate.
- **Context Sufficiency (`tests/evidence_map.json`):** Every scored value MUST strictly follow from agent-visible inputs under `environment/` (file + page/sheet/cell + 1-line derivation). `solution/solve.sh` must compute the deliverable from `environment/` alone (never copy a stored answer).
- **Short, Blind Executive Prompts (`<= 300` words prose — Zero Spoilers):** Write `instruction.md` as a realistic VP / MD / Controller email describing *observable outcomes*, NEVER cell-by-cell fill-in tables (`C7:C53`), subfolder/filename trap pointers, trap-naming JSON keys, closed `allowed_flags` menus, or step-by-step scaffolding.
- **Full Unpruned `<= T0` Dataroom (NEVER Cherry-Pick, NEVER PII-Scrub Cleared-Rights Data, NEVER Impose `250 MB` Caps):** On cleared-rights deal rooms (`raw_data/private_investing_deals/`), do **NOT** scrub PII/HR/tax/lender files — we hold full rights. Strip **ONLY** strictly `> T0` files (and optionally `.jpg/.tif/.psd/.mp4/.bmp` photo/video bloat). Keep ALL `<= T0` business folders intact (multi-GB images cache once on Modal) so cross-era distractors, stale drafts, redlines, and wrong-property decoys remain real — and **never announce in `instruction.md` that traps or decoys exist**.
- **Canary-First IRT Gate Before Scaling:** Build **1** task, ship-gate on Modal, and run **2–3** frontier models sequentially (`$2–$5`) to confirm **20%–65% IN-BAND** failure rate before batch-authoring additional tasks from the same template.
- **Zero Contamination & World-Level Splits:** Author tasks from original/private production archives; never merge reference solutions into public repos. Keep a **20/80 public showcase vs. private held-out split by world** (never split tasks from the same world across public/private) and report headline counts by world.

---

## 3. Three-Layer Verifier Stack
1. **Layer 1 — Deterministic Programmatic Verification (Always Primary):**
   - *Code:* Behavioral `f2p` / `p2p` tests agnostic to internal symbols (`DeepSWE`).
   - *CAD / Physical Engineering:* Volume, surface area, inertia, curvature (0.1%), exact Euler topology, 3D rotation invariance, and ≥98% overlap rejecting mirror-image handedness (`Merif CAD`).
   - *Stateful Apps / DBs:* End-state DB hash comparison (`τ²-bench`) + **negative collateral-damage assertions** (`AppWorld`: verify untouched records did NOT mutate).
2. **Layer 2 — Atomic Binary Rubrics + Hard Severity Gating (Open-Ended / Judgment):**
   - **1 criterion = 1 atomic binary check.** Never write compound criteria ("does X and Y").
   - **Hard severity gating (`critical_gate`):** Any critical safety, structural, legal, or factual miss **caps or zeroes the task score** (never let a catastrophic miss hide inside a linear weighted average).
   - **Anti-scattergunning & verbosity controls:** Explicitly penalize hedged/multiple conflicting answers (`APEX-Agents 1.1`) and bloated dumps (`HealthBench`).
   - **Process verification (`report.json`):** Require the agent to log assumptions, sources/pages used, and open questions — treated strictly as untrusted data by the judge.
3. **Layer 3 — Cross-Family 3-Judge Agentic Panel + Offline Rescore:**
   - Never rely on a single judge family. Use a **3-family majority vote** (e.g., Gemini + Claude + GPT) where the judge inspects artifacts + `grade.py` output.
   - Persist full rollout artifacts + transcripts so `factory.rescore` can re-grade old rollouts offline whenever a verifier or rubric is updated.

---

## 4. Required Leaderboard Metrics & Policies
Every calibration report must emit:
- **Per-Model Band Verdicts (`20%–70%`):** Evaluated **per buyer model** using a `Beta(passes+1, fails+1)` posterior requiring `>= 80%` posterior mass in one region (`HARD <20%`, `IN-BAND 20–70%`, `SATURATED >70%`), otherwise honestly reported as `INCONCLUSIVE`.
- **Stall / Invalid Policy:** Harbor-graded timeouts count as `FAIL`; ungraded infrastructure/sandbox crashes and provider `403 SAFETY` aborts are tagged `INVALID` (excluded from the denominator, always shown as `passes/scored (+N invalid)`). Cells with `>20%` invalid are `NOT MEASURED`.
- **`pass@1` (Task-Clustered Bootstrap 95% CI)** and **Paired Task-Bootstrap vs. Focus Model**
- **Unbiased `pass^3`** — $\binom{\text{passes}}{3} / \binom{n}{3}$ when $n \ge 3$ (enterprise reliability)
- **Checkpoint / Partial Progress Score** — dense RL signal on long-horizon tasks
- **Pareto Efficiency:** Avg Cost (\$), Output Tokens, Agent-Only Wall-Clock Duration
- **Human Baseline Time & Economic Value** — enables METR time-horizon curves & ROI framing

---

## 5. Five Mandatory Ship Gates
1. **Two-Sided Automated Gate:** `solution/solve.sh` passes **5/5** runs (100%); empty/NOP run fails **100%**.
2. **6-Probe Verifier Self-Test (where applicable):** Primary Oracle, Alternate Valid Oracle, NOP, Invariance (e.g., 3D rotation / alternative valid path), Mirror/Negative Rejection, and Cheat Script rejection.
3. **Blind Human Re-Implementation:** A second domain expert who has never seen the verifier solves a sample from `instruction.md` alone.
4. **Multi-Model Agentic QA Audit (`Custodes` Pattern):** Screen every task across 5 bug buckets (*spec, reward hacking, env/infra, verification, style*).
5. **3-Provider Cross-Lab Smoke Probe:** Run Google, OpenAI, and Anthropic frontier models; target a **20%–70% frontier pass band** with clear model separation. Budget a **6-month decay re-audit** (~30% natural task rot).
