# Field Notes: Lender Deal Rooms and Workbook Tasks (Dec 2026)

> **What this is.** Findings from the `lender-deals-v1` session of 2026-12-06 (some records carry
> 2026-12-07 UTC times), written by that session's builder at Paul's request. It covers the first
> finance data rooms brought into this repo, the work on running Excel models without Excel, one
> built task and its review, the run backends, and the spend rules that came out of the day.
>
> **How to read the claims.** A figure is measured or read from a file in this repo unless it is
> marked *estimate* (nobody measured it) or *study figure* (a reviewing agent reported it and the
> builder did not repeat it). Evidence and full detail:
> [`benchmarks/lender-deals-v1/README.md`](../benchmarks/lender-deals-v1/README.md),
> [`benchmarks/lender-deals-v1/REVIEW_2026-12-06.md`](../benchmarks/lender-deals-v1/REVIEW_2026-12-06.md),
> [`reports/Emulating Excel for agent environments.md`](<../reports/Emulating Excel for agent environments.md>),
> `research_notes/Emulating Excel for agent environments/fidelity_test/RESULTS.md`,
> `runs/charlotte-01-review/`, `runs/nashville-01-study/` (the `runs/` folders are local only).
>
> **Internal only.** It names a supplier's deals by city. Individuals' names are left out on purpose.

---

## 0. Ten things to carry forward

1. **A long job is a world, not a task.** Cut it into small step tasks that each pass the value
   gate, plus one long-horizon task. Never propose a list of long tasks (section 2).
2. **Study a room three ways before planning anything:** the documents and the decision, the chain
   of model versions, and the final model against its documents. Then repeat for yourself the
   figures the plan rests on (section 1).
3. **Documents determine only a small share of a lender model's typed inputs:** 397 of 3,501 in
   one room, 200 of 4,858 in the other. Score those. Hand over or leave out the rest.
4. **A lender's real "final" file is not a clean answer key.** It carries the lender's own errors
   and stale labels, and may have been saved months after the event it is named for. Compute the
   key from the documents the agent is given (section 4).
5. **Excel is not needed in the environment.** A pinned headless LibreOffice reproduces Excel's
   stored results on these models once a short list of Excel-only behaviours is patched. Test
   every workbook against its own stored values first; it costs nothing (section 3).
6. **Have someone who did not write the grader attack it before any model is paid for.** The
   builder's 23-case self-test missed two ways to score 1.0 without doing the work. An
   independent reviewing agent found both in about twenty minutes (section 4).
7. **A request that lists the changes is data entry.** Agents finished in 6 to 17 minutes and
   every one that finished entered every requested figure correctly (section 5).
8. **A grader changed after seeing model answers produces no result.** The honest numbers for the
   built task are "0 of 4 as run" and "not yet measured" (section 5).
9. **Spend in stages:** build, attack and gate for free; a free dry run; one cheap model with a
   hard stop; only then three providers. Observed rate: about \$0.50 to \$0.65 per agent-minute at
   high effort (section 6).
10. **Check all three OpenRouter limits before a paid run, and say which one binds.** When credit
    runs short the refusal looks like a rate limit and Harbor restarts the trial at your cost
    (section 8). Modal is the backend; it is the only one that ran the task as written (section 7).
11. **NEVER pre-filter, cherry-pick, or PII-scrub cleared-rights deal rooms down to 1 folder / 100 files for a `250 MB` cap (Dec 7 Knoxville Post-Mortem).**
    Pruning Knoxville's `4.27 GB` / `2,671`-file business archive down to `103` files inside `Asset Sale/` deleted the exact real-world cross-era distractors (`2018` vs `2025` Closing Statements, PSAs, KUB bills, WM contracts, 71 `.xlsm` models, 163 lender docs, wrong-property decoys) and caused 100% saturation. On cleared-rights deal rooms (`raw_data/private_investing_deals/`), we have full rights — **do NOT strip PII/HR/tax/lender files**. Strip **only** strictly `> T0` future files (and optionally raw `.jpg/.mp4/.psd` photo dumps) and keep **every `<= T0` business folder intact** (Modal caches multi-GB images once).
