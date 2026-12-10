# MCP-Atlas

- **Publisher:** Scale AI + NUS
- **Date:** 2026-02-01
- **Domain:** `tool use & mcp`
- **Grading Architecture:** `claim_level_rubric`
- **Saturation:** `high`
- **Scale / Scope:** 1,000 tasks / 36 servers / 220 tools
- **Top Reported Score:** 90.7% (Gemini 4 Argon)
- **Primary Source:** https://arxiv.org/pdf/2602.00933

## Environment & Topology
36 real production MCP servers exposing 220+ tools

## Task Sourcing & Construction
1,000 expert-written NL tasks omitting server/tool/param names to test discovery among distractors & cross-server chaining

## Verifier & Grading Design
Answer-centric atomic factual claims grounded in tool outputs (allows valid alternative trajectories) + 11-category diagnostic error taxonomy

## Reported Metrics
Pass rate across 1,000 tasks

## Key Design Lesson for Our Own Benchmarks
> Answer-centric claim-level rubrics avoid penalizing valid alternative tool-call trajectories.
