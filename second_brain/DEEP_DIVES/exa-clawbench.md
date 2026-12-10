# ClawBench

- **Publisher:** ClawBench
- **Date:** 2026-06-01
- **Domain:** `computer use & browser`
- **Grading Architecture:** `http_interception_plus_judge`
- **Saturation:** `unsaturated`
- **Scale / Scope:** 130 tasks / 63 live platforms
- **Top Reported Score:** V2 Hermes leaderboard
- **Primary Source:** https://claw-bench.com/leaderboard

## Environment & Topology
63 live web platforms with HTTP request interception proxy

## Task Sourcing & Construction
130 real online tasks (booking flights, ordering food, job apps) on live websites

## Verifier & Grading Design
Two-stage scoring: intercepts final HTTP submission payload before real-world side effect -> LLM judge checks correctness

## Reported Metrics
Reward, Intercepted rate, Strict reward, Cost/task

## Key Design Lesson for Our Own Benchmarks
> HTTP interception lets you verify real write actions on live websites safely without executing actual purchases.
