# Get Up to Speed: Relevant Work from `rl_environments`

> **Purpose:** If you are opening `benchmark-task-factory` in a fresh session, this document summarizes **all the relevant code, rules, playbooks, research evidence, and hard-won pilot lessons** already built in the upstream repo (`/Users/paulrice/Projects/rl_environments`) so you never reinvent the wheel—while keeping client data and deal-triage workflows strictly separated.

---

## 1. How the Two Repos Fit Together

```text
[Upstream: ~/Projects/rl_environments]                [Downstream: ~/Projects/benchmark-task-factory]
  Client Intake & Google Drive 7-Folder Setup    --->   Task Generation & Harbor v1.3+ Scaffolding
  Rights & Legal Clearance Checks                --->   Deterministic & Hybrid Rubric Verifiers
  Stage -1 Triage, Pagers & Data-Hole Audits     --->   Anti-Gaming Gates (Oracle 5/5, NOP, 6-Probe, Custodes QA)
  3-Tier Follow-Up Data Asks                     --->   3-Lab Calibration (pass@1, pass^3, Pareto Cost/Tokens)
  Raw Client Archives (company_data/)            --->   Offline Rescore + Public/Private Harbor Packaging
```

**Rule of thumb:** Never put raw client samples, deal notes, or legal/intake workflows into `benchmark-task-factory`. Once a dataset passes Stage -1 triage and legal clearance in `rl_environments`, bring the **scrubbed, cleared handoff** into `benchmark-task-factory/raw_data/` (gitignored) to build the benchmark.

---

## 2. Hard-Won Lessons & First Principles (Already Proven)

1. **Connections Before Volume (`kb/rules/rule-connected-jobs.md`):**
   - Raw volume is cheap; what frontier labs pay for is **connected jobs**—linked artifacts that let a verifier check one record against another (request → working versions → feedback → issued output → execution record → reasons).
   - **Join keys must survive de-identification.** If scrubbing breaks the link between a ticket, a PR/drawing, and an outcome, the RL/eval value collapses.
   - **Three proven connected-job topologies:**
     1. `workflow_chain` (e.g., ticket → chat/email → code/doc/drawing → review → final artifact)
     2. `verifiable_technical_pair` (e.g., 2D engineering drawing ↔ 3D STEP model; vulnerable build ↔ security patch)
     3. `decision_to_delayed_outcome` (e.g., underwriting/risk decision at `T0` using only `≤ T0` data → graded deterministically against actual outcome at `T+30d/T+24mo`).
2. **Why Easy/Scaffolded Tasks Fail (The First Pilot Lesson):**
   - Our first 14-task pilot batch on an agency dataset produced **0 training-grade tasks**: single-step tasks where the rules were handed to the model were passed by *every* model, including the smallest.
   - **Fix:** Always build **multi-step, cross-source tasks**, strip scaffolding from `instruction.md`, and verify difficulty with a 3-provider smoke probe before scaling.
3. **1-World → N Checkpoint-Sliced Tasks & Build-vs.-Sell-Raw ROI:**
   - Building a rich environment from scratch for 1 task is negative ROI. Slice 1 deep real-world project (e.g., a 200-page building drawing set, a 3D CAD assembly, or a deal room) into **2–9 progressive checkpointed tasks** sharing one parameterized `grade.py`.
4. **Planning Survival Defaults (Still Needs Empirical Calibration at Scale):**
   - Current planning defaults synced in `rl_environments`: **~15%** of raw task candidates reach training grade and **~6%** reach eval grade. Replace these `DEFAULT:` numbers with real measurements as you build batches here.
5. **The 5 Deal Multipliers (`research/13-deal-evidence-three-million-operating-archive.md`):**
   - Datasets command dramatically higher lab pricing when they have: (1) runnable proprietary software + DB + code, (2) high adverse-outcome density (failures, defaults, incidents, clashes), (3) pre-existing internal QA records, (4) multi-regime temporal depth, and (5) recurring post-cutoff refresh feeds with persistent anonymous IDs.

---

## 3. Existing Code in `rl_environments/pipeline/` Worth Porting or Referencing

Before writing new orchestration code from scratch in `factory/`, check these working modules in `~/Projects/rl_environments/pipeline/`:

| Module | What It Already Does | Relevance to `benchmark-task-factory` |
|---|---|---|
| `pipeline/smoke_probe.py` | Runs a **3-provider Cross-Lab Smoke Probe** (Google, OpenAI, Anthropic via direct keys or OpenRouter) in isolated workspaces with deterministic `grade.py`, SHA-256 anti-tamper, cross-family grounded judging, and calibration stats. | **High — prime candidate to port into `factory/calibrate.py`** (and extend with `pass^3` + Pareto cost/token logging). |
| `pipeline/task_factory.py` | Earlier Harbor v1.3 Task Factory (`plan → scaffold → verify [11 Harbor checks + H1–H23 static leakage & Oracle/NOP probes] → pack`). | **High — reference for expanding `factory/verify.py` and `factory/pack.py`** with the full H1–H23 static checks and buyer ZIP + datasheet packaging. |
| `pipeline/chain.py`, `work_units.py`, `task_mining.py`, `mining_rules.json` | Builds connected-job graphs and mines task candidates across Slack, Jira, Git, GitHub PRs, Harvest, CSV, and Office docs (plus SOC/DFIR security incident rules `soc-01`, `det-01`). | **Medium-High** — useful whenever converting a multi-tool SaaS/enterprise export into candidate worlds and tasks. |
| `pipeline/match_evals.py` & `scope_products.py` | Matches a dataset's artifacts against published eval archetypes and runs a Build-vs.-Sell-Raw ROI calculation. | **Medium** — useful during initial benchmark scoping. |
| `pipeline/deid_stub.py` | Placeholder de-identification script (includes concept for subnet-preserving IP scrubbing and persistent entity pseudonymization). | **Warning: stub only!** Real production de-identification still needs to be built before external release. |

