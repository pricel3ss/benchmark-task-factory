# Task design brief: score only what the inputs determine

**Written:** 2026-12-05. **For:** the agent building this repo, and Paul.

**Companion to** `docs/REVIEW_SCORING_PIPELINE.md`. That review asks whether our scoring machinery can be trusted. This brief asks the earlier question: what should a task be, so that a score on it means something.

**Internal only.** This file names a supplier and quotes figures from its sample material, which we hold under a confidentiality undertaking. Keep it out of buyer packs and out of any public repo.

---

## Bottom line

We hold three sample tasks built by one supplier, Esskay Data: two joist takeoff tasks on one warehouse, and one private-equity modelling task ("Beaver Dam"). All three share a design: withhold the professional's real output and ask the agent to reproduce it.

The raw material is the valuable part. The jobs are real and private, and the professional's output exists. The design is the weak part. The professional's output depends on things the agent is never given, so a low score cannot separate "the model cannot do this work" from "the inputs do not contain this answer". In the one task with saved runs, all three models followed the workbook they were handed and were marked wrong for it.

**The change this brief asks for:** keep the real job as the world, and stop using the professional's output as the answer sheet. Give the agent the complete real artifact and pose a change, a what-if or a set of planted errors. Compute the key by applying that change to the artifact with a script. Every scored value then follows from files the agent can open, and one world yields many tasks whose difficulty we control.

Nine rules follow. Each has the reason, what to build, and a test that tells you it is done. The code they need is listed under "Changes requested in this repo".

## Terms used here

| Term | Meaning |
|---|---|
| World | One real job or deal and all of its files |
| Key | The expected values the grader compares an answer to |
| Scored value | One entry in the key that contributes to the reward |
| Reproduction task | The professional's final output is withheld and the agent must recreate it |
| Computed-key task | The agent gets the complete artifact plus a posed change; a script applies the change to the artifact to produce the key |
| Shortcut answer | An answer that needs no real work: empty, the input copied back, or the same general notes on every member |

## What was and was not checked

| Checked | Not checked |
|---|---|
| Joist tasks: instructions, grading notes, judge config, test script, key statistics, the helper's scoring formula | Any model run or judge run. Nothing was sent to a model provider |
| Beaver Dam: instructions, key, grading notes, both starter workbooks, three saved runs with their notes and miss tables | The financial model was not rebuilt, so I cannot say which reading of any input is correct |
| Beaver Dam grader read in full and rerun: it reproduces the supplier's scores (32, 32, 36), gives 100 for the reference and 0 for an empty answer | No engineering check of the joist key. The joist helper was read, not run |
| Text layer of the 93-page joist drawing set | 36 of the 93 pages are images with no text, so "not in the text" does not mean "not on the drawing" |
| The supplier's four brochures (claims only) | The supplier's dental, debt-sizing, corporate-model and surveying tasks are not on disk |

So the keys are **not shown to be wrong**. They are not shown to follow from the inputs. The rules below exist to settle that before a task ships.

---

## What the samples show

### Worth keeping

1. **Real private jobs with the professional's real output.** Nothing public, nothing memorised.
2. **Code decides the reward (Beaver Dam).** `grade.py` writes `reward.json`. The optional judge writes a separate file and never replaces it.
3. **Companion gates (Beaver Dam).** An IRR or yield scores only if that engine's 2018 EBITDA or 20-year maintenance total is also within tolerance. A lucky number does not score.
4. **Accepted readings are written down (Beaver Dam).** Each alternate value is listed with its reason, and the notes say "Combinations of these readings are not keyed."
5. **Leak check at build time (Beaver Dam).** The environment build fails if a withheld file is among the inputs, checked by name and SHA-256.
6. **A miss table per run (Beaver Dam).** Each missed key is marked as a first wrong step or a knock-on of an earlier one.

### Problems

