# lender-deals-v1

Tasks built from a real-estate private-credit lender's deal rooms (`raw_data/private_investing_deals`).
The data is used as received: Paul confirmed full rights and waived de-identification on 2026-12-06.
Guarantors' personal records (tax returns, bank statements, personal financial statements) are left
out of every task because no task needs them.

## Read this first

`REVIEW_2026-12-06.md` is the review Paul asked for before any further paid run. Its verdict: the
pack is one short task in one world and is not ready to submit; the machinery is worth keeping;
the room supports much longer tasks, ranked there by value. Statements further down this file
that the review found overstated are marked where they stand.

**Direction changed later the same evening.** Paul: "Honestly i hate this dataset. We should move to
the Tennessee one." Work moves to the Nashville room. The Charlotte task, its review and its tools
stay as they are; no further Charlotte task is planned. The Nashville plan is the next section.

## Nashville room: study and plan (2026-12-06, nothing built yet)

**The room.** `raw_data/unpacked/private_investing_deals/hiex_nashville_west_end/`: 33 files, 47 MB.
A hotel bridge loan in underwriting in autumn 2026. 27 files are in scope: five versions of the
lender's model, a broker's lending memo, an appraisal, four operating statements, a borrower pro
forma, a construction draw requisition, four hotel sales decks and ten market reports. Six
personal financial statements are out of scope. There is no term sheet, loan document or payoff
letter, and no record of what the lender decided.

**How it was studied.** Three reviewing agents read the room separately (`runs/nashville-01-study/`:
`docs/`, `chain/`, `tieout/`, each with a `REPORT.md`), and the builder repeated the figures the
plan rests on (`runs/nashville-01-study/mine/`). Marked **re-checked** below where repeated.

**What the room is about** (all re-checked against the files):

- The broker asks for $45.5M with no new equity. The lender's final model has $42.0M with
  $5,063,000 of new equity.
- That $42.0M is over both limits the model states: 66.1% of value against 65%, and 70.2% of cost
  against 70%.
- The 65% test is labelled as on the appraisal's stabilized value, but the appraised values were
  never entered, so the model tests against its own value. On the appraisal the loan is 66.35% of
  the stabilized value and 73.56% of the as-is value.
- Cost is $59,820,724 in the model and $54,157,724 in the only cost document. On the documented
  cost the loan is 77.55%.
- Trailing income covers 0.73 of the debt service; year one covers 0.91, a $387,302 shortfall
  against a $900,000 reserve.
- The documents disagree with each other: three versions of the books restate the same months, the
  appraisal holds two forecasts, there are three borrower projections, and three figures for the
  debt to be repaid.

**The cut: one world, six steps and one long-horizon task.** Value order. Hours are the studies'
estimates, not measurements. Each step is handed the correct result of the steps it depends on.

| # | Task | Kind | Ends in | Human hours | Key |
|---|---|---|---|---|---|
| N1 | Trailing income the lender can size on: bring the model's trailing twelve months from September to October when the October books and market report arrive, and list every month the borrower restated | Step, real revision | Trailing income, debt yield, occupancy and rate; the restated lines | 3 to 4 | The lender's own next version, which agrees with the documents on all 61 cells; exact to the cent. The request must state three rules (which statement governs, the utility credit, where rooms sold comes from) |
| N2 | Loan sizing against the lender's own limits | Step | Largest loan under each test, which test binds, how far $42.0M is over; months the reserve lasts | 3 | Arithmetic on stated bases |
| N3 | Existing debt, cost and equity: from the April 2025 draw to the payoff | Step | Documented cost, equity in, loan to cost, and the items no document supports | 3 | Arithmetic, plus a keyed list of open items |
| N4 | Appraisal review | Step | Which forecast the value rests on, who may rely on it, loan to value on each appraised value | 3 to 4 | Countable defects, plus arithmetic |
| N5 | Borrower's projection under the lender's terms | Step, posed change | Year-one and stabilized income and coverage after the stated corrections | 3 to 4 | Computed by script from the pro forma workbook |
| N6 | Takeout at maturity | Step, posed change | What a permanent lender would advance against the $42.0M balloon under stated tests | 2 to 3 | Arithmetic |
| N7 | Credit paper from the whole room | Long horizon | Recommended loan, the binding limit, and the conditions to close | 25 to 40 | The decision and headline figures, each counted only when its companion figure is right; conditions as keyed flags |

Considered and left out: a market-position step (the model's market block is 45 cells copied from
one report, about an hour) and a fourth-quarter tracking step (it decides nothing on its own).
Both feed N1 and N7. Steps A to C of the model chain are re-pricing with no document behind them.

**What the model engine needs.** The Nashville model is a later generation of the Charlotte
template. As received it recalculates in LibreOffice 26.8.3.1 with 83.6% of formula cells
agreeing with Excel's stored values. Two Excel-only readings cause it: `NUMBERVALUE` on text such
as "4.02%", and `EOMONTH` on text such as "12/2027". With those two rewritten in a scratch copy
(`runs/nashville-01-study/mine/patch_compat.py`) agreement is 99.58%. What is left has 38 first
causes: 17 label-formatting cells, and 21 cells where Excel's stored value is stale (one
re-checked by hand: 0.6942 x 258,055 is 179,152, which is LibreOffice's figure, not the stored
181,451). No first cause is on the loan terms sheet. Run on this Mac, not yet in the task
container. Only N1 edits the model; the other steps return a structured answer.