---

## 4. Reference Knowledge Base in `rl_environments/kb/` & `research/`

We already merged all **252 published eval cards** from `rl_environments/kb/entities/evals/_index.json` into our unified [second_brain/MASTER_CATALOG.json](../second_brain/MASTER_CATALOG.json) (alongside our 26 fresh Dec 2026 Exa deep-dives and 340 raw Exa sources).

The following reference docs remain in `rl_environments` and are worth reading on demand when designing specific benchmark types:

- **15 Quality & Safety Rules (`rl_environments/kb/rules/`):**
  - `rule-reward-hack-defense.md` (23 hack types `H1–H23`, red-team procedure, ship gate)
  - `rule-grader-design.md`, `rule-rubric-writing.md`, `rule-llm-judge-validation.md`
  - `rule-difficulty-calibration.md`, `rule-contamination-control.md`, `rule-qc-pipeline.md`
  - `rule-connected-jobs.md`, `rule-task-authoring.md`, `rule-realism.md`
  - `rule-env-infra.md`, `rule-sandbox-security.md`, `rule-provenance-legal.md`, `rule-expert-sourcing.md`, `rule-evidence-package.md`
- **12 Product Playbooks (`rl_environments/kb/playbooks/`):**
  - `pb-rl-task-pack.md` (Harbor containers), `pb-world-environment.md` (simulated company worlds), `pb-tool-agent-env.md` (`τ-bench` style), `pb-swe-tasks.md`, `pb-computer-use-env.md`, `pb-rlvr-tasks.md`, `pb-rubric-set.md`, `pb-eval-benchmark.md`, `pb-sft-preference-data.md`, `pb-trajectories.md`, `pb-pretraining-corpus.md`.
- **39 Data-to-Task Methods (`rl_environments/kb/entities/methods/`):**
  - Summarized in `rl_environments/research/08-data-to-task-methods.md` (maps 25 canonical data types → concrete task-generation recipes).
- **14 Market & Deal Evidence Notes (`rl_environments/research/00–13`):**
  - Lab-specific buyer evidence (`01-mercor.md`, `03-openai.md`, `04-anthropic.md`), formats (`06-data-formats.md`), enterprise conversion (`09-enterprise-data-conversion.md`), task mining (`10`), post-training generation (`11`), connected-job evidence (`12`), and the \$3M operating archive deal (`13`).

---

## 5. Known Technical Debt & Gaps to Be Aware Of

Carry these open engineering realities forward so nothing catches you by surprise:
1. **Docker / Real Harbor Execution Not Yet Battle-Tested Locally:** Earlier pipeline code in `rl_environments` was validated statically and in local Python sandboxes, not yet run at scale under live `harbor run` / Modal / Daytona containers. **First engineering milestone here:** run our first real Dockerized task through `harbor run` with a 5x Oracle + NOP CI pass.
2. **De-Identification Is Still a Stub:** Do not assume upstream files are safe to publish; always verify zero residual company names, emails, URLs, account IDs, or third-party model logs before shipping.
3. **Reference Benchmarks Studied on Disk:** We audited two real high-signal task patterns already in hand:
   - **Physical-World Mechanical CAD (pure deterministic 3D math):** Uses the **6-probe verifier self-test** (primary oracle, alternate valid oracle, NOP, 3D rotation invariance, mirror-image rejection, cheat scripts — vendor-reported 155/155 checks passing, not yet independently reproduced locally).
   - **Structural Takeoff (Harbor v1.3 hybrid):** Proved separate verifier + `no-network` + SHA-256 anti-tamper + `grader_context.md` + `report.json`, and highlighted 5 upgrades we baked directly into `templates/harbor_hybrid_rubric/` (adding `solution/solve.sh`, hard `critical_gate` severity gating, 3-family judge panels, anti-scattergunning, and multi-building scale).

---

## 6. Recommended Immediate First Sprint in This Repo

1. **Port `smoke_probe.py` → `factory/calibrate.py`** with `pass@1` (95% CI), `pass^3`, and Pareto cost/token/step output.
2. **Port `H1–H23` static checks & `pack` from `task_factory.py` → `factory/verify.py` & `factory/pack.py`**.
3. **Pick Vertical #1 (recommended: Physical-World Engineering — CAD / Structural / Surveying)**, scaffold 5–10 starter Harbor v1.3 tasks, run live Docker 5x Oracle + NOP + 6-probe tests, and run a 3-lab calibration probe (Google vs. OpenAI vs. Anthropic).
