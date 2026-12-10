# Review of `cyber-ir-v1` / `ir-01-forensic-reconstruction`

Written 2026-12-05 for the agent building `benchmarks/cyber-ir-v1/`, and for Paul.
It responds to `benchmarks/cyber-ir-v1/AUDIT_NOTES.md` and applies `docs/TASK_DESIGN_BRIEF.md` and `docs/REVIEW_SCORING_PIPELINE.md`.

**Internal only.** This file describes a supplier's security incident and gaps in its de-identification.

## Bottom line

The answer key is sound. I re-derived every scored value from the evidence independently, and the task's own grader scored my answer 1.00.

The task does not yet measure incident-response skill, for three reasons:

1. **The evidence contains only the attacker.** The supplier saved the attacker's log lines and nothing else, so "which address, which accounts, which business" is answered by which rows are in the folder.
2. **The answer sheet tells the story.** The output format in `instruction.md` names every event the agent is supposed to discover and prints five scored values outright.
3. **Half the reward needs no investigation.** An answer built from line counts, a directory listing and the printed defaults scores 0.50. The gate's two shortcut probes do not catch it.

Separately, **hold model runs until the real user ID is replaced.** A real production user ID is in the evidence. Rights are not the blocker: Paul confirmed on 2026-12-06 that we hold full legal rights to this data.

Recommended next steps are in "Order of work" near the end.

## Terms

| Term | Meaning here |
|---|---|
| Answer key | The values `tests/grade.py` compares the agent's answer against. |
| Check | One of the nine weighted pass/fail groups in `tests/grade.py`. A check passes only if every value in it is right. |
| Gate | The pre-ship run recorded in `runs/gates/…/gate.json`: reference solution five times, a do-nothing agent once, and the probes. |
| Probe | A deliberately lazy answer, run to confirm the grader does not reward it. |
| Pseudonym | A made-up name the supplier's scrubbing tool put in place of a real one. |

## What I checked, and what I did not

| Checked | How |
|---|---|
| Every file in the task, the gate record, and `AUDIT_NOTES.md` | Read in full. |
| The supplier's package, including the folders excluded from the task | Read in full (`raw_data/unpacked/cyber_security_data/eng_14780/`). |
| Every scored value | Re-derived from the evidence with my own script, then scored with the task's `grade.py`: 1.00. |
| Request-to-event joins | Compared each database event time with request start plus latency. |
| Shortcut resistance and tolerance to form | Scored eight reviewer-written answers with the task's `grade.py`. |
| Shipped evidence against the supplier's files | Byte comparison. Code and three log files are identical; only the database records were relabelled. |
| Upstream intake record for this package | `~/Projects/rl_environments/workspace/co-004/triage/TRIAGE_REPORT.md`. |

Not done: no model runs, no judge runs, no container build, no Modal run. I did not review the Octave or Juicy Orange triage beyond reading section 1 of the notes. Whether frontier models pass this task is a prediction below, not a measurement.

## What holds up

- **The key follows from the inputs.** This is the main thing the two Esskay samples lacked.
- **The joins are unique, and tighter than the notes say.** Each of the four keyed database events lands 0.6 to 8.9 ms before exactly one request's start-plus-latency. The nearest other candidate is 953 ms away.
- **The reference solution computes its answer** from the evidence instead of copying a stored file.
- **Unsupported claims were left unscored.** The admin-tool and second-business claims have no rows behind them, and the notes say so.
- **Answer folders and the post-cleanup event were removed**, and the per-address filenames were neutralised.
- **The gate ran in the real container**: reference 5 of 5 at 1.0, do-nothing agent at 0.

## Findings

P0 blocks shipping or any model run. P1 must be fixed before calibration numbers mean anything. P2 is cleanup.

### 1. P0: A real user ID is in the evidence, and rights are not on file

**Update 2026-12-06:** Paul confirmed we hold full legal rights to this data. The rights half of this finding is closed. The real user ID is still open.

**Evidence**

- The user ID beginning `e82feb23` also appears in the supplier's original, pre-scrub package held upstream. It is the real production ID.
- The supplier's scrubbed package still carries it in 7 lines of the application log.
- Step 4 in section 2 of the notes replaced the label `[attacker-account-1]` with that ID. It is now in 15 lines across two evidence files, and hardcoded in `tests/grade.py` and `tests/evidence_map.json`.
- The upstream intake record lists rights and cyber-safety checks for this package as unverified, and names the real user ID as something to scrub before any outside run.
- `factory/calibrate.py` sends every task to models through OpenRouter.
- Section 1 of the notes marks this dataset PASS and raises clearance only for Octave.
- Scrub damage ships unchanged: `api.redwood atlantic.com` in all 1,007 request-log lines, `RoleRedwood AtlanticAdvisor` in Go source, and browser versions rewritten as address-like strings (`Chrome/192.0.2.241`) beside real address fields.
- `instruction.md` uses the supplier's internal code name and release number, which the scrub left in place.