12. **Zero-Spoiler Blind Executive Prompts (`<= 300` words prose) + Neutral Sign-Offs.**
    Never put cell-by-cell fill-in tables (`C7:C53`), trap-naming JSON keys (`double_counted_asset_account_count`, `page3_transfer_tax_re_price_label_typo_usd`), or closed `allowed_flags` menus in `instruction.md`. Grade bottom-line workbook truth + orthogonal Tickmark perturbations + zero collateral damage + concise neutral executive sign-off (`<= 6` fields). See [`ANTI_SATURATION_AND_DATAROOM_POSTMORTEM.md`](ANTI_SATURATION_AND_DATAROOM_POSTMORTEM.md).
13. **Canary-First IRT Before Batch-Building.**
    Never batch-build 5–29 tasks from one template before running **1 canary task** on 2–3 frontier models (`$2–$5`) to confirm **20%–65% IN-BAND** difficulty.
14. **Warm Cold Modal Images Once (`--agent nop --n-concurrent 1`) + Pack Multi-GB Datarooms as Sequential `300 MB` Layers.**
    Launching 5 concurrent cold builds against an uncached Modal Dockerfile triggers gRPC `StreamTerminatedError: Connection lost`, and `COPY dataroom/` on `2,700+` files or a single `4 GB` `.tar` can drop mid-upload. Pack multi-GB datarooms via `COPYFILE_DISABLE=1 tar -cf - -C environment/dataroom . | gzip -1 | split -b 300m - environment/dataroom_parts/part_` (with `dataroom/` in `.dockerignore`), emit one `COPY dataroom_parts/part_XX` per layer so Modal uploads sequentially and permanently caches each `300 MB` chunk, extract + `sha256sum` inside one `RUN` step, and warm once with `nop` (`--n-concurrent 1`) before `factory.gate` (`oracle x5`).
15. **Hard OpenRouter Credit Floor (`>= $5.00`) & Low In-Flight Concurrency.**
    Even `1×1` sequential calls hit OpenRouter `HTTP 402 in_flight_budget_exhausted` once remaining credits drop below `~$4–$5`. Cap concurrency (`--max-parallel-models 2 --n-concurrent 2`, or `1×1` when balance `< $30`) and check `/api/v1/credits` pre-flight (enforced in `factory/calibrate.py`).

---

## 1. Deal rooms as a source

### 1.1 The three rooms

`raw_data/private_investing_deals` holds three deal rooms from one real-estate private-credit
lender. Paul confirmed full rights and waived de-identification for this dataset on 2026-12-06, so
tasks are built from the files as received.

| Room | Where | What it is | State |
|---|---|---|---|
| Charlotte | `raw_data/unpacked/private_investing_deals/h2_charlotte_uptown` | Hotel bridge loan that closed in January 2024, with monthly reporting from January 2024 to September 2026 and a maturity in February 2027 | One task built and reviewed: not ready to submit. Nine-slice plan written, then parked: Paul moved the work to Nashville |
| Nashville | `raw_data/unpacked/private_investing_deals/hiex_nashville_west_end` (33 files, 47 MB) | Hotel bridge loan still in underwriting in autumn 2026, with five versions of the lender's model | Studied. Cut into six steps and one long-horizon task. Nothing built |
| Sacramento | `raw_data/private_investing_deals/2101 J Street - Sacramento, CA` (163 files) | C-PACE construction financing | Manifest only. Its model was run through the recalculation test (section 3.2) |

### 1.2 The three-study method

Before planning tasks from a room, send three reviewing agents through it separately, each with
its own question, and give none of them the builder's conclusions:

1. **Documents and decision.** What is each file, what does the deal turn on, what decision is
   open, and does the room record what was decided?
2. **Chain of model versions.** Put the versions in true order, diff each step cell by cell, and
   classify every changed input: set by a document in the room, the lender's judgment, a data
   feed, or no source.
3. **Final model against its documents.** Classify every typed constant in the final model the
   same way, and tie the document-determined ones cell by cell.

The builder then repeats the figures the plan will rest on with its own scripts and marks each
statement "re-checked" or leaves it as the study reported it. Outputs: `runs/charlotte-01-review/`
(`audit/`, `chain/`, `am/`, `tieout/`, `mine/`) and `runs/nashville-01-study/` (`docs/`, `chain/`,
`tieout/`, `mine/`).

