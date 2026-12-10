# Cooperation Bench

- **Publisher:** Scale AI
- **Date:** 2026-12-01
- **Domain:** `enterprise multi-agent`
- **Grading Architecture:** `final_system_state`
- **Saturation:** `unsaturated`
- **Scale / Scope:** 75 tasks (25 public / 50 private)
- **Top Reported Score:** 38.7% pass^3 (GPT-6.2 Astra), 36.0% (Fable 5.2); 9/22 models score 0%
- **Primary Source:** https://labs.scale.com/blog/cooperation-bench

## Environment & Topology
Scale AgentEnv (Daytona sandboxes) — Star Property Management (21 staff, 41 contacts, 11 live tools)

## Task Sourcing & Construction
75 dynamic workplace tasks (25 open, 50 private) tagged on 4 axes: cooperation mode, obstacle mode, dynamism type, risk domain

## Verifier & Grading Design
At least one unrequested mid-task change alters the correct end state; judge scores ONLY final state of company systems; independent audit by Tokenless

## Reported Metrics
pass^3 (must pass all 3 runs)

## Key Design Lesson for Our Own Benchmarks
> Unrequested mid-task changes + pass^3 reliability metric exposes brittle agents immediately.
