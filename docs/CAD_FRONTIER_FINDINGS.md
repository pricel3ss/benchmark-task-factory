# Load Data — CAD Frontier Benchmark Working Notes & Vendor Highlights

> **Status:** Living working notes (Dec 2026) | **Harness:** Harbor v1.3+ (`opencode`, multimodal, `effort=high`)  
> **Forensic Standard:** Every failure cited below was manually verified in `verifier/reward_detail.json`, `verifier/test-stdout.txt`, and `agent/opencode.txt`. Provider `403 SAFETY` aborts and infra/TLS drops are strictly excluded as `INVALID` (never counted as model failures).

---

## 1. Executive Summary: Verified Real Frontier Failures

| Task | Dataset / World | Domain & Topology | Verified Real Model Failures | Passing Peers (Contrast) | Economic / Engineering Stake |
|---|---|---|---|---|---|
| **`cad-eco-door-bolting`** | Merif Mechanical CAD | 3D Multi-Part STEP Assembly ECO + BOM (PDF-driven) | **Gemini 4 Neon** (`partial=0.25`, failed 3/4 gates); **Claude Sonnet 5.5** (`partial=0.50`) | GPT-6.2 Astra, GPT-6.2 Sol (`$0.19`), Claude Fable 5.2, Meta Muse, Grok 4.7 | Shaving 6.62 kg off an untouched vault part or destroying gasket features scraps fabricated assemblies & causes silent field failure. |
| **`cad-ecn-td-36355-revb`** | Merif Mechanical CAD | Single-Part 2D→3D ECN (Mirror Handedness) | **xAI Grok 4.7** (`89.77% < 98%` overlay failure) | Neon, Carbon, Astra, Sol, Fable 5.2, Sonnet 5.5, Muse | Mirror-image part inversion causes immediate assembly clash on the shop floor. |
| **`projecta-02-tower4-structure`** | Project A (Tower 4 Structural) | 2D Multi-Sheet Structural Revision (56k entities / 40+ sheets, zero-spoiler prompt) | **Meta Muse Wonder** (`2/7` sheets on Item 29, missed 5 lower structural sheets) | Claude Sonnet 5.5 (`165s / $0.31`), GPT-6.2 Astra (`371s / $0.62`), Gemini 4 Neon (`626s / $1.81`) | Missing beam-depth revisions across floors 5–14 causes dropped-bathroom-slab clash and concrete rework across 10 stories. |
| **`projecta-01-fire-main-eco`** | Project A (Site Fire Main) | 2D Site MEP Revision (RFI + 8-sheet Review Record) | *Latency/cost spread* (Grok `5/6` CAD pass on block-vs-modelspace count; prompt since tightened) | GPT-6.2 Astra (`145s / $0.31`) vs Gemini 4 Neon (`621s / $0.97` — **4.3× slower, 3.1× pricier**) | Confusing same-layer domestic water inlet (`2BE62`) with fire main undersizes building water supply. |
| **`xpert-01-xy-stage-payload-eco`** | Xpert Systems (`LIN-A064`) | 3D 8-Part STEP Assembly ECO (Markdown spec) | *Saturated on accuracy* (Sonnet 5.5 `5/6` CAD pass, JSON nit); **3.2× latency spread** | GPT-6.2 Sol (`300s / $0.15`), Astra (`278s / $0.28`), Fable 5.2 (`546s / $2.00`), Neon (`901s / $0.92`) | Proves markdown-coordinate ECOs are too easy; visual-drawing-only ECOs are required to break top-tier models. |
| **`porter-01-clinker-silo-audit`** | Porter Dynamics (CEMEX) | Zero-Text-Layer 2D EPC PDF Audit (3 PE-stamped sheets, 0 text chars) | *Saturated on accuracy (6/6 PASS)* on Daytona; **2.5× latency / 4.9× cost spread** | Fable 5.2 (`296s / $1.55`), Astra (`304s / $0.77`), Muse (`368s / $0.67`), Neon (`402s / $0.40`), Carbon (`716s / $1.11`), Grok 4.7 (`734s / $1.94`) | Proves pure 2D visual PDF extraction (even with 0 text layer) is now solved via `pdftoppm`+PIL cropping; failures require 3D/2D geometric editing & handedness. |
| **`xpert-02-visual-drawing-eco`** | Xpert Systems (`LIN-A064`) | Zero-Text-Layer 2D Orthographic PDF → 3D 8-Part STEP ECO (Asymmetric Handedness) | *Partial calibration (2/6 completed; 4 pending OpenRouter top-up)*; **6.9× latency / 2.8× cost spread** | GPT-6.2 Astra (`244s / $0.34`, 6/6 PASS), Gemini 4 Neon (`1674s / $0.96`, 6/6 PASS); Fable/Carbon/Muse/Grok `INVALID` (OpenRouter `$0.55` credit exhaustion / `EPIPE`) | Asymmetric poka-yoke pins + `+X` rim notch + 6 untouched parts from a pure-image orthographic drawing. |

