#!/usr/bin/env python3
"""
Builds the unified Benchmark & Eval Design Second Brain from:
  1. Existing repo KB: kb/entities/evals/_index.json (252 structured eval cards)
  2. Live Exa harvest: workspace/benchmark_second_brain/raw_exa/corpus_dedup.json (340 URLs)
  3. Curated 2025-2026 frontier benchmark design records extracted from our Exa sweeps.

Outputs:
  - MASTER_CATALOG.json  (unified structured database)
  - MASTER_CATALOG.csv   (spreadsheet-ready export)
  - INDEX.md             (navigation hub + stats + domain/grading matrices)
  - DEEP_DIVES/*.md      (detailed design anatomy cards for key 2026 benchmarks)
  - PATTERNS/*.md        (6 reusable design-pattern playbooks)
"""
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path("/Users/paulrice/Projects/rl_environments")
KB_INDEX = ROOT / "kb/entities/evals/_index.json"
SB_DIR = ROOT / "workspace/benchmark_second_brain"
EXA_CORPUS = SB_DIR / "raw_exa/corpus_dedup.json"

# Curated high-resolution design records from our live Dec 2026 Exa sweeps
EXA_CURATED = [
    {
        "id": "exa-deepswe",
        "name": "DeepSWE (v1.1)",
        "publisher": "Datacurve",
        "date": "2026-05-26",
        "domain": "software engineering",
        "topology": "Harbor container + separate pristine verifier (Pier)",
        "sourcing": "Original authored from scratch across 91 active OSS repos (5 langs: TS, Go, Py, JS, Rust); never merged upstream",
        "grading": "behavioral_unit_tests",
        "verifier_detail": "Hand-written behavioral f2p/p2p tests agnostic to internal symbols; 0.3% FP / 1.1% FN vs SWE-Bench Pro's 8.5% FP / 24.0% FN; [[verifier.collect]] extracts commits into pristine container",
        "metrics": "pass@1 (95% CI), pass@4, avg cost ($), output tokens, agent steps",
        "size": "113 tasks / 91 repos / mean 668 LOC & 7 files",
        "top_score": "74% pass@1 (GPT-6 Astra / Gemini 3.8 Flash / Opus 5)",
        "saturation": "mid",
        "url": "https://deepswe.datacurve.ai/",
        "design_lesson": "Short behavioral prompts (2.1k chars) + original never-merged tasks + behavioral verifiers cleanly separate frontier models."
    },
    {
        "id": "exa-sudo-l7",
        "name": "sudo L7",
        "publisher": "Surge AI",
        "date": "2026-11-30",
        "domain": "software engineering",
        "topology": "Private production codebases in isolated coding harness",
        "sourcing": "60 staff-engineer tasks built around real frontier model failures; deliberately underspecified requests & flawed premises",
        "grading": "agentic_rubric_judge",
        "verifier_detail": "Agentic grader reads transcript + inspects & runs code against 1,287 atomic criteria across 8 behavioral dimensions; all-pass on top 2 severity tiers (>50% non-functional: risk detection, premise questioning, truthful reporting)",
        "metrics": "pass@1 across 3 attempts",
        "size": "60 tasks / 1,287 atomic criteria",
        "top_score": "52.2% (Claude Fable 5.2)",
        "saturation": "unsaturated",
        "url": "https://arxiv.org/html/2611.30517v3",
        "design_lesson": "Tests staff-level engineering judgment (premise questioning, risk spotting, truthful reporting) rather than just green tests."
    },
    {
        "id": "exa-dayjob",
        "name": "DAYJOB (Healthcare, Finance, Law, Tax, Accounting)",
        "publisher": "Surge AI",
        "date": "2026-10-05",
        "domain": "professional knowledge work",
        "topology": "Containerized Harbor environment with workspace files",
        "sourcing": "130 core tasks (50 Healthcare, 80 Finance) + Law/Tax/Accounting; 13.6h-16.6h avg human time; includes contradicted premises in records",
        "grading": "agentic_rubric_judge",
        "verifier_detail": "Median 47.5-57.5 binary criteria per task applied by agentic judge to delivered files; strict all-pass gating",
        "metrics": "All-pass rate across attempts",
        "size": "130+ tasks / 47.5-57.5 criteria/task",
        "top_score": "24.7% Healthcare / 23.9% Finance (Opus 5.5); median 0.6%-2.5%",
        "saturation": "unsaturated",
        "url": "https://arxiv.org/html/2610.01306",
        "design_lesson": "Ultra-long-horizon (15h) tasks with 50+ binary criteria + premise traps crush frontier models."
    },
    {
        "id": "exa-halluminate-diligence",
        "name": "Westworld Finance Diligence Bench",
        "publisher": "Halluminate",
        "date": "2026-08-11",
        "domain": "finance",
        "topology": "Dynamic desktop (CU) + structured email/chat tools (TU) + data room",
        "sourcing": "Anonymized documents from real private equity acquisition transactions; complete deal diligence end-to-end",
        "grading": "hybrid_mixed_verifier",
        "verifier_detail": "Mixed pipeline of agentic rubric + discrete + binary checks, expert-weighted and independently QA-audited; verifies process (shown work) not just final number",
        "metrics": "Mean score (0-1), pass rate (>=0.50), Pareto cost vs score, tool usage (k=3)",
        "size": "88 problems / hundreds of steps per trajectory",
        "top_score": "Pareto frontier across native CLI vs Halluminate CU+TU harness",
        "saturation": "unsaturated",
        "url": "https://www.halluminate.ai/blog/due-diligence-bench",
        "design_lesson": "Real private deal data + combined desktop Computer Use & Tool Use + process verification."
    },
    {
        "id": "exa-halluminate-dealtrace",
        "name": "DealTrace Bench",
        "publisher": "Halluminate",
        "date": "2026-05-15",
        "domain": "finance",
        "topology": "5-stage sequential PE deal evaluation pipeline",
        "sourcing": "Real private-equity deals split into 5 stages: extract, reconcile, forecast, market, recommend",
        "grading": "staged_hybrid_verifier",
        "verifier_detail": "Stage-by-stage graded verification isolating exact error propagation (found forecasting is primary bottleneck)",
        "metrics": "Per-stage accuracy & end-to-end pass rate",
        "size": "Staged real PE deals",
        "top_score": "Forecasting stage dominates failures",
        "saturation": "unsaturated",
        "url": "https://www.halluminate.ai/blog/dealtrace",
        "design_lesson": "Stage-sliced evaluation pinpoints *where* in a long workflow frontier models break."
    },
    {
        "id": "exa-halluminate-custodes",
        "name": "Custodes (Benchmark QA)",
        "publisher": "Halluminate",
        "date": "2026-11-17",
        "domain": "benchmark qa & meta-eval",
        "topology": "Multi-model agentic QA pipeline over RL task packs",
        "sourcing": "1,616 planted bugs across 28 QA issue types & 5 buckets (spec, reward hacking, env/infra, verification, style) in 40 finance RL tasks",
        "grading": "bug_detection_recall",
        "verifier_detail": "Multi-model QA system catches 77% of planted bugs (vs <=73% single model); audited 536 public tasks from SpreadsheetBench 2, FINCH, GDPval, DAYJOB and found critical bugs in >=24% of tasks in 3 of 4 benchmarks",
        "metrics": "Bug detection recall across obvious/subtle/near-impossible tiers",
        "size": "1,616 planted bugs / 40 tasks",
        "top_score": "77% multi-model QA catch rate",
        "saturation": "unsaturated",
        "url": "https://www.halluminate.ai/blog/qa-benchmark",
        "design_lesson": "Always run an independent multi-model agentic QA audit before shipping any benchmark."
    },
    {
        "id": "exa-halluminate-webbench",
        "name": "WebBench & BrowserBench & Westworld v1",
        "publisher": "Halluminate",
        "date": "2025-11-23",
        "domain": "computer use & browser",
        "topology": "Live web (WebBench/BrowserBench) -> Task-centric web simulators (Westworld v1)",
        "sourcing": "WebBench: 2,454 tasks on 452 live sites (READ/CREATE/UPDATE/DELETE/FILE); BrowserBench: 292 sites; Westworld v1: 100 tasks across 5 simulated clones (Noodle Flights, Travelpedia, GoodBuy, Azora, Megamart)",
        "grading": "state_check",
        "verifier_detail": "Deterministic site-state evaluators (Westworld v1); Stealth Failure Rate (BrowserBench); sim-to-real transfer study showed mixed real+sim training wins",
        "metrics": "Task success rate, Stealth Failure Rate",
        "size": "2,454 live / 292 stealth / 100 sim tasks",
        "top_score": "81.4% (rtrvr) / 76.5% (OpenAI CUA) on WebBench",
        "saturation": "mid",
        "url": "https://www.halluminate.ai/blog/westworld",
        "design_lesson": "Task-centric simulation (build only high-value workflows, not full site clones) avoids live-web CAPTCHA/DOM noise."
    },
    {
        "id": "exa-mercor-apex-agents",
        "name": "APEX-Agents 1.0 / 1.1",
        "publisher": "Mercor",
        "date": "2026-09-08",
        "domain": "professional knowledge work",
        "topology": "Harbor 0.20.0 + Archipelago multi-app world (9 apps, 63 tools, ~161 files/world)",
        "sourcing": "Elite experts (10.8 yrs avg exp) role-play 5-10 day engagements in IB, Law, Consulting to build worlds, then write 1-2h tasks adversarially iterated against frontier models",
        "grading": "binary_rubric_llm_judge",
        "verifier_detail": "954 binary criteria (mean 3.98/task) over final deliverables + state-change logs; 98.5% judge-human agreement; v1.1 explicitly penalizes scattergunning (hedged multiple answers)",
        "metrics": "Pass@1 (all criteria), Mean Score (k=3)",
        "size": "v1.1: 240 tasks / 31 worlds / 4,983 files (v1.0: 480 tasks / 33 worlds)",
        "top_score": "84.2% pass@1 (Gemini 4 Carbon High)",
        "saturation": "mid",
        "url": "https://www.mercor.com/apex/methodology/",
        "design_lesson": "1 expert role-played world amortizes across 8-15 tasks; explicit anti-scattergunning rules are mandatory."
    },
    {
        "id": "exa-mercor-coworkerbench",
        "name": "CoworkerBench",
        "publisher": "Mercor",
        "date": "2026-11-28",
        "domain": "enterprise multi-agent",
        "topology": "Living simulated organization with multi-party coworker interactions",
        "sourcing": "Long-horizon workplace tasks requiring collaboration as a coworker in a dynamic organization",
        "grading": "rubric_and_state",
        "verifier_detail": "Evaluates collaborative execution, communication, and final organizational deliverables",
        "metrics": "Pass@1, Mean Score",
        "size": "Organizational coworker scenarios",
        "top_score": "See coworkerbench.mercor.com",
        "saturation": "unsaturated",
        "url": "https://coworkerbench.mercor.com/",
        "design_lesson": "Moves from solo-agent worlds (APEX-Agents) to living multi-coworker organizations."
    },
    {
        "id": "exa-mercor-apex-swe",
        "name": "APEX-SWE",
        "publisher": "Mercor + Cognition",
        "date": "2026-01-15",
        "domain": "software engineering",
        "topology": "Containerized repos + live observability/integration services",
        "sourcing": "200 expert-authored engineering tasks split across observability and live-service integration",
        "grading": "hybrid_rubric_and_tests",
        "verifier_detail": "Combines programmatic repo/functional tests against live services with expert-authored rubrics",
        "metrics": "Pass@1 (k=3)",
        "size": "200 tasks",
        "top_score": "Leaderboard on mercor.com/apex",
        "saturation": "mid",
        "url": "https://www.mercor.com/apex/methodology/",
        "design_lesson": "Tests production observability and cross-service integration beyond single-repo bug fixes."
    },
    {
        "id": "exa-scale-swe-pro-v2",
        "name": "SWE-Bench Pro V2",
        "publisher": "Scale AI + Reflection",
        "date": "2026-09-22",
        "domain": "software engineering",
        "topology": "Zero-network Docker container + pristine re-grade container",
        "sourcing": "642 public tasks (11 repos, 4 langs) + private held-out/commercial splits; 480/731 V1 tasks repaired/retired (404 eng-hrs) + blind human re-solve from text alone",
        "grading": "unit_tests",
        "verifier_detail": "Hardened protocol: web/network disabled (caught 32/642 trajectories calling code hosts), patch re-graded on pristine image (caught go.sum checksum forgery), two-sided Oracle/NOP gate",
        "metrics": "Resolve rate pass@1 (51-task Hard split)",
        "size": "642 public (51 Hard) + 1,134 private",
        "top_score": "99.2% public / 52.9%-98.0% Hard split",
        "saturation": "high_public_mid_hard",
        "url": "https://arxiv.org/html/2610.24206v1",
        "design_lesson": "Pristine-image regrading + zero-network + blind human re-solve are non-negotiable anti-gaming gates."
    },
    {
        "id": "exa-scale-coop-bench",
        "name": "Cooperation Bench",
        "publisher": "Scale AI",
        "date": "2026-12-01",
        "domain": "enterprise multi-agent",
        "topology": "Scale AgentEnv (Daytona sandboxes) — Star Property Management (21 staff, 41 contacts, 11 live tools)",
        "sourcing": "75 dynamic workplace tasks (25 open, 50 private) tagged on 4 axes: cooperation mode, obstacle mode, dynamism type, risk domain",
        "grading": "final_system_state",
        "verifier_detail": "At least one unrequested mid-task change alters the correct end state; judge scores ONLY final state of company systems; independent audit by Tokenless",
        "metrics": "pass^3 (must pass all 3 runs)",
        "size": "75 tasks (25 public / 50 private)",
        "top_score": "38.7% pass^3 (GPT-6.2 Astra), 36.0% (Fable 5.2); 9/22 models score 0%",
        "saturation": "unsaturated",
        "url": "https://labs.scale.com/blog/cooperation-bench",
        "design_lesson": "Unrequested mid-task changes + pass^3 reliability metric exposes brittle agents immediately."
    },
    {
        "id": "exa-scale-rsi-bench",
        "name": "RSI Bench",
        "publisher": "Scale AI",
        "date": "2026-08-01",
        "domain": "ai r&d / self-improvement",
        "topology": "Harbor containers with fixed GPU/time budgets (e.g., 12 GPU-hrs)",
        "sourcing": "45 real LLM R&D tasks across pre-training, post-training, alignment, infra, data curation, agent swarms; working baseline + validation script",
        "grading": "continuous_gap_closure",
        "verifier_detail": "Hidden test replays agent's plan/method and scores % of gap closed between baseline and theoretical best (penalizes skill regression)",
        "metrics": "Mean % gap closed across 3 attempts",
        "size": "45 tasks",
        "top_score": "29.7% (GPT-6.2 Astra), 27.4% (Fable 5.2)",
        "saturation": "unsaturated",
        "url": "https://labs.scale.com/leaderboard/rsi-bench",
        "design_lesson": "Continuous gap-closure scoring works cleanly for open-ended optimization where the optimal ceiling is unknown."
    },
    {
        "id": "exa-scale-rli",
        "name": "Remote Labor Index (RLI)",
        "publisher": "Scale AI + CAIS",
        "date": "2025-11-01",
        "domain": "professional knowledge work",
        "topology": "End-to-end project workspace (brief + input files -> deliverable)",
        "sourcing": "240 self-contained projects sourced bottom-up from 358 verified Upwork freelancers across 23 domains (filtered from 550), with real human time & payout cost",
        "grading": "expert_deliverable_comparison",
        "verifier_detail": "Direct comparison of AI agent deliverable against professionally accepted human freelance work",
        "metrics": "Automation rate / economically grounded project completion",
        "size": "240 projects / 23 domains",
        "top_score": "41.25% (Claude Fable 5.2)",
        "saturation": "unsaturated",
        "url": "https://labs.scale.com/leaderboard/rli",
        "design_lesson": "Bottom-up sourcing from real paid market transactions anchors evals in genuine economic value."
    },
    {
        "id": "exa-scale-mcp-atlas",
        "name": "MCP-Atlas",
        "publisher": "Scale AI + NUS",
        "date": "2026-02-01",
        "domain": "tool use & mcp",
        "topology": "36 real production MCP servers exposing 220+ tools",
        "sourcing": "1,000 expert-written NL tasks omitting server/tool/param names to test discovery among distractors & cross-server chaining",
        "grading": "claim_level_rubric",
        "verifier_detail": "Answer-centric atomic factual claims grounded in tool outputs (allows valid alternative trajectories) + 11-category diagnostic error taxonomy",
        "metrics": "Pass rate across 1,000 tasks",
        "size": "1,000 tasks / 36 servers / 220 tools",
        "top_score": "90.7% (Gemini 4 Argon)",
        "saturation": "high",
        "url": "https://arxiv.org/pdf/2602.00933",
        "design_lesson": "Answer-centric claim-level rubrics avoid penalizing valid alternative tool-call trajectories."
    },
    {
        "id": "exa-terminal-bench",
        "name": "Terminal-Bench 2.0 / 2.1 / 4.1.0",
        "publisher": "Stanford / Laude Institute / Harbor",
        "date": "2026-03-20",
        "domain": "terminal & systems",
        "topology": "Harbor container per task (1-16 CPUs, up to 32GB RAM, GPU tasks in v4.1.0, 8h timeout)",
        "sourcing": "Expert-authored CLI tasks across 16+ languages (C/C++/COBOL/CUDA/Lean/Rust/Python) with oracle solutions; continuous re-auditing (26-28/89 repaired in 6mo)",
        "grading": "container_state_tests",
        "verifier_detail": "Deterministic tests on final container state; 5x oracle pass CI gate on Modal; separate verifier container in Harbor 0.25+",
        "metrics": "Resolution rate (95% CI)",
        "size": "89 tasks (v2.0/2.1), 66 harder tasks (v4.1.0)",
        "top_score": "84.7%-87.6% (v2.0)",
        "saturation": "mid",
        "url": "https://github.com/harbor-framework/terminal-bench",
        "design_lesson": "Harbor format is now the industry standard; budget ~30% task repair every 6 months."
    },
    {
        "id": "exa-idler-shelflife-corplaw",
        "name": "ShelfLife, ShelfLife E-Sim & CorpLaw",
        "publisher": "Idler",
        "date": "2026-08-19",
        "domain": "enterprise operations & legal",
        "topology": "Digital twin of live multi-brand e-commerce company / stateful retail simulator / anonymized law firm workspace",
        "sourcing": "Built directly from real production company operating data (e-commerce operations & real law firm matters)",
        "grading": "state_and_rubric",
        "verifier_detail": "Evaluates agents on authentic multi-system production workflows derived from real company archives",
        "metrics": "Task completion & operational state accuracy",
        "size": "Production digital twin suites",
        "top_score": "Commercial / frontier lab evals",
        "saturation": "unsaturated",
        "url": "https://idler.ai/",
        "design_lesson": "Direct proof that real anonymized company operating archives are a fundable ($9M Paradigm seed) frontier eval moat."
    },
    {
        "id": "exa-proximal-frontierswe",
        "name": "FrontierSWE & CyberGym-Verified",
        "publisher": "Proximal",
        "date": "2026-09-15",
        "domain": "software engineering & security",
        "topology": "Long-horizon containerized coding & security RL environments",
        "sourcing": "Long-horizon software engineering tasks + systematic verifier audits of public security benchmarks",
        "grading": "audited_programmatic_verifiers",
        "verifier_detail": "Treats verifier correctness and anti-hacking audits as primary research artifacts",
        "metrics": "Pass@1 on audited verifiers",
        "size": "Long-horizon coding & verified security suites",
        "top_score": "Commercial frontier benchmark",
        "saturation": "unsaturated",
        "url": "https://www.proximal.ai/",
        "design_lesson": "Auditing and repairing broken verifiers in existing benchmarks is itself a high-signal differentiator."
    },
    {
        "id": "exa-toloka-arena",
        "name": "Toloka Arena (Enterprise Tool Use)",
        "publisher": "Toloka",
        "date": "2026-04-16",
        "domain": "enterprise tool use",
        "topology": "Private simulated enterprise workflows with live DBs, API tools & strict business rules across 9 domains",
        "sourcing": "Modeled on tau-bench; strictly private test split (zero public leakage)",
        "grading": "db_state_and_policy",
        "verifier_detail": "Live DB state + policy adherence across 5 independent trials per task",
        "metrics": "pass^5 (all 5 trials must succeed), cost, tokens",
        "size": "9 enterprise domains (private)",
        "top_score": "33% pass^5 (Claude Opus 4.6)",
        "saturation": "unsaturated",
        "url": "https://toloka.ai/arena",
        "design_lesson": "pass^5 + strictly private test splits create a massive reliability spread even for frontier models."
    },
    {
        "id": "exa-osworld-2",
        "name": "OSWorld 2.0",
        "publisher": "XLANG Lab / HKU + Snorkel + Qwen",
        "date": "2026-08-01",
        "domain": "computer use & os",
        "topology": "Full OS desktop VM + 31 self-hosted websites",
        "sourcing": "108 long-horizon real-world workflows; 69.6% take humans >1h (median 1.6h, avg 318 tool calls for Opus 4.7)",
        "grading": "checkpoint_state_checks",
        "verifier_detail": "Execution-based state verification with mean 27.25 scoring checkpoints per task",
        "metrics": "Full completion + checkpoint progress score",
        "size": "108 tasks / 31 self-hosted sites / 27.25 checkpoints/task",
        "top_score": "Unsaturated long-horizon CU benchmark",
        "saturation": "unsaturated",
        "url": "https://osworld-v2.xlang.ai/",
        "design_lesson": "27+ scoring checkpoints per task solve sparse-reward problems on 300-step trajectories."
    },
    {
        "id": "exa-meta-gaia2",
        "name": "Gaia2",
        "publisher": "Meta SuperIntelligence Labs",
        "date": "2026-02-12",
        "domain": "dynamic tool use",
        "topology": "Asynchronous consumer-app environment (Agents Research Environments)",
        "sourcing": "Scenarios where environment evolves independently of agent (time constraints, noisy events, ambiguity, multi-agent collab)",
        "grading": "write_action_verifier",
        "verifier_detail": "Fine-grained action-level write-action verifier, directly usable for RLVR",
        "metrics": "pass@1 across capability slices (incl. time-sensitive)",
        "size": "Asynchronous multi-scenario suite",
        "top_score": "42% pass@1 (GPT-5 high); fails on time-sensitive tasks",
        "saturation": "unsaturated",
        "url": "https://arxiv.org/html/2602.11964",
        "design_lesson": "Asynchronous clocks & independent background events expose real-world sim2real gaps."
    },
    {
        "id": "exa-vals-suite",
        "name": "Vals AI Suite (Finance v2, Legal Research, Tax Agent, Vals Index v2.2)",
        "publisher": "Vals AI",
        "date": "2026-10-01",
        "domain": "finance, legal, tax",
        "topology": "Tool-equipped research harness (SEC EDGAR, case-law, web search) + private held-out test sets",
        "sourcing": "Finance v2 (927 Qs), Legal Research (208 private Qs across 8 law areas), Tax Agent (391 US corporate tax Qs); GDP-weighted Vals Index",
        "grading": "gated_rubric_3vote_judge",
        "verifier_detail": "Expert-written rubrics; partial credit ONLY after required gating checks pass; 3-vote LLM judge; tracks cost/tokens/duration per test",
        "metrics": "All-pass, gated weighted score, cost/test, duration/test",
        "size": "45+ benchmarks (1,500+ private finance/legal/tax Qs)",
        "top_score": "Vals Index 70.1% (Fable 5.2); Legal 56.3% / Tax 54.9% (Gemini 4 Neon)",
        "saturation": "unsaturated",
        "url": "https://www.vals.ai/benchmarks",
        "design_lesson": "Gated partial credit (zero credit unless required checks pass) + private test sets = commercial B2B gold standard."
    },
    {
        "id": "exa-arc-agi-3",
        "name": "ARC-AGI-3",
        "publisher": "ARC Prize Foundation",
        "date": "2026-04-22",
        "domain": "frontier reasoning & agency",
        "topology": "Interactive turn-based abstract environments with zero explicit instructions",
        "sourcing": "Novel Core-Knowledge environments calibrated via human test-takers (humans solve 100%)",
        "grading": "action_efficiency_score",
        "verifier_detail": "Deterministic goal completion normalized by human action-efficiency baseline",
        "metrics": "Action-efficiency score vs human baseline",
        "size": "Interactive abstract environment suite",
        "top_score": "<1% (Mar 2026 frontier AI) vs 100% humans",
        "saturation": "unsaturated",
        "url": "https://arcprize.org/media/ARC_AGI_3_Technical_Report.pdf",
        "design_lesson": "Removing explicit instructions forces true exploration, world-modeling, and adaptive efficiency."
    },
    {
        "id": "exa-clawbench",
        "name": "ClawBench",
        "publisher": "ClawBench",
        "date": "2026-06-01",
        "domain": "computer use & browser",
        "topology": "63 live web platforms with HTTP request interception proxy",
        "sourcing": "130 real online tasks (booking flights, ordering food, job apps) on live websites",
        "grading": "http_interception_plus_judge",
        "verifier_detail": "Two-stage scoring: intercepts final HTTP submission payload before real-world side effect -> LLM judge checks correctness",
        "metrics": "Reward, Intercepted rate, Strict reward, Cost/task",
        "size": "130 tasks / 63 live platforms",
        "top_score": "V2 Hermes leaderboard",
        "saturation": "unsaturated",
        "url": "https://claw-bench.com/leaderboard",
        "design_lesson": "HTTP interception lets you verify real write actions on live websites safely without executing actual purchases."
    },
    {
        "id": "exa-pe-bench-compound",
        "name": "PE Bench / DeepFinance / DealBench-100 / VouchBench",
        "publisher": "Compound / Julius Research / Blobfish AI / Vouch Labs",
        "date": "2026-09-01",
        "domain": "finance",
        "topology": "PE & IB deal-work agentic environments",
        "sourcing": "Real private equity & investment banking deal workflows (LBOs, diligence, memos, models)",
        "grading": "hybrid_rubric_and_numeric",
        "verifier_detail": "Numeric model checks + deal-professional rubrics",
        "metrics": "Deal accuracy & pass@1",
        "size": "100+ PE/IB tasks per suite",
        "top_score": "Active 2026 leaderboards",
        "saturation": "unsaturated",
        "url": "https://getcompound.ai/pe-bench",
        "design_lesson": "Finance/PE is the hottest 2026 vertical for vertical-native agent benchmarks."
    },
    {
        "id": "exa-swe-marathon-milestone",
        "name": "SWE-Marathon / SWE-Milestone / Multi-step SWE",
        "publisher": "Academic / Research Labs",
        "date": "2026-09-01",
        "domain": "software engineering",
        "topology": "Sequential multi-milestone repository evolution",
        "sourcing": "Agents must keep building on their OWN code across sequential milestones over long horizons",
        "grading": "cumulative_unit_tests",
        "verifier_detail": "Tests cumulative maintainability & compounding technical debt across sequential feature milestones",
        "metrics": "Milestone survival rate & cumulative pass rate",
        "size": "Multi-milestone repo trajectories",
        "top_score": "Exposes compounding debt failure",
        "saturation": "unsaturated",
        "url": "https://www.swe-marathon.org/",
        "design_lesson": "Making an agent live with its own prior code across milestones tests real software architecture."
    },
]

