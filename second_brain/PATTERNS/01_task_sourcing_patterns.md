# 01 — Task Sourcing Patterns Across 270+ Benchmarks

How frontier benchmarks acquire tasks determines **contamination half-life**, **realism**, and **cost per task**.

| Sourcing Pattern | Canonical Examples | Pros | Failure Modes / Risks | Best Use Case |
|---|---|---|---|---|
| **1. Original Authored, Never-Merged** | `DeepSWE` (Datacurve), `Terminal-Bench`, `APEX-SWE`, `FrontierMath` | Zero pretraining contamination; behavioral verifiers written from scratch; short natural prompts | High expert authoring cost; requires blind human re-solve to prevent ambiguity | Frontier coding, systems, math, and verifiable vertical tasks |
| **2. Real Anonymized Production Archives** | `Westworld Finance Diligence Bench` & `DealTrace` (Halluminate), `ShelfLife` & `CorpLaw` (Idler), `HealthBench Professional` (OpenAI) | Highest possible realism & economic validity; natural cross-artifact messiness & delayed ground truth | Legal/IP clearance & PII/entity de-identification; preserving cross-file join keys | **Highest-ROI moat for `rl_environments`** — enterprise workflows, diligence, ops, DFIR, CAD/surveying |
| **3. Expert Role-Played "Worlds"** | `APEX-Agents 1.0/1.1` & `CoworkerBench` (Mercor), `Cooperation Bench` (Scale), `Plato` | 1 world (5–10 days of human role-play, ~160 files) amortizes across 8–15 tasks; zero client NDA risk | Sim-to-real gap if role-play feels contrived; requires adversarial iteration against frontier models | Multi-app white-collar knowledge work (IB, Law, Consulting, Property Mgmt) |
| **4. Adversarial Frontier-Failure Mining** | `sudo L7` (Surge AI), `DAYJOB` (Surge AI), `Humanity's Last Exam` | Guaranteed unsaturated at launch; exposes premise blindness, risk-blindness, and soft hacks | Selection bias toward specific models if only tested on one lab (HealthBench Pro caveat) | Staff-level judgment & high-discrimination frontier leaderboards |
| **5. Freelance / Real Market Transactions** | `SWE-Lancer` (OpenAI, \$1M Upwork), `Remote Labor Index` (Scale, 240 Upwork projects), `GDPval` (OpenAI, 44 BLS/O*NET occupations) | Directly maps capability to USD earned or GDP share | High variance in brief quality; requires heavy filtering (RLI filtered 550 → 240) | Macroeconomic & ROI-grounded benchmarks |
| **6. Continuous Rolling Post-Cutoff Mining** | `SWE-bench-Live` (Microsoft), `SWE-rebench` (Nebius), `LiveCodeBench`, `LiveBench`, `LoLBench` | Automatable; mitigates static pretraining contamination via timestamp cutoffs | Inherited PR tests have high FP/FN rates (8.5% FP / 24% FN in SWE-Bench Pro V1) | High-volume rolling leaderboards & RL training pools |
| **7. Sequential Self-Evolution (Compounding Code)** | `SWE-Marathon`, `SWE-Milestone`, `Multi-step SWE`, `ViBench 2.0` (Replit) | Forces agents to live with their *own* architectural decisions across 10–15 sequential milestones | Expensive rollout compute; failure in milestone 2 cascades | Evaluating true long-horizon software architecture & maintainability |

---

## Empirical Saturation Boundary & Frontier-Breaker Framework (Load Data CAD Field Findings, Dec 2026)

Across 8 calibrated physical-engineering / CAD benchmarks on 6–8 late-2026 flagship models (`GPT-6.2 Astra/Sol`, `Claude Fable 5.2 / Sonnet 5.5`, `Gemini 4 Neon / Carbon`, `Meta Muse Wonder`, `xAI Grok 4.7`), a sharp boundary separates **saturated tasks** from **genuine frontier-breakers**:

### What Is Saturated (STOP Building These for Failure Signal)
1. **Pure 2D PDF visual extraction — even with `0` extractable text characters:** Every flagship writes a `pdftoppm` + PIL crop/zoom loop and reads PE-stamped drawings with 100% accuracy (`porter-01-clinker-silo-audit`: 6/6 PASS).
2. **Single-part extrusions & simple prismatic/rectangular-plate 3D ECOs:** Once coordinates are read, flat-plate CadQuery booleans are largely solved (`cad-drawing-md36271`: 5/5 PASS; `xpert-01`: all flagships PASS; `xpert-02`: Astra & Neon PASS).
3. **Hinted 2D CAD geometry authoring:** Giving away bay offsets, grid counts, or target handles in `instruction.md` collapses a spatial synthesis problem into a mechanical copy-paste (`projecta-03-tower4-sprinklers`: 6/6 PASS, though still exposing 4.5× latency / 7.8× cost spread).
4. **1-click deterministic formulas:** Rejected up front by the 3-Question Economic Value Gate (`traverse-01-field-reduction`).

### The 4 Proven Frontier-Breaker Mechanisms (Double Down Here)
1. **Complex Non-Primitive Multi-Body 3D B-Rep Surgery (`cad-eco-door-bolting`, `xpert-03-sheetmetal-pem-eco`):** Editing real 100–400-face industrial B-reps (formed sheet metal with bends/vents/PEM nuts, vault doors with gaskets, cast valve bodies with toroidal fillets, B-spline housings) where models **cannot** rebuild from scratch and naive booleans cause silent collateral damage (`Neon` shaved 6.62 kg off untouched `PRT-001`; `Sonnet 5.5` destroyed 6 gasket features).
2. **Zero-Text-Layer 2D Orthographic Drawings Coupled to 3D B-Rep Synthesis (`xpert-03-sheetmetal-pem-eco`, `cad-ecn-td-36355-revb`):** Forces multimodal reading of dimensions, datums, and handedness *directly* into 3D solid cuts — exposes silent dimension misreads (`Neon` misread `Z=20.0` as `Z=28.0` and cut an IEC C14 inlet 8 mm too high) and mirror-image handedness inversions (`Grok 4.7` 89.77% overlay fail).
3. **Untouched-Part Preservation + Silent-Corruption Traps:** Require surgical edits to a subset of parts/stations (e.g., upgrade 4 outer PEM nuts while leaving 1 center PEM nut byte/volume-identical) and catch models that corrupt untouched parts and falsely self-report *"no unintended file changes."*
4. **Zero-Spoiler, High-Entity-Count Multi-Sheet 2D Revisions (`projecta-02-tower4-structure`):** 40+ sheets / 56,000+ entities with implicit cross-sheet engineering-intent traps (e.g., review note mentions `200*900` while 5 of 7 lower sheets label the beam `400x900` — caught `Meta Muse Wonder` missing 5/7 sheets).

---

## Real Lender Deal Rooms: What a Room Actually Supports (Lender-Deals Field Findings, Dec 2026)

Pattern 2 above (real production archives) was tried on three lender deal rooms. Full notes with evidence: [../DEAL_ROOM_FIELD_NOTES.md](../DEAL_ROOM_FIELD_NOTES.md) §1–§2.

1. **Study a room three ways before planning any task:** (a) the documents and the decision, (b) the chain of model versions, (c) the final model against its documents. One reviewing agent per question, none of them given the builder's conclusions. The builder then repeats the figures the plan rests on.
2. **Documents determine only a small share of a lender model's typed inputs:** about 397 of 3,501 in one final model, 200 of 4,858 in another. The rest is the lender's judgment, data feeds, residue from other deals, or has no source. Score the document-determined blocks and hand over or leave out the rest. "Underwrite the deal from the broker package" is not a scoreable task.
3. **Most model revisions have no document behind them.** In a chain of five model versions only one step was a real revision (61 inputs set by two documents that had arrived); the other three were re-pricing. That one step is the room's real-revision task, and the lender's own next version is its key.
4. **The real files carry real errors, and those are the best material.** One final model follows a superseded appraisal. Another tests its loan-to-value limit against its own value because the appraised values were never entered, and its loan is over both limits the model states. This breaks a naive planted-errors task (an honest agent repairs the real errors too) and it is what a paid professional is there to find.
5. **File names mislead about dates.** The date in a file name is when the file was started; the contents are as of the last save. A "final" named for the closing date was last saved six months later.
6. **Rooms lack things a task needs** (a forward curve, an index-rate table, a payoff letter, the decision itself). Hand in what no document carries and list it as given in the evidence map. Where no decision is recorded, compute the key on stated bases.
7. **Slice the world.** One world becomes small step tasks that each pass the value gate, plus one long-horizon task. Each step is handed the correct result of the steps before it, and no step's key sits inside another's (`docs/SPEC_STANDARD.md` §2; [03](03_verifier_and_rubric_architectures.md) §6).
