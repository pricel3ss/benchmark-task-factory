# SWE-Bench Pro V2

- **Publisher:** Scale AI + Reflection
- **Date:** 2026-09-22
- **Domain:** `software engineering`
- **Grading Architecture:** `unit_tests`
- **Saturation:** `high_public_mid_hard`
- **Scale / Scope:** 642 public (51 Hard) + 1,134 private
- **Top Reported Score:** 99.2% public / 52.9%-98.0% Hard split
- **Primary Source:** https://arxiv.org/html/2610.24206v1

## Environment & Topology
Zero-network Docker container + pristine re-grade container

## Task Sourcing & Construction
642 public tasks (11 repos, 4 langs) + private held-out/commercial splits; 480/731 V1 tasks repaired/retired (404 eng-hrs) + blind human re-solve from text alone

## Verifier & Grading Design
Hardened protocol: web/network disabled (caught 32/642 trajectories calling code hosts), patch re-graded on pristine image (caught go.sum checksum forgery), two-sided Oracle/NOP gate

## Reported Metrics
Resolve rate pass@1 (51-task Hard split)

## Key Design Lesson for Our Own Benchmarks
> Pristine-image regrading + zero-network + blind human re-solve are non-negotiable anti-gaming gates.