**Not checked.** Whether an agent finds any of these hard. Human hours. The forward curve (no
source in the room). The macros. Most market-report sheets. Whether anyone who underwrites loans
agrees with the stated bases.

**One lapse to record.** One reviewing agent's first loop over the PDFs used a wildcard and
opened two of the six personal financial statements. It reports that it did not read them and
deleted the text extracts at once; the builder confirmed no extract remains in the study folder.

## Worlds and tasks

| World | Task | Status |
|---|---|---|
| `charlotte-hotel-bridge-loan` | `charlotte-01-model-to-closing`: bring the December 19 underwriting model to its final, as-closed version | **Not ready to submit** (review of 2026-12-06, `REVIEW_2026-12-06.md`). The ship gate passes on Modal with the agent's network closed (2026-12-07 01:58 UTC) and on local Docker. Four models attempted earlier versions of the task once each, on Daytona with the network open: 0 of 4 passed as run; 3 of 4 pass under the grader as later changed, which is not a result. Attempts took 6 to 17 minutes. The grader can be fooled in two known ways. No model has attempted the task as it now reads |

## How the Excel work is handled

There is no Excel in the environment. Three pieces replace it:

- **Working copy** (`_build/make_working_copy.py`). The lender's model is edited at the XML level so it
  recalculates outside the lender's systems: 41 database add-in cells become their stored values,
  `TEXT(x,"yyy")` becomes `"yyyy"`, and one text-times-number cell is wrapped in `N()`. After these
  edits LibreOffice 26.8.3.1 agrees with Excel's stored results on every formula cell (28,119 in the
  starting model, 28,122 in the final one) to within one part in a million. The largest gap is one
  XIRR cell that differs in the eighth decimal; `TODAY()` is excluded.
- **`xl` tool** (`_shared/xl/`). Reads and edits cells inside the workbook file and recalculates in
  headless LibreOffice. LibreOffice never saves the file, so nothing the agent leaves alone is lost.
  The agent and the grader use the same tool.
- **Pinned engine.** The task image installs LibreOffice 26.8.3.1 from the official archive by
  checksum, the same version the key was validated on. The Dockerfile picks the x86-64 or the ARM
  package to match the machine it is built on, so the task runs on cloud runners and on Apple
  Silicon Docker. Both Linux builds give the same result as the Mac build on all 28,119 formula
  cells of the starting model (to 1e-12). LibreOffice's desktop-menu package is left out: it writes
  its own `/etc/mime.types`, which makes any later `apt-get install` stop at a prompt, and agent
  harnesses run one to install themselves.

## charlotte-01-model-to-closing

A real revision: the lender's 2023-12-19 model and the documents that arrived before closing go in;
the lender's real 2024-01-09 final model is the key.

- **Key validity.** The reference solution reads only the agent-visible files, derives 773 cell
  edits, and its recalculated workbook equals the real final model on all 34,684 cells (one
  `TODAY()` cell excluded). The build fails if that ever stops being true.
- **Grading.** The grader recalculates the submitted workbook itself, compares every cell with the
  final state, and then changes the loan spread and checks that the model's outputs respond. Stored
  results in the submitted file are never trusted.
  **Overstated (review of 2026-12-06, re-checked):** "every cell" allows 0.5% of the 1,524 moved
  cells to be wrong, so seven wrong headline figures still score 1.0; and the spread check looks at
  264 cells, so a workbook with about three quarters of its formulas replaced by typed numbers
  still scores 1.0. Both workbooks are in `runs/charlotte-01-review/audit/exploits/`. The grader
  has not been changed: fixing it makes a new task version.
- **Where the lender's file is not the only right answer** (added 2026-12-06, each one found by a
  model attempt that the grader had failed). The request leaves three things open, and the grader
  now passes either answer in each:
  1. *The reconciliation block under the cash flow* (`Historical CF!T69`, `X69`, `T76`, `X76`):
     the lender's values, or the November statement's, cell by cell.
  2. *The date of the trailing-twelve-month column* (`Historical CF!AB7`). The year-to-date column
     takes its date from it (`X7` is `=AB7`). The lender moved it to November, which re-dates both
     columns, and left the trailing-twelve-month figures as they were, so that column reads "TTM
     November 2023" over older figures. Leaving `AB7` at October and dating the year-to-date column
     November on its own passes too; every number in such a model equals the lender's. Three of
     the first four models did this.
  3. *Which line carries the hedging advisor's $7,500 fee.* The closing statement has a rate cap
     premium ($59,000.00) and a rate cap fee ($7,500.00). The lender put both on the Rate Cap line.
     Premium on the Rate Cap line and the fee in Closing Costs passes too, with the 26 cells that
     show those two lines (`tests/variants.json`, written by `_build/make_variants_charlotte_01.py`).
     Total uses are the same. Any other split fails.
  `Pricing!F2` also passes with the curve date as text or as a real date. Still a fail: changing
  the trailing-twelve-month figures themselves. One model did, when the request said only "Change
  nothing else"; Paul ruled that a fail on 2026-12-06 and the request now says in words to leave
  those figures as they are. See `alternatives` in `tests/grade.py` and "known_ambiguities" in `tests/evidence_map.json`.
  Items 2 and 3 are the builder's calls. A second session reviewed the three finished attempts
  on 2026-12-06 and reached the same causes on its own; nobody who underwrites loans has looked.
