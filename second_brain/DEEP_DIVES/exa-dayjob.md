# DAYJOB (Healthcare, Finance, Law, Tax, Accounting)

- **Publisher:** Surge AI
- **Date:** 2026-10-05
- **Domain:** `professional knowledge work`
- **Grading Architecture:** `agentic_rubric_judge`
- **Saturation:** `unsaturated`
- **Scale / Scope:** 130+ tasks / 47.5-57.5 criteria/task
- **Top Reported Score:** 24.7% Healthcare / 23.9% Finance (Opus 5.5); median 0.6%-2.5%
- **Primary Source:** https://arxiv.org/html/2610.01306

## Environment & Topology
Containerized Harbor environment with workspace files

## Task Sourcing & Construction
130 core tasks (50 Healthcare, 80 Finance) + Law/Tax/Accounting; 13.6h-16.6h avg human time; includes contradicted premises in records

## Verifier & Grading Design
Median 47.5-57.5 binary criteria per task applied by agentic judge to delivered files; strict all-pass gating

## Reported Metrics
All-pass rate across attempts

## Key Design Lesson for Our Own Benchmarks
> Ultra-long-horizon (15h) tasks with 50+ binary criteria + premise traps crush frontier models.
