# Custodes (Benchmark QA)

- **Publisher:** Halluminate
- **Date:** 2026-11-17
- **Domain:** `benchmark qa & meta-eval`
- **Grading Architecture:** `bug_detection_recall`
- **Saturation:** `unsaturated`
- **Scale / Scope:** 1,616 planted bugs / 40 tasks
- **Top Reported Score:** 77% multi-model QA catch rate
- **Primary Source:** https://www.halluminate.ai/blog/qa-benchmark

## Environment & Topology
Multi-model agentic QA pipeline over RL task packs

## Task Sourcing & Construction
1,616 planted bugs across 28 QA issue types & 5 buckets (spec, reward hacking, env/infra, verification, style) in 40 finance RL tasks

## Verifier & Grading Design
Multi-model QA system catches 77% of planted bugs (vs <=73% single model); audited 536 public tasks from SpreadsheetBench 2, FINCH, GDPval, DAYJOB and found critical bugs in >=24% of tasks in 3 of 4 benchmarks

## Reported Metrics
Bug detection recall across obvious/subtle/near-impossible tiers

## Key Design Lesson for Our Own Benchmarks
> Always run an independent multi-model agentic QA audit before shipping any benchmark.