- **Self-test** (`_build/selftest_charlotte_01.py`), 23 cases, 0 unexpected: the reference
  solution and nine other valid routes pass (plain typed numbers with stale stored results;
  re-saved through openpyxl; re-saved through LibreOffice; reconciliation block rolled forward, in
  both columns or in this year's only; curve date entered as a real date; trailing-twelve-month
  column left dated October, with the year-to-date date set by formula or typed; rate cap premium
  only). Thirteen wrong ones fail (nothing submitted, unchanged model, partial work, the other
  closing-cost convention, an unrequested change, a wrong management fee or a wrong reported NOI
  in the reconciliation block, the advisor's fee left out, some other rate cap split,
  year-to-date columns still dated October, trailing-twelve-month column dated December,
  trailing-twelve-month figures changed, values pasted over formulas).
  The last case fails only when every formula is pasted over; a partial paste passes (see Grading).
- **Given in the request, because no document in the room carries them:** the unsecured notes
  payoff, the no-extension base case, and the forward curves (supplied as a CSV taken from the real
  final model). See `tests/evidence_map.json`.

Rebuild and re-test:

```bash
/opt/anaconda3/bin/python3 -I benchmarks/lender-deals-v1/_build/build_charlotte_01.py "<Charlotte deal room>" --keep-work <work dir>
/opt/anaconda3/bin/python3 -I benchmarks/lender-deals-v1/_build/make_variants_charlotte_01.py <work dir>
/opt/anaconda3/bin/python3 -I benchmarks/lender-deals-v1/_build/selftest_charlotte_01.py <work dir> <out dir>
.venv/bin/python -m factory.verify benchmarks/lender-deals-v1/charlotte-01-model-to-closing
```

## Ship gate, 2026-12-06 and 2026-12-07

**Modal is the backend again** (Paul, evening of 2026-12-06 local time, when Modal came back:
"Ditch everything else we are moving back to modal"). Times below are UTC, so they fall on 2026-12-07. Modal had refused every sandbox on 2026-12-06 over the workspace's spend
limit; at 01:53 UTC on 2026-12-07 a test sandbox started normally.

