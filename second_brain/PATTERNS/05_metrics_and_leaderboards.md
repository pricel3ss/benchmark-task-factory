# 05 — Metrics, Reliability & Economic Grounding

Single-number `pass@1` is no longer sufficient for a frontier leaderboard in late 2026.

| Metric | Pioneered / Used By | What It Measures | Why Labs & Buyers Care |
|---|---|---|---|
| **`pass@1` + 95% CI (`k >= 3`)** | `DeepSWE`, `Terminal-Bench`, `APEX-Agents` | Expected single-attempt capability with statistical error bars | Separates real model gains from rollout variance |
| **`pass^3` / `pass^5`** | `Cooperation Bench` (`pass^3`), `Toloka Arena` (`pass^5`), `τ-bench` | **Enterprise reliability:** must pass *every* independent trial | Exposes brittle lucky runs (top models drop from ~70% `pass@1` to 33–39% `pass^3`/`pass^5`) |
| **Pareto Cost / Tokens / Steps / Duration** | `DeepSWE`, `Vals AI`, `Westworld Diligence Bench`, `Toloka Arena` | Accuracy per dollar, output token efficiency, wall-clock speed | Critical for enterprise deployment ROI (e.g., 99x cost gaps on `VIALS-AA`) |
| **Checkpoint / Continuous Progress** | `OSWorld 2.0` (27.25 checkpoints), `RSI Bench` (% gap closed), `DealTrace` (5 stages) | Fine-grained progress on 100–300 step tasks | Provides dense RL reward signal & pinpoints exact failure stage |
| **Human Time Horizon (50% / 80%)** | `METR Time Horizons 1.1` (logistic fit over HCAST/RE-Bench/SWAA) | Longest human-duration task an agent solves reliably | Tracks exponential autonomy scaling over years |
| **Economic / Dollar / GDP Weighting** | `SWE-Lancer` (\$1M payouts), `GDPval` (44 BLS occupations), `RLI` (Upwork fees), `Vals Index` (GDP-weighted) | Real-world labor automation value | Translates abstract scores into executive & macro-economic impact |
| **Action-Efficiency Score** | `ARC-AGI-3` | Steps taken vs. human baseline on zero-instruction envs | Measures fluid adaptation efficiency rather than brute-force search |

---

## Observed Cost and Duration (Lender-Deals Field Findings, Dec 2026)

From three priced attempts on one workbook task (`opencode`, high effort). A small sample: treat these as planning figures. Full notes: [../DEAL_ROOM_FIELD_NOTES.md](../DEAL_ROOM_FIELD_NOTES.md) §5–§6.

| Figure | Value |
|---|---|
| Cost per agent-minute | about \$0.50 to \$0.65 |
| A human task of 1 to 1.5 hours (estimate) | held agents 6 to 17 minutes, 33 to 73 steps |
| Planning figure for a 2 to 4 hour step | 15 to 45 agent-minutes, \$8 to \$30 an attempt; \$70 to \$270 for three providers and three attempts each |
| Planning figure for one long-horizon task | \$270 to \$810 for the same nine attempts |
| Two cost records for the same attempts | \$3.79 to \$9.44 in Harbor's results against \$4.58 to \$16.84 on the run meter; which was billed is not established |

Report agent-minutes and steps beside every pass rate. A task that holds an agent for minutes is not a long-horizon task, whatever its human-hour estimate says.