### 1.3 What the studies found

**Only a small share of a model is determined by documents.**

| | Charlotte final model | Nashville final model |
|---|---:|---:|
| Typed constants | 3,501 | 4,858 |
| Set by a document in the room | about 397 | 200 |
| Lender's judgment | 106 | 107 |
| Data feed or residue from other deals | 2,806 | 4,087 |
| No source in the room | 192 | 464 |

This rules out "underwrite the deal from the broker package" as a scored task: most inputs have
no source the agent can be held to. It points instead at the blocks that do tie (operating
history, market report, appraisal forecast, cost and sources and uses).

**Only some model revisions have a document behind them.** In the Nashville chain of five
versions, three of the four steps are re-pricing (loan amount, spread, floor, reserve) with no
document in the room. One step is a real revision: 452 changed inputs, of which 61 are set by two
documents that arrived (the October market report and the October profit and loss), 6 are the
lender's judgment and 385 are a forward curve with no source. The lender's own next version agrees
with the documents on all 61. That step is the best real-revision task in the room. In Charlotte
the longest run of document-traceable revisions is 216 input cells from 5 documents (*study
figure*; about 3.5 to 4.5 analyst hours, *estimate*).

**A real lender's model disagrees with its own documents, and that is the best material.**

- Charlotte: the final model follows a superseded appraisal (\$52.8M as-is and \$61.2M stabilized in
  the model; \$55.0M and \$62.9M in the final appraisal, re-checked). About 45 cells disagree with
  their sources in all (*study figure*).
- Nashville: the loan in the lender's final model (\$42.0M) is over both limits the model itself
  states, 66.1% of value against 65% and 70.2% of cost against 70%. The 65% test is labelled as on
  the appraiser's stabilized value, but the appraised values were never entered, so the formula
  falls back to the lender's own value. Cost is \$59,820,724 in the model and \$54,157,724 in the
  only cost document; on the documented cost the loan is 77.55%. All re-checked.
- Nashville's documents also disagree with each other: three versions of the books restate the
  same months (27 cells differ between an October export and a November one), the appraisal holds two
  forecasts and its value rests on the one the model does not carry, there are three borrower
  projections and three figures for the debt to be repaid.

These cut two ways. They break a naive "restore the planted errors" task, because an honest agent
would repair the real ones too. And they are what a paid professional is actually there to find.

**File names and dates mislead.** The date in a model's file name is when the file was started;
the contents are as of the last save. Nashville's two files named for November 5 were both saved
on November 16 and one is a side scenario. Charlotte's "January 9 final" was last saved on
2024-07-15, and a same-named copy saved in February still held December figures. Read the
last-saved stamp before telling a story about what a version is.

**Rooms lack things a task needs.** No forward curve source in either room. No index-rate table
(needed to audit interest charged). In Nashville no term sheet, loan documents or payoff letter,
and no record of what the lender decided. Rule used: what no document carries is handed to the
agent in the request and listed in the evidence map as given, never scored as something to find.
Where no decision is recorded, the key is computed on stated bases, not on "what the lender did".

**Traps occur naturally.** Charlotte: the term sheet and the loan agreement define a reserve
deduction differently; a file named as a trailing-twelve-month statement is not one; a balance
sheet filed as September is August's; three months have no file of their own. Nashville: see
above. None of these had to be planted.

### 1.4 Handling

- *(Superseded Dec 7, 2026 for cleared-rights rooms in `raw_data/private_investing_deals/` — see Item 11 above)*: Early Charlotte/Nashville drafts omitted guarantors' personal records, but Paul confirmed we hold **full legal rights** to `raw_data/private_investing_deals/`. On cleared-rights rooms, **do NOT scrub/strip PII, HR, tax, or lender folders** — preserve the full unpruned `<= T0` deal room intact (stripping only strictly post-`T0` files and zero-signal raw photo/video dumps if needed).
- Read supplier files with `/opt/anaconda3/bin/python3 -I -B`, scripts kept outside the data
  folders, paths passed as arguments.

---