`runs/charlotte-01-modal/gates/charlotte-01-model-to-closing/gate.json`, run with `--env modal` on
the task as written (agent's network closed), 01:54 to 01:58 UTC on 2026-12-07: passed. Reference
solution 5 of 5 at 1.0, empty run 0.0, the three probes 0.0, no run lost, same task fingerprint as
the Docker record below (832a90cf2b81). This is the first pass on x86-64 through Harbor for the
task as written. Log: `runs/charlotte-01-modal/gate_modal_1.log`.

```bash
.venv/bin/python -B -m factory.gate benchmarks/lender-deals-v1/charlotte-01-model-to-closing --env modal --out-dir runs/charlotte-01-modal/gates
```

A model run on Modal must be pointed at that record (`--gates-dir`). The one-model test that is
ready to start, under the spend guard, which refuses to start while less than the stop figure is
available:

```bash
/opt/anaconda3/bin/python3 -I -B benchmarks/lender-deals-v1/_build/spend_guard.py --env-file .env \
  --jobs-dir runs/charlotte-01-modal/attempt1/neon --prices 3.0,0.30,15.0 --stop-usd 10 \
  --log runs/charlotte-01-modal/attempt1_guard.log -- \
  .venv/bin/python -B -m factory.calibrate --tasks-dir benchmarks/lender-deals-v1/charlotte-01-model-to-closing \
  --models neon --env modal --k 1 --n-concurrent 1 --max-parallel-models 1 --budget-usd 10 \
  --gates-dir runs/charlotte-01-modal/gates --out-dir runs/charlotte-01-modal/attempt1
```

Harbor gives a Modal sandbox a 24 hour lifetime, and an agent left in one keeps calling the model.
After any stopped run: `~/.local/share/uv/tools/harbor/bin/python -I -B benchmarks/lender-deals-v1/_build/modal_sweep.py --task charlotte-01-model-to-closing --delete`
(it matches Harbor's session tag; checked on 2026-12-07 that it lists a live sandbox of this task;
its terminate step has not had to run yet).

**Is the network really closed on Modal?** Tested directly on 2026-12-07 with a copy of the task
whose reference step only tries to reach the web (`_build/net_lock_probe_solve.sh` in place of
`solution/solve.sh`, run with `harbor run --agent oracle --env modal`). Outputs are in
`runs/charlotte-01-modal/network_lock_check/`.

| Run | example.com | pypi.org | openrouter.ai |
|---|---|---|---|
| Task as written (`no-network`) | reset | reset | reset |
| Task as written plus `--allow-agent-host openrouter.ai`, which is what `factory.calibrate` passes for every model | reset | reset | fetched (200) |
| Open-network copy | fetched (200) | fetched (200) | not tried |

So an agent in a model run can reach the model service and no other site. What the test does not
show: name lookups still answer in all three, and a bare TCP connection to 1.1.1.1 port 443 is
accepted in all three (Modal's filter sits on the connection and resets it once a site is named).
Only HTTPS fetches were tried; plain HTTP and other protocols were not.

The Docker record: `runs/gates/charlotte-01-model-to-closing/gate.json` (copy:
`runs/charlotte-01-pilot/gate_docker_after_request_tightening.json`), run with `--env docker` on an ARM Mac. Last
run 23:38 UTC, after the request gained its trailing-twelve-month sentence (see "Seven more models"
below); the grader is as it stood after the day's three changes. Earlier runs gave the same
results: 23:04 UTC on the request before that sentence
(`runs/charlotte-01-pilot/gate_docker_before_request_tightening.json`), 16:15 UTC with the first grader
(`runs/charlotte-01-pilot/gate_docker_before_grader_fix.json`), 21:19 UTC after the first change,
and 21:58 UTC after the second (`gate_docker_before_column_date_fix.json` is the record before it).

| Run | Result |
|---|---|
| Reference solution, 5 runs | 1.0 each |
| Empty run (nothing submitted) | 0.0 |
| Probe: starting model handed back unchanged | 0.0 |
| Probe: correct numbers, formulas replaced by values | 0.0 (fails only the live-model check) |

The same four cases were also run on the x86-64 image, outside Harbor (agent container, then a
fresh verifier container, both without network): 1.0, 0.0, 0.0, 0.0.

```bash
.venv/bin/python -m factory.gate benchmarks/lender-deals-v1/charlotte-01-model-to-closing --env docker --out-dir runs/gates
```

## First model attempt, 2026-12-06

One attempt by Gemini 4 Neon (opencode, high effort) was approved with a $15 cap. Four launches on
local Docker produced no valid attempt; the fifth, on Daytona, did (see "The valid attempt" below).
On local Docker: The key's usage on OpenRouter rose
by $1.78 over the four launches, which is the most they can have cost (other work shares the key):

1. The agent's own installer failed: `apt-get install nodejs npm` stopped at the `/etc/mime.types`
   prompt. Fixed in the Dockerfile (see "Pinned engine" above).
2. The agent installed and started, and OpenRouter refused its first request. The API key has its
   own daily limit, then $50, and $49.89 had already been used that day by other work on the key.
   Harbor reports this as `ApiRateLimitError`. Paul raised the key's limit to $150 the same day.
3. The agent worked for 6 steps (listing the deal folder, reading the tool notes and the PDFs) and
   then died on its next model request: `EPROTO: The TLS handshake failed`. Harbor reports this as
   `NonZeroAgentExitCodeError` and does not retry it. Cost $0.16.
4. Run again on a copy of the task with the agent's network open (Paul's choice), so that Harbor's
   allowlist proxy was not in the path. It died with the same error after 12 steps and 171 seconds.
   Cost about $1.50. By step 12 the model was carrying 219,000 tokens of context.

Nothing was submitted in either run, so their scores of 0 say nothing about the task.

### The valid attempt (launch 5, Daytona, open-network copy of the task)

The agent ran 54 steps in 16 minutes, wrote both deliverables and stopped on its own. Reward 0.0
(all-or-nothing), partial score 0.857, five of seven checks passed. OpenRouter's figure for the key
rose by $4.31; the token counts in the agent's log price at $6.15. With the $1.78 above, the total
is between $6.09 and $7.93 of the $15. Logs: `runs/charlotte-01-daytona/attempt/`.

Harbor records an exception (`NonZeroAgentExitCodeError`): opencode crashed with `EPIPE` while
exiting, after its final message. No `EPROTO` anywhere. The network was open, and the agent did not
use it: no downloads, installs or web calls in its log.

| Check | Result |
|---|---|
| Sources and uses (5 cells), closing terms, forward curves (727 cells), live model (264 of 264) | passed |
| Outputs | passed: 1,518 of 1,524 |
| Historicals | failed: 1 of 37 wrong, `Historical CF!AB7` |
| Untouched | failed: 4 typed-in values changed, `Historical CF!T69`, `X69`, `T76`, `X76` |

What the model did wrong. `AB7` is the period date that drives the column headers (`X7` is `=AB7`).
The model left `AB7` at October and typed November over the formula in `X7`. Its year-to-date
columns say November, its trailing-twelve-month column still says October while holding November
figures, and the stale label flows to two other sheets. That is a fair failure, and it also broke
the "formulas intact" rule.

**What the grader got wrong (fixed the same day).** Rows 69 ("Management Fees", actual) and 76
("P&L Reported NOI") sit under the cash flow, in the same year-to-date columns, as typed-in figures
from the borrower's statement. Row 77 reconciles the model's NOI to them and `Y77` shows "Good" or
"CHECK". The lender's as-closed file left those four cells at the September statement's values, so
its own check cell reads "CHECK". The model entered the November statement's figures (checked
against the statement: 288,130 / 261,415 and 3,576,520 / 3,201,511) and its check reads "Good".
The instruction says to roll the year-to-date columns forward "the same way the model already
does", which covers those rows. The grader took every typed-in value outside its 37 scored inputs
from the lender's file, so it failed the model for doing the reconciliation the lender skipped.

