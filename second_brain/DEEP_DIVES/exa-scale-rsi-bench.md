# RSI Bench

- **Publisher:** Scale AI
- **Date:** 2026-08-01
- **Domain:** `ai r&d / self-improvement`
- **Grading Architecture:** `continuous_gap_closure`
- **Saturation:** `unsaturated`
- **Scale / Scope:** 45 tasks
- **Top Reported Score:** 29.7% (GPT-6.2 Astra), 27.4% (Fable 5.2)
- **Primary Source:** https://labs.scale.com/leaderboard/rsi-bench

## Environment & Topology
Harbor containers with fixed GPU/time budgets (e.g., 12 GPU-hrs)

## Task Sourcing & Construction
45 real LLM R&D tasks across pre-training, post-training, alignment, infra, data curation, agent swarms; working baseline + validation script

## Verifier & Grading Design
Hidden test replays agent's plan/method and scores % of gap closed between baseline and theoretical best (penalizes skill regression)

## Reported Metrics
Mean % gap closed across 3 attempts

## Key Design Lesson for Our Own Benchmarks
> Continuous gap-closure scoring works cleanly for open-ended optimization where the optimal ceiling is unknown.
