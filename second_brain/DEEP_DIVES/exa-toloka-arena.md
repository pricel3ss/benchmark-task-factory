# Toloka Arena (Enterprise Tool Use)

- **Publisher:** Toloka
- **Date:** 2026-04-16
- **Domain:** `enterprise tool use`
- **Grading Architecture:** `db_state_and_policy`
- **Saturation:** `unsaturated`
- **Scale / Scope:** 9 enterprise domains (private)
- **Top Reported Score:** 33% pass^5 (Claude Opus 4.6)
- **Primary Source:** https://toloka.ai/arena

## Environment & Topology
Private simulated enterprise workflows with live DBs, API tools & strict business rules across 9 domains

## Task Sourcing & Construction
Modeled on tau-bench; strictly private test split (zero public leakage)

## Verifier & Grading Design
Live DB state + policy adherence across 5 independent trials per task

## Reported Metrics
pass^5 (all 5 trials must succeed), cost, tokens

## Key Design Lesson for Our Own Benchmarks
> pass^5 + strictly private test splits create a massive reliability spread even for frontier models.
