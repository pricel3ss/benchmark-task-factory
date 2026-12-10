# Load Data Benchmark Task Factory — Agent Operational Playbook

> **Audience:** Any AI agent or engineer picking up this repository cold. This playbook contains everything needed to triage raw datasets, test tasks for economic relevance and context sufficiency, generate Harbor v1.3+ tasks, run `$0` verification & ship gates, execute 8-model OpenRouter + Modal/Docker calibration runs, and forensically audit results.  
> **Vendor Highlights & Failure Ledger:** See [docs/CAD_FRONTIER_FINDINGS.md](../docs/CAD_FRONTIER_FINDINGS.md) for the live summary of verified frontier failures across labs.

---

## 1. Environment & Toolchain Setup

### Required Binaries & Auth
- **Harbor + Modal CLI:** Installed via `uv` at `/Users/paulrice/.local/bin/harbor` (`harbor==0.28.0`, `modal==1.7.0`, `dockerfile-parse==2.0.1`).
  - Reinstall/upgrade if needed: `uv tool install --force "harbor[modal]"`
  - Always prefix commands calling `harbor` with `PATH="/Users/paulrice/.local/bin:$PATH"`.
- **Modal Auth:** Stored at `~/.modal.toml`.
- **OpenRouter API Key:** Stored in gitignored `.env` (`OPENROUTER_API_KEY=...`). Never commit `.env`, `raw_data/`, `task_samples/`, `private_splits/`, or `runs/`.
- **Python:** Local system `python3` may be 3.9 (no `tomllib`, no backslashes in f-strings). Factory scripts (`factory/*.py`) are Python 3.9+ compatible; use `uv run --with <pkg> python3 ...` for ad-hoc local data inspection (`ezdxf`, `xlrd`, `modal`).

### Verified 8-Model OpenRouter Calibration Roster (Dec 2026)
| Alias | OpenRouter Model Slug | Input / Output ($/1M) | Role |
|---|---|---|---|
| `neon` | `openrouter/google/gemini-4-neon` | \$3 / \$15 | Primary buyer target (Google DeepMind) |
| `carbon` | `openrouter/google/gemini-4-carbon` | \$4 / \$20 | Google comparison tier |
| `openai` | `openrouter/openai/gpt-6.2-astra` | \$8 / \$40 | OpenAI flagship |
| `openai-low` | `openrouter/openai/gpt-6.2-sol` | \$2 / \$10 | OpenAI fast/cost tier |
| `anthropic` | `openrouter/anthropic/claude-fable-5.2` | \$8 / \$40 | Anthropic flagship |
| `anthropic-low` | `openrouter/anthropic/claude-sonnet-5.5` | \$2 / \$10 | Anthropic fast/cost tier |
| `muse` | `openrouter/meta/muse-wonder` | \$4 / \$20 | Meta SuperIntelligence Labs |
| `grok` | `openrouter/x-ai/grok-4.7` | \$2 / \$6 | xAI |

### Neutral Multimodal Harness Rule
- **Always use `--agent opencode`** (default in `factory/calibrate.py`) with `--allow-agent-host openrouter.ai`.
- Do **not** use `terminus-2` for CAD/visual tasks — `terminus-2` is text-only and silently drops images. `opencode` is verified multimodal across all 6+ families (`runs/canary-vision-v1/DIAGNOSTIC_REPORT.md`: 6/6 pass for \$0.41).

---

## 2. Pre-Scaffold Relevance & Validity Gates (Mandatory)

Before scaffolding **any** task or spending calibration tokens, enforce both gates in `.agents/rules/task-spec-gate.md` (backed by `docs/SPEC_STANDARD.md` and `docs/TASK_DESIGN_BRIEF.md`):

### Gate 1: The 3-Question Economic Value Gate
Every task (and every slice of a multi-slice world) MUST pass all three:
1. **Not already solved by deterministic software:** Existing 1-click tools or fixed formulas cannot do this — a paid professional currently does this work.
   - *REJECT example:* `traverse-01-field-reduction` (converting raw total-station bearings/distances to N/E/Z CSV) — Carlson/Civil 3D does this in 1 click. Do not pitch or spend calibration tokens on it.
   - *PASS example:* `projecta-01-fire-main-eco` and `cad-eco-door-bolting` — reconciling unstructured RFIs/ECOs/review sheets against multi-layer CAD assemblies while protecting untouched parts/utilities.
2. **Requires domain judgment over distributed, imperfect context:** The answer is not sitting in one clean field; the worker must reconcile multiple sources (drawings, RFI letters, multi-sheet Excel review records, specs), catch traps/conflicts/out-of-scope requests, and leave untouched work intact.
3. **Real-world economic or safety stakes:** Getting it wrong causes measurable real-world cost (undersized domestic water/fire mains, failed code inspection, procurement of wrong pipe material, altered vault parts).

