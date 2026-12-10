# 02 — Environment Topologies & Runtime Architectures

Your environment topology dictates **what skills can be measured**, **infrastructure cost**, and **RL trainability**.

| Topology | Canonical Examples | Runtime / Packaging | Strengths | Bottlenecks |
|---|---|---|---|---|
| **1. Single Container + Separate Pristine Verifier** | `DeepSWE v1.1`, `Terminal-Bench 2/4`, `SWE-Bench Pro V2`, `RSI Bench`, `DAYJOB` | **Harbor (`>=0.25.0`)** (`task.toml`, `Dockerfile`, `[[verifier.collect]]`) | Industry-standard interchange (runs on Harbor, NeMo Gym, Prime `verifiers`, OpenEnv); blocks container tampering | Static filesystem unless background daemons/services are added |
| **2. Multi-App Simulated Workspace ("World")** | `APEX-Agents` (9 apps, 63 tools), `AppWorld` (9 apps, 457 APIs), `TheAgentCompany`, `Toloka Arena` | Harbor + Archipelago / Docker Compose / MCP servers | Realistic cross-tool synthesis (Mail + Chat + Docs + Sheets + DB); amortizes 1 world → N tasks | Environment is frozen while the agent thinks unless dynamic events are added |
| **3. Dynamic / Asynchronous Multi-Party Organization** | `Cooperation Bench` (Scale `AgentEnv`, 21 staff, 41 contacts), `CoworkerBench` (Mercor), `Meta Gaia2` | Event-driven simulators + simulated NPCs + async clocks | Tests coordination, contention, evolving requirements, and unrequested mid-task state changes | Non-determinism from LLM-simulated coworkers; requires `pass^3` / `pass^5` |
| **4. Combined Computer Use + Tool Use (CU + TU)** | `Westworld Finance Diligence Bench` (Halluminate), `OSWorld 2.0` (VM + 31 self-hosted sites), `Cua-Bench` | Full desktop VM (GUI/Excel/browser) + structured API/MCP tools | Mirrors real knowledge work (GUI spreadsheets + data room + email/chat APIs) | Heavy compute & long trajectories (100–318 steps); needs checkpoint scoring |
| **5. Task-Centric Web Simulators** | `Westworld v1` (Halluminate: Noodle Flights, GoodBuy, Azora, Megamart) | Self-hosted lightweight web app clones (only high-value workflows) | Zero CAPTCHA/DOM-drift noise; deterministic RLVR; proven sim-to-real transfer (Yutori Navigator) | Requires engineering to build each app clone |
| **6. Live Web with HTTP Interception Proxy** | `ClawBench` (63 live platforms), `WebBench`, `BrowserBench`, `Online-Mind2Web` | Real browser + HTTP interceptor proxy | Zero simulator maintenance; real-world adversarial web | Live site drift, CAPTCHAs (25–50% stealth distortion per BrowserBench), cannot reset state |
| **7. Zero-Instruction Interactive Abstract Worlds** | `ARC-AGI-3`, `WitnessBench` (Fleet AI) | Turn-based state machine with action-efficiency tracking | Pure fluid intelligence & world-modeling with zero language/knowledge priors | Narrowly measures abstract agency, not domain knowledge work |

---

## Workbook Environments Without Excel (Lender-Deals Field Findings, Dec 2026)

A variant of topology 1 for tasks whose input and deliverable is a large Excel model. Full notes: [../DEAL_ROOM_FIELD_NOTES.md](../DEAL_ROOM_FIELD_NOTES.md) §3. Research behind the choice: `reports/Emulating Excel for agent environments.md`.

| Piece | What it is | Why |
|---|---|---|
| File-first Linux container | The workbook, its documents, a shell and Python. No GUI and no Excel | It is the field's standard (SpreadsheetBench 2, Vals, MBABench). Real Excel needs a Windows machine and an unattended licence per instance, and Microsoft's product terms since 1 May 2026 bar bot-driven Office outputs from AI training (the report's reading, not legal advice) |
| One pinned headless engine | LibreOffice 26.8.3.1 installed by checksum, x86-64 or ARM package chosen at build | The answer key is validated on exactly this build |
| Thin cell tool (`xl`) | Reads and edits cells inside the workbook file. The engine recalculates and never saves the working file | An engine save drops the what-if table, the iterate flag and defined names, and rewrites the VBA project |
| Working copy | Excel-only behaviours rewritten at the XML level; database add-in cells frozen to their stored values | As received, three lender models agreed with Excel's stored results on 99.26%, 83.56% and 73.06% of formula cells. After a short list of rewrites the first two reach 100.00% and 99.58%; the third reaches 99.95% with its first causes pinned |

**Free test before building anything.** Every workbook stores the value Excel last computed for each formula cell. Overwrite the stored values with a marker, recalculate in the pinned engine, compare, and trace each mismatch to its first cause.

**Limit of that test.** Agreement on the file as received does not prove agreement after inputs change: one array-offset pattern gives silently wrong numbers only once the as-of date moves.


## Unpruned `<= T0` Dataroom Rule (Dec 7, 2026 Post-Mortem)
- **Never cherry-pick, pre-filter, or PII-scrub cleared-rights deal rooms down to 1 folder / ~100 files to satisfy an arbitrary `250 MB` Docker cap.** On cleared-rights data (`raw_data/private_investing_deals/`), we have full rights — do **not** strip PII/HR/tax/lender files. Strip **only** strictly post-`T0` files (`> T0`) and optionally zero-signal photo/video dumps (`.jpg/.tif/.psd/.mp4/.bmp`). Keep **every `<= T0` business folder intact** (multi-GB images cache once on Modal and boot in seconds) so cross-era distractors (`2018` vs `2025` Closing Statements, PSAs, utility bills, stale `.xlsm` drafts, wrong-property decoys) remain real. See [ANTI_SATURATION_AND_DATAROOM_POSTMORTEM.md](../ANTI_SATURATION_AND_DATAROOM_POSTMORTEM.md).
