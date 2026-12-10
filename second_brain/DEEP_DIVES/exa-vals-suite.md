# Vals AI Suite (Finance v2, Legal Research, Tax Agent, Vals Index v2.2)

- **Publisher:** Vals AI
- **Date:** 2026-10-01
- **Domain:** `finance, legal, tax`
- **Grading Architecture:** `gated_rubric_3vote_judge`
- **Saturation:** `unsaturated`
- **Scale / Scope:** 45+ benchmarks (1,500+ private finance/legal/tax Qs)
- **Top Reported Score:** Vals Index 70.1% (Fable 5.2); Legal 56.3% / Tax 54.9% (Gemini 4 Neon)
- **Primary Source:** https://www.vals.ai/benchmarks

## Environment & Topology
Tool-equipped research harness (SEC EDGAR, case-law, web search) + private held-out test sets

## Task Sourcing & Construction
Finance v2 (927 Qs), Legal Research (208 private Qs across 8 law areas), Tax Agent (391 US corporate tax Qs); GDP-weighted Vals Index

## Verifier & Grading Design
Expert-written rubrics; partial credit ONLY after required gating checks pass; 3-vote LLM judge; tracks cost/tokens/duration per test

## Reported Metrics
All-pass, gated weighted score, cost/test, duration/test

## Key Design Lesson for Our Own Benchmarks
> Gated partial credit (zero credit unless required checks pass) + private test sets = commercial B2B gold standard.