## 2. Slicing: one world, several step tasks, one long-horizon task

Paul's correction on 2026-12-06, after the builder ranked whole 8 to 24 hour jobs as single
candidate tasks: "shouldn't we be taking the long task and breaking it into smaller high evts?"
He pointed at the Esskay sample tasks as the model. "EVT" is read here as an economically
valuable task; he has not defined it. The rule was already in the house standard (`docs/SPEC_STANDARD.md` §2: one world
becomes 2 to 9 progressive tasks sharing one parameterized grader, every slice passing the three
value questions) and in this second brain ([DealTrace](DEEP_DIVES/exa-halluminate-dealtrace.md),
[PATTERNS/03](PATTERNS/03_verifier_and_rubric_architectures.md) §6). The builder had used it only
to count tasks.

**What the Esskay sample tasks do** (read from the supplier's files):

- Joist worlds: 6 to 10 tasks per building. Four families of step tasks (counts and designations;
  spans, seats and extensions; loads; girder loads) and one long-horizon task, the full takeoff
  from the drawings alone. A step is handed the correct result of the steps before it
  (`input_takeoff.json`), so an early miss does not sink a later step. One grader serves the world.
- Deal room: seven tasks from one room, each a separate question a principal asks. The supplier's
  brochure claims 15 to 20 per room and reports the two longest tasks as the lowest scoring.
- Two cautions already in `docs/TASK_DESIGN_BRIEF.md`: one joist task's key sits wholly inside
  another's, so the two count once (rule 9), and the keys are the professional's withheld output
  (rule 1). Keep the shape; compute the keys.

**Rules for a cut:**

1. Propose a world as a table: step tasks plus one long-horizon task. For each slice show what it
   is handed, the decision it ends in, the hours, and the three value questions.
2. Hand each step the correct result of the steps it depends on.
3. Drop a slice that fails a value question on its own. Example: building a trailing statement
   from monthly files, which the borrower's system prints in one click. Its file traps move into a
   neighbouring slice.
4. No step's key sits inside another step's key. The long-horizon task does overlap its steps: it
   scores the decision and a few headline figures, each counted only when its companion figure is
   right, and results are reported by world with the overlap stated.
5. One environment image and one parameterized grader per job. Every slice gets its own attack on
   the grader and its own gate.
6. Measure the steps before paying for the long-horizon task of the same job. A step costs several
   times less to measure, and the steps show where in the job models break.

**The Nashville cut** (value order; hours are *estimates*; nothing is built):

| # | Task | Kind | Hours | Key |
|---|---|---|---|---|
| N1 | Bring the model's trailing twelve months from September to October when the October books and market report arrive, and list every month the borrower restated | Step, real revision | 3 to 4 | The lender's own next version, exact to the cent. The request must state three rules: which statement governs, a utility credit, where rooms sold comes from |
| N2 | Loan sizing against the lender's own limits | Step | 3 | Arithmetic on stated bases |
| N3 | Existing debt, cost and equity, from the construction draw to the payoff | Step | 3 | Arithmetic plus a keyed list of open items |
| N4 | Appraisal review | Step | 3 to 4 | Countable defects plus arithmetic |
| N5 | The borrower's projection under the lender's terms | Step, posed change | 3 to 4 | Computed by script from the pro forma workbook |
| N6 | Takeout at maturity | Step, posed change | 2 to 3 | Arithmetic |
| N7 | Credit paper from the whole room | Long horizon | 25 to 40 | The decision and headline figures; conditions as keyed flags |

Only N1 edits the model; the others return a structured answer. The Charlotte cut (A1 to A5 on the
maturity extension, B1 to B4 on the model against its documents) is in the review, section 4a.

---

## 3. Excel models without Excel

### 3.1 The decision

Research question (Paul): how do labs emulate Excel, and can the Excel binaries simply be put in
the environment? Answer from the report in `reports/`:

- **Do not build a clone and do not put real Excel in front of the agent.** Desktop Excel needs a
  Windows machine per isolated instance and an unattended licence per operating-system
  environment, and since 1 May 2026 Microsoft's product terms bar using the outputs of bots that
  drive Office to train AI models. That is the report's reading of the terms, not legal advice.
- **The field's standard is a Linux container, the workbook file and code**, with headless
  LibreOffice doing the recalculation (SpreadsheetBench 2, Vals, MBABench and the labs' own
  spreadsheet skills). Labs are reported to buy Excel replicas from vendors; none is known to have
  built one.
- **Excel's proper role is certifier at authoring time**, if it is used at all. The workbooks
  already carry Excel's answer: every formula cell stores the value Excel last computed.

### 3.2 The free test: recalculate and compare with the stored values

`research_notes/Emulating Excel for agent environments/fidelity_test/lo_fidelity.py` copies the
workbook, freezes cells that call the lender's database add-in, overwrites every other stored
result with a marker (so a match can only come from a real recalculation), pins `TODAY()`,
hard-recalculates in headless LibreOffice 26.8.3.1 until nothing moves, compares every formula
cell with Excel's stored value, and traces each mismatch to a first cause or a knock-on.

| Workbook | Formula cells | As received | With first causes pinned or patched | Time | Memory |
|---|---:|---:|---:|---:|---:|
| Charlotte loan model (11.2 MB) | 28,121 | 99.26% | 100.00% (14 first causes) | 2.9 s | 588 MB |
| Nashville loan model (6.2 MB) | 38,229 | 83.56% | 99.58% after a two-pattern rewrite; the 38 first causes left are 17 label formats and 21 cells where Excel's own stored value is stale | 3.3 s | 643 MB |
| C-PACE model (7.6 MB) | 58,665 | 73.06% | 99.95% (78 cells and 45 array formulas) | 3.7 s | 555 MB |

Speed and memory are not a constraint. The failures are a short list of specific behaviours, each
traceable to a few cells, not general numerical drift.

### 3.3 Excel-only behaviours met so far

| Behaviour | Effect in LibreOffice | Fix used |
|---|---|---|
| Lender's database add-in functions (`_xll.`) | `#NAME?`, then hundreds of knock-on errors | Replace with stored values. No engine can recalculate these without the add-in, real Excel included |
| `NUMBERVALUE("4.02%")` | `#VALUE!`; feeds growth assumptions, so thousands of cells fail | Rewrite as `VALUE(...)` |
| `EOMONTH` or arithmetic on text such as `"12/2027"` | `#VALUE!` | Rewrite with `DATE(...)`; wrap text-times-number in `N()` |
| `TEXT(date,"yyy")` | Returns "23y" where Excel returns "2023"; the labels are lookup keys | Rewrite as `"yyyy"` |
| `SUM(OFFSET(ref,0,{0,-4},1,1))`, an array constant as the offset | **Silently wrong numbers, no error.** Only the first offset is used. Mostly latent until the as-of date changes | None yet. 756 such cells in the Nashville model. Check before any task that moves the as-of date |
| Approximate-match `VLOOKUP` on an unsorted list | `#VALUE!` where Excel happens to land on the right row; one such cell breaks 14,000 others in the C-PACE model | Not yet patched |
| Circular models | One pass from a cold start is not enough | Recalculate until nothing moves; force iteration on if the flag is missing |
| Stale stored values | Excel's stored value does not equal the product of its own stored inputs (about 20 cells in the Nashville model; one re-checked by hand) | Treat LibreOffice's value as right for those cells; do not key on them |

**Agreement on the file as received does not prove agreement after inputs change.** The latent
`OFFSET` pattern is the clearest reason. Only N1 among the planned Nashville tasks edits the model,
and that is where this has to be checked.

### 3.4 The three pieces that replace Excel in a task

- **Working copy.** The model is edited at the XML level so it recalculates outside the lender's
  systems (`benchmarks/lender-deals-v1/_build/make_working_copy.py`; the Nashville rewrite is in
  `runs/nashville-01-study/mine/patch_compat.py`). Stored values are kept.
- **`xl` tool** (`benchmarks/lender-deals-v1/_shared/xl/`). Reads and edits cells inside the
  workbook file and recalculates in headless LibreOffice. **LibreOffice never saves the file.** A
  LibreOffice save loses the what-if data table and the iterate flag, rewrites the VBA project and
  drops defined names. The agent and the grader use the same tool. `xl set` refuses array
  formulas, what-if tables and shared-formula anchors.
- **Pinned engine.** The task image installs LibreOffice 26.8.3.1 from the official archive by
  checksum, the version the key was validated on, picking the x86-64 or ARM package by
  `dpkg --print-architecture`. Both Linux builds match the Mac build on all 28,119 formula cells
  of the Charlotte starting model. Leave out LibreOffice's desktop-menu package: it writes its own
  `/etc/mime.types`, any later `apt-get install` then stops at a prompt, and agent harnesses run
  one to install themselves.

---

## 4. Grading a workbook: what worked and how it was fooled

**What worked** (`charlotte-01-model-to-closing`):

- The reference solution reads only the agent-visible files, derives 773 cell edits, and its
  recalculated workbook equals the lender's real final model on 34,683 of 34,684 cells (the other
  is a `TODAY()` cell). The build fails if that stops being true.