### Gate 2: Context-Sufficiency & Key-Validity Gate
Score **only** what the agent-visible files in `environment/` strictly determine:
1. **Change Topology Preference Order:**
   1. **Real revision (`vN + RFI/ECN → vN+1`)** *(Gold standard — e.g., `ProjectA`)*
   2. **Posed change / what-if** with script-computed answer key
   3. **Planted errors** (controlled defect injection)
   4. **Cross-document reconciliation**
   5. **Reproduction** *(only if every scored value has a traceable input source)*
2. **Mandatory `tests/evidence_map.json` (`schema: "evidence_map_v1"`):**
   - Every scored key under `scored_values` MUST list exact `source_files` under `environment/`, `location` (sheet/row/cell/layer/handle), and a 1-line `derivation`.
   - Drop any unsourced or ambiguous as-built drift to `unscored_values`.
3. **Computing Oracle (`solution/solve.sh`):**
   - MUST compute the deliverable from `/workspace/` inputs at runtime. Never copy a pre-baked answer or hardcode answer handles/values.
4. **One Reading, or Every Reading:**
   - Eliminate ambiguity in `instruction.md` first. If two professional conventions are equally valid (e.g., in-place CAD note edit vs adjacent revision callout for Item 7), document both explicitly in `instruction.md` and accept both in `tests/grade.py`.
5. **Code Decides Reward + Numeric-Only `reward.json`:**
   - Harbor 0.28 raises `VerifierOutputParseError` if `reward.json` contains strings/booleans/nested dicts.
   - Write **only finite numbers** (`reward`, `partial_score`, `gate_*` as `0`/`1`) to `/logs/verifier/reward.json`, and write full diagnostic strings/arrays to sibling `/logs/verifier/reward_detail.json`.
6. **Shortcut-Cap Probes (`probes/probes.json`):**
   - Include at least: `shortcut_empty`, `shortcut_copy_unchanged`, and a domain-specific naive shortcut (e.g., `shortcut_naive_global_replace`). Every probe MUST score `<= 0.10`.
7. **Split & Count by World:**
   - Always set `world_id` in `[metadata]` of `task.toml`. Headline counts and public/private splits are always by `world_id`, never by overlapping task slices.

### Gate 3: Anti-Saturation, Zero-Spoiler & Full-Dataroom Gate (`ANTI_SATURATION_AND_DATAROOM_POSTMORTEM.md`)
Read [ANTI_SATURATION_AND_DATAROOM_POSTMORTEM.md](ANTI_SATURATION_AND_DATAROOM_POSTMORTEM.md) before authoring any task. Six ironclad rules:
1. **NEVER Cherry-Pick, Pre-Filter, or Scrub Cleared-Rights Datarooms (NO `250 MB` Cap!):** On cleared-rights deal rooms (`raw_data/private_investing_deals/`), do **NOT** scrub PII/HR/tax/lender files — we hold full rights. Strip **ONLY** strictly post-`T0` files (`> T0`) and optionally zero-signal `.jpg/.tif/.psd/.mp4/.bmp` photo/video dumps. Stage **ALL `<= T0` business folders intact** (multi-GB images cache once on Modal and boot in seconds). Never delete cross-era distractors (`2018` vs `2025` Closing Statements, PSAs, utility bills, stale `.xlsm` drafts, wrong-property decoys).
2. **Blind Executive Prompt (`<= 300` Words Prose):** Write `instruction.md` as a realistic VP / MD / Controller email. **Strictly ban** cell-by-cell fill-in tables (`C7:C53`), subfolder/filename pointers to hidden traps, trap-naming JSON keys (`double_counted_asset_account_count`, `page3_typo_usd`), closed multiple-choice `allowed_flags` menus, rigid intermediate row ordering, and any mention that decoys/redlines/typos exist.
3. **Hidden Verification vs. Neutral Sign-Off:** Keep `tests/grade.py` 100% automated on bottom-line outcomes, live XML `<f>` formula integrity, `>= 3` orthogonal Tickmark perturbations, zero collateral damage on untouched tabs/parts, and a concise neutral sign-off JSON (`<= 6` non-spoiling fields) + free-form `memo.md`.
4. **Mutate Real Messy Artifacts Over Starter Templates:** Prefer real `.xlsm`/`.xlsx`/`.step`/`.dwg` artifacts over pre-labeled templates.
5. **Canary-First IRT Rule:** Build **1** task → Modal ship-gate → run **2–3** frontier models sequentially (`$2–$5`) → confirm **20%–65% IN-BAND** failure rate & inspect trajectories **before** building task #2.
6. **Modal Warmup, Multi-GB Chunked-Layer Upload & OpenRouter Hygiene:** For multi-GB full datarooms (`> 500 MB` or `> 500` files), NEVER `COPY dataroom/` directly (2,700+ concurrent gRPC `MountPutFile` calls trigger `StreamTerminatedError`, and a single 4 GB tarball can reset mid-S3-multipart). Instead: pack `COPYFILE_DISABLE=1 tar -cf - -C environment/dataroom . | gzip -1 | split -b 300m - environment/dataroom_parts/part_`, put `dataroom/` in `environment/.dockerignore` (keeping `environment/dataroom/` on disk for `factory.verify`), use one `COPY dataroom_parts/part_XX /tmp/dataroom_parts/part_XX` per chunk in `Dockerfile` (so Modal uploads sequentially and caches every `300 MB` layer permanently), and extract + SHA-256 lock in one `RUN` step. Warm cold Modal images once (`harbor run --agent nop --env modal --n-samples 1 --n-concurrent 1`) before `factory.gate` (`oracle x5`). Enforce OpenRouter `>= $5.00` pre-flight credit floor and cap concurrency (`--max-parallel-models 2 --n-concurrent 2`, or `1×1` when balance `< $30`).