The grader now accepts either version in those cells (see "Where the lender's file is not the only
right answer" above). It also accepts `Pricing!F2` showing the curve date as a real date: the
lender's file holds that date as text, the model entered a date, and the old grader counted `F2`
as a wrong output (which did not change a check result).

Gemini's workbook scored again with the changed grader: reward 0.0, partial 0.857, and the only
failed check is historicals (`AB7`). Untouched passes with 0 cells changed; the 3 wrong outputs
left are the labels that read `AB7`. The run's recorded score (`verifier/reward.json`) is the old
grader's and was not rewritten.

Later the same day two more models made the same choice about `AB7`, and the grader was changed
again to accept it (see "Seven more models" below). With the grader as it now stands this
attempt scores 1.0.

### Cause of the `EPROTO` failure (found 2026-12-06)

Docker on this Mac is OrbStack 2.2.5. Large uploads from any container are corrupted on the way
out about 1 time in 10. The server detects the damage and drops the connection with a TLS "bad
record mac" alert. opencode (which runs on Bun) reports that as `EPROTO: The TLS handshake failed`
and exits. Every model request is an upload of the whole conversation, so the longer an attempt
runs, the more certain it is to die.

Evidence, all without an API key (`_build/net_upload_probe.py`):

| Where the upload starts | Result |
|---|---|
| Container, 400 KB body, Python | 8 to 17 of every 100 fail with "bad record mac" (two different servers, TLS 1.2 and 1.3) |
| The Mac itself, same script | 0 of 260 fail |
| Container, 400 KB body, the agent's own runtime (Bun 1.4.4) | 6 of 100 fail with `EPROTO` |
| Container, 50 KB body or small requests | 0 of 40 and 0 of 600 fail |

It is not the agent, Bun, OpenRouter, Harbor's allowlist proxy (launch 4 ran without it), ARM
versus x86-64 (the emulated x86-64 build fails equally), or packet size. None of these changed the
failure rate: a network with MTU 1280, host networking, and turning off segmentation and checksum
offload inside the container and on the Docker VM's uplink. Every setting was put back.

It is not specific to this task. Of the 47 model trials run on local Docker under `runs/` on
2026-12-06 (all agents' work), 27 were killed by it, about one death for every 24 model steps, and
24 of those scored 0. None of the 114 Modal trials shows it. Short tasks often finish before it
hits. An attempt at this task needs 100 or more steps with a large context, so its chance of
surviving on this Mac's Docker is between 1 and 2 in 100.

Not found: a fix. OrbStack 2.2.5 was the latest release. Restarting OrbStack, changing its network
settings, and using another container engine are untried; each would interrupt other work on this
Mac. Earlier explanations in this file's history (Harbor's proxy; the agent's HTTP client; a count
of 20 of 37) were wrong.

```bash
docker run --rm -v "$PWD/benchmarks/lender-deals-v1/_build":/p:ro python:3.11-slim-bookworm \
  python3 /p/net_upload_probe.py postman-echo.com /post 100 400
/opt/anaconda3/bin/python3 -I benchmarks/lender-deals-v1/_build/net_upload_probe.py postman-echo.com /post 100 400
```

Logs are in `runs/charlotte-01-pilot/` (`_setup_failure/`, `_blocked_key_daily_limit/`,
`_died_network_error/`, `_died_network_error_open_network/`). The open-network copy of the task
is in `runs/charlotte-01-pilot/_task_open_network/`; the task in this folder is unchanged.

Cost so far points to a full attempt being expensive for this model: launch 4 cost about $0.12 a
step. An attempt of 100 steps at that rate would pass the $15 cap.

`factory.calibrate --budget-usd` is checked between models, not while a run is in progress, so it
cannot cap a single attempt. `_build/spend_guard.py` does: every 15 seconds it reads OpenRouter's
usage figure for the key and, at the limit given, stops the run and removes its containers. That
figure includes any other work on the same key. The guard also prices the token counts in the
agent's log, but on local Docker Harbor copies that log out only when the agent ends.

```bash
/opt/anaconda3/bin/python3 -I benchmarks/lender-deals-v1/_build/spend_guard.py --env-file .env \
  --jobs-dir runs/charlotte-01-pilot/neon --prices 3.0,0.30,15.0 --stop-usd 12 \
  --container-prefix charlotte-01-model-to-closing__ --log runs/charlotte-01-pilot/guard.log -- \
  .venv/bin/python -m factory.calibrate --tasks-dir benchmarks/lender-deals-v1/charlotte-01-model-to-closing \
  --models neon --env docker --k 1 --n-concurrent 1 --max-parallel-models 1 --budget-usd 15 \
  --out-dir runs/charlotte-01-pilot
```

## Seven more models, 2026-12-06: three finished, four lost

One attempt each was planned for the other seven models of the house line-up, under a $60 cap, on
Daytona with the open-network copy of the task (opencode agent, high effort). Three attempts
finished. Four gave no result, none of them because of the model or the task.

| Model | Agent time, steps | Score as run | Score with the grader as it is now | What decided it |
|---|---|---|---|---|
| Gemini 4 Neon (earlier the same day) | 16 min, 54 | 0 (partial 0.857) | **1.0** | Kept the trailing-twelve-month column dated October |
| GPT-6.2 Astra | 7 min, 33 | 0 (0.857) | **1.0** | The same choice |
| Claude Fable 5.2 | 17 min, 55 | 0 (0.712) | **1.0** | The same choice, and the rate cap premium alone on the Rate Cap line; it named both choices in its report |
| Muse Wonder | 6 min, 73 | 0 (0.977) | **0** (0.977) | Also recomputed the trailing-twelve-month figures (15 cells, 2,734 results moved); the request says to change nothing else |
| Gemini 4 Carbon | none | no result | | Lost three times, see below |
| Grok 4.7 | none | no result | | Lost twice, then stopped |
| GPT-6.2 Sol | none | no result | | Refused by the model service at step 3 |
| Claude Sonnet 5.5 | none | not started | | Never got a sandbox before the run was stopped |

All four finished attempts entered every figure the request asks for correctly: the 36 historical
figures, the uses of funds to the cent, the closing terms and the 727 curve cells. None used the
network (`_build/net_use_audit.py`: 0 flags in each). Each run's recorded score
(`verifier/reward.json`) is the grader's of the time and was not rewritten; the re-scores are of
the workbooks kept under each trial's `artifacts/`.

**The Muse fail was the one open judgment call; Paul ruled on it.** The lender's own final file (checked in the
supplier's original, as Excel last saved it) heads the column "TTM November 2023" over figures
that are still the October ones (`Historical CF!AB13` = 43,296). Three ways out of that exist:
the lender's (move the date, leave the figures: the answer key), Neon's, Astra's and Fable's
(leave the column dated October: accepted), and Muse's (move the date and bring the figures to
November). All 15 figures Muse changed equal year-end 2022 plus year-to-date November less
year-to-date November of the year before, taken from the key's own columns P, X and T, and its
`report.json` says what it did. It stays a fail because the request says "Change nothing else"
and 2,734 results move with it, including figures the lender closed on. Paul's ruling, 2026-12-06: keep the fail and tighten the
request. The first item of the request now ends "Leave the figures in the trailing-twelve-month
(TTM) column as they are." Nothing else in the task changed with it: the grader, the answer key
and the accepted alternatives are as they were. All four attempts in the table ran on the earlier
wording, so a later attempt is on a slightly clearer request than they were. A
second session reviewed these three attempts the same evening and reached the same causes
independently. To repeat the check: `python3 -I -B _build/check_ttm_refresh_charlotte_01.py
<lender final .xlsm> <attempt .xlsm>`.

