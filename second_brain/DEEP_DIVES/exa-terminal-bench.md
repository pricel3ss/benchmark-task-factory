# Terminal-Bench 2.0 / 2.1 / 4.1.0

- **Publisher:** Stanford / Laude Institute / Harbor
- **Date:** 2026-03-20
- **Domain:** `terminal & systems`
- **Grading Architecture:** `container_state_tests`
- **Saturation:** `mid`
- **Scale / Scope:** 89 tasks (v2.0/2.1), 66 harder tasks (v4.1.0)
- **Top Reported Score:** 84.7%-87.6% (v2.0)
- **Primary Source:** https://github.com/harbor-framework/terminal-bench

## Environment & Topology
Harbor container per task (1-16 CPUs, up to 32GB RAM, GPU tasks in v4.1.0, 8h timeout)

## Task Sourcing & Construction
Expert-authored CLI tasks across 16+ languages (C/C++/COBOL/CUDA/Lean/Rust/Python) with oracle solutions; continuous re-auditing (26-28/89 repaired in 6mo)

## Verifier & Grading Design
Deterministic tests on final container state; 5x oracle pass CI gate on Modal; separate verifier container in Harbor 0.25+

## Reported Metrics
Resolution rate (95% CI)

## Key Design Lesson for Our Own Benchmarks
> Harbor format is now the industry standard; budget ~30% task repair every 6 months.
