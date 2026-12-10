# Benchmark & Eval Design Second Brain

> **Unified Knowledge Graph:** **273 structured benchmarks** (26 deep-dived 2026 frontier benchmarks + 247 KB eval cards from `kb/entities/evals/`) + **340 raw deduplicated Exa sources** harvested via `/search`, `/contents`, and `/findSimilar` (Dec 2026).

---

## Quick Navigation

- **READ FIRST — Anti-Saturation, Zero-Spoiler & Full-Dataroom Post-Mortem (Dec 7, 2026):** [ANTI_SATURATION_AND_DATAROOM_POSTMORTEM.md](ANTI_SATURATION_AND_DATAROOM_POSTMORTEM.md) — **mandatory reading before designing any task**: why our Dec 5–7 batches saturated (`100%`), why pruning an `8.6 GB` deal room down to `103` files destroyed difficulty, and the 7 ironclad laws (Full `<= T0` Unpruned Dataroom, Blind Executive Email `<= 300` words, Zero Schema Spoilers, Canary-First IRT Gate, Modal Warmup & OpenRouter Credit Hygiene).
- **Agent Operational Playbook (Start Here):** [FACTORY_PLAYBOOK.md](FACTORY_PLAYBOOK.md) — end-to-end guide for running the pipeline, generating Harbor v1.3 tasks, enforcing the Economic Value, Context-Sufficiency & Zero-Spoiler gates, ship-gating on Modal, and running multi-lab calibration + forensic audits.
- **Live CAD Frontier Lab Dossier:** [../docs/MASTER_CAD_LAB_OBSERVATIONS.md](../docs/MASTER_CAD_LAB_OBSERVATIONS.md) — forensically audited per-lab failure matrix (GDM, Meta, Anthropic, xAI, OpenAI), `INVALID` isolation ledger, and empirical saturation boundary across 8 calibrated CAD benchmarks.
- **Sales-Ready Lab Outreach Blurbs:** [../docs/LAB_OUTREACH_BLURBS.md](../docs/LAB_OUTREACH_BLURBS.md) — copy-paste-ready outreach paragraphs for GDM, Meta, Anthropic, and xAI (task created, explicit failure + peer contrast, and datasets that help).
- **Finance Deal Rooms & Workbook Tasks (Field Notes):** [DEAL_ROOM_FIELD_NOTES.md](DEAL_ROOM_FIELD_NOTES.md) — what three lender deal rooms support, how to cut one world into step tasks plus a long-horizon task, running Excel models without Excel, how a workbook grader was fooled, staged spend, run backends, and the three OpenRouter limits (Dec 2026). Short versions sit at the end of `PATTERNS/01`–`05` and in the playbook's §8.
- **Unified Database:** [MASTER_CATALOG.json](MASTER_CATALOG.json) | [MASTER_CATALOG.csv](MASTER_CATALOG.csv)
- **Raw Exa Corpus (340 URLs):** [raw_exa/corpus_dedup.json](raw_exa/corpus_dedup.json)
- **Query CLI:** `python3 second_brain/scripts/query_brain.py --help`
- **Refresh / Expand via Exa:** `EXA_API_KEY=... python3 second_brain/scripts/exa_crawler.py second_brain/raw_exa`

## Design-Pattern Playbooks (`PATTERNS/`)
1. [01 — Task Sourcing Patterns](PATTERNS/01_task_sourcing_patterns.md)
2. [02 — Environment Topologies](PATTERNS/02_environment_topologies.md)
3. [03 — Verifier & Rubric Architectures](PATTERNS/03_verifier_and_rubric_architectures.md)
4. [04 — Anti-Gaming, QA & Maintenance Gates](PATTERNS/04_anti_gaming_and_qa_gates.md)
5. [05 — Metrics, Reliability & Economic Grounding](PATTERNS/05_metrics_and_leaderboards.md)
6. [06 — 2026 Vendor, Startup & Directory Map](PATTERNS/06_vendor_and_ecosystem_map.md)

---

## Coverage Breakdown (273 Benchmarks)

