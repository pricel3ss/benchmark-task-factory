# DeepSWE (v1.1)

- **Publisher:** Datacurve
- **Date:** 2026-05-26
- **Domain:** `software engineering`
- **Grading Architecture:** `behavioral_unit_tests`
- **Saturation:** `mid`
- **Scale / Scope:** 113 tasks / 91 repos / mean 668 LOC & 7 files
- **Top Reported Score:** 74% pass@1 (GPT-6 Astra / Gemini 3.8 Flash / Opus 5)
- **Primary Source:** https://deepswe.datacurve.ai/

## Environment & Topology
Harbor container + separate pristine verifier (Pier)

## Task Sourcing & Construction
Original authored from scratch across 91 active OSS repos (5 langs: TS, Go, Py, JS, Rust); never merged upstream

## Verifier & Grading Design
Hand-written behavioral f2p/p2p tests agnostic to internal symbols; 0.3% FP / 1.1% FN vs SWE-Bench Pro's 8.5% FP / 24.0% FN; [[verifier.collect]] extracts commits into pristine container

## Reported Metrics
pass@1 (95% CI), pass@4, avg cost ($), output tokens, agent steps

## Key Design Lesson for Our Own Benchmarks
> Short behavioral prompts (2.1k chars) + original never-merged tasks + behavioral verifiers cleanly separate frontier models.