**Change**

- Replace the ID with a synthetic one in the evidence, grader and evidence map, then re-run the gate.
- Add a residue check to the notes: IDs, hostnames, code names, e-mail domains.
- Repair the space-in-identifier damage and record the repair. The damage came from our own de-identification pass, not from the supplier: their original package has none of it (checked 2026-12-06). Fix that pass and re-run it. Then drop the grader's two-spelling allowance.
- Rights are confirmed (Paul, 2026-12-06). Do not run `factory.calibrate` until the real user ID is replaced.

**Done when:** a search for the ID under `benchmarks/` returns nothing, the notes state the rights status with its source, and the gate has passed on the new checksum.

### 2. P0: The evidence contains only the attacker

**Evidence**

| File | Rows | What is in it |
|---|---|---|
| Request log part 1 | 998 | One address |
| Request log part 2 | 9 | One address |
| Application log | 7 | One user |
| Database events | 38 | Four accounts, all part of the story |
| Cloud audit trail | 32,045 | Five columns, none linking to the application |

- The supplier's README says the logs are "the attacker's full session" and the database rows are those of the attacker accounts, the third account and the one business.
- The unfiltered logs no longer exist. The supplier's ticket notes 30-day retention and that an engineer saved these lines only.
- The upstream intake record flagged this as high severity (`cyber_pre_filtered_logs_no_benign_baseline`). The notes do not mention it.
- The reference solution shows the effect: it reads the attacker's address from the first row of part 1 and the business from the first ownership row.
- `task.toml` says the work "cannot be done by 1-click software". For these values it can.

**Change**

- Describe the task as what it is: reconstruction from a curated evidence bundle. Do not sell it as detection or scoping.
- Stop scoring values that only restate which rows were supplied: both addresses, the business ID, the window bounds and the request counts.
- Do not add made-up benign traffic to create a haystack unless Paul approves selling a composite (decision 3).

**Done when:** every scored value needs two sources combined or a reading of the code, and none can be read from one file's first row or a count.

### 3. P0: Half the reward needs no investigation, and the gate misses it

**Evidence**

I wrote an answer that never opens the database events and never decides who did what. It uses line counts, first and last rows, one function-name search, a directory listing, and the defaults printed in the instruction. The task's grader gives it **0.50**.

| Check passed by that answer | Weight | Where the values came from |
|---|---|---|
| `network_primary_session` | 0.10 | First row, last row and status counts of part 1 |
| `network_return_session` | 0.08 | First row and one count of part 2 |
| `root_cause_code_and_prs` | 0.14 | Printed resolver names, one search for the function, four names copied from it, every file in a two-file folder |
| `cloud_audit_assessment` | 0.10 | Row count, one label count, two printed defaults |
| `epistemic_limits` | 0.08 | Two printed defaults |

- The gate's probes are an empty workspace and an all-blank template. Neither tries anything.
- `epistemic_limits` is protected by a rule that one core check must pass first. `network_primary_session` counts as core, so line counting unlocks it.

**Change**

- Add this answer as a third probe with the 0.10 cap. The script is `docs/review_artifacts/cyber_ir_v1_probe.py`, answer A.
- Re-weight until it passes. Finding 2 removes most of the free values.

**Done when:** the probe scores 0.10 or less and the reference solution still scores 5 of 5.

### 4. P0: The answer sheet tells the story

**Evidence**

- The output format names two escalation routes, a super-admin event, a legitimate owner and an unauthorised claim that adds another user, a primary and a return address, `curl` requests, a case-insensitive role check, and a staff-role function.
- Five scored values are printed with the key's value: `vulnerable_resolvers`, `access_denied_event_count`, `infrastructure_compromise_evidenced`, and both `epistemic_limits` answers.
- A field note gives `RoleInternal`, one of the four constants asked for.
- The key for `origin_patch_files` is every file in the folder.
- The notes already suspect this (open question 1). It is the failure `docs/GET_UP_TO_SPEED.md` records from the first pilot: tasks that hand over the structure are passed by every model.

**Change**

- Ask what a lead would ask: what happened, who is affected, how was it possible, and what can this evidence not establish.
- Have the agent fill open lists it must populate itself, with nothing pre-named. For example: accounts with a classification and the supporting request IDs; unauthorised changes by request ID; code causes by file and function; open questions by location.
- Score the lists as sets, crediting correct items and penalising extra ones, with a cap on list length.
- Use `null` placeholders so no default can match the key.
- Drop `origin_patch_files` unless the supplier provides unrelated changes to mix in.