### By Domain (Top 20)
| Domain | Count |
|---|---|
| `software engineering` | 16 |
| `professional knowledge work` | 4 |
| `finance` | 4 |
| `medicine` | 4 |
| `safety` | 3 |
| `law` | 3 |
| `composite index` | 3 |
| `ML research engineering (AI self-improvement)` | 3 |
| `safety / agent alignment` | 3 |
| `computer use & browser` | 2 |
| `enterprise multi-agent` | 2 |
| `science` | 2 |
| `ML research` | 2 |
| `memory` | 2 |
| `multilingual` | 2 |
| `computer use` | 2 |
| `software engineering / multilingual` | 2 |
| `software engineering / terminal agents` | 2 |
| `software engineering / systems / science / multi-domain computer work` | 2 |
| `science / biosecurity (preparedness)` | 2 |

### By Grading Architecture (Top 15)
| Grading Type | Count |
|---|---|
| `mixed` | 52 |
| `state_check` | 49 |
| `llm_judge` | 39 |
| `exact_match` | 37 |
| `unit_tests` | 30 |
| `rubric` | 30 |
| `unknown` | 7 |
| `human_eval` | 5 |
| `agentic_rubric_judge` | 2 |
| `behavioral_unit_tests` | 1 |
| `hybrid_mixed_verifier` | 1 |
| `staged_hybrid_verifier` | 1 |
| `bug_detection_recall` | 1 |
| `binary_rubric_llm_judge` | 1 |
| `rubric_and_state` | 1 |

---

## 2026 Frontier Deep-Dive Cards (`DEEP_DIVES/`)