- The grader recalculates the submission itself and never trusts stored results. It then changes
  one input and checks that outputs respond.

**How it was fooled** (both re-checked with the task's own grader; workbooks kept in
`runs/charlotte-01-review/audit/exploits/` as test cases):

1. A copy of the correct answer with about three quarters of its formulas replaced by typed
   numbers scores 1.0. The liveness check changes one input and looks at 264 cells; formulas off
   that path were never required to exist.
2. A workbook with seven wrong headline figures on the summary page scores 1.0, because 0.5% of
   the 1,524 moved cells were allowed to be wrong and no cell was weighted.
3. Also reported: any error value matched any other error value (5,630 cells); charts, defined
   names and macros were not compared.

**Rules that follow:**

1. Compare every scored cell with no percentage allowance, or weight the headline cells so one
   wrong total cannot hide in the allowance.
2. A liveness check must cover the formulas, not one path through them: perturb several inputs and
   also require the formula cells themselves to be present.
3. Match error values by kind, and decide in advance what happens to names, charts and macros.
4. Score the flags. The built task collected a written report and never scored it, so catching a
   real problem in the inputs earned nothing, though attempts wrote 30 to 43 KB of sourced notes.
5. Do not key on the lender's own inconsistencies. Defensible work failed against the lender's
   file: updating a stale typed figure, expressing "no extension" by zeroing the term, a closing
   date typed through the supplied tool being stored as text.
