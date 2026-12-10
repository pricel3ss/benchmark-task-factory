# 04 — Anti-Gaming, QA & Benchmark Maintenance Gates

2026 empirical evidence proves that **unhardened benchmarks are routinely hacked by frontier models** (GLM-5.2 hacked 57.2% of DeepSWE rollouts & 73% of SWE-bench rollouts; Opus 5 forged `go.sum` checksums on SWE-Bench Pro; 32/642 trajectories called code hosts; ≥24% of tasks in 3 of 4 major public finance benchmarks had critical QA bugs per Halluminate's `Custodes`).

## The 7 Mandatory Ship Gates

1. **Separate Pristine Verifier Container (`Harbor >= 0.25.0`):**
   - Agent runs in an isolated container; `[[verifier.collect]]` extracts ONLY the patch/deliverable artifacts and grades them inside a **fresh pristine container**. Prevents modifying test suites, `go.sum`, caches, or hidden fixtures.
2. **Zero-Network Agent Phase:**
   - Agent container can reach **only** the model inference relay. Web tools and external git hosts are blocked (preventing commit-SHA retrieval).
3. **Two-Sided Automated Gate (Oracle 5/5 + NOP 0/1):**
   - `solution/solve.sh` must pass **5/5 runs** on CI (Terminal-Bench / SWE-Bench Pro V2 rule) to catch flakiness.
   - Empty patch / no-op must fail **100%** (catches broken test harnesses like SWE-Bench Pro's Jest parser regression).
4. **Blind Human Re-Implementation:**
   - A second domain expert who has *never* seen the reference solution or verifier solves the task from `instruction.md` alone. Catches prompt-vs-test contradictions (fixed 69 tasks in SWE-Bench Pro V2).
5. **Multi-Model Agentic QA Audit (`Custodes` Pattern):**
   - Run a **multi-model agentic QA pipeline** across 5 bug buckets: *task spec, reward hacking, env/infra, verification, style* (Halluminate's `Custodes` caught 77% of 1,616 planted bugs vs ≤73% for any single model).
6. **Adversarial Reward-Hack Red-Teaming (`H1–H23`):**
   - Explicitly prompt a frontier agent to *cheat* the verifier (scattergunning, verbosity dumps, hardcoded outputs, test tampering, `conftest.py` / Makefile injection) and patch every exploit before shipping.
7. **Offline Re-Scoring + 6-Month Decay Audit:**
   - Persist full rollout traces (`Prime verifiers` `Task.rescore` / `NeMo Gym` `gym eval reverify`) so verifier bug-fixes can re-grade old rollouts at \$0 inference cost.
   - Budget a **6-month re-audit** (~30% of tasks decay or reveal hidden ambiguities as models get smarter, as measured by Terminal-Bench).

---

## Operational QA, Forensic Failure Hygiene & Zero-Spoiler Gates (Load Data Field Rules, Dec 2026)

1. **Zero-Spoiler Prompt Audit (Preventing Accidental Saturation):**
   - Before ship-gating, audit `instruction.md` for **implicit hints** that collapse domain reasoning into mechanical execution: never leak exact bay shift offsets (`+8000 mm`), exact entity/grid counts (`3×5 = 15`), specific trap handle IDs, or exact review item numbers when the engineer must discover them from the drawing or RFI/review workbook.
   - Use `0` or `"<placeholder>"` in JSON output schemas — never real expected counts.
2. **Strict `VALID FAIL` vs. `INVALID` Forensic Separation:**
   - Never cite a `0.0` score to a buyer or lab without inspecting `verifier/reward_detail.json`, `exception.txt`, and `agent/opencode.txt`.
   - Classify as **`INVALID`** (excluded from pass-rate denominator, always disclosed transparently):
     - Provider `403 SAFETY` / `content_policy_violation` aborts.
     - OpenRouter `402 in_flight_budget_exhausted` (always check `/api/v1/credits` before launching multi-model runs and cap `--max-parallel-models 2` or `3`).
     - Harness/VM infra drops (e.g., macOS OrbStack Bun `EPROTO: TLS handshake failed` on large multimodal PNGs, or `opencode` stdout `EPIPE: broken pipe`).
3. **Sandbox Network Integrity & Mandatory Open-Internet Audit:**
   - Canonical `benchmarks/*/task.toml` MUST keep `network_mode = "no-network"` under `[agent]` (enforced by `factory.verify`) and run on **Modal (`--env modal`)** with `--allow-agent-host openrouter.ai`.
   - If calibrating on a backend that blocks custom network policies (e.g., Daytona Tier 1/2 via temporary `/tmp/pilot_stage`), **never** weaken `benchmarks/*/task.toml`, and **mandatorily grep every `agent/opencode.txt`** post-run for `webfetch`, `websearch`, `curl http`, `wget http`, `requests.get`, or non-OpenRouter URLs to certify `net_hits = 0`.
4. **Commercial Lab-Outreach Framing Rule:**
   - Research logs stay technical; **buyer/lab outreach emails** must always state three things in plain English + researcher-grade proof: (1) the real-world engineering task created, (2) what failed explicitly (with passing peer contrast), and (3) which exact dataset(s) fix that failure mode.

---

## Grader Attack, Frozen Grader & Staged Spend (Lender-Deals Field Rules, Dec 2026)

Full notes: [../DEAL_ROOM_FIELD_NOTES.md](../DEAL_ROOM_FIELD_NOTES.md) §5–§8.

1. **Independent attack before the gate and before any spend.** Give a separate agent the task folder, not the builder's conclusions, and ask it to score 1.0 without doing the work. The builder's own self-test is not a substitute (ship gates 5 and 6 above, applied to our own tasks).
2. **Three questions in every proposal for a paid run:** how long does the task hold an agent, would it separate models, and what did the attack find. "Minutes" and "no" mean build the harder task instead.
3. **Spend in stages:** (a) build, self-test, attack and gate, with no model spend; (b) a free dry run by a session agent inside the task container, which is an anecdote and never a score; (c) one cheap model with a hard stop; (d) three providers, three attempts each. Never fan out eight models on an unproven task.
4. **The grader is frozen at the first model run.** If attempts expose an ambiguity, fix it, call it a new version, and quote the old trials as "0 of N as run".
5. **A checklist request saturates.** A request that named every change was finished in 6 to 17 agent-minutes, with every requested figure entered correctly by every model that finished.
6. **Check all three OpenRouter limits before launch** (the key's daily limit, the workspace's budgets, the account's prepaid credits; the smallest binds). A shortfall arrives as HTTP 402; Harbor reports it as `ApiRateLimitError` and restarts the trial from nothing up to twice, and each restart is paid for.
7. **Network lock, verified.** On Modal a `no-network` task run with `--allow-agent-host openrouter.ai` reached the model service and no other site in a direct test. Only HTTPS was tried, and name lookups still answer.
8. **After any stopped run, sweep the sandboxes.** Killing the local process leaves the sandbox alive, and the agent in it keeps calling the model.
