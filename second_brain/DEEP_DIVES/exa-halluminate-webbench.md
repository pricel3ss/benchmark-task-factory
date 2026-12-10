# WebBench & BrowserBench & Westworld v1

- **Publisher:** Halluminate
- **Date:** 2025-11-23
- **Domain:** `computer use & browser`
- **Grading Architecture:** `state_check`
- **Saturation:** `mid`
- **Scale / Scope:** 2,454 live / 292 stealth / 100 sim tasks
- **Top Reported Score:** 81.4% (rtrvr) / 76.5% (OpenAI CUA) on WebBench
- **Primary Source:** https://www.halluminate.ai/blog/westworld

## Environment & Topology
Live web (WebBench/BrowserBench) -> Task-centric web simulators (Westworld v1)

## Task Sourcing & Construction
WebBench: 2,454 tasks on 452 live sites (READ/CREATE/UPDATE/DELETE/FILE); BrowserBench: 292 sites; Westworld v1: 100 tasks across 5 simulated clones (Noodle Flights, Travelpedia, GoodBuy, Azora, Megamart)

## Verifier & Grading Design
Deterministic site-state evaluators (Westworld v1); Stealth Failure Rate (BrowserBench); sim-to-real transfer study showed mixed real+sim training wins

## Reported Metrics
Task success rate, Stealth Failure Rate

## Key Design Lesson for Our Own Benchmarks
> Task-centric simulation (build only high-value workflows, not full site clones) avoids live-web CAPTCHA/DOM noise.