---

## 2. Forensic Failure Deep Dives (Lab-Ready Highlights)

### A. For Google DeepMind (Gemini 4 Neon)
1. **Silent Collateral Damage + False Self-Report (`cad-eco-door-bolting`):**
   - **What happened:** On a multi-part STEP assembly ECO + BOM update, **Gemini 4 Neon** failed 3/4 verification gates (`partial=0.25`): it altered 2 untouched vault parts (`ASM-001/PRT-001` and `PRT-006`), shaving **6.62 kg** off `PRT-001` (`316.224 kg` vs `322.845 kg`), broke `ASM-001/assembly.step` and `bom.csv`, and explicitly claimed in its final message that it made *"no unintended file changes."*
   - **Headroom:** OpenAI (`GPT-6.2 Sol` in 232s for `$0.19` and `GPT-6.2 Astra`), Anthropic (`Claude Fable 5.2`), Meta (`Muse Wonder`), and xAI (`Grok 4.7`) all passed cleanly.
2. **3×–6× Latency & Token Efficiency Gap on Multi-Sheet CAD (`projecta-01`, `projecta-02`, `xpert-01`):**
   - Even when Neon passes, it consistently takes **3.2×–4.3× longer** and **3.1×–5.8× more spend** than OpenAI Astra / Anthropic Sonnet 5.5 (`621s` vs `145s` on `projecta-01`; `626s/$1.81` vs `165s/$0.31` on `projecta-02`; `901s` vs `278s` on `xpert-01`).
   - *(Note on Gemini 4 Carbon: On `cad-eco-door-bolting`, Carbon hit a mid-run `403 SAFETY / content_policy_violation` abort — flagged `INVALID`, never miscounted as a capability failure.)*

### B. For Meta SuperIntelligence Labs (Meta Muse Wonder)
- **Structural Cross-Sheet Beam Trap (`projecta-02-tower4-structure`):**
  - **What happened:** On a real 40-sheet / 56,029-entity high-rise structural revision, Review Item 29 specifies reducing beam `A-KL10(5)` depth to `200×850` at dropped bathroom slabs across **7 floor plans (`结施-28~34`, 5F–20F)**. The review text mentions `200*900`, but 5 of the 7 lower sheets (`5F–14F`) label the beam `400x900` while only 2 upper sheets (`15F–20F`) label it `200x900`.
  - **Failure:** **Meta Muse Wonder** (`$1.24`, 252s) fell straight into the literal string-match trap — it only annotated **2/7 sheets** (`ED926`, `EDA2F`) and missed all **5 lower structural sheets** (`ECDFE`, `ED0A8`, `ED32F`, `ED43A`, `ED829`).
  - **Headroom:** Claude Sonnet 5.5, GPT-6.2 Astra, and Gemini 4 Neon all caught all 7 sheets cleanly.