def main():
    SB_DIR.mkdir(parents=True, exist_ok=True)
    (SB_DIR / "DEEP_DIVES").mkdir(exist_ok=True)
    (SB_DIR / "PATTERNS").mkdir(exist_ok=True)

    kb_data = json.loads(KB_INDEX.read_text()) if KB_INDEX.exists() else []
    exa_corpus = json.loads(EXA_CORPUS.read_text()) if EXA_CORPUS.exists() else []

    # Unify KB + Exa Curated into MASTER_CATALOG
    unified = []
    seen_names = set()

    for rec in EXA_CURATED:
        unified.append({
            "id": rec["id"],
            "name": rec["name"],
            "publisher": rec["publisher"],
            "date": rec["date"],
            "domain": rec["domain"],
            "grading": rec["grading"],
            "saturation": rec["saturation"],
            "topology": rec["topology"],
            "sourcing": rec["sourcing"],
            "verifier_detail": rec["verifier_detail"],
            "metrics": rec["metrics"],
            "size": rec["size"],
            "top_score": rec["top_score"],
            "design_lesson": rec["design_lesson"],
            "source_type": "exa_deep_dive_2026",
            "url": rec["url"],
            "kb_card": "",
        })
        seen_names.add(re.sub(r"[^a-z0-9]", "", rec["name"].lower()))

    for k in kb_data:
        norm = re.sub(r"[^a-z0-9]", "", k.get("name", "").lower())
        if norm in seen_names:
            continue
        seen_names.add(norm)
        unified.append({
            "id": k.get("id", ""),
            "name": k.get("name", ""),
            "publisher": k.get("publisher", ""),
            "date": k.get("date", ""),
            "domain": k.get("domain", ""),
            "grading": k.get("grading", ""),
            "saturation": k.get("saturation", ""),
            "topology": ", ".join(k.get("product_forms") or []),
            "sourcing": k.get("min_data", ""),
            "verifier_detail": k.get("ground_truth_from", ""),
            "metrics": "",
            "size": "",
            "top_score": k.get("top", ""),
            "design_lesson": k.get("build_idea", ""),
            "source_type": "kb_card",
            "url": "",
            "kb_card": f"kb/entities/evals/{k.get('id','')}.md",
        })

    # Write MASTER_CATALOG.json
    (SB_DIR / "MASTER_CATALOG.json").write_text(json.dumps(unified, indent=2))

    # Write MASTER_CATALOG.csv
    fields = [
        "id", "name", "publisher", "date", "domain", "grading", "saturation",
        "topology", "sourcing", "verifier_detail", "metrics", "size",
        "top_score", "design_lesson", "source_type", "url", "kb_card"
    ]
    with (SB_DIR / "MASTER_CATALOG.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for row in unified:
            w.writerow(row)

    # Write per-benchmark DEEP_DIVES cards for every Exa curated benchmark
    for rec in EXA_CURATED:
        md = f"""# {rec['name']}

- **Publisher:** {rec['publisher']}
- **Date:** {rec['date']}
- **Domain:** `{rec['domain']}`
- **Grading Architecture:** `{rec['grading']}`
- **Saturation:** `{rec['saturation']}`
- **Scale / Scope:** {rec['size']}
- **Top Reported Score:** {rec['top_score']}
- **Primary Source:** {rec['url']}

## Environment & Topology
{rec['topology']}

## Task Sourcing & Construction
{rec['sourcing']}

## Verifier & Grading Design
{rec['verifier_detail']}

## Reported Metrics
{rec['metrics']}

## Key Design Lesson for Our Own Benchmarks
> {rec['design_lesson']}
"""
        (SB_DIR / "DEEP_DIVES" / f"{rec['id']}.md").write_text(md)

    # Stats for INDEX.md
    dom_counts = Counter(r["domain"] for r in unified)
    grade_counts = Counter(r["grading"] for r in unified)
    sat_counts = Counter(r["saturation"] for r in unified)

    dom_rows = "\n".join(f"| `{d}` | {c} |" for d, c in dom_counts.most_common(20))
    grade_rows = "\n".join(f"| `{g}` | {c} |" for g, c in grade_counts.most_common(15))
    deep_links = "\n".join(
        f"| [{r['name']}](DEEP_DIVES/{r['id']}.md) | {r['publisher']} | `{r['domain']}` | `{r['grading']}` | {r['design_lesson']} |"
        for r in EXA_CURATED
    )

    index_md = f"""# Benchmark & Eval Design Second Brain

> **Unified Knowledge Graph:** **{len(unified)} structured benchmarks** ({len(EXA_CURATED)} deep-dived 2026 frontier benchmarks + {len(unified)-len(EXA_CURATED)} KB eval cards from `kb/entities/evals/`) + **{len(exa_corpus)} raw deduplicated Exa sources** harvested via `/search`, `/contents`, and `/findSimilar` (Dec 2026).

---

## Quick Navigation

- **Unified Database:** [MASTER_CATALOG.json](MASTER_CATALOG.json) | [MASTER_CATALOG.csv](MASTER_CATALOG.csv)
- **Raw Exa Corpus (340 URLs):** [raw_exa/corpus_dedup.json](raw_exa/corpus_dedup.json)
- **Query CLI:** `python3 workspace/benchmark_second_brain/scripts/query_brain.py --help`
- **Refresh / Expand via Exa:** `EXA_API_KEY=... python3 workspace/benchmark_second_brain/scripts/exa_crawler.py workspace/benchmark_second_brain/raw_exa`

## Design-Pattern Playbooks (`PATTERNS/`)
1. [01 — Task Sourcing Patterns](PATTERNS/01_task_sourcing_patterns.md)
2. [02 — Environment Topologies](PATTERNS/02_environment_topologies.md)
3. [03 — Verifier & Rubric Architectures](PATTERNS/03_verifier_and_rubric_architectures.md)
4. [04 — Anti-Gaming, QA & Maintenance Gates](PATTERNS/04_anti_gaming_and_qa_gates.md)
5. [05 — Metrics, Reliability & Economic Grounding](PATTERNS/05_metrics_and_leaderboards.md)
6. [06 — 2026 Vendor, Startup & Directory Map](PATTERNS/06_vendor_and_ecosystem_map.md)

---

## Coverage Breakdown ({len(unified)} Benchmarks)

### By Domain (Top 20)
| Domain | Count |
|---|---|
{dom_rows}

### By Grading Architecture (Top 15)
| Grading Type | Count |
|---|---|
{grade_rows}

---

## 2026 Frontier Deep-Dive Cards (`DEEP_DIVES/`)

| Benchmark | Publisher | Domain | Grading | Key Design Takeaway |
|---|---|---|---|---|
{deep_links}
"""
    (SB_DIR / "INDEX.md").write_text(index_md)
    print(f"Built Second Brain: {len(unified)} unified benchmarks, {len(EXA_CURATED)} deep-dive cards, {len(exa_corpus)} raw Exa URLs.")

if __name__ == "__main__":
    main()