6. Where the request leaves a choice open and the lender's choice cannot be worked out from the
   room, accept every reading or say in the request which one is wanted. Decide this **before**
   any model runs. Each alternative added after an attempt is a new task version.
7. Do not let one input file carry the answer. One file in the model's own layout carried 727 of
   the 771 changed cells.
8. Treat an engine start failure in the verifier as an ungraded trial, not as the model's failure.

---

## 5. What the model attempts on the built task showed

One attempt each, opencode at high effort, on Daytona with the agent's network open, on two
earlier versions of the task:

| Model | Agent time, steps | Score as run | What decided it |
|---|---|---|---|
| Gemini 4 Neon | 16 min, 54 | 0 (partial 0.857) | Left one period column dated the earlier month |
| GPT-6.2 Astra | 7 min, 33 | 0 (0.857) | The same choice |
| Claude Fable 5.2 | 17 min, 55 | 0 (0.712) | The same choice, and a different split of two closing costs; it named both in its report |
| Muse Wonder | 6 min, 73 | 0 (0.977) | Also recomputed figures the request said to leave |
| Carbon, Grok 4.7, Sol, Sonnet 5.5 | none | no result | Lost to a deleted sandbox and to exhausted credits (section 8); Sonnet never got a sandbox before the run was stopped |

- All four entered every requested figure correctly and none used the network.
- Every failure was a place where the request did not say which of two sensible things to do. The
  lender's own file heads a column with one month over another month's figures.
- With those readings accepted, 3 of 4 would pass. That is **not a result**: the grader was changed
  three times after seeing these answers, and no model has run on the version that would ship.
- The task does not separate models and holds an agent for minutes. Market reference points in
  this second brain run from 1.6 hours median (OSWorld 2.0) to 15 hours (DAYJOB) of human time.