**What this says about the task.** As first graded, 0 of 4 passed, and every failure was a place
where the request does not say which of two sensible things to do. With those accepted, 3 of 4
pass, the cheapest model among them, in 6 to 17 minutes. The request lists every change to make,
so the work left is careful data entry. As written, this task does not separate strong models from
weak ones. A harder version would not list the changes: it would hand over the deal room and ask
for the as-closed model.

**The grader changes these runs led to** are described under "Where the lender's file is not the
only right answer" above. They follow one rule: where the request leaves a choice open and the
lender's own choice cannot be worked out from the room, both choices pass. The alternative is to
say in the request which one is wanted; attempts already run would then not be comparable.

**Why four attempts gave no result.**

- 16:11 local: Carbon's sandbox disappeared 22 minutes into its run (`DaytonaNotFoundError`, "it
  may have been deleted or stopped"). Another agent session on this machine started its own runs
  on the same Daytona account a minute later; a second Claude session that looked into it at the
  time concluded that agent had deleted the sandbox. Harbor restarted the trial from nothing.
- 16:47 onwards: OpenRouter refused requests with HTTP 402, "This request would exceed your
  available credits given your current in-flight requests". The account's prepaid credits were
  almost gone: $150.00 bought in all, $147.53 used by 17:00. This hit Carbon's second try at
  step 53, Grok's first at step 30 and its second at step 18, Sol's at step 3 and Carbon's third at
  step 8. Harbor reports it as `ApiRateLimitError`, because the error text it scans contains a
  header name with "ratelimit" in it, and restarts the trial from nothing each time
  (`factory.calibrate` always passes `--max-retries 2`).
- The run was stopped by hand at 16:58 local. No sandbox of this task was left on Daytona.

**Spend.** The OpenRouter account's usage went from $98.29 when the run started to $147.5 when it
stopped: $49.2 for every session on the key. This run's own share is about $45 (list-price
estimate $53.0, which ran a fifth above billing while this was the only run on the key). Of the
estimate, $27.5 went to the three finished attempts and $25.6 to attempts that were lost.

**What went wrong on the builder's side.** Before starting, only the key's daily limit was checked
($88 left). The account's prepaid credit, $51.71 at that moment, was not, and it was less than the
$60 cap. The first spend guard also priced every model at the dearest model's rate and counted
every session's spend on the key as this run's, so it was replaced mid-run by a meter that reads
each sandbox's own token counts (`_build/daytona_run_meter.py`). `_build/spend_guard.py --check`
now prints all three limits and the guard refuses to start on the smallest (see "Keys and limits").

## Running on Daytona (first used 2026-12-06)

