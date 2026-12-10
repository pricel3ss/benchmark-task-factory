# APEX-Agents 1.0 / 1.1

- **Publisher:** Mercor
- **Date:** 2026-09-08
- **Domain:** `professional knowledge work`
- **Grading Architecture:** `binary_rubric_llm_judge`
- **Saturation:** `mid`
- **Scale / Scope:** v1.1: 240 tasks / 31 worlds / 4,983 files (v1.0: 480 tasks / 33 worlds)
- **Top Reported Score:** 84.2% pass@1 (Gemini 4 Carbon High)
- **Primary Source:** https://www.mercor.com/apex/methodology/

## Environment & Topology
Harbor 0.20.0 + Archipelago multi-app world (9 apps, 63 tools, ~161 files/world)

## Task Sourcing & Construction
Elite experts (10.8 yrs avg exp) role-play 5-10 day engagements in IB, Law, Consulting to build worlds, then write 1-2h tasks adversarially iterated against frontier models

## Verifier & Grading Design
954 binary criteria (mean 3.98/task) over final deliverables + state-change logs; 98.5% judge-human agreement; v1.1 explicitly penalizes scattergunning (hedged multiple answers)

## Reported Metrics
Pass@1 (all criteria), Mean Score (k=3)

## Key Design Lesson for Our Own Benchmarks
> 1 expert role-played world amortizes across 8-15 tasks; explicit anti-scattergunning rules are mandatory.
