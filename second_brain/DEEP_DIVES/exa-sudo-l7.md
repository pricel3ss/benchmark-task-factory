# sudo L7

- **Publisher:** Surge AI
- **Date:** 2026-11-30
- **Domain:** `software engineering`
- **Grading Architecture:** `agentic_rubric_judge`
- **Saturation:** `unsaturated`
- **Scale / Scope:** 60 tasks / 1,287 atomic criteria
- **Top Reported Score:** 52.2% (Claude Fable 5.2)
- **Primary Source:** https://arxiv.org/html/2611.30517v3

## Environment & Topology
Private production codebases in isolated coding harness

## Task Sourcing & Construction
60 staff-engineer tasks built around real frontier model failures; deliberately underspecified requests & flawed premises

## Verifier & Grading Design
Agentic grader reads transcript + inspects & runs code against 1,287 atomic criteria across 8 behavioral dimensions; all-pass on top 2 severity tiers (>50% non-functional: risk detection, premise questioning, truthful reporting)

## Reported Metrics
pass@1 across 3 attempts

## Key Design Lesson for Our Own Benchmarks
> Tests staff-level engineering judgment (premise questioning, risk spotting, truthful reporting) rather than just green tests.