| Benchmark | Publisher | Domain | Grading | Key Design Takeaway |
|---|---|---|---|---|
| [DeepSWE (v1.1)](DEEP_DIVES/exa-deepswe.md) | Datacurve | `software engineering` | `behavioral_unit_tests` | Short behavioral prompts (2.1k chars) + original never-merged tasks + behavioral verifiers cleanly separate frontier models. |
| [sudo L7](DEEP_DIVES/exa-sudo-l7.md) | Surge AI | `software engineering` | `agentic_rubric_judge` | Tests staff-level engineering judgment (premise questioning, risk spotting, truthful reporting) rather than just green tests. |
| [DAYJOB (Healthcare, Finance, Law, Tax, Accounting)](DEEP_DIVES/exa-dayjob.md) | Surge AI | `professional knowledge work` | `agentic_rubric_judge` | Ultra-long-horizon (15h) tasks with 50+ binary criteria + premise traps crush frontier models. |
| [Westworld Finance Diligence Bench](DEEP_DIVES/exa-halluminate-diligence.md) | Halluminate | `finance` | `hybrid_mixed_verifier` | Real private deal data + combined desktop Computer Use & Tool Use + process verification. |
| [DealTrace Bench](DEEP_DIVES/exa-halluminate-dealtrace.md) | Halluminate | `finance` | `staged_hybrid_verifier` | Stage-sliced evaluation pinpoints *where* in a long workflow frontier models break. |
| [Custodes (Benchmark QA)](DEEP_DIVES/exa-halluminate-custodes.md) | Halluminate | `benchmark qa & meta-eval` | `bug_detection_recall` | Always run an independent multi-model agentic QA audit before shipping any benchmark. |
| [WebBench & BrowserBench & Westworld v1](DEEP_DIVES/exa-halluminate-webbench.md) | Halluminate | `computer use & browser` | `state_check` | Task-centric simulation (build only high-value workflows, not full site clones) avoids live-web CAPTCHA/DOM noise. |
| [APEX-Agents 1.0 / 1.1](DEEP_DIVES/exa-mercor-apex-agents.md) | Mercor | `professional knowledge work` | `binary_rubric_llm_judge` | 1 expert role-played world amortizes across 8-15 tasks; explicit anti-scattergunning rules are mandatory. |
| [CoworkerBench](DEEP_DIVES/exa-mercor-coworkerbench.md) | Mercor | `enterprise multi-agent` | `rubric_and_state` | Moves from solo-agent worlds (APEX-Agents) to living multi-coworker organizations. |
| [APEX-SWE](DEEP_DIVES/exa-mercor-apex-swe.md) | Mercor + Cognition | `software engineering` | `hybrid_rubric_and_tests` | Tests production observability and cross-service integration beyond single-repo bug fixes. |
| [SWE-Bench Pro V2](DEEP_DIVES/exa-scale-swe-pro-v2.md) | Scale AI + Reflection | `software engineering` | `unit_tests` | Pristine-image regrading + zero-network + blind human re-solve are non-negotiable anti-gaming gates. |
| [Cooperation Bench](DEEP_DIVES/exa-scale-coop-bench.md) | Scale AI | `enterprise multi-agent` | `final_system_state` | Unrequested mid-task changes + pass^3 reliability metric exposes brittle agents immediately. |
| [RSI Bench](DEEP_DIVES/exa-scale-rsi-bench.md) | Scale AI | `ai r&d / self-improvement` | `continuous_gap_closure` | Continuous gap-closure scoring works cleanly for open-ended optimization where the optimal ceiling is unknown. |
| [Remote Labor Index (RLI)](DEEP_DIVES/exa-scale-rli.md) | Scale AI + CAIS | `professional knowledge work` | `expert_deliverable_comparison` | Bottom-up sourcing from real paid market transactions anchors evals in genuine economic value. |
| [MCP-Atlas](DEEP_DIVES/exa-scale-mcp-atlas.md) | Scale AI + NUS | `tool use & mcp` | `claim_level_rubric` | Answer-centric claim-level rubrics avoid penalizing valid alternative tool-call trajectories. |
| [Terminal-Bench 2.0 / 2.1 / 4.1.0](DEEP_DIVES/exa-terminal-bench.md) | Stanford / Laude Institute / Harbor | `terminal & systems` | `container_state_tests` | Harbor format is now the industry standard; budget ~30% task repair every 6 months. |
| [ShelfLife, ShelfLife E-Sim & CorpLaw](DEEP_DIVES/exa-idler-shelflife-corplaw.md) | Idler | `enterprise operations & legal` | `state_and_rubric` | Direct proof that real anonymized company operating archives are a fundable ($9M Paradigm seed) frontier eval moat. |
| [FrontierSWE & CyberGym-Verified](DEEP_DIVES/exa-proximal-frontierswe.md) | Proximal | `software engineering & security` | `audited_programmatic_verifiers` | Auditing and repairing broken verifiers in existing benchmarks is itself a high-signal differentiator. |
| [Toloka Arena (Enterprise Tool Use)](DEEP_DIVES/exa-toloka-arena.md) | Toloka | `enterprise tool use` | `db_state_and_policy` | pass^5 + strictly private test splits create a massive reliability spread even for frontier models. |
| [OSWorld 2.0](DEEP_DIVES/exa-osworld-2.md) | XLANG Lab / HKU + Snorkel + Qwen | `computer use & os` | `checkpoint_state_checks` | 27+ scoring checkpoints per task solve sparse-reward problems on 300-step trajectories. |
| [Gaia2](DEEP_DIVES/exa-meta-gaia2.md) | Meta SuperIntelligence Labs | `dynamic tool use` | `write_action_verifier` | Asynchronous clocks & independent background events expose real-world sim2real gaps. |
| [Vals AI Suite (Finance v2, Legal Research, Tax Agent, Vals Index v2.2)](DEEP_DIVES/exa-vals-suite.md) | Vals AI | `finance, legal, tax` | `gated_rubric_3vote_judge` | Gated partial credit (zero credit unless required checks pass) + private test sets = commercial B2B gold standard. |
| [ARC-AGI-3](DEEP_DIVES/exa-arc-agi-3.md) | ARC Prize Foundation | `frontier reasoning & agency` | `action_efficiency_score` | Removing explicit instructions forces true exploration, world-modeling, and adaptive efficiency. |
| [ClawBench](DEEP_DIVES/exa-clawbench.md) | ClawBench | `computer use & browser` | `http_interception_plus_judge` | HTTP interception lets you verify real write actions on live websites safely without executing actual purchases. |
| [PE Bench / DeepFinance / DealBench-100 / VouchBench](DEEP_DIVES/exa-pe-bench-compound.md) | Compound / Julius Research / Blobfish AI / Vouch Labs | `finance` | `hybrid_rubric_and_numeric` | Finance/PE is the hottest 2026 vertical for vertical-native agent benchmarks. |
| [SWE-Marathon / SWE-Milestone / Multi-step SWE](DEEP_DIVES/exa-swe-marathon-milestone.md) | Academic / Research Labs | `software engineering` | `cumulative_unit_tests` | Making an agent live with its own prior code across milestones tests real software architecture. |