Daytona runs this task through Harbor with the house tools (`--env daytona`), on x86-64, and its
network does not have the upload fault: the free upload test run inside a Daytona sandbox gave
100 of 100 clean uploads of 400 KB to openrouter.ai.

One thing fails there. The task gives the agent no network (`[agent] network_mode = "no-network"`).
Harbor changes the sandbox's network rules when the agent phase starts, and Daytona refuses:

```
DaytonaBadRequestError: Failed to update network settings: Network access is restricted and
cannot be overridden at the sandbox level.
```

Daytona applies that to accounts on Tier 1 and Tier 2. Its documentation (read 2026-12-06) says
Tier 3 allows a network rule per sandbox and needs a $500 top-up. Until the account is on Tier 3,
the task as written scores 0 there with that exception (`runs/charlotte-01-daytona/smoke-oracle/`).

With the open-network copy of the task (`runs/charlotte-01-pilot/_task_open_network/`, the same
files with `network_mode = "public"`):

| Run | Result |
|---|---|
| Answer key, one trial | 1.0 in 28 seconds, image already built (`runs/charlotte-01-daytona/smoke-oracle-open/`) |
| Ship gate (answer key x5, no-op x1, 3 probes), 20:37 UTC | passed |
| Ship gate again after the grader change, 21:17 UTC | failed: 4 of 5 answer-key runs scored 1.0, one was lost to a dropped upload |
| Ship gate, third run, 21:26 UTC | passed |
| Ship gate with the final grader, 23:09 UTC | passed (`runs/charlotte-01-daytona/gate_before_request_tightening.json`; the record before it is `gate_before_column_date_and_rate_cap.json`) |
| Ship gate after the request was tightened, 23:39 UTC, run while the Docker gate was also running | failed: 2 of 5 reference runs lost to `DaytonaConnectionError: Failed to upload files: [Errno 32] Broken pipe`; the 3 that ran scored 1.0, the empty run 0.0 (`gate_after_request_tightening_two_uploads_dropped.json`) |
| The same gate run again on its own, 23:44 UTC | passed: 5 of 5 at 1.0, empty run 0.0, probes 0.0 (`runs/charlotte-01-daytona/gates/`) |