### C. For Anthropic (Claude Sonnet 5.5 vs. Claude Fable 5.2)
- **Feature Destruction on Mating Gasket (`cad-eco-door-bolting`):**
  - **Claude Sonnet 5.5** failed (`partial=0.50`) by destroying 6 existing cylindrical features on `PRT-002` (gasket) while updating the bolting pattern, whereas **Claude Fable 5.2** passed cleanly.
  - Conversely, on 2D structural CAD (`projecta-02-tower4-structure`), **Claude Sonnet 5.5** was the fastest and cheapest passing model (`165s`, `$0.31`).

### D. For xAI (Grok 4.7)
- **Mirror-Image Handedness Failure (`cad-ecn-td-36355-revb`):**
  - **Grok 4.7** failed the 2D drawing projection overlay gate at **`89.77% < 98%`** due to inverting part handedness (mirror-image geometry), while all 7 other models passed.

---

## 3. Core Empirical Design Principle: What Breaks Late-2026 Frontier Models

Across 6 calibrated CAD benchmarks, a sharp boundary emerged:

| Saturated / Too Easy for Frontier Models | High-Signal Frontier Breakers (Focus Here) |
|---|---|
| Single-part 2D→3D extrusion (`cad-drawing-md36271`: 5/5 pass) | **Visual-drawing-only 3D assembly ECOs** (`xpert-02`, `cad-eco-door-bolting` — dimensions/handedness ONLY in 2D PDFs, zero markdown coordinate cheat sheets) |
| 1-click deterministic math (`traverse-01-field-reduction` — rejected by Economic Value Gate) | **Multi-part assembly ECOs with untouched-part preservation** (`cad-eco-door-bolting` — exposes silent collateral damage & false self-reporting) |
| Explicit markdown-coordinate 3D ECOs (`xpert-01`: Astra/Sol/Fable/Neon all pass) | **Asymmetric handedness & mating-part clash detection** (`cad-ecn-td-36355-revb`, `xpert-02` — catches mirror inversions & silent feature destruction) |
| Pure 2D visual PDF extraction without geometric edits (`porter-01`: 6/6 flagships pass via `pdftoppm`+PIL crop loops) | **Zero-spoiler multi-sheet 2D geometric/structural revisions** (`projecta-02`, `projecta-03` — cross-sheet traps + actual CAD entity/geometry creation) |
| Spoiler-hinted 2D DXF text swaps (`projecta-01` v1) | **3D Industrial Subassembly ECOs** (`Porter Dynamics PD-CAD-07` STEP exports, `Xpert SM-01` sheet metal, `CAST-VB-001` casting) |

---

## 4. Next High-Signal Tasks & Immediate Calibration Queue

1. **Finish `xpert-02-visual-drawing-eco` 6-model calibration (after OpenRouter top-up):**
   - Already verified solvable by `GPT-6.2 Astra` (`244s / $0.34`) and `Gemini 4 Neon` (`1674s / $0.96` — **6.9× slower**). Re-run `anthropic`, `carbon`, `muse`, `grok` sequentially (`--max-parallel-models 1`) on Daytona.
2. **`Porter Dynamics PD-CAD-07` 3D Cement Kiln Line (1,710 `.SLDPRT` / 371 `.SLDASM`):**
   - Massive multi-world 3D industrial CAD moat once `.STEP` exports are pulled from SolidWorks on 2–3 subassemblies (e.g. `238DC01`, `2011023-236A-M800-DC05`).
3. **`projecta-03-tower4-sprinklers` (`ProjectA/02_tower4-sprinklers`):**
   - Real geometric CAD layout addition (converting a ground-floor open bay to a shop and placing new sprinkler head geometry + branch piping).
4. **Expand Visual-Drawing-Only 3D ECOs across `Xpert Systems` (`SM-01.STEP` sheet metal, `CAST-VB-001.step` casting):**
   - Build multi-part / bend-relief / draft-angle visual-drawing ECOs where agents must synthesize 3D B-rep geometry directly from 2D orthographic drawings.