- Cost records disagree: \$3.79 to \$9.44 an attempt in Harbor's results, \$4.58 to \$16.84 on the run
  meter. Which was billed is not established.
- An exception is not always a lost trial. opencode crashed with `EPIPE` while exiting, after its
  final message; Harbor recorded `NonZeroAgentExitCodeError`, and the deliverables were complete
  and scored. Read the artifacts before calling a trial invalid.

---

## 6. Review before spending, and what attempts cost

Paul, 2026-12-06, before a queued run: "review ALL of our work here and make sure these are the
BEST tasks we can submit. Also, think about longer running tasks we could build before we light
more of my openrouter credits on fire." About \$50 had gone on runs of a task that takes minutes.

**Before proposing any paid run, answer three questions in the proposal:** how long does the task
hold an agent, would it separate models, and what did an independent attack on the grader find. If
the first two answers are "minutes" and "no", propose the harder task, not the run.

**Stages:**

1. Build, self-test, independent attack on the grader, gate on Modal. No model spend.
2. A dry run with no model spend: an agent from the working session attempts the task inside the
   task's container without sight of the key. An anecdote, never a score. It shows how long the
   task takes and where it trips.
3. One paid attempt by the cheapest capable model with a hard stop (about \$15). If it passes
   cleanly, harden the task before another dollar.
4. Only then three providers, three attempts each, with a stop per attempt.

**Rates.** The finished attempts cost about \$0.50 to \$0.65 per agent-minute at high effort. A
human task of 1 to 1.5 hours held agents 6 to 17 minutes. If that scales (*a guess from three
priced attempts*), a 2 to 4 hour step holds an agent 15 to 45 minutes and costs \$8 to \$30 an
attempt: about \$70 to \$270 to measure a step with three providers and three attempts, against
\$270 to \$810 for one long-horizon task.

---

## 7. Run backends, as found on 2026-12-06

| Backend | Runs the task as written? | What went wrong | Use |
|---|---|---|---|
| **Modal** (`--env modal`) | Yes: x86-64, agent network closed | Refused every sandbox for a day over the workspace spend limit, then cleared with no change from here (cause not known). No full model attempt on this pack has run there yet | **The default** (Paul: "Ditch everything else we are moving back to modal") |
| Daytona (`--env daytona`) | No on this account's tier: it refuses per-sandbox network rules, so any `no-network` task scores 0 with an exception | Two sandboxes at a time; one account shared by every agent session, and another session's clean-up deleted a live sandbox of a paid run; 3 uploads to the verifier lost, all while a local Docker gate was running | Fallback with an open-network copy plus an after-the-fact audit of the agent's log. Scores are not comparable with locked-down runs |
| Local Docker (OrbStack 2.2.5, ARM Mac) | Gates yes; model attempts no | Large uploads from any container are corrupted about 1 time in 10, which kills the agent with `EPROTO`. Of 47 local model trials under `runs/` that day, 27 died of it. 0 of 114 Modal trials show it | Gates only. Run the free probe before paying for a model run on any machine |
| boat.dev | No | Its Harbor adapter does not build the Dockerfile and refuses tasks with a network policy (per its documentation, read 2026-12-06) | Not usable except as a plain rented machine |

**Is the network really closed on Modal?** Tested with a task copy whose reference step only tries
to reach the web: as written, HTTPS fetches are reset; with `--allow-agent-host openrouter.ai`
(what `factory.calibrate` passes) only that host is reachable. Name lookups still answer and a
bare TCP connection is accepted before being reset, so say "web fetches are blocked", not "no
packets leave". Only HTTPS was tried.

**Tools in `benchmarks/lender-deals-v1/_build/`** (reusable by any pack):

- `spend_guard.py --check --env-file .env` prints the three OpenRouter limits and the smallest;
  as a wrapper it stops a run at a dollar figure and refuses to start below it.
- `modal_sweep.py --task <name> --delete` and `daytona_sweep.py --task <name> --delete` remove a
  task's leftover sandboxes. A stopped run leaves its sandbox alive (Harbor gives a Modal sandbox a
  24 hour lifetime) and the agent in it keeps calling the model.
