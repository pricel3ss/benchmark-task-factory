# Westworld Finance Diligence Bench

- **Publisher:** Halluminate
- **Date:** 2026-08-11
- **Domain:** `finance`
- **Grading Architecture:** `hybrid_mixed_verifier`
- **Saturation:** `unsaturated`
- **Scale / Scope:** 88 problems / hundreds of steps per trajectory
- **Top Reported Score:** Pareto frontier across native CLI vs Halluminate CU+TU harness
- **Primary Source:** https://www.halluminate.ai/blog/due-diligence-bench

## Environment & Topology
Dynamic desktop (CU) + structured email/chat tools (TU) + data room

## Task Sourcing & Construction
Anonymized documents from real private equity acquisition transactions; complete deal diligence end-to-end

## Verifier & Grading Design
Mixed pipeline of agentic rubric + discrete + binary checks, expert-weighted and independently QA-audited; verifies process (shown work) not just final number

## Reported Metrics
Mean score (0-1), pass rate (>=0.50), Pareto cost vs score, tool usage (k=3)

## Key Design Lesson for Our Own Benchmarks
> Real private deal data + combined desktop Computer Use & Tool Use + process verification.