---

## 3. Step-by-Step Task Generation Workflow

### Step 1: Inspect Raw Data & Convert Proprietary CAD Formats
- Unpack archives into `raw_data/unpacked/<dataset>/` (gitignored).
- **Data rooms and Excel models:** before planning tasks from a deal room, run the three-study method (§8.1) and cut the world into slices (§8.2). Before designing any task around a workbook, run the free recalculation test against the workbook's own stored values (§8.3).
- **DWG → DXF Conversion Gotcha:**
  - `LibreDWG` (`dwg2dxf` 0.13.3) fails with `READ ERROR 0x100` on many AutoCAD 2010–2018 / Chinese Tianzheng `.dwg` files.
  - **Use ODA File Converter (`ODAFileConverter` Linux `.deb`) headlessly via `xvfb-run` on Modal** (`ODAFileConverter <in_dir> <out_dir> ACAD2018 DXF 0 1 "*.dwg"`). It decodes Tianzheng/AutoCAD DWGs cleanly with intact UTF-8 Chinese text, layers, frozen states, and handles.
  - If the resulting ASCII `.dxf` is large (e.g. 137 MB), `gzip -6` it into `environment/drawings/*.dxf.gz` (~3 MB) and `gunzip` it inside `environment/Dockerfile` before computing SHA-256 tamper checksums.

### Step 2: Scaffold & Author Task Files
Start from `templates/harbor_deterministic/` (or `templates/harbor_hybrid_rubric/`) or copy the gold-standard reference task `benchmarks/projecta-cad-v1/projecta-01-fire-main-eco/`.

Required directory layout:
```
benchmarks/<pack>/<task-id>/
├── task.toml                  # schema_version = "1.3", [task] name = "loaddata/<task-id>"
├── instruction.md             # Clear engineering brief; NEVER leak exact answer counts/handles in schema examples
├── environment/
│   ├── Dockerfile             # Installs tools, unpacks inputs, writes /etc/loaddata_input_sha256.txt; NEVER copies tests/ or solution/
│   └── <raw inputs>           # Only genuine agent-visible inputs (NO README spoilers, NO preview answer crops)
├── solution/
│   └── solve.sh               # Computing oracle (chmod +x)
├── tests/
│   ├── test.sh                # Tamper check via sha256sum -c + runs python3 /tests/grade.py (chmod +x)
│   ├── grade.py               # Deterministic verifier -> numeric reward.json + reward_detail.json (chmod +x)
│   └── evidence_map.json      # schema: "evidence_map_v1"
└── probes/
    ├── probes.json            # schema: "probes_v1"
    └── *.sh                   # Shortcut probes (chmod +x)
```

### Step 3: Static Verification (`$0`)
```bash
PATH="/Users/paulrice/.local/bin:$PATH" python3 -m factory.verify \
  --strict-evidence-map benchmarks/<pack>/<task-id>
```
Checks: `harbor lint`, TOML schema, Dockerfile leak scan, non-empty computing oracle, strict `evidence_map.json` paths under `environment/`, and world-level grouping.

### Step 4: Two-Sided Behavioral Ship Gate (`$0` LLM spend)
```bash
PATH="/Users/paulrice/.local/bin:$PATH" python3 -m factory.gate \
  benchmarks/<pack>/<task-id> \
  --env modal \
  --oracle-k 5 \
  --out-dir runs/gates
```
Pass requirements (writes checksum-locked `runs/gates/<task-id>/gate.json`):
- **Oracle:** `5/5 = 1.000` (100% deterministic pass)
- **NOP:** `1/1 = 0.000`
- **All `probes/probes.json` shortcuts:** `<= 0.10`

---

## 4. Multi-Model Calibration & Forensic Auditing