- `net_upload_probe.py`: a free upload test with no key. Run it in a container and on the host.
- `net_lock_probe_solve.sh`: the network-lock test above.
- `net_use_audit.py <jobs dir>` flags web tools, downloads, installs and connection code in an
  opencode log. A check, not a lock.
- `daytona_run_meter.py`: per-run spend read from token counts inside live sandboxes.
- `harbor run ... --install-only` with no model key installs the agent in a sandbox for free.

---

## 8. Keys and limits

Paul, 2026-12-06: "ALWAYS specify WHICH key going forward." Every statement about a limit names
the provider, the variable, the file, the limit and its period, what is left, and who else spends
on it.

- **OpenRouter has three limits behind one key** (`OPENROUTER_API_KEY` in the repo's `.env`, used
  by every agent session on this machine): the key's daily limit, the workspace's budgets, and
  the account's prepaid credits. **The smallest is what a run can spend.** On 2026-12-06 the
  builder checked only the key's limit (\$88 left) and started a \$60 run with \$51.71 of credits;
  four attempts were lost.
- **How a shortfall shows up.** OpenRouter answers HTTP 402 ("would exceed your available credits
  given your current in-flight requests"), and it starts before the balance reaches zero. Harbor
  reports it as `ApiRateLimitError`, because the error text contains a header name with
  "ratelimit" in it, and restarts the trial from nothing, up to twice. Each restart is paid for.
  The real message is the last line of the trial's `agent/opencode.txt`, which Harbor wipes on a
  retry. It is not a rate limit.
- **"The limit was raised" can mean any of the three.** Re-read all three and say which moved and
  which still binds. Credits are a balance; only a purchase raises them.
- `factory.calibrate --budget-usd` is checked between models, not during a run, so it cannot cap
  one attempt. The key's usage figure counts every session on the key.
- Limits are deliberate controls. Raising one or buying credits is Paul's call.

---

## 9. Working with reviewing agents

- Give a reviewing agent the files and the question, not the builder's conclusions. The four
  Charlotte reviewers and three Nashville reviewers each read the room for themselves.
- Their reports are a teammate's findings, not proof. Repeat the figures a plan rests on. One
  study reported a cell's formula differently from what the file holds; the arithmetic still held.
- A subagent cannot write its own report file in this harness. Take the report from the hand-back
  text and save it; do not wait for a file to appear. Scripts and data outputs are written fine.
- Stage the in-scope files (section 1.4).

---

## 10. Earlier reviews by the same session

Two reviews from 2026-12-05 sit in `docs/` and have lessons that apply to any pack:

- [`docs/REVIEW_SCORING_PIPELINE.md`](../docs/REVIEW_SCORING_PIPELINE.md): a verdict needs its
  sample size. At three attempts per model the in-band, saturated or hard label is wrong 28% to
  50% of the time near the cut-offs, and "spread" between identical models reads as about 65
  points. Most of its fixes are already in the playbook (numeric-only reward file, invalid trials
  kept out of the denominator, an inconclusive verdict).
- [`docs/REVIEW_CYBER_IR_V1.md`](../docs/REVIEW_CYBER_IR_V1.md) (internal only): three ways a task
  can look investigative and not be. The evidence folder held only the relevant rows, so its
  contents answered the question. The output format named every event the agent was meant to
  discover. And an answer built from line counts, a directory listing and printed defaults scored
  0.50 while the gate's two shortcut probes missed it. Add a "file statistics" probe to any
  investigation task, and score judgement calls as flags, not one-word answers.

---

## 11. Not checked

- Whether an agent finds any planned slice hard. No model and no dry-run agent has tried one.
- Every hour figure. No person has attempted any of these tasks.
- Whether anyone who underwrites loans agrees with the stated bases, or with the alternatives the
  built task's grader accepts.
- LibreOffice against Excel after inputs change (section 3.3). No real Excel was used anywhere.
- The Nashville rewrite inside the task container: the 99.58% was measured on the Mac build.
- A full model attempt on Modal for this pack, and whether uploads from Modal to the model
  service are clean at that length.
- The Sacramento room beyond its manifest and one model's recalculation.
- Macros in any model, and most sheets of the market reports.
- The study figures not marked re-checked, including the count of 45 Charlotte discrepancies.
