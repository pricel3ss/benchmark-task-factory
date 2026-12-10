# Gaia2

- **Publisher:** Meta SuperIntelligence Labs
- **Date:** 2026-02-12
- **Domain:** `dynamic tool use`
- **Grading Architecture:** `write_action_verifier`
- **Saturation:** `unsaturated`
- **Scale / Scope:** Asynchronous multi-scenario suite
- **Top Reported Score:** 42% pass@1 (GPT-5 high); fails on time-sensitive tasks
- **Primary Source:** https://arxiv.org/html/2602.11964

## Environment & Topology
Asynchronous consumer-app environment (Agents Research Environments)

## Task Sourcing & Construction
Scenarios where environment evolves independently of agent (time constraints, noisy events, ambiguity, multi-agent collab)

## Verifier & Grading Design
Fine-grained action-level write-action verifier, directly usable for RLVR

## Reported Metrics
pass@1 across capability slices (incl. time-sensitive)

## Key Design Lesson for Our Own Benchmarks
> Asynchronous clocks & independent background events expose real-world sim2real gaps.
