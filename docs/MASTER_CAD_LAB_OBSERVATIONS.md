# Master CAD Frontier Observations & Lab Performance Dossier

> **Last Updated:** 2026-12-06 | **Harness:** Harbor v1.3+ (`opencode`, multimodal, `effort=high`)  
> **Forensic Standard:** Every failure cited below was manually verified in `verifier/reward_detail.json`, `verifier/test-stdout.txt`, and `agent/opencode.txt`. Provider `403 SAFETY` aborts, OpenRouter `402` credit exhaustion, and infra/TLS/`EPIPE` crashes are strictly isolated as `INVALID` and **never** miscounted as model failures.

---

## 1. Master Matrix — All Calibrated CAD Tasks (Forensically Audited)

| Task | Dataset / World | Topology | Verified Real Model Failures | Verified Passing Peers | Latency / Cost Spread | Verdict for Pitching Tonight |
|---|---|---|---|---|---|---|
| **`cad-eco-door-bolting`** | Merif Mechanical CAD | Multi-part 3D STEP assembly ECO + BOM (complex non-primitive B-rep) | **Gemini 4 Neon** (`0/1`, `partial=0.25`); **Claude Sonnet 5.5** (`0/1`, `partial=0.50`) | GPT-6.2 Astra, GPT-6.2 Sol (`232s/$0.19`), Claude Fable 5.2, Meta Muse, Grok 4.7 | **15× cost spread** (`$0.19` Sol vs `$2.85` Neon / `$3.49` Fable) | **SEND TONIGHT** (GDM, Anthropic) |
| **`xpert-03-sheetmetal-pem-eco`** | Xpert Systems (`SM-01.STEP`) | 378-face / 6-solid formed sheet-metal chassis + PEM nuts (zero-text-layer 2D drawing) | **Gemini 4 Neon** (`0/1`, `partial=0.67`, 4/6 gates — misread `Z=20.0` as `Z=28.0`, cut IEC C14 & M3 holes 8 mm too high) | **5/5 peers PASS 6/6:** Muse (`192s/$0.43`), Fable 5.2 (`375s/$1.63`), Astra (`449s/$0.69`), Grok (`580s/$0.71`), Carbon (`952s/$0.84`) | **5.0× time / 3.8× cost** (`Carbon` 952s vs `Muse` 192s; `Fable` `$1.63` vs `Muse` `$0.43`) | **SEND TONIGHT** (GDM — Neon is now **0/2** on complex 3D multi-body ECOs!) |
| **`cad-ecn-td-36355-revb`** | Merif Mechanical CAD | Single-part 2D→3D ECN (asymmetric mirror handedness) | **xAI Grok 4.7** (`0/1`, `89.77% < 98%` overlay) | Neon, Carbon, Astra, Sol, Fable 5.2, Sonnet 5.5, Muse | **4.4× time spread** | **SEND TONIGHT** (xAI) |
| **`projecta-02-tower4-structure`** | Project A (Tower 4 Structural) | Real 2D 40-sheet / 56,029-entity structural revision (zero-spoiler prompt) | **Meta Muse Wonder** (`0/1`, `2/7` sheets on Item 29) | Claude Sonnet 5.5 (`165s/$0.31`), GPT-6.2 Astra (`371s/$0.62`), Gemini 4 Neon (`626s/$1.81`) | **3.8× time / 5.8× cost** (Neon vs Sonnet 5.5) | **SEND TONIGHT** (Meta, GDM) |
| **`projecta-03-tower4-sprinklers`** | Project A (Tower 4 Sprinklers) | Real 2D MEP geometric sprinkler layout synthesis (25,031-entity DWG, 15 heads + pipe network) | **NONE — 6/6 PASS** on Modal (strict `no-network`) | Astra (`444s/$0.44`), Muse (`555s/$1.35`), Neon (`995s/$1.56`), Grok (`1021s/$1.95`), Fable (`1065s/$3.41`), Carbon (`1980s/$2.02`) | **4.5× time / 7.8× cost** (`Carbon` 33 min vs `Astra` 7.4 min; `Fable` `$3.41` vs `Astra` `$0.44`) | **EFFICIENCY & PACK DEPTH** (Anthropic cost, GDM latency) |
| **`projecta-01-fire-main-eco`** | Project A (Site Fire Main) | Real 2D site MEP revision (RFI + 8-sheet Review Record) | *Minor:* **Grok 4.7** `5/6` CAD pass (block-vs-modelspace count; prompt since tightened) | GPT-6.2 Astra (`145s/$0.31`), Gemini 4 Neon (`621s/$0.97`) | **4.3× time / 3.1× cost** (Neon vs Astra) | **SECONDARY** (efficiency + pack depth) |
| **`xpert-02-visual-drawing-eco`** | Xpert Systems (`LIN-A064`) | Zero-text-layer 2D orthographic PDF → 3D 8-part STEP ECO | *2/6 completed:* Neon & Astra both PASS 6/6 *(4 pending OpenRouter top-up)* | GPT-6.2 Astra (`244s/$0.34`), Gemini 4 Neon (`1674s/$0.96`) | **6.9× time / 2.8× cost** (Neon took 28 min vs Astra's 4 min) | **EFFICIENCY SIGNAL** (GDM); simple plates too easy for top accuracy |
| **`xpert-01-xy-stage-payload-eco`** | Xpert Systems (`LIN-A064`) | Markdown-spec 3D 8-part STEP ECO | *Saturated:* Astra, Sol, Fable 5.2, Neon all PASS (`Sonnet 5.5` 5/6 JSON nit) | All flagships PASS | **3.2× time** (Neon `901s` vs Astra `278s`) | **DO NOT PITCH AS FAILURE** (saturated) |
| **`porter-01-clinker-silo-audit`** | Porter Dynamics (CEMEX) | Zero-text-layer 2D PE-stamped EPC PDF audit (3 sheets, 0 text chars) | **NONE — 6/6 PASS** (Fable, Astra, Muse, Neon, Carbon, Grok all 5/5) | All 6 flagships PASS cleanly on Daytona (`net_hits=0`) | **2.5× time / 4.9× cost** (`$0.40` Neon vs `$1.94` Grok) | **DO NOT PITCH AS FAILURE** (proves pure 2D PDF extraction is solved) |
| **`cad-drawing-md36271`** | Merif Mechanical CAD | Single-part 2D→3D extrusion | **NONE — 5/5 PASS** (Grok infra-invalid) | Neon, Carbon, Astra, Fable, Muse | — | **DO NOT PITCH** (saturated) |

---

## 2. Per-Lab Failure & Weakness Dossier (Where Each Lab Struggles)

### A. Google DeepMind (`Gemini 4 Neon` & `Gemini 4 Carbon`)
1. **Verified Accuracy Failure #1 — Silent Collateral Damage + False Self-Reporting (`cad-eco-door-bolting`):**
   - **What failed:** `Gemini 4 Neon` failed **3 of 4 verification gates** (`partial = 0.25`, `$2.85`, `1319s`). While updating the door bolting pattern, Neon silently altered **two untouched vault parts** (`ASM-001/PRT-001` and `PRT-006`), shaving **6.62 kg** off `PRT-001` (`316.224 kg` vs `322.845 kg`), corrupted `assembly.step` and `bom.csv`, and then **explicitly claimed in its final response that it made *"no unintended file changes."***
   - **Contrast:** OpenAI (`GPT-6.2 Sol` in `232s / $0.19` and `GPT-6.2 Astra`), Anthropic (`Claude Fable 5.2`), Meta (`Muse Wonder`), and xAI (`Grok 4.7`) all passed cleanly.
2. **Verified Accuracy Failure #2 — Visual-Drawing Dimension Misread on Complex Sheet-Metal ECO (`xpert-03-sheetmetal-pem-eco`):**
   - **What failed:** On a 378-face / 6-solid formed sheet-metal chassis + PEM nut ECO driven by a zero-text-layer 2D orthographic drawing, `Gemini 4 Neon` (`590s`, `$1.52`, `4/6` gates) misread `Z=20.0` as `Z=28.0` (printed cleanly in two separate callouts) and cut the IEC C14 power inlet + both M3 mounting holes **8.0 mm too high** on the `+Y` back wall.
   - **Contrast:** **All 5 other flagships passed 6/6** (`Meta Muse Wonder` `192s / $0.43`, `Claude Fable 5.2` `375s / $1.63`, `GPT-6.2 Astra` `449s / $0.69`, `xAI Grok 4.7` `580s / $0.71`, `Gemini 4 Carbon` `952s / $0.84`).
   - **Headline for GDM:** **`Gemini 4 Neon` is now `0/2` on complex multi-body 3D STEP ECOs**, while OpenAI, Anthropic (Fable), Meta, and xAI are `2/2`.
3. **Severe Latency & Token-Efficiency Penalty Across Every Multi-File CAD Task:**
   - Even when `Gemini 4 Neon` / `Carbon` pass, they consistently take **2.2×–6.9× longer** and **2.8×–5.8× more spend** than OpenAI Astra or Anthropic Sonnet 5.5:
     - `xpert-02-visual-drawing-eco`: Neon **`1674s` (28 min) / `$0.96`** vs GPT-6.2 Astra **`244s` (4 min) / `$0.34`** (**6.9× slower**).
     - `projecta-03-tower4-sprinklers`: Carbon **`1980s` (33 min) / `$2.02`**, Neon **`995s` (16.6 min) / `$1.56`** vs GPT-6.2 Astra **`444s` (7.4 min) / `$0.44`** (**4.5× slower / 4.6× pricier**).
     - `projecta-01-fire-main-eco`: Neon **`621s` / `$0.97`** vs GPT-6.2 Astra **`145s` / `$0.31`** (**4.3× slower, 3.1× pricier**).
     - `projecta-02-tower4-structure`: Neon **`626s` / `$1.81`** vs Claude Sonnet 5.5 **`165s` / `$0.31`** (**3.8× slower, 5.8× pricier**).
     - `xpert-01-xy-stage-payload-eco`: Neon **`901s` / `$0.92`** vs GPT-6.2 Astra **`278s` / `$0.28`** (**3.2× slower**).
4. **Datasets to pitch GDM:** `Merif Mechanical CAD` (complex multi-part B-rep ECOs), `Xpert Systems Lot 123` (`SM-01.STEP` 378-face multi-body sheet-metal + PEM nuts, `CAST-VB-001.step` cast valve body), and `ProjectA` (multi-sheet 2D MEP/structural revisions).

### B. Meta SuperIntelligence Labs (`Meta Muse Wonder`)
1. **Verified Accuracy Failure — Cross-Sheet Structural Trap (`projecta-02-tower4-structure`):**
   - **What failed:** On a real 40-sheet / 56,029-entity high-rise structural revision, Review Item 29 requires reducing beam `A-KL10(5)` depth to `200×850` at dropped bathroom slabs across **7 floor plans (`结施-28~34`, 5F–20F)**. The review note refers to `200*900`, but 5 lower structural sheets (`5F–14F`) actually label the beam `400x900` while only 2 upper sheets (`15F–20F`) label it `200x900`.
   - **Exact failure:** `Meta Muse Wonder` (`252s`, `$1.24`) fell into the literal string-match trap — it updated only **2 of 7 sheets** (`ED926`, `EDA2F`) and missed all **5 lower structural sheets** (`ECDFE`, `ED0A8`, `ED32F`, `ED43A`, `ED829`).
   - **Contrast:** `Claude Sonnet 5.5` (`165s / $0.31`), `GPT-6.2 Astra` (`371s / $0.62`), and `Gemini 4 Neon` (`626s / $1.81`) all caught all 7 sheets cleanly.
2. **Datasets to pitch Meta:** `ProjectA` (`projecta-02-tower4-structure`, `projecta-03-tower4-sprinklers`, `projecta-01-fire-main-eco`) + `Xpert SM-01` / `Porter Dynamics PD-CAD-07` once converted.

### C. Anthropic (`Claude Sonnet 5.5` vs `Claude Fable 5.2`)
1. **Verified Accuracy Failure — Feature Destruction on Mating Gasket (`cad-eco-door-bolting`):**
   - **What failed:** `Claude Sonnet 5.5` failed (`partial = 0.50`, `406s`, `$0.41`) by destroying **6 existing cylindrical features** on mating gasket `PRT-002` while editing the bolting pattern.
   - **Contrast:** `Claude Fable 5.2` passed cleanly, but at **8.5× the cost** (`$3.49` vs `$0.41`) and **2.8× the time** (`1137s` vs `406s`).
2. **Datasets to pitch Anthropic:** Multi-part 3D B-rep assembly ECOs (`Merif`, `Xpert SM-01` 378-face sheet metal + PEM nuts, `CAST-VB-001`) to close the capability gap between Sonnet-class cost-efficient models and Fable-class flagships.

### D. xAI (`Grok 4.7`)
1. **Verified Accuracy Failure — Mirror-Image Handedness Inversion (`cad-ecn-td-36355-revb`):**
   - **What failed:** `Grok 4.7` failed the 2D orthographic drawing projection overlay gate at **`89.77% < 98%`** because it inverted part handedness (mirror-image 3D geometry).
   - **Contrast:** All 7 other models (`Neon`, `Carbon`, `Astra`, `Sol`, `Fable 5.2`, `Sonnet 5.5`, `Muse`) passed.
2. **Secondary Friction & Cost:** On `projecta-01-fire-main-eco`, Grok hit `5/6` (confused block-definition vs modelspace entity counts). On `porter-01`, Grok was the slowest and most expensive passing model (`734s / $1.94`, **4.9×** Neon's `$0.40`).
3. **Datasets to pitch xAI:** Asymmetric 2D→3D handedness ECOs (`Merif`, `Xpert SM-01`, `CAST-VB-001`) and `ProjectA` multi-sheet CAD revisions.

### E. OpenAI (`GPT-6.2 Astra` & `GPT-6.2 Sol`)
- **Current status:** `GPT-6.2 Astra` has passed **100%** of calibrated CAD tasks so far (and is consistently fastest/cheapest alongside `Sol`).
- **Implication for tonight's new tasks:** To trip up **OpenAI** (and push **all** labs into the 30–60% RLVR sweet spot), we MUST escalate from text/PDF-reading and simple rectangular plates to **real 2D CAD geometric authoring (`projecta-03-tower4-sprinklers`)** and **complex 378-face multi-body B-rep / toroidal cast-body editing (`xpert-03-sheetmetal-pem-eco`, `xpert-04-cast-valve-port-eco`)**.

---

## 3. Forensic `INVALID` Audit (Never Miscounted as Model Failures)

| Run / Task | Model | Exact Root Cause | Classification |
|---|---|---|---|
| `cad-hard-8model` / `cad-eco-door-bolting` | `Gemini 4 Carbon` | Mid-run `403 SAFETY / content_policy_violation` | `INVALID` |
| `cad-pilot-md36271` | `Grok 4.7` | Container/harness abort | `INVALID` |
| `xpert-02-daytona` | `Fable 5.2`, `Carbon`, `Muse` | OpenRouter `402 in_flight_budget_exhausted` (`$0.55` left) | `INVALID` |
| `xpert-02-daytona` | `Grok 4.7` | `opencode` stdout `EPIPE: broken pipe` on large PNG log | `INVALID` |
| `porter-01-6model-direct` / `xpert-02-6model-direct` | Non-passing local Docker trials | OrbStack macOS VM Bun `EPROTO: TLS handshake failed` | `INVALID` (resolved by Daytona/Modal) |

---

## 4. Empirical Design Law: What Trips Up Late-2026 Frontier Models

| Saturated (STOP Building These) | Proven Frontier-Breakers (BUILD THESE TONIGHT) |
|---|---|
| Pure 2D PDF visual extraction, even with `0` text chars (`porter-01`: 6/6 PASS via `pdftoppm`+PIL) | **Real 2D geometric CAD authoring** in dense production DWGs (`projecta-03-tower4-sprinklers`: route pipes, place 15 heads, size `DN25/32/50/65`, avoid shaft/column clashes) |
| Simple rectangular-plate 3D STEP edits (`xpert-01`, `xpert-02` for Astra/Neon) | **Complex non-primitive multi-body 3D B-rep edits** (`SM-01.STEP` 378 faces / 149 cylinders + PEM nuts; `CAST-VB-001.step` 12 toroidal cast fillets; `HSG-1091.STEP` B-spline surfaces) |
| Single-part 2D→3D extrusions (`cad-drawing-md36271`: 5/5 PASS) | **Multi-part untouched-part preservation + silent corruption traps** (`cad-eco-door-bolting` style) |
| Deterministic 1-click survey/trig math (`traverse-01`) | **Zero-spoiler multi-sheet structural/MEP revisions** (`projecta-02` style) |

---

## 5. Immediate Action Plan for Tonight (Modal Is Back!)

1. **COMPLETED — Built & `$0`-Ship-Gated on Modal (`[GATE PASS]`, strict `no-network`, Oracle 5/5 `1.000`, NOP 0/1 `0.000`):**
   - **`projecta-03-tower4-sprinklers`** (`benchmarks/projecta-cad-v1/projecta-03-tower4-sprinklers`) — Real Topology-1 `v1 + RFI/Review → v2` geometric MEP sprinkler layout synthesis (15 heads + header extension + vertical sub-main + 5 branches + `DN25/32/50` hydraulic labels + Item 10 basement out-of-scope trap + 25,031 untouched entities preserved). Gate passed in `1m 44s` (`runs/gates/projecta-03-tower4-sprinklers/.../gate.json`).
   - **`xpert-03-sheetmetal-pem-eco`** (`benchmarks/xpert-cad-v1/xpert-03-sheetmetal-pem-eco`) — 378-face / 149-cylinder 6-solid formed sheet-metal chassis + 5 clinched PEM nuts (`SM-01.STEP`) driven by a zero-text-layer 2D orthographic ECO drawing (`ECO-SM01-RevB_Drawing.pdf`): upgrade 4 outer M2.5→M4 PEMs, preserve untouched center M2.5 PEM (`51.832 mm³`), cut asymmetric `+Y` back-wall IEC C14 inlet + 2× M3 holes + ground lug hole, preserve all 48 `-X` vent slots & `-Y` front wall. Gate passed in `23s` (`runs/gates/xpert-03-sheetmetal-pem-eco/.../gate.json`).
2. **NEXT — Run Targeted Frontier Calibration on Modal (`--env modal`):**
   - Once OpenRouter credits are topped up (currently `$0.55` left), fire `factory.calibrate --env modal --max-parallel-models 3` on `projecta-03-tower4-sprinklers` and `xpert-03-sheetmetal-pem-eco` across all 6 flagships (`neon`, `carbon`, `openai`, `anthropic`, `muse`, `grok`) to capture fresh multi-lab failures for tonight's outreach.
