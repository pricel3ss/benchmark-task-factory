# Review: can we trust our scores?

**Reviewed:** 2026-12-05, against Harbor 0.28.0. **Scope:** everything that decides whether a task we generate, or a model we run on it, "scores well": the templates' graders, `factory/verify.py`, `factory/calibrate.py`, `factory/rescore.py`, the spec's metric definitions, and the two reference packs (Merif CAD, joist takeoff).

**For:** the agent building this repo. Each finding has the evidence, the change requested, and a test that tells you it is done. Line numbers are as of the review date.

---

## Bottom line

Today the pipeline cannot answer the question. There are three reasons, in order of severity:

1. **Tasks built from our templates cannot be scored at all.** Harbor rejects the reward file they write, so every trial ends as an error. A five-line fix is verified below.
2. **`calibrate.py` reports numbers Harbor has rejected.** It reads the raw reward file even when Harbor marked the trial invalid, and it counts infrastructure errors as model failures. A broken harness looks like a hard task.
3. **The verdicts are not supported by the sample sizes.** At the default `k=3`, the IN-BAND / SATURATED / HARD label is wrong 28–50% of the time near the cutoffs, and the "spread" column shows about 65 points of separation between models that are identical.

What is sound: every Harbor flag `calibrate.py` uses exists in 0.28; all six default model IDs are live on OpenRouter; the trial parser reads the vendor's 48 real trial records correctly; and once the reward format is fixed, the templates run end to end (oracle 10/10, no-op 0/4, all valid).

### What was and was not tested

| Tested (results below) | Not tested |
|---|---|
| Templates through real `harbor run` on Modal, oracle and no-op, before and after the fix | Any model rollout. No model API spend, no task data sent to model providers |
| Template reward files through Harbor's own parser | The vendor's graders and probes (need Docker, or Harbor runs using vendor data) |
| `calibrate.py --report-only` on the vendor's 48 trial records, and on our errored template runs | Whether `opencode` actually delivers images to each model |
| `verify.py` on six deliberately broken tasks, on the templates, and on both reference packs | Native harnesses (`claude-code`, `codex`, …) routed through OpenRouter |
| `rescore.py` on a real Harbor job directory | `harbor check` and `harbor analyze` (both call an LLM) |
| Error rates of the band and spread verdicts (exact binomial and simulation) | |

---

## P0 — fix before producing any score

### 1. Template graders write a reward file Harbor rejects

**Finding.** Harbor accepts only finite numbers as values in `reward.json` (`harbor/verifier/verifier.py`, `_parse_reward_json`). Both templates write strings and nested objects into it: `"reason": "missing_output"`, `"checks": {...}`, `"error": "artifact_mutated"`.

**Evidence.** Scaffolded copies of both templates, run on Modal:

| Agent | Harbor's result | Raw `reward.json` on disk |
|---|---|---|
| `oracle` | 2 of 2 trials errored, `VerifierOutputParseError: Non-numeric reward {'example_check': True}`, `reward_valid: false` | `{"reward": 1.0, "passed": true, "checks": {...}}` |
| `nop` | 2 of 2 trials errored, `VerifierOutputParseError: Non-numeric reward 'missing_output'` | `{"reward": 0.0, "passed": false, "reason": "missing_output"}` |

The vendor's grader documents the same rule in its own code (`tests/grade.py`, `write_reward`): numbers go to `reward.json`, everything else to `grade.json`.

**Change.** In both `templates/*/tests/grade.py`, write numbers only to `--out` and the full result to a sibling file. This patch was applied to scratch copies and rerun: oracle 10/10 at reward 1.0, no-op 4/4 at reward 0.0, zero errors.

```python
# replaces: args.out.write_text(json.dumps(result, indent=2))
numeric = {k: (int(v) if isinstance(v, bool) else v) for k, v in result.items()
           if isinstance(v, (bool, int, float))}
args.out.write_text(json.dumps(numeric, indent=2))
args.out.with_name(args.out.stem + "_detail.json").write_text(json.dumps(result, indent=2))
```

In both `tests/test.sh`, change the tamper branch to `{"reward": 0.0, "artifact_mutated": 1}`.

**Done when.** `harbor run --agent oracle -k 5` and `--agent nop -k 1` on a freshly scaffolded task of each template show `n_errored_trials: 0`, oracle reward 1 five times, no-op reward 0.

### 2. `calibrate.py` trusts rewards Harbor rejected, and counts errors as model failures

**Finding.** Three behaviours in `_parse_trial_dir` combine into wrong numbers:

- `calibrate.py:277-282` falls back to reading `verifier/reward.json` directly when Harbor's `verifier_result` is empty. That is exactly the case where Harbor refused the file.
- `calibrate.py:300-313` records an exception only as a text reason. The trial still enters the denominator and is scored pass or fail.
- `calibrate.py:341` silently drops any trial whose task name does not match a task folder name.

**Evidence.** Pointed at the errored template runs from finding 1, where Harbor recorded zero valid trials, the report says:

```
| Oracle (reference solution) | 100.0% (34–100%) | pass^k 100.0% |
| No-op (does nothing)        |   0.0% (0–66%)   | pass^k   0.0% |
| smoke-det | 100% | 0% | Spread 100% | IN-BAND (20-70%) |
```

The ledger shows `passed: True` next to `failure_reason: VerifierOutputParseError`.

**Why it matters.** If `opencode` cannot start for one model (missing host on the allowlist, wrong model ID, no image support), every trial errors, every error counts as a fail, and the task is labelled `HARD (<20%)` — the label we are hoping to see. The failure and the success look the same.

**Change.** Use Harbor's own validity flag and give every trial one of three outcomes:

| Outcome | Rule | Enters the pass-rate denominator? |
|---|---|---|
| `PASS` / `FAIL` | `reward_valid` is true; compare `reward` to the task's threshold. Includes agent timeouts that Harbor still graded | Yes |
| `INVALID` | `reward_valid` is false. Sub-class by `exception_info.exception_type`: infrastructure, harness, or verifier | No, but always shown |

- Delete the raw-file fallback.
- Show every cell as `passes / scored (+ invalid)`, for example `3/8 (+2 invalid)`.
- If more than 20% of a cell's trials are invalid, print `NOT MEASURED` instead of a rate.
- Any verifier-class invalid (`VerifierOutputParseError`, `RewardFileNotFoundError`, `VerifierTimeoutError`) is our bug: fail the run loudly and name the task.
- Replace the silent skip at line 341 with a count of unmatched trials in the report.
- Pass `--max-retries 2` with `--retry-include` set to infrastructure exception types, so transient sandbox errors are retried by Harbor instead of scored.

**Done when.** Rerunning the report on the errored template jobs shows 0 scored trials and 4 invalid, and exits non-zero.

### 3. The two-sided gate and the probes do not exist as code

**Finding.** The spec's first ship gate (oracle 5/5, no-op 0) and the 6-probe self-test are described in three documents and implemented nowhere. The only oracle evidence in `runs/` is one trial, on a vendor task. No no-op run has been made on any task.

`docs/GET_UP_TO_SPEED.md` says the 6-probe self-test was "proved … 155/155 checks passing". Those 155 results are the vendor's recorded files from 18–19 November (`probes/probes-2026111*.json`). Nothing here has rerun them, and the vendor's runner needs local Docker, which this machine does not have.

**Change.** Add `factory/gate.py`:

1. Run `harbor run --agent oracle -k 5` and `harbor run --agent nop -k 1`. Both agents are built into Harbor.
2. Require every trial to be `reward_valid`, oracle reward ≥ threshold five times, no-op reward below threshold.
3. If the task has `probes/probes.json` (use the vendor's schema: `name`, `script`, `expect`, `why`), run each probe and compare reward to `expect`. Run them through Harbor so no local Docker is needed. Harbor accepts a custom agent by import path; a small subclass of its oracle agent that runs a named script instead of `solve.sh` should be enough.
4. Write `gate.json` into the task's run folder. `calibrate.py` refuses to run a task without a passing `gate.json` for the current task checksum.

For a deterministic grader, five oracle runs are enough. For a judge-scored grader they are not: a judge that passes the oracle 90% of the time still goes 5/5 in 59% of attempts. See finding 13.

**Done when.** `python3 -m factory.gate <task>` passes on a scaffolded template and fails on each of fixtures A, C and E in the next finding.

### 4. `verify.py` passes broken tasks and fails good ones

**Finding.** The checks are substring matches on file text (`verify.py:38-59`). They do not parse `task.toml` and do not run anything.

**Evidence.**

| Input | `verify.py` | Truth |
|---|---|---|
| Both house templates (grader passes on `{"ok": true}`, and is unscoreable per finding 1) | PASS | Broken |
| A. Grader that awards 1.0 to any answer | PASS | A no-op run would score 1 |
| B. Answer key copied into the agent image | PASS | Leak |
| C. Tamper guard deleted, the word `sha256sum` left in a comment | PASS | Check is satisfied by a comment |
| D. `[agent] network_mode = "public"`, with `no-network` only under `[verifier]` | PASS | Agent has open internet |
| E. Empty `solve.sh` | PASS | Oracle cannot pass |
| F. `COPY latests_prices.csv …` in the Dockerfile | **FAIL** | Harmless; the regex matched "tests" inside "latests" |
| All 8 Merif tasks | **FAIL** | They lack the literal string `sha256sum`; they use a stronger lock-and-seal guard (`tests/guard.py`) |
| Both joist tasks | FAIL | Correct: the sample ships no `solution/solve.sh` |

**Change.**

- Call `harbor lint` first. It already parses the config and has rules for image leaks, shared verifiers, unpinned images and verifier downloads. On our hybrid template it reports `Unknown field 'verifier.judge_panel'`.
- Parse `task.toml` with `tomllib` and check the effective agent network mode, artifacts list and verifier mode as values. `pyproject.toml` says Python ≥ 3.9; `tomllib` needs 3.11.
- Drop the `sha256sum` string requirement. The guard matters only when something untrusted runs inside the verifier (an agentic judge). Require it for judge-scored tasks, and test it by behaviour.
- Move everything behavioural to the gate in finding 3. A static check cannot tell whether a grader works.
- Keep the six fixtures above as regression tests under `tests/fixtures/`.

**Done when.** A–E fail, F passes, and the Merif tasks produce no false errors.

---

## P1 — scores exist but can mislead

### 5. The band verdict ignores sample size

**Finding.** `calibrate.py:404-411` labels a task from the point estimate alone, using the mean of per-model rates. With six models at `k=3`, that is 18 trials.

**Evidence.** Probability the label is wrong, by true pass rate (all models equal, exact binomial):

| True pass rate | Correct label | Wrong at k=3 (18 trials) | Wrong at k=8 (48 trials) |
|---|---|---:|---:|
| 15% | HARD | 28% | 17% |
| 20% | IN-BAND | 50% | 50% |
| 30% | IN-BAND | 17% | 6% |
| 50% | IN-BAND | 5% | 0.3% |
| 65% | IN-BAND | 36% | 25% |
| 75% | SATURATED | 28% | 20% |
| 80% | SATURATED | 13% | 4% |

A single (task, model) cell at `k=3` says almost nothing: 1 of 3 has a 95% interval of 6–79%.

Running the report on the vendor's own records labels `cad-drawing-td-36355` SATURATED (6/8, interval 41–93%) and `cad-ecn-td-36355-revb` HARD (1/8, interval 2–47%). The vendor calls both in band. Neither claim is supported by eight trials.

**Change.**

- Print `passes/scored` and an interval in every cell, never a bare percentage.
- Add a fourth verdict, `INCONCLUSIVE`, and decide with a rule that knows the sample size. Suggested rule: uniform prior, posterior Beta(passes+1, fails+1); give a verdict only when one region (below 20%, 20–70%, above 70%) holds at least 80% of the posterior.
- Sample in batches of four and stop when a verdict is reached, with a cap of 16. Simulated behaviour of that rule:

| True pass rate | Correct verdict | Wrong verdict | Inconclusive at cap | Mean trials |
|---|---:|---:|---:|---:|
| 5% | 85% | 0.7% | 15% | 10.6 |
| 30% | 64% | 8% | 29% | 11.6 |
| 45% | 84% | 6% | 10% | 10.2 |
| 60% | 60% | 18% | 23% | 10.4 |
| 90% | 90% | 0.7% | 9% | 6.5 |

- Applied to the vendor's counted results: 3/8 and 4/8 are IN-BAND; 5/8 (twice), 6/8 and 1/8 are INCONCLUSIVE. Two of the six "in band" claims hold at this confidence.

Under this rule every possible result at three trials is INCONCLUSIVE, which is the honest reading of `k=3`.

**Done when.** Every verdict is printed with its trial count and the posterior share behind it, and a `k=3` run prints INCONCLUSIVE for every cell.

### 6. "In band" is not defined

**Finding.** The spec says "20%–70% frontier pass band". The code uses the mean across six models. A task at 90% for one lab and 10% for another averages to 50% and is labelled in band, while being saturated for one buyer and possibly broken for the other.

**Change.** State in `docs/SPEC_STANDARD.md` which pass rate the band applies to. Recommended: per model, in that lab's own harness at its highest reasoning setting, because that is how the buyer will run it. Report one verdict per model. This needs a decision from Paul; see the end of this document.

### 7. The spread column measures noise

**Finding.** `calibrate.py:403` reports max minus min of per-model pass rates as evidence of "clear model separation".

**Evidence.** Six models with the same true pass rate, simulated:

| Trials per model | Mean reported spread | Chance of showing ≥ 34 points |
|---:|---:|---:|
| 3 | 61–69 points | 71–79% |
| 8 | 40–44 points | 73–80% |
| 20 | 26–28 points | 21–31% |

Telling a 30% model from a 50% model on one task takes about 93 trials each.

**Change.** Remove per-task spread. Compare models at the benchmark level, pooled over tasks, with a paired bootstrap that resamples tasks. Report a difference only with its interval.

### 8. The leaderboard interval and `pass^k` are mis-specified

- `calibrate.py:364-367` pools every trial of every task into one Wilson interval, as if trials were independent. Trials on the same task are correlated, so the interval is too narrow. On the vendor data it prints `50.0% (36–64%)` from six tasks whose own rates run from 12% to 75%. Use a bootstrap over tasks.
- `calibrate.py:369-373` computes "all recorded trials passed" and labels it `pass^k` with no `k`. On the vendor data `k` was silently 8 and the figure was 0%. If cells have different trial counts, the figure mixes different `k`. Fix `k` (3, per the spec), require exactly that many scored trials or use the unbiased estimator C(passes, k) / C(n, k), and print `k`.
- `calibrate.py:292-296` uses whole-trial wall time. In the vendor's records that exceeds agent time by up to 12 minutes (image build, verifier). Use `agent_execution` timestamps.
- `calibrate.py:545-547` only warns when a Harbor job exits non-zero, then writes a normal-looking report. Mark the report `INCOMPLETE` and list which cells are short.

### 9. Stalled and errored runs need a written policy

**Finding.** The vendor ran 58 trials, kept 48, and removed 10 "stalled" runs from the denominator (17%). The choice changes verdicts:

| Task | Excluding stalls | Counting stalls as fails |
|---|---|---|
| `cad-drawing-td-36355` | 6/8 = 75% | 6/12 = 50% |
| `cad-assembly-check-…-asm014` | 5/8 = 62% | 5/13 = 38% |
| `cad-drawing-md36271` | 3/8 = 38% | 3/9 = 33% |

The stalls are mixed. Some are "no model progress for ~3 h" (arguably a model failure). One has a sandbox API traceback (infrastructure). The vendor decided by hand, and the stalled runs have no `result.json`, only a short note each, so the decision cannot be audited.

**Change.** Decide by exception type, in code, before running. Suggested default: a trial Harbor graded (including agent timeouts) is a pass or fail; a trial Harbor could not grade is `INVALID` and is retried. Never delete trial records. Always print both figures when they differ. Needs Paul's confirmation.

### 10. Results from different runs and task versions are mixed

**Finding.** `calibrate.py:336` globs every `result.json` under `<out-dir>/<alias>/`, across all job folders ever written there. The docstring says "latest job". Rerunning after a verifier fix adds new trials to stale ones. Harbor records a `task_checksum` in every trial; the code ignores it.

**Change.** Key every trial by `(task_checksum, agent name, agent version, model, effort)`. Refuse to aggregate across different keys. Write a manifest into `summary.json`: Harbor version, job IDs included, and those keys.

### 11. Run conditions are not pinned or recorded

**Finding.** `build_harbor_cmd` (`calibrate.py:218-257`) sets no reasoning effort, no agent version and no timeout. Consequences:

- **Effort.** The vendor's gate ran Grok at `xhigh`. Ours would run every model at its default. Harbor has `--effort`.
- **Harness version.** Harbor installs `opencode-ai@latest` unless a version is given. The same command gives different results next month.
- **Harness choice.** Every default model runs in `opencode`. The vendor used the lab's own harness (`grok-build`). Buyers will use theirs. Harbor ships `claude-code`, `codex`, `gemini-cli`, `grok-build` and `muse-code`.
- **Timeout.** The vendor tasks allow the agent 8 hours. A stalled trial holds a slot that long.

**Change.**

- Add effort, agent version and a timeout cap to each model preset, pass them to Harbor, and record them in the manifest.
- Make the primary measurement each lab's own harness at top effort, with `opencode` as a second, neutral column to show how much the harness contributes.
- **First run:** reproduce the vendor's condition (`grok-build`, `xai/grok-4.7`, `xhigh`) on `cad-drawing-md36271` and `cad-eco-door-bolting`. Eight trials cannot confirm 3/8 precisely, but 0/8 or 8/8 would show the pipeline is broken before money is spent on six models.

### 12. Nothing proves the harness works before a result is believed

**Finding.** The docstring says `opencode` was chosen "so agents can inspect PNG CAD drawings". Nothing tests that an image reaches the model, for any of the six models. Two vendor tasks have a PNG as their only input.

**Change.** Add two canary tasks under `benchmarks/_canary/`, both trivial for any frontier model: one text-only, one that requires reading a value from an image. Run them first for every (model, harness) pair. A pair that does not pass both 3/3 is reported as `HARNESS NOT WORKING` and excluded. This is the control that separates "the task is hard" from "the model never saw the task".

### 13. Cost is not estimated or capped

**Evidence.** The vendor's Grok runs averaged 8.4M input tokens per trial (97% served from cache) and 54k output tokens. At today's OpenRouter list prices and the same token volume:

| Run | With cache hits like the vendor's | With no caching |
|---|---:|---:|
| Documented "full calibration": 6 tasks × 6 models × k=3 (108 rollouts) | about $520 | about $4,500 |
| Same at k=8 (288 rollouts) | about $1,400 | about $12,100 |

These are rough: other models will use different token volumes, and whether `opencode` through OpenRouter gets the same cache rate is unknown. The spread between the two columns is the point.

Also: all 48 vendor trials have `cost_usd: null`, because `grok-build` does not report cost. The "Avg Cost" column would be blank for that harness.

**Change.**

- Run a pilot of one trial per model on one task, read the actual tokens and cache rate, and print a projected total. Require an explicit `--budget-usd`; stop when it is reached.
- When the harness reports no cost, compute it from token counts and a price table, and say which was used.

### 14. Judge-scored tasks are not supported end to end

**Finding.**

- The hybrid template never calls a judge. `templates/harbor_hybrid_rubric/tests/test.sh` copies the deterministic result to `reward.json`. `rubric.json`, the critical gate and the judge panel are never read. Every hybrid task is scored by the deterministic helper alone.
- `judge_panel` in the hybrid `task.toml` is not a Harbor field (`harbor lint` flags it) and nothing in this repo reads it. The three models it names are a generation behind the ones being calibrated.
- `calibrate.py` cannot pass verifier environment variables (`--ve`). The joist reference tasks exit with an error unless `REWARDKIT_JUDGE` is set, so every trial would be invalid.
- `--pass-threshold` defaults to 1.0 (`calibrate.py:510`). The joist tasks return a weighted mean between 0 and 1, so nearly every trial would count as a fail.
- Nothing measures whether a judge gives the same answer twice.

**Change.**

- Wire a real judge into the hybrid template (the joist pack's `rewardkit` + `judge.toml` pattern works under Harbor), or rename the template so nobody assumes rubric scoring happens.
- Put the pass threshold in each task's metadata. Report mean reward alongside pass rate for continuous scores.
- Add `--ve` pass-through to `calibrate.py` and the gate.
- Add a judge reliability check to the gate: regrade the same oracle artifact and three or more seeded-wrong artifacts ten times each. Require the oracle above threshold every time and the wrong answers below it every time. Report the score standard deviation.
- Do not copy the joist pack's scoring shape as it stands. It uses three weighted numeric criteria and one judge, which is not the atomic-binary, critical-gate, three-family design in our spec.

### 15. `rescore.py` gives wrong answers silently; Harbor already does this

**Evidence.** Run against the real job in `runs/oracle-smoke/`, where Harbor scored the trial 1:

- With a template grader: prints `[OK] … reward=0.0` and exits 0. It looks for the answer at the trial root; Harbor stores it under `artifacts/`.
- With the task's own grader: prints `[ERR]` with an empty message and exits 0. The vendor grader has a different command line.
- It writes `rescore_reward.json` into the source trial folder, altering the record it is meant to re-check.

**Change.** Delete it and use `harbor job regrade <job-dir> --task-path <task> --env modal`. That reruns the real `test.sh` in a clean verifier container against the recorded artifacts, writes a new job folder, and never touches the source. Its default backend is Docker, so pass `--env`. Update `README.md`.

---

## P2 — needed to call a score "good"

### 16. Audit failures and passes, not just counts

A pass rate measures the task plus the verifier. A fail can be a model error, an ambiguous instruction, or a verifier that rejects a valid answer. A pass can be a shortcut the verifier missed. The vendor audits failures by hand in each task README ("first wrong decision at step 32 …", "why these are fair"). We have no equivalent.

**Change.** After calibration, run `harbor analyze --failing` and `harbor analyze --passing` on each job. Its default rubric covers reward hacking and task specification. Record a class for each audited trial: model error, spec ambiguity, verifier bug, or shortcut. Only model errors count as evidence of difficulty. Any verifier bug or shortcut sends the task back to the gate.

### 17. One scorecard per task

The question "does this task score well?" should have one file as its answer. Suggested `scorecard.json` plus a rendered `SCORECARD.md` per task:

- **Identity:** task checksum, Harbor version, date.
- **Gate:** oracle n/5, no-op result, probes matched n/m, judge reliability if judged.
- **Per model:** harness, version, effort; passes / scored (+ invalid); interval; verdict; median cost, tokens and agent time.
- **Audit:** counts by failure class; any shortcut passes.
- **Status:** one of `SHIP`, `FIX VERIFIER`, `TOO EASY`, `TOO HARD`, `NEEDS TRIALS`, `NOT MEASURED`.

### 18. Smaller items

- Pin base images to a digest and set a non-root agent user in both templates (`harbor lint --select ALL` flags both).
- `docs/GET_UP_TO_SPEED.md`: change "proved … 155/155" to "vendor-reported, not yet reproduced here".
- `README.md`: `verify.py` is described as an automated ship gate with anti-hack checks; it is a static file check. `factory/pack.py` is referenced and does not exist.
- `docs/SPEC_STANDARD.md`: add the definitions this review asks for — which rate the band applies to, the denominator policy, minimum trials for a verdict, and `k` for `pass^k`.

---

## Suggested order of work

1. Fix the reward format in both templates (finding 1). Ten minutes; unblocks everything.
2. Build `factory/gate.py` with oracle ×5 and no-op (finding 3), and rebuild `verify.py` on `harbor lint` (finding 4).
3. Fix trial classification in `calibrate.py` (finding 2) and the run manifest (findings 10, 11).
4. Add the canary tasks (finding 12) and the budget pilot (finding 13).
5. Reproduce the vendor's Grok condition on two tasks (finding 11). First real model spend.
6. Replace the band and spread logic (findings 5, 7, 8).
7. Judge support and reliability (finding 14), then audits and the scorecard (findings 16, 17).

## Decisions needed from Paul

1. **Band definition** (finding 6): per buyer model in its own harness, or mean across models?
2. **Stall policy** (finding 9): count Harbor-graded timeouts as fails and retry everything else?
3. **Budget** for the first calibration (finding 13).
4. **Data handling:** calibration sends task inputs to model providers and to Modal. The Merif assessment note of 30 November records that no data had been sent to model providers. Confirm the rights position for each dataset before its first model run.

One item outside scoring but urgent: `task_samples/` is not in `.gitignore`. It holds 70 MB including a real drawing set and a named third-party author, and the repo has no commits yet.

---

## Appendix: reproducing the evidence

```bash
# Finding 1 — templates error under Harbor
python3 -m factory.scaffold --benchmark smoke-bench --task-id smoke-det --template deterministic
harbor run --path benchmarks/smoke-bench --agent oracle --env modal --jobs-dir runs/smoke/oracle -k 1
#   -> result.json: n_errored_trials 1, VerifierOutputParseError

# Finding 2 — calibrate reports rejected rewards (reads the job written just above)
#   models file: {"oracle": {"label": "Oracle", "model": "oracle", "agent": "oracle"}}
python3 -m factory.calibrate --tasks-dir benchmarks/smoke-bench --out-dir runs/smoke \
  --models oracle --models-file <that file> --report-only
#   -> leaderboard shows 100% for a job with zero valid trials

# Finding 4 — verifier vs reference packs
python3 -m factory.verify templates                                    # ALL PASSED
python3 -m factory.verify raw_data/unpacked/merif_tasks/CadTasks-main  # 8 error(s)
harbor lint templates/harbor_hybrid_rubric                             # unknown field verifier.judge_panel

# Finding 15 — rescore on a real job (copy the job first; it writes into the folder)
python3 -m factory.rescore --task templates/harbor_deterministic --runs-dir <copy of runs/oracle-smoke/2026-12-05__14-37-07>
#   -> [OK] reward=0.0 for a trial Harbor scored 1
```

Vendor trial records used for findings 5, 9 and 13: `raw_data/unpacked/merif_tasks/CadTasks-main/in-band/*/trials/*/result.json` (48 files) and `trials/stalled/*/NOTES.md` (10 runs).
