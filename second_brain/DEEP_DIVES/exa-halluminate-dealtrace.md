# DealTrace Bench

- **Publisher:** Halluminate
- **Date:** 2026-05-15
- **Domain:** `finance`
- **Grading Architecture:** `staged_hybrid_verifier`
- **Saturation:** `unsaturated`
- **Scale / Scope:** Staged real PE deals
- **Top Reported Score:** Forecasting stage dominates failures
- **Primary Source:** https://www.halluminate.ai/blog/dealtrace

## Environment & Topology
5-stage sequential PE deal evaluation pipeline

## Task Sourcing & Construction
Real private-equity deals split into 5 stages: extract, reconcile, forecast, market, recommend

## Verifier & Grading Design
Stage-by-stage graded verification isolating exact error propagation (found forecasting is primary bottleneck)

## Reported Metrics
Per-stage accuracy & end-to-end pass rate

## Key Design Lesson for Our Own Benchmarks
> Stage-sliced evaluation pinpoints *where* in a long workflow frontier models break.