### Running Calibration (`factory/calibrate.py`)
Always get explicit user approval and set `--budget-usd` before paid runs:
```bash
PATH="/Users/paulrice/.local/bin:$PATH" python3 -m factory.calibrate \
  --tasks-dir benchmarks/<pack> \
  --include-tasks <task-id> \
  --models neon carbon openai openai-low anthropic anthropic-low muse grok \
  --max-parallel-models 8 \
  --env modal \
  --k 1 \
  --budget-usd 12.00 \
  --gates-dir runs/gates \
  --out-dir runs/<run-name>
```

### Mandatory Forensic Failure Policy
Never cite a `0.0` score as a model failure without inspecting `verifier/test-stdout.txt`, `verifier/reward_detail.json`, and `agent/opencode.txt`:
- **Valid `FAIL`:** Agent finished or hit Harbor task timeout and produced a wrong/corrupted deliverable (e.g., modified untouched parts, missed fire-main labels, violated handedness).
- **`INVALID` (excluded from pass-rate denominator, always reported):**
  - Provider `403 SAFETY` / `content_policy_violation` aborts (auto-detected by `factory/calibrate.py` as `PROVIDER_SAFETY_ABORT`).
  - Ungraded infrastructure crashes / non-zero harness aborts (`exit 130`, container disconnects).
- **Rule 7 Cross-Family Consensus `HOLD`:** When `>= 2` distinct model families fail identically against the key, `factory/calibrate.py` flags `HOLD` — audit the verifier/prompt for ambiguity before trusting the score!
- **Statistical discipline:** Report **per-model breakouts** (never cross-model averages). Beta posterior verdicts stay `INCONCLUSIVE` until `>= 80%` posterior mass (`k >= 3` recommended for buyer-facing claims).

### Spend in Stages (Lender-Deals Rule, Dec 2026)
Paul, 2026-12-06: "review ALL of our work here and make sure these are the BEST tasks we can submit ... before we light more of my openrouter credits on fire." About \$50 had gone on a task that holds an agent for 6 to 17 minutes.

Every proposal for a paid run states three things first: how long the task holds an agent, whether it would separate models, and what an independent attack on the grader found. Then spend in this order:
1. **Build, self-test, independent grader attack, gate on Modal.** No model spend. The attack is a separate agent given the task folder and asked to score 1.0 without doing the work.
2. **Free dry run.** A session agent attempts the task inside the task container without sight of the key. An anecdote, never a score: it shows how long the task takes and where it trips.
3. **One paid attempt by the cheapest capable model with a hard stop** (about \$15). If it passes cleanly, harden the task before another dollar.
4. **Only then three providers, three attempts each,** with a stop per attempt. Never fan out eight models on an unproven task.

Before step 3, read all three OpenRouter limits and name the one that binds (§6 item 9):
```bash
/opt/anaconda3/bin/python3 -I -B benchmarks/lender-deals-v1/_build/spend_guard.py --check --env-file .env
```
`--budget-usd` is checked between models, not during a run. To cap one attempt, wrap the command in the same script (`--jobs-dir DIR --prices IN,CACHE,OUT --stop-usd N --log F -- <command>`). Planning rate from three priced attempts: about \$0.50 to \$0.65 per agent-minute at high effort.

The grader is frozen at the first model run. A change after seeing answers makes a new task version, and the earlier trials are quoted as "0 of N as run".

---

## 5. Current Dataset & Task Inventory (Dec 2026)