**Done when:** `instruction.md` contains no key value and no field that exists only because of the answer, and an answer made of the printed defaults scores 0.

### 5. P1: Three judgement calls are scored as one-word answers

The three are whether the third account can be shown to be the attacker's, whether the cloud trail shows compromise, and whether the attacker's reads can be determined. All three keys equal the default printed in the instruction.

**Evidence: the third account**

- The evidence map says no address or login links it to the attacker. The evidence holds more than that.
- Its survey answers are keyboard noise (`xm,bjkhmn`, `erfrgsv`), and its price filter has a minimum of 555 and a maximum of 55.
- It was created about two minutes before the business, and the attacker made it an owner about 14 minutes after it went quiet.
- The upstream intake record read this as "almost certainly linked".
- Its stated website, `ashmontsolutions.com`, shares a stem with the attacker's e-mail domain, `ashmontpartners.net`. **This link is fake.** I compared the two real domains in the original package and they are unrelated. The supplier's scrubbing tool gave them the same stem.
- The redaction pattern leaks the supplier's view: the attacker e-mails are kept, the third account's is `[redacted]`.

**Evidence: the cloud trail**

- The five staff events are a console sign-in and two remote shell sessions from 15:19 to 15:26. That is inside the attack window, shortly before the attacker's heaviest burst (328 successful calls between 15:50 and 16:05).
- The export has no user, source address or target, so it cannot show who that was.
- The key's "false" rests on the supplier's sentence that this "was routine work", which sits in an excluded README.
- The reference solution derives "false" by looking for identity, secrets and key-management events. Those services do not occur in the file, so that code can never return "true".

"Cannot be proven" and "no compromise shown" are defensible keys under a strict reading. The problem is that a true/false cannot separate a model that weighed these clues from one that left the default.

**Change**

- Follow rule 5 of the brief: drop the three booleans, and credit flags instead. Each flag names a location and an issue, is scored by location, and the list is capped.
- Re-run our de-identification pass without stem collisions. The collision is ours; the supplier's original does not have it (checked 2026-12-06). Do not hand-edit it silently. Until then, list the collision under `known_ambiguities`.
- Add each clue above to the evidence map with one line on why it is not decisive.

**Done when:** no scored boolean has a key equal to the blank template's value, and the evidence map accounts for every clue listed here.

### 6. P1: All-or-nothing checks punish form, and failures cannot be diagnosed

**Evidence**

Each row is an otherwise perfect answer with one change, scored by the task's grader.

| Change to a perfect answer | Reward |
|---|---|
| Function written `UserClaims.HasRole` | 0.86 |
| Constants written as the code writes them, `model.RoleInternal` | 0.86 |
| Window starts at the first sign-in request (10:55:45), not the first request | 0.90 |
| Third account also listed as escalated | 0.88 |
| Shell sessions judged as possible compromise | 0.90 |
| Third account judged to be the attacker's | 0.92 |

- The report records pass or fail per check, not per value. A failed seven-value check does not say which value missed, so the per-value consensus report in rule 7 of the brief cannot be built.
- Several terms are not defined in the instruction: the "window", what counts as a staff-user event, what counts as a `curl` request.
- The request log has two time fields. `time` is the second the request finished and `fields.time` is when it started. They differ in 140 of 998 rows. The keyed timestamps agree under both, by luck.
- The list-length penalty sits inside the second account's check, so an extra account costs the points for a different, correct account.

**Change**

- Write one row per scored value to the report: submitted, expected, pass.
- Accept receiver-qualified and package-qualified names.
- Define each term in the instruction, or stop scoring it.
- Make list length its own rule.
- Record the start-plus-latency join in the evidence map as the derivation, and name which time field the key uses.

**Done when:** each variant above scores 1.00 or the instruction makes it clearly wrong, and a per-value report can be produced from saved runs.

### 7. P2: Claims in the notes that are stronger than the evidence

| Claim in `AUDIT_NOTES.md` | What the files show |
|---|---|
| "Zero answer leakage" | The scan covered five strings. Still present: one log file per address, the supplier's `actor_type` label column, and the redaction pattern. |
| "All strictly mapped" | `factory.verify` confirms map entries exist and point to real files. It does not test derivations. For the three judgement values the reference solution's logic was chosen to produce the key. |
| `human_time_estimate_min = 90` | No source. |
| Calibrate at one run per model across 8 models | One run per model cannot support a verdict (finding 5 of the pipeline review). |
| Exactly two vulnerable resolvers | True for the code supplied. The real fix closed a third path, deal-contact creation, whose code is not in the evidence. Note it in the map. |
| `INTERNAL` is a recognised staff role | Inferred from the constant's name. The file that defines the constants is not in the evidence. Record the assumption. |

