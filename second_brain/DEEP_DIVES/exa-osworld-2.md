# OSWorld 2.0

- **Publisher:** XLANG Lab / HKU + Snorkel + Qwen
- **Date:** 2026-08-01
- **Domain:** `computer use & os`
- **Grading Architecture:** `checkpoint_state_checks`
- **Saturation:** `unsaturated`
- **Scale / Scope:** 108 tasks / 31 self-hosted sites / 27.25 checkpoints/task
- **Top Reported Score:** Unsaturated long-horizon CU benchmark
- **Primary Source:** https://osworld-v2.xlang.ai/

## Environment & Topology
Full OS desktop VM + 31 self-hosted websites

## Task Sourcing & Construction
108 long-horizon real-world workflows; 69.6% take humans >1h (median 1.6h, avg 318 tool calls for Opus 4.7)

## Verifier & Grading Design
Execution-based state verification with mean 27.25 scoring checkpoints per task

## Reported Metrics
Full completion + checkpoint progress score

## Key Design Lesson for Our Own Benchmarks
> 27+ scoring checkpoints per task solve sparse-reward problems on 300-step trajectories.