| Source / Task | Path | Economic Gate | Gate / Calibration Status |
|---|---|---|---|
| **ProjectA — Site Fire Main ECO** | `benchmarks/projecta-cad-v1/projecta-01-fire-main-eco` | **PASS** (Real RFI/review revision, zero-spoiler prompt, 11 fire-main vs 1 same-layer domestic inlet + 25 frozen + 6 non-fire + out-of-scope indoor RFI) | **SHIP-GATED** (Oracle 5/5, NOP 0/1, 3 probes `0.00`; pre-tighten pilot: Neon/Astra PASS, Grok 5/6) |
| **ProjectA — Tower 4 Structural Revisions** | `benchmarks/projecta-cad-v1/projecta-02-tower4-structure` | **PASS** (Real 4-item structural revision across 10 sheets / 56k entities, zero-spoiler prompt, cross-sheet workbook trap, 400x900 vs 200x900 beam trap, floor-range column disambiguation) | **SHIP-GATED** (Oracle 5/5, NOP 0/1, 3 probes `0.00`); ready for calibration (`--max-parallel-models 2`) |
| **ProjectA — Tower 4 Sprinklers (Real Geometry)** | `benchmarks/projecta-cad-v1/projecta-03-tower4-sprinklers` | **PASS** (Real `v1 → v2` 25k-entity MEP geometric synthesis: 15 heads + header extension + vertical sub-main + 5 branches + `DN25/32/50` labels + Item 10 basement out-of-scope trap + 25,031 untouched entities) | **CALIBRATED 6/6 PASS** on Modal (`Astra` `444s/$0.44`, `Muse` `555s/$1.35`, `Neon` `995s/$1.56`, `Grok` `1021s/$1.95`, `Fable` `1065s/$3.41`, `Carbon` `1980s/$2.02` — **4.5× time / 7.8× cost spread**). Lesson: never leak bay shift/grid counts in `instruction.md`. |
| **Xpert Systems — Sheet-Metal Chassis & PEM ECO** | `benchmarks/xpert-cad-v1/xpert-03-sheetmetal-pem-eco` | **PASS** (378-face / 149-cyl / 6-solid formed sheet-metal chassis + 5 clinched PEM nuts `SM-01.STEP`, zero-text-layer 2D orthographic ECO drawing: upgrade 4 outer M2.5→M4 PEMs, preserve center M2.5 PEM, cut asymmetric `+Y` IEC C14 + M3 + ground lug) | **CALIBRATED 6-MODEL ON MODAL ($5.81):** **Gemini 4 Neon FAIL (`0/1`, 4/6 gates, `590s/$1.52`)** — misread `Z=20.0` as `Z=28.0` & cut IEC C14 / M3 holes 8 mm too high; **all 5 peers PASS 6/6** (`Muse` `192s/$0.43`, `Fable` `375s/$1.63`, `Astra` `449s/$0.69`, `Grok` `580s/$0.71`, `Carbon` `952s/$0.84`). **Neon is now 0/2 on complex 3D STEP ECOs.** |
| **Merif — Multi-part Assembly ECO** | `raw_data/unpacked/merif_tasks/CadTasks-main/in-band/cad-eco-door-bolting` | **PASS** (Multi-part STEP assembly + BOM ECO) | Calibrated 8-model (`runs/cad-hard-8model`): **Neon FAIL** (shaved 6.62 kg off untouched `PRT-001`), **Sonnet 5.5 FAIL** (broke gasket), **Carbon INVALID** (`403 SAFETY`), OpenAI/Fable/Muse/Grok PASS |
| **Merif — Single-part ECN** | `raw_data/unpacked/merif_tasks/CadTasks-main/in-band/cad-ecn-td-36355-revb` | **PASS** (Handedness trap) | Calibrated 8-model (`runs/cad-hard-8model`): **Grok 4.7 FAIL** (`89.77%` mirror error); others PASS |
| **Porter Dynamics (PD-CAD-07)** | `raw_data/Porter Dynamics - Lode samples (PD-CAD-07)` (1.45 GB) | **HIGH POTENTIAL** (1,710 `.SLDPRT` + 371 `.SLDASM` cement kiln + 3 PE-stamped CEMEX PDF drawings) | `.7z` has 0 `.STEP` files (needs SolidWorks `.STEP` export for 3D Linux CAD); 3 PDFs ready for multimodal drawing audits |
| **Porter Dynamics — Clinker Silo Visual Audit (PDF)** | `benchmarks/porter-cad-v1/porter-01-clinker-silo-audit` | **PASS** (3 zero-text-layer PE-stamped CEMEX PDFs: RFC vs IFB holds, NAVD29/NAVD88 `+0.43 FT` survey conversion, cross-sheet elevation tie-in, Roof Beam Connections `SS#1..FS#6`, 17 equipment tags) | **CALIBRATED 6/6 PASS** on Daytona (`Fable 5.2` `296s/$1.55`, `Astra` `304s/$0.77`, `Muse` `368s/$0.67`, `Neon` `402s/$0.40`, `Carbon` `716s/$1.11`, `Grok 4.7` `734s/$1.94`; 0 open-internet hits). Proves pure 2D PDF extraction is saturated. |
| **Xpert Systems — Visual Drawing 3D STEP ECO** | `benchmarks/xpert-cad-v1/xpert-02-visual-drawing-eco` | **PASS** (Zero-text-layer 2D orthographic ECO PDF → 8-part 3D STEP assembly ECO: asymmetric poka-yoke pins `Ø6`/`Ø8`, `+X` cable notch, M8→M10 slots/holes, 6 untouched parts, `assembly.step` + `bom.csv`) | **PARTIAL CALIBRATION** on Daytona: `Astra` PASS 6/6 (`244s/$0.34`), `Neon` PASS 6/6 (`1674s/$0.96`, 6.9× slower, 0 open-internet hits); `Fable`/`Carbon`/`Muse`/`Grok` pending OpenRouter credit top-up (`$0.55` left). |
| **Xpert Systems — XY Stage Payload ECO (Markdown)** | `benchmarks/xpert-cad-v1/xpert-01-xy-stage-payload-eco` | **PASS** (8-part IP-cleared 3D STEP assembly ECO with markdown spec) | Calibrated (`Astra`, `Sol`, `Fable`, `Neon` PASS 6/6; `Sonnet 5.5` 5/6) — superseded by visual-drawing-only `xpert-02` |
| **CADfilesLot123 (Xpert — Remaining)** | `raw_data/unpacked/xpert_cad/CADfilesLot123` (`SM-01.STEP`, `CAST-VB-001.step`, LOT1/LOT2) | **HIGH** (Sheet-metal assembly with PEM nuts, cast valve body, 41 additional parts) | Ready for additional 3D STEP worlds |
| **Project Traverse (T1)** | `benchmarks/traverse-cad-v1/traverse-01-field-reduction` | **FAIL** (1-click trig reduction in Civil 3D/Carlson) | Gated technically, **DO NOT PITCH / DO NOT CALIBRATE** |
| **Rapid Theory** | `raw_data/Rapid-Theory-deidentified.zip` | **N/A (NOT CAD)** (Commercial insurance ops) | Excluded from CAD pitch |
| **Lender Deal Rooms — Charlotte: Model to Closing** | `benchmarks/lender-deals-v1/charlotte-01-model-to-closing` | **WEAK AS BUILT** (a real revision of a lender's bridge-loan model, but the request lists every change, so the work left is data entry) | **GATED, NOT READY TO SUBMIT** (review: `benchmarks/lender-deals-v1/REVIEW_2026-12-06.md`). Modal gate with the agent's network closed: oracle 5/5, NOP 0, 3 probes 0. Four model attempts on earlier versions (Daytona, network open): **0 of 4 as run**, 6 to 17 agent-minutes; the grader was later changed, so no pass rate exists. Grader fooled two ways by an independent attack. No further Charlotte task is planned (Paul, 2026-12-06); a nine-slice plan is parked in the review, section 4a. |
| **Lender Deal Rooms — Nashville (Hotel Bridge Loan in Underwriting)** | `raw_data/unpacked/private_investing_deals/hiex_nashville_west_end` (33 files, 47 MB) | **HIGH** (the loan in the lender's final model is over both limits the model states; the appraised values were never entered; the room holds three versions of the books, two appraisal forecasts and three borrower projections) | **STUDIED, NOTHING BUILT.** One world cut into six step tasks and one long-horizon task (N1 to N7), value order, in `benchmarks/lender-deals-v1/README.md`. The model recalculates outside Excel at 99.58% after a two-pattern rewrite. No model and no dry-run agent has tried a slice. |
| **Lender Deal Rooms — Sacramento (C-PACE Construction Financing)** | `raw_data/private_investing_deals/2101 J Street - Sacramento, CA` (163 files) | **NOT ASSESSED** | Manifest only. Its model recalculates outside Excel at 73.06% as received, 99.95% with the first causes pinned. |

---

## 6. Known Gotchas & Quick Fixes
1. **Harbor 0.28 CLI flags:** Use `--n-samples` (not `--n-attempts`), `--include-task-name` (not `--task-name`), `--agent-timeout-multiplier`, and `--allow-agent-host openrouter.ai`.
2. **`task.name` lint rule:** Must be `org/name` (e.g. `loaddata/projecta-01-fire-main-eco`).
3. **Never leak counts in `instruction.md`:** Use `0` or `"<placeholder>"` in JSON schema examples, never the real expected counts/handles.
4. **Modal `DeprecationError` warnings:** Harbor 0.28 prints Modal `outbound_domain_allowlist` deprecation lines to stderr; these are harmless warnings, not failures.
5. **OpenRouter `in_flight_budget` rate limits:** Launching 8 high-reasoning models simultaneously reserves concurrent credit on OpenRouter and can trigger `ApiRateLimitError (in_flight_budget)` on smaller balances. Use `--max-parallel-models 2` or `3` (or top up OpenRouter credits) to avoid `INVALID` trials.
6. **JSON serialization of NumPy/ezdxf types:** Always cast `bool(...)`, `int(...)`, `float(...)` explicitly before `json.dumps(...)` in `tests/grade.py` so `reward_detail.json` never hits `TypeError: Object of type bool is not JSON serializable` (`numpy.bool_`).
7. **Internal-only docs:** Keep `docs/TASK_DESIGN_BRIEF.md` internal-only (references vendor names).
8. **Daytona (`--env daytona`) Tier 1/2 recipe:** Daytona Tier 1/2 blocks custom `network_mode = "no-network"` (`DaytonaBadRequestError: update_network_settings`) and caps total concurrent disk/CPU. To calibrate cleanly on Daytona while keeping canonical `benchmarks/*/task.toml` strictly `no-network`: stage copies in `/tmp/pilot_stage/`, omit `network_mode`, set `cpus = 1`, `memory_mb = 2048`, `storage_mb = 3072` (or `5120` for CadQuery), pass `--models-file /tmp/pilot_stage/models_direct.json` (`allow_hosts: []`), and **always audit `agent/opencode.txt` post-run** to verify zero open-internet calls. Also check OpenRouter `/api/v1/credits` before launching multi-model runs.
9. **OpenRouter has three limits behind one key, and the smallest is what a run can spend:** the key's daily limit, the workspace's budgets, and the account's prepaid credits. `OPENROUTER_API_KEY` in `.env` is shared by every agent session on this machine. Print all three with `benchmarks/lender-deals-v1/_build/spend_guard.py --check --env-file .env`. When reporting a limit, always name the provider, the variable, the file, the limit and its period, what is left, and who else spends on it. "The limit was raised" can mean any of the three: re-read them and say which moved.
10. **A credit shortfall looks like a rate limit and is paid for three times.** OpenRouter answers HTTP 402 before the balance reaches zero (credit is held for requests in flight). Harbor reports it as `ApiRateLimitError` and restarts the trial from nothing, up to twice (`factory.calibrate` passes `--max-retries 2`); each restart is billed. The real message is the last line of `agent/opencode.txt`, which Harbor wipes on a retry.
11. **A stopped run leaves its sandbox alive.** Harbor gives a Modal sandbox a 24 hour lifetime, and an agent left in one keeps calling the model. After any stopped run: `~/.local/share/uv/tools/harbor/bin/python -I -B benchmarks/lender-deals-v1/_build/modal_sweep.py --task <task-id> --delete` (Daytona: `daytona_sweep.py`, same arguments). Both touch only sandboxes of the task named. Never run an account-wide delete while another session's run is live: one such clean-up removed a live sandbox of a paid run.
12. **Local Docker on this Mac is for gates only.** OrbStack 2.2.5 corrupts about 1 in 10 large uploads from a container, which kills the agent with `EPROTO: The TLS handshake failed`. Of 47 local model trials under `runs/` on 2026-12-06, 27 died of it; 0 of 114 Modal trials show it. Before reading any local Docker score, check `agent/opencode.txt` for `EPROTO`. Free test for any machine, no key needed: `benchmarks/lender-deals-v1/_build/net_upload_probe.py`.
13. **Do not set `DOCKER_DEFAULT_PLATFORM=linux/amd64` for a Harbor run on an ARM Mac.** Harbor builds its network-control sidecar for the native architecture and the run dies. Make a Dockerfile that installs an architecture-specific binary choose it with `dpkg --print-architecture`.
14. **LibreOffice's desktop-menu package breaks agent installs.** It writes its own `/etc/mime.types`; any later `apt-get install` then stops at a prompt, and agent harnesses run one to install themselves. Leave the package out of the image.
15. **No `__pycache__` in a task folder.** A stray one changes the task checksum the gate records. Run Python that imports from a task folder with `-B`.
16. **An exception is not always a lost trial.** `opencode` can crash with `EPIPE` while exiting, after its final message; Harbor records `NonZeroAgentExitCodeError` although the deliverables are complete and scored. Read the trial's artifacts before classifying it `INVALID`.
17. **Daytona, further to item 8:** the account runs two sandboxes of a task at a time whatever `--max-parallel-models` says; every session on this machine shares `DAYTONA_API_KEY`; `factory.gate` does not load `.env`, so the key must be in its environment; and uploads to the verifier sandbox were lost three times, each time while a local Docker gate was running, so do not run the two at once.
18. **Is the network really closed on Modal? Tested 2026-12-07:** a `no-network` task resets HTTPS fetches to every site; with `--allow-agent-host openrouter.ai` only that host answers. Name lookups still answer and only HTTPS was tried, so say "web fetches are blocked", not "no packets leave". Test: `benchmarks/lender-deals-v1/_build/net_lock_probe_solve.sh` in place of a task's `solution/solve.sh`.
19. **This second brain is hand-kept here.** `second_brain/scripts/build_second_brain.py` writes `INDEX.md`, `DEEP_DIVES/` and the catalogs into `~/Projects/rl_environments/workspace/benchmark_second_brain`, not into this folder, and does not write `PATTERNS/` at all. Copying a rebuilt `INDEX.md` over this one would drop the hand-added navigation lines.
20. **Reviewing subagents:** they cannot write their own report file in this harness (take the report from the hand-back text), and a filename rule does not keep them out of excluded files (a `*.pdf` loop opened two personal records). Copy the in-scope files to a staging folder and brief them on that.

---

## 7. Core Frameworks Uncovered (Read Before Authoring Any New Task)

1. **The Saturation Boundary (Don't Waste Tokens on Solved Patterns):**
   - **Saturated:** Pure 2D PDF extraction (even `0` text chars — `porter-01` went 6/6 PASS via `pdftoppm`+PIL), simple flat-plate 3D ECOs (`xpert-01`/`02`), single-part extrusions (`md36271`), and hinted 2D geometry copies (`projecta-03`).
   - **Proven Frontier-Breakers:** (a) **Complex non-primitive multi-body 3D B-rep surgery** (100–400 faces, bends, toroidal fillets, B-splines, clinched fasteners), (b) **zero-text-layer 2D orthographic drawings coupled directly to 3D B-rep edits**, (c) **untouched-part preservation + silent-corruption traps**, and (d) **zero-spoiler 40+ sheet / 50k+ entity 2D revisions with implicit cross-sheet intent traps**.
2. **Zero-Spoiler Prompt Discipline:**
   - Never mention bay shift distances, grid dimensions, entity counts, or trap handle IDs in `instruction.md`. Make the agent discover geometry and conventions from the baseline CAD files and RFI/review documents.
3. **Differential Verifier Hygiene:**
   - Use **differential `orig` vs `rev` point-in-solid checks** on untouched walls (never assume factory walls have no pre-existing slots), **exact analytical volume-delta gates**, and **connected-component topological graphs** for 2D MEP networks.
4. **Sales-Ready Outreach Framing:**
   - Whenever summarizing failures for labs/buyers, pair plain-English stakes (for PMs) with forensic technical proof (for researchers) and always include: **(1) the task created, (2) what failed explicitly (with passing peer contrast), and (3) which exact dataset(s) help.** See [../docs/MASTER_CAD_LAB_OBSERVATIONS.md](../docs/MASTER_CAD_LAB_OBSERVATIONS.md).

---

## 8. Finance Deal Rooms & Workbook Tasks (Read Before Building From a Data Room)

Findings of the `lender-deals-v1` session, 2026-12-06. Full notes with evidence and the list of what was not checked: [DEAL_ROOM_FIELD_NOTES.md](DEAL_ROOM_FIELD_NOTES.md). Pack records: [../benchmarks/lender-deals-v1/README.md](../benchmarks/lender-deals-v1/README.md) and [REVIEW_2026-12-06.md](../benchmarks/lender-deals-v1/REVIEW_2026-12-06.md).

1. **Study the room three ways, then re-check.** One reviewing agent each for (a) the documents and the decision, (b) the chain of model versions, (c) the final model against its documents. Give them a staged copy of the in-scope files and the question, not the builder's conclusions. Then repeat for yourself every figure the plan rests on. What to expect: documents determine only a small share of a lender model's typed inputs (397 of 3,501; 200 of 4,858); most model revisions are re-pricing with no document behind them; the lender's real files disagree with their own documents; the date in a file name is not the date of its contents.
2. **Cut the world into slices** (`docs/SPEC_STANDARD.md` §2; Paul, 2026-12-06: "shouldn't we be taking the long task and breaking it into smaller high evts?", pointing at the Esskay sample tasks). Propose a table of step tasks plus one long-horizon task, never a list of long tasks. Each step is handed the correct result of the steps before it. Each slice passes Gate 1 on its own; drop one that a system prints in one click. No step's key sits inside another step's key. One image and one parameterized grader per job. Measure the steps before paying for the long-horizon task.
3. **Run Excel models without Excel.** File-first Linux container, LibreOffice 26.8.3.1 pinned by checksum, the `xl` cell tool (`benchmarks/lender-deals-v1/_shared/xl/`), and a working copy with Excel-only behaviours rewritten. The engine never saves the working file. First step for any workbook, free:
   ```bash
   /opt/anaconda3/bin/python3 -I -B "research_notes/Emulating Excel for agent environments/fidelity_test/lo_fidelity.py" <work dir> <report dir> --timeout 900 <workbook>
   ```
   It compares every formula cell with the value Excel last stored and traces each mismatch to its first cause. Known Excel-only behaviours: database add-in functions, `NUMBERVALUE` on text, `EOMONTH` on text, `TEXT(x,"yyy")`, an array constant inside `OFFSET` (silently wrong, no error), approximate `VLOOKUP` on an unsorted list. Agreement on the file as received does not prove agreement after inputs change.
4. **Compute the key from the documents the agent is given.** A lender's "final" file carries its own stale labels and errors and may have been saved months after the event. What no document carries (a forward curve, an index-rate table, a payoff figure) is handed in and listed as given in the evidence map, never scored as something to find.
5. **Workbook grader rules** ([PATTERNS/03](PATTERNS/03_verifier_and_rubric_architectures.md), last section): recalculate the submission yourself; no unweighted percentage allowance; liveness over the formulas, not one path; score the flags; one reading or every reading decided before the first model run; keep exploit files as regression cases.
6. **A request that lists the changes is data entry.** Hand over the documents and the model and ask for the result. Report agent-minutes and steps beside every score.
7. **Personal records stay out.** Guarantors' tax returns, bank statements and personal financial statements are left out of every task and not opened (the builder's default; no planned task needs them).