## A better cut for this world

The timeline is the weakest slice of this package, because the supplier had already done the searching. Four other slices are stronger, and two need no new data. All of them are one world, so under rule 9 of the brief they count once.

| Slice | The task | Where the key comes from | Status |
|---|---|---|---|
| Cleanup check | Given the state after the fix and the cleanup record, say what is still open. | The ownership row for the third account is still active in the supplier's 2026-11-28 export. The cleanup record never mentions it. | Buildable now from excluded files |
| Account audit | Four outside accounts hold staff roles. Sort them into self-granted, and needs staff confirmation. | Role-change events exist for two. The other two hold roles in the normal lowercase form with no events. | Buildable now. Restore the two older accounts under neutral IDs instead of omitting them |
| Change review | Review the December 2023 change as a normal code review, with no mention of an incident. | The change makes profile edits save caller-supplied roles with no allow-list. | Needs 10 to 20 unrelated changes as controls. The upstream record says about 125 exist |
| Fix review | Given the ticket's five requirements and a version of the fix with one requirement broken, say which. | By construction: we plant the break. | Buildable by reading. Proof needs the compilable code |
| Working patch | Write the fix so the supplier's tests pass. | The supplier's tests. | Blocked on compilable code, as the notes say |

The two older accounts are the only harmless lookalikes in the package. Omitting them "to avoid label spoiler" removed the one place a model could be wrong in an interesting way.

The upstream record's advice still stands: one incident cannot carry a cyber benchmark, and this supplier's value is its code-change history.

## Your open question 1: will it saturate?

My prediction, not a measurement: models will earn the first half freely and most of the second half, because it is four role lists and one claim row. They will lose points mainly on form and on undefined terms. In a table of one run per model that would look like a spread between models, and it would be noise. Fix findings 1, 3, 4 and 6 before spending on runs.

## Supplier asks to add to section 5 of the notes

1. Withdrawn (2026-12-06). Paul confirmed we hold full legal rights to this data, so no rights ask goes to the supplier.
2. Not a supplier ask (corrected 2026-12-06). The colliding pseudonyms, the spaces inside identifiers and hostnames, and the altered browser version were introduced by our own de-identification pass; the supplier's original has none of them. Fix that pass on our side, and have it replace the real user ID as well.
3. Ten to twenty merged authorisation changes with tests, to act as controls.
4. The staff-tool audit rows for the two older staff-role accounts.
5. A heads-up: their 2026-11-28 export still shows the third account as an owner of the customer's business.

## Order of work

1. Replace the real user ID and record the rights status (finding 1). Nothing leaves the machine before this.
2. Add the file-statistics probe to the gate and watch it fail (finding 3).
3. Rewrite the instruction and output format (finding 4), drop the free values (finding 2), and move the judgement calls to flags (finding 5).
4. Add per-value reporting and the tolerance fixes (finding 6), then re-gate.
5. Build the cleanup check and the account audit from the files already on disk.
6. Calibrate only after Paul's decisions below.

## Decisions needed from Paul

1. **Rights. Answered 2026-12-06:** Paul confirmed we hold full legal rights to this data. Calibration no longer waits on rights; it waits on the real user ID being replaced (finding 1).
2. **Keep or park ir-01.** I recommend keeping it after the fixes, as one low-weight slice of a single world.
3. **Composite evidence.** May we mix real attacker rows with benign traffic from another source, if the datasheet says so? I recommend no for now.

## Appendix: reproducing the numbers

Run from the repo root. The script reads the task and writes only to the output folder you name.

```bash
python3 -I docs/review_artifacts/cyber_ir_v1_probe.py benchmarks/cyber-ir-v1/ir-01-forensic-reconstruction <output folder>
```

It prints:

- Answer A (file statistics only): reward 0.50.
- The reviewer's independent re-derivation: reward 1.00.
- The six variants in finding 6.
- The join precision for the keyed events, and the count of rows where the two time fields differ.

Other figures:

| Figure | How to reproduce |
|---|---|
| One address per request log; four accounts in 38 events | Count distinct `remote_ip` and `actor_id` values. |
| Real user ID | Search for the `e82feb23` ID in the supplier's scrubbed package (7 lines) and in the task evidence (15 lines). The upstream original is at `~/Projects/rl_environments/company_data/cyber_incident/`. |
| Staff events and timing | Filter the audit trail on `actor_type == staff-user`. |
| Attacker burst | Count successful `POST /query` rows in part 1 from 15:50 to 16:05. |
| Fake domain link | Compare the URL host and the e-mail domains in the original package's event file. Do not copy the real values into this repo. |