**P1. The models followed the inputs and were marked wrong.** The GE starter workbook's inflation row (`Assumptions` row 76) is flat at 1.0. The Rolls-Royce starter's same row rises about 2% a year from January 2016. The key, taken from a withheld lender workbook, inflates GE prices at 2%. All three models kept the GE row as given. The supplier's results note calls this "the one root miss all three share". Its miss table traces six of Opus's twelve listed misses to that row, and the break-even price in part.

**P2. Two model families agree with each other against the key.** Opus 5.5 and GPT-5.6 Sol report the same four yields to six figures (for example `rr_yield_5y` 0.134556 in both). The key marks all four wrong. The supplier's miss table gives Sol's cause as a merchant revenue reading and Opus's as "RR workbook not traced yet", for the identical number. Using each key's own tolerance, at least two models agree with each other and miss the key on 11 of 21 scored keys.

**P3. The decision is not scored, and flagging earns nothing.** The task asks which engine to recommend. All three models chose Rolls-Royce; the key says GE; the key is unscored. Opus's notes point out that the Rolls-Royce escalation row rises 2% a year while GE's is flat, and call it "the most important assumption to confirm". The grader gives no credit for that. The instruction says to put null where a number cannot be supported, but null and a wrong number both score zero.

**P4. The key moved after the runs.** The runs are dated 24 November. The GE hedge keys were changed on 28 November, which the results note says is "the whole of" two models' score change. The shipped miss table still carries the old expected values on seven fields.

**P5. The joist score is one LLM judge's opinion.** The reward is the judge's 0–1 output. The judge is told the code helper's numbers "are a starting point; you decide the final score". The helper counts a note only on a word-for-word match. The package has no reference solution and no saved runs.

**P6. Most of the joist key is repetition.** In the all-loads task, 582 of 667 expected notes (87%) are six strings repeated on all 97 joists. By the helper's formula, an answer holding only those six notes on every joist would get an F1 of 0.93 if worded as the key words them. I computed that from the formula; nobody has run it, and the judge may score it differently. The distributed-loads task's key is contained in the all-loads key, so the two tasks are not independent.

**P7. The joist key puts supplier values above derived ones.** The grading notes say: "Require the accepted supplier values. Independently checked estimates do not replace them." The key gives snow drift in pounds per foot (250, 350, 400). The drawing text gives it in pounds per square foot over a width. The key may be derivable from joist spacing; I did not find the spacing in the text layer.

**P8. The evidence and the package are thin.** Beaver Dam has one run per model, made in Cursor at different effort settings, not in the container being sold. The archive cannot be built: the 111-file data room is missing and the Dockerfile refuses to build without it. `solution/solve.sh` copies a stored answer file, which shows the grader accepts the key but not that the key can be reached.

---

## The rules

### 1. Compute the key from the real artifact

**Why.** P1, P2, P7. When the key is someone's withheld output, any choice that person made outside the files becomes a scored value the agent cannot reach.

**Build.** Prefer task types in this order:

1. **Real revision.** Where the archive holds version N, the request that changed it (an RFI, an addendum, a lender comment) and version N+1: give the agent version N and the request, and score against the change to N+1. The answer is real and the request states what changes. The Merif CAD pack already has this shape: `cad-ecn-td-36355-revb` gives the rev A drawing and the change notice, and scores against rev B.
2. **Posed change or what-if.** Give the complete artifact, pose a change, compute the key by script.
3. **Planted errors.** Break a known number of things in the complete artifact and ask the agent to find and repair them. The key is the list of planted locations plus the restored outputs. Use error types the world really contains (P1's flat inflation row is one).
4. **Reconcile.** Give two real documents that disagree. The key is the computed list of differences.
5. **Reproduction**, only where rule 2 passes for every scored value.

Write one generator script per world. It takes the artifact and a change spec and writes the instruction, the inputs, the key and the evidence map. Recalculate spreadsheets headless in LibreOffice; the supplier already produces its key that way.

Starting from a working artifact is easier than rebuilding one. Restore difficulty with chained changes, planted errors and the size of the file set, then measure it. Do not assume it.

**Done when.** For one world, the generator emits five or more variants, and for each variant `solution/solve.sh` reproduces the key inside the agent image (rule 8).

### 2. Every scored value has a source

**Why.** P1, P7, P8.

**Build.** Add `tests/evidence_map.json`. For each scored value it lists the input files and locations it comes from (page, or sheet and cell), all under `environment/`, and a one-line derivation. A value with no entry moves to `unscored`.

The mechanical proof is the reference solution. `solution/solve.sh` must compute the answer from the files in `environment/` alone. A solution that copies a stored answer proves nothing about reachability.

**Done when.** `factory.verify` fails a task that has a scored value with no entry, or an entry pointing outside `environment/`, and warns when `solution/` ships a ready-made answer file.

### 3. One reading, or every reading

**Why.** P1, P2. The supplier's alternates (worth keeping, item 4) are the right idea applied after the fact.

**Build.** When the inputs support more than one reading, pick one of three treatments and record it in `grader_context.md`:

- **Remove it.** Fix the inputs or the instruction so one reading remains. For a computed-key task this is usually possible.
- **Key every reading.** Each reading is a whole, consistent answer set. Score against the best-matching set. Never mix values across sets.
- **Make it a trap.** The correct behaviour is to flag it (rule 5).

Never silently adopt the professional's reading. `docs/SPEC_STANDARD.md` §2 asks for "premise traps": keep them, but every trap must be listed in the key with its location. An unlisted trap is an unkeyed ambiguity.

**Done when.** Each task lists its known ambiguities with the treatment chosen, and a test answer built from each accepted reading scores full marks on the values that reading covers.

### 4. Code decides the reward

**Why.** P5.

**Build.** The answer is structured data and `grade.py` scores it. A judge may run beside it and write its own file. It never sets `reward.json` for a numeric or structured answer. For load notes, the answer is fields (kind, magnitude, unit, chord, position, load case, members), matched with tolerances. It is not sentences matched word for word.

Where a deliverable really is free text, review finding 14 applies in full: a reliability check, atomic criteria and three judge families.

**Done when.** A re-cut joist task takes its reward from code, and two correct answers with different wording score the same.

### 5. Score the decision and credit flags

**Why.** P3.

**Build.**

- Score the decision the task asks for. Gate it on its supporting numbers, as the supplier gates IRR on EBITDA, so a guess cannot score.
- Let the answer carry a `flags` list of `{location, issue}`. The grader holds the known ambiguities and planted errors by location and gives credit per hit. Above a stated number of flags, flag credit is zero, so listing every row does not pay. No LLM is needed.
- A null scores zero and never less. Credit for doubt comes from the flag list.

**Done when.** Three probe answers behave as follows: the right decision with wrong numbers scores zero on the decision; flags on every row score zero flag credit; the reference flags score full flag credit.

### 6. Weight by distinct decisions and cap shortcuts

**Why.** P6.

**Build.** Score a rule that applies to every member once. Score member-specific assignments separately, as precision and recall over (member, value) pairs. For every task, write shortcut answers into `probes/`, using the `probes/probes.json` schema from review finding 3 with `expect` read as a maximum reward:

- empty answer
- the input copied back unchanged
- the general notes on every member, or the most common value everywhere
- the starter file's cached outputs

Suggested cap: 0.10. Show the best shortcut's reward beside the task's results on the scorecard (review finding 17).

**Done when.** `factory.gate` runs the probes and fails a task when any shortcut exceeds its cap.

### 7. Freeze the key, then check consensus

**Why.** P2, P4.

**Build.**

- The key is frozen before the first model run. A key change is a new task version: old trials are not mixed with new ones (review finding 10) and miss tables are regenerated.
- `grade.py` writes one row per scored value (name, submitted value, hit or miss) to `reward_detail.json`.
- After calibration, report every scored value where two or more model families agree with each other within the key's tolerance and miss the key. Mark it `HOLD`. Group held values by shared source in the evidence map, so one root cause is reviewed once.
- A person who did not write the key re-derives each held value from the agent's inputs only. There are three outcomes. Key wrong: fix it, new version, rerun. Inputs ambiguous: apply rule 3. Models wrong: record the derivation in the evidence map and keep the key.

Consensus triggers a review. It never changes a key. Moving keys toward what models output would make the benchmark measure agreement with models.

**Done when.** Run on the three saved Beaver Dam answers, the report holds 11 of 21 scored values, including the four yields in P2.

### 8. The package builds and proves itself in its own container

**Why.** P8.

**Build.** A task is not evidence until all of these hold:

- The image builds from the delivered archive on a clean machine, with every input present.
- The gate passes: computing solution 5 of 5, empty answer zero, every shortcut probe under its cap.
- Model results come from the shipped container, with harness, version and effort recorded (review finding 11), and enough valid trials for a verdict under review finding 5. One run per model supports no claim.
- Results from any other setting, such as a chat IDE, are labelled as anecdotes and kept off the scorecard.

**Done when.** A task's scorecard can be regenerated from a clean checkout with one command, and it refuses to print a verdict from fewer trials than finding 5 requires.

### 9. Count by world

**Why.** P6. Variants cut from one world share inputs and failure causes.

**Build.** Report results per world with its tasks nested under it. A pack's headline number is worlds, with tasks per world stated. A task whose key is contained in another's counts once. The public and private split in `docs/SPEC_STANDARD.md` §2 is made by world, never by task.

**Done when.** `factory.verify` flags a task whose key is a subset of another task's key in the same world, and the pack manifest lists worlds first.

---

## The two samples, re-cut

| | As supplied | Under these rules |
|---|---|---|
| **Beaver Dam** | Rebuild two corrupted models to match withheld lender workbooks | Give both complete models and the data room. Pose changes (EPC price up 10%, start date slips three months, hedge term shortened) and compute the new IRR and yields by recalculation |
| Planted errors | None; the starter's flat inflation row is an unlisted trap | Plant it deliberately, with the self-referencing maintenance row and the 60- versus 67-month hedge count that the grading notes already describe. Score finding and repairing them |
| Decision | Engine choice unscored | Scored, gated on both engines' base numbers |
| **Joist** | Recreate the supplier's load notes; an LLM judge scores them | Structured load records scored in code |
| Global rules | Six notes × 97 joists = 87% of the key | Each general-note rule scored once, plus which members it applies to |
| Local loads | Supplier's values in pounds per foot | Scored only where the evidence map shows the derivation; otherwise supply the supplier's calculation sheet as an input or drop the value |
| More tasks from the same world | Distributed loads as a subset of all loads | An addendum task ("drift changes from 47 to 60 psf over 21 ft: update the affected joists") and a review task (a completed takeoff with altered entries to find) |

## Changes requested in this repo

| Where | Change | Rule |
|---|---|---|
| `docs/SPEC_STANDARD.md` §2 | Add "every scored value follows from agent-visible inputs". Require traps to be listed in the key. Make the public/private split by world | 1, 3, 9 |
| `docs/HARDENING_CHECKLIST.md` | New section "Key validity": evidence map complete, computing solution, ambiguities listed, shortcut probes, key frozen | 2, 3, 6, 7 |
| Both templates | Add `tests/evidence_map.json`, a `flags` field and a gated decision value in `grade.py`, per-value rows in `reward_detail.json`, a `probes/` folder, and a `solve.sh` stub that computes | 2, 5, 6, 7 |
| `factory/verify.py` | Evidence-map checks; warn on a stored answer in `solution/`; warn when a few repeated values make up most of a key; flag subset keys within a world | 2, 6, 9 |
| `factory/gate.py` | Run `probes/probes.json` with a maximum reward per probe. It runs the oracle and the no-op today and has no probe support | 6, 8 |
| `factory/calibrate.py` | Per-value consensus report with `HOLD`; results grouped by world | 7, 9 |
| New `factory/generate.py` (or one script per world) | Change spec in; instruction, inputs, key and evidence map out | 1 |

## Suggested order of work

1. Evidence map and its `verify` checks (rule 2). Cheap, and it tells us which existing values are reachable.
2. Shortcut probes in the gate (rule 6).
3. Per-value detail and the consensus report (rule 7). Test it on the saved Beaver Dam answers before any spend.
4. One generator for one world (rule 1), with flags and a scored decision (rule 5).
5. First calibration of generated variants under the review's sample-size rule (rule 8).

## Decisions needed from Paul

1. **Reproduction tasks:** allowed where every scored value has a source (recommended), or dropped entirely?
2. **Supplier ask:** do we go back to Esskay for the complete workbooks, the data room and a source for each keyed value before taking this further? Rule 1 needs the complete artifacts.
3. **Doubt:** credit through the flag list only (recommended), or also make a wrong number cost more than a null?
4. **Counting:** how many variants per world count as separate tasks when we price a pack?

---

## Appendix: reproducing the evidence

The joist sample is in `task_samples/example_rl_data/joist-06-supply-warehouse/`. The Beaver Dam archive is in the upstream repo, not here: `~/Projects/rl_environments/company_data/client_data_run_2026-12-01/Client Data Uploads/Beaver Dam - Engine Benchmark (supplier unconfirmed)/3-beaver-engines.zip`. Unpack it and its nested zips into an empty scratch folder outside this repo. Keep scripts in a different folder and run Python with `-I`.

```text
P1  openpyxl, data_only: inputs/IMG_project_model_{GE,RR}_Feb16_STARTER.xlsx, sheet Assumptions, row 76
    -> GE: all 1.  RR: 1 through 2015, then 1.0549, 1.0567, ... from Jan 2016
P2  compare runs/{opus-t1,sol-t1,gemini-t1}/answer.json against tests/expected.json,
    keys stored as [expected, mode, tolerance, [alternates]]
    -> two or more runs agree within tolerance and miss the key on 11 of 21 keys
    -> opus-t1 and sol-t1 identical to six figures on ge_yield_5y, ge_yield_10y, rr_yield_5y, rr_yield_10y
    -> misses.csv cause for rr_yield_5y: opus "RR workbook not traced yet", sol "merchant revenue ~5% above the room's"
P3  engine_choice is RR in all three answer.json files; listed under "unscored" in expected.json
    Results/Drive dev runs (beaver)/runs/rehearsal/opus-5-5/notes.md, section "Starter inconsistencies"
    (that run's answer.json is identical to runs/opus-t1/answer.json)
P4  Results/RESULTS - 3-beaver-engines.md: runs 24 November, re-key 28 November
    runs/opus-t1/misses.csv "expected" differs from expected.json on 7 fields
P5  joist tests/test.sh, judge.toml, judge.md; no solution/ folder in either task
P6  count strings in tests/takeoff.json of the all-loads task: 667 notes, 582 in six strings x 97 joists
    helper formula (tests/grade.py): F1 = 2 x right / (expected + reported) over all notes
    -> 2 x 582 / (667 + 582) = 0.93
P7  tests/grader_context.md, K-SUPPLIER-AUTHORITY; drawing text: sheet S1 general notes, sheet S2.4 roof plan
P8  environment/Dockerfile data-room check; solution/solve.sh;
    Results/Drive dev runs (beaver)/pack.txt and each run's run.yaml (harness Cursor; effort medium, high, high)
Grader check: python3 -I tests/grade.py <folder holding answer.json> --reward <out file>
    -> reward 0.32, 0.32, 0.36 for the saved answers; 1.0 for the reference; 0.0 for the empty template
```