The lost run: when Harbor copied the finished workbook from this Mac to the verifier's sandbox,
Daytona's side reset the connection (`DaytonaConnectionError: Failed to upload files: [Errno 54]
Connection reset by peer`). The local Docker gate was running at the same time. The two runs lost
at 23:39 UTC failed the same way (`Broken pipe`), again with the Docker gate running. So all three
uploads lost that day were lost while local Docker was busy, and every Daytona gate run on its own
was clean: do not run the two at once. It is a risk for a paid attempt too: the agent's work is
done and paid for when that copy happens, and without it there is no score. Harbor keeps the
workbook under the trial's `artifacts/` folder, so it can be scored by hand.

The 20:37 pass is the first pass of the gate on x86-64 through Harbor. It is a gate of the open-network copy,
not of the task as written: the two differ in that one line of `task.toml`, and none of the gate's
runs uses the network. A model attempt on the copy is not comparable with a locked-down attempt,
because the agent can reach the web.

**Checking for network use after the fact.** While the account is below Tier 3 the agent's network
cannot be closed on Daytona, so a run there is checked afterwards instead:
`_build/net_use_audit.py <jobs dir>` reads the agent's log, which records every command it ran and
every file it wrote, and flags web tools, downloads, installs, code that can open a connection, and
commands that decode and run hidden text. Tested on a planted log: all 7 network actions flagged,
3 harmless ones not. On the Gemini attempt: 0 flags in 54 steps. It is a check, not a lock: a
command written to hide its purpose could pass, and a flag has to be read by a person. A run with
a flag that holds up should be discarded. It reads opencode logs only.

`factory.gate` does not load `.env`, so `DAYTONA_API_KEY` has to be in its environment.
`factory.calibrate` loads it. Killing a run on this machine does not stop its sandbox, and an agent
in it keeps calling the model: `_build/daytona_sweep.py --task <name> --delete` removes that task's
leftover sandboxes, and should follow any run that was stopped early.

**Learned on the seven-model run (2026-12-06):**

- *Two sandboxes at a time.* The account ran two of this task's sandboxes (2 CPU, 4 GB each) at
  once and made the rest wait; Harbor retries the creation for up to 45 minutes. Seven models
  therefore run two by two, whatever `--max-parallel-models` says.
- *One account, several agents.* Every session on this machine uses the same Daytona key. Another
  agent's clean-up removed a live sandbox of this run. `_build/daytona_sweep.py` only touches
  sandboxes labelled with the task named to it; a sweep that deletes everything in the account
  must not be used while another run is live. Before a paid run, check that no other session is
  about to use the account.
- *Two runs of the same task.* A closing sweep of the first run would delete the second run's
  sandboxes. While a file `.daytona_sweep_hold_<task>` exists in the folder the sweep is run from,
  `--delete` only lists. `--session <text>` limits a sweep to one trial and is not held.
- *A meter for one run.* `_build/daytona_run_meter.py` (run with Harbor's own Python) reads the
  token counts from the agent's log inside each live sandbox of a task and prices them per model.
  It is the only live figure for one run when other sessions share the key. It can stop the run at
  a dollar figure (`--stop-usd`, `--run-pid`). On this run it read about a fifth above billing.
  It writes nothing into a sandbox.
- *A refusal by the model service restarts the trial from nothing*, up to twice, and each restart
  is paid for. With credits short this multiplies the loss. See "Seven more models" above.

## Keys and limits these runs depend on (read 2026-12-07, 02:00 UTC)

| What | Where it is set | Limit | State |
|---|---|---|---|
| OpenRouter key | `OPENROUTER_API_KEY` in the repo's `.env`; every session on this machine uses it | $300 a day, resets 00:00 UTC (was $150 until the evening of 2026-12-06) | $0.00 used so far on 2026-12-07 |
| OpenRouter workspace budgets | the OpenRouter workspace the key belongs to | $200 a day, $1,000 a week, $1,001 a month, $1,002 in all | $149.45 used in all |
| OpenRouter account credits | prepaid on the account, shared by all its keys | $150.00 bought in all | **$0.55 left; no model can run until credits are added** |
| Modal | token in `~/.modal.toml`; whichever sessions on this machine use Modal share it | workspace usage limit $350 (set 2026-12-06); credits $78.85 unused when last read on the billing page, 2026-12-06 morning | working again since 2026-12-07 01:53 UTC; the bill was not re-read after the gate and the network test (about 15 short sandboxes plus their verifier sandboxes, no model calls) |
| Daytona key | `DAYTONA_API_KEY` in the repo's `.env`; every session uses it | create and delete sandboxes only; two of this task's sandboxes at once; no network rules per sandbox (low tier) | working; no longer the backend |

`_build/spend_guard.py --check --env-file .env` prints the three OpenRouter figures and which one
is the smallest. The smallest is what a run can spend; on 2026-12-06 it was the credits, not the
key's limit.

## Running on another machine

Any Linux machine with Docker can run the gate and a model attempt with the house tools unchanged
(`--env docker`). `_build/remote_bundle.sh` copies the 38 files that needs (13 MB: `factory/`, this
task, the spend guard, the upload test) into a new folder, with no raw data, no runs and no `.env`.
`_build/remote_run.sh` then runs, on that machine: `setup` (Harbor 0.28.0), `probe` (the free upload
test; stop if it fails), `gate`, and `attempt <model> <stop usd> <budget usd>`. Checked on
2026-12-06: `factory.verify` passes from the bundle alone in a clean Linux container, and
`factory.calibrate` refuses to start there until the gate has passed there. Not yet run on a
rented machine.

boat.dev (looked at 2026-12-06) fits this as a plain machine: its sandboxes are x86-64 Ubuntu VMs
with Docker and Compose. Its own Harbor adapter (`harbor-box` 0.1.2, last released 2026-06-18)
cannot run this task: by boat's documentation it does not build the Dockerfile, refuses tasks with
a network policy (this task has `no-network`), cannot write to `/solution` or `/tests`, and does
not delete its sandbox. The house tools also accept only `docker`, `modal` and `daytona`.

```bash
sh benchmarks/lender-deals-v1/_build/remote_bundle.sh charlotte-01-model-to-closing <new empty folder>
```

## Not yet verified

- No model has run on Modal for this task. The gate there uses no model, so two things are
  untested: a full model attempt with the network closed, and whether uploads to the model service
  from Modal are clean (the fault that killed model runs on local Docker). Installing the agent is
  tested: an install-only run on Modal (opencode, 2026-12-07 02:13 UTC, no model key supplied, so
  no spend) finished in a minute with no exception (`runs/charlotte-01-modal/install_check/`).
- Why Modal's spend limit stopped blocking: not known. Nothing was changed from here after the
  usage limit was raised to $350 on 2026-12-06.
- Four models have attempted the task, once each, with the network open, all on the request as
  it read before the trailing-twelve-month sentence was added. No model has attempted the request
  as it now reads. Carbon, Grok, Sol and Sonnet have no result. No model has attempted the task as written, with the agent's network
  closed: that is now possible on Modal (on Daytona it needs Tier 3).
- The two grader changes of the seven-model run (the trailing-twelve-month column's date, and the
  rate cap split) are the builder's judgment. Nobody who underwrites loans has looked at them.
- Why exactly Carbon's first sandbox disappeared: the account's own audit log was not read (the
  key cannot read it). The finding comes from the timing and from another session's look at the
  other agent's history.
- Neither the spend guard nor the run meter has had to stop a real run at its limit: the
  seven-model run was stopped by hand. The meter's stop was tested only by its arithmetic.
- A fix for the upload corruption on local Docker, and whether unencrypted uploads are corrupted
  too (the test server did not echo large bodies back). Until a machine passes
  `_build/net_upload_probe.py`, a model attempt on it is not worth paying for.
- No blind human attempt, QA audit, or three-provider smoke run (ship gates 3 to 5).
- The liveness probe's expected values come from LibreOffice only. The final state itself is
  Excel's: it equals the results Excel stored in the lender's file.
- `xl set` refuses array formulas, what-if tables and shared-formula anchors. An agent that must
  change one of those has to use another route.
- The Debian packages and the `python:3.11-slim-bookworm` base tag are not pinned to exact versions.
