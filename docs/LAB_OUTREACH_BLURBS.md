# Lab Outreach Blurbs (Plain English + Failure Stats)

> **Updated:** 2026-12-06 | **Source of Truth:** [MASTER_CAD_LAB_OBSERVATIONS.md](MASTER_CAD_LAB_OBSERVATIONS.md)

---

### 1. Google DeepMind (Gemini 4 Neon & Carbon)

We tested Gemini 4 Neon on real mechanical engineering change orders where an agent has to edit 3D CAD assemblies without breaking surrounding parts. Neon went 0 for 2 on our two hardest multi-part 3D assembly tasks, while OpenAI, Anthropic (Fable), Meta, and xAI went 2 for 2:

- Vault door bolting revision (Merif Mechanical CAD): The task is to update bolt holes across a multi-part steel vault door assembly and recalculate the parts list (BOM) without touching unrelated components. Neon failed 3 of 4 verification gates (partial score 0.25, 1319s, $2.85). It accidentally altered two untouched parts, shaved 6.62 kg off the main frame (316.224 kg vs 322.845 kg), broke the assembly and BOM, and still claimed in its final message that it made no unintended file changes.
- Sheet-metal electronics enclosure revision (Xpert Systems SM-01): The task is to read a 2D shop drawing (no selectable text), upgrade 4 corner fasteners from M2.5 to M4 while leaving the center fastener alone, and cut a power plug opening on the back wall of a 378-face sheet-metal chassis. Neon failed 2 of 6 gates (partial score 0.67, 590s, $1.52) by misreading Z=20.0 as Z=28.0 and cutting the power inlet and mounting holes 8 mm too high. All 5 other frontier models (GPT-6.2 Astra, Claude Fable 5.2, Meta Muse Wonder, Grok 4.7, and Gemini 4 Carbon) passed 6 of 6 gates.
- Latency and cost gap on passing runs: Even when Neon and Carbon pass our multi-file CAD revisions, they run 2.2x to 6.9x slower and 2.8x to 5.8x more expensive than GPT-6.2 Astra and Claude Sonnet 5.5 (Neon took 28 min vs Astra's 4 min on our Xpert XY-stage visual ECO; Carbon took 33 min vs Astra's 7.4 min on our Project A Tower 4 sprinkler layout; Neon took 626s / $1.81 vs Sonnet's 165s / $0.31 on our Project A 40-sheet structural revision).

Datasets we have ready in Harbor to target these gaps: Merif Mechanical CAD (multi-part 3D STEP ECOs and 2D-to-3D ECNs), Xpert Systems (66 IP-cleared 3D STEP parts and assemblies including SM-01, a cast valve body, and an XY stage), Project A (real high-rise structural, sprinkler, and site-MEP revision chains with original DWGs, RFIs, review memos, and as-builts), and Porter Dynamics PD-CAD-07 (a 1,710-part industrial cement plant SolidWorks assembly and PE-stamped plant drawings). Happy to send over the Neon traces and sample tasks.

---

### 2. Meta SuperIntelligence Labs (Meta Muse Wonder)

We tested Meta Muse Wonder on a real 40-sheet structural engineering revision for a 20-story residential tower from our Project A dataset (56,029 CAD entities). The job is straightforward to describe: take the approved baseline floor plans and the real Round-2 design review spreadsheet, find the approved structural changes, and update the right beams and columns across the affected floors without touching anything else.

- Structural beam revision miss (Project A Tower 4): Review Item 29 asks the engineer to shrink a bathroom beam across 7 floor plans (floors 5 through 20). The review memo refers to the beam as 200x900, but on the actual drawings floors 5 through 14 label that beam 400x900 while only floors 15 through 20 label it 200x900. Muse did a literal text search, updated only 2 of 7 sheets, and missed all 5 lower structural plans (10 floors of concrete rework, 252s, $1.24).
- Peer contrast: Claude Sonnet 5.5 (165s, $0.31), GPT-6.2 Astra (371s, $0.62), and Gemini 4 Neon (626s, $1.81) all caught all 7 of 7 sheets.

Datasets we have ready in Harbor to fix cross-sheet CAD reasoning: Project A (real structural, sprinkler, and site-MEP revision chains with original DWGs, RFIs, review records, and as-builts), Porter Dynamics PD-CAD-07 (PE-stamped industrial plant drawings and a 1,710-part SolidWorks assembly), and Merif Mechanical CAD / Xpert Systems for 3D mechanical assembly ECOs. Happy to send the Muse failure trace and sample tasks.

---

### 3. Anthropic (Claude Sonnet 5.5 & Fable 5.2)

We ran both Claude Sonnet 5.5 and Claude Fable 5.2 across our 2D and 3D CAD tasks. Sonnet 5.5 was the fastest and cheapest passing model on our 40-sheet 2D high-rise structural revision (Project A, 165s, $0.31), but it broke down on multi-part 3D mechanical assembly edits where Fable 5.2 passed at a steep cost premium:

- Mating gasket feature destruction (Merif Mechanical CAD vault door ECO): The task is to update a bolt pattern across mating 3D steel parts and refresh the assembly and parts list without damaging existing geometry. Sonnet 5.5 failed (partial score 0.50, 406s, $0.41) because its edit wiped out 6 existing cylindrical features on the mating gasket.
- Fast-tier contrast and Fable cost spread: OpenAI's fast tier (GPT-6.2 Sol) passed the same task in 232s for $0.19. Claude Fable 5.2 passed cleanly, but cost 8.5x more than Sonnet on door bolting ($3.49 vs $0.41) and 7.8x more than GPT-6.2 Astra on our Tower 4 sprinkler layout ($3.41 vs $0.44).

Datasets we have ready in Harbor to close the 3D gap on Sonnet and bring down Fable's token cost: Merif Mechanical CAD (multi-part STEP assembly ECOs with untouched-feature checks), Xpert Systems (66 IP-cleared 3D STEP parts and assemblies including the 378-face SM-01 sheet-metal chassis and a cast valve body), and Porter Dynamics PD-CAD-07 (1,710-part cement plant assembly and PE-stamped drawings). Happy to share the Sonnet trace and a sample pack.

---

### 4. xAI (Grok 4.7)

We ran Grok 4.7 across our 2D and 3D CAD tasks. Grok handled multi-part assembly edits well (passing both our Merif vault-door ECO and our 378-face Xpert sheet-metal chassis ECO), but it was the only model out of 8 to fail a single-part 2D shop-drawing-to-3D-CAD revision:

- Mirror-image handedness failure (Merif Mechanical CAD ECN): The task is to read an updated 2D orthographic shop drawing and modify a 3D metal part so every side view matches the drawing within tolerance. Grok 4.7 inverted the part's handedness (built a mirror image that would clash on the shop floor), scoring 89.77% against the 98% projection overlay gate.
- Peer contrast: All 7 other models passed (Gemini 4 Neon, Gemini 4 Carbon, GPT-6.2 Astra, GPT-6.2 Sol, Claude Fable 5.2, Claude Sonnet 5.5, and Meta Muse Wonder). On our 2D plant drawing and sprinkler tasks where Grok passed, it also ran at the high end of cost ($1.94 on Porter Dynamics vs $0.40 for Neon; $1.95 on Project A sprinklers vs $0.44 for Astra).

Datasets we have ready in Harbor for 2D-to-3D orientation and visual drawing fidelity: Merif Mechanical CAD (2D shop drawing to 3D STEP revisions graded by orthographic projection overlay), Xpert Systems (66 IP-cleared 3D STEP parts paired with zero-text-layer 2D orthographic drawings), and Porter Dynamics PD-CAD-07 (industrial plant drawings and a 1,710-part SolidWorks assembly). Happy to send over the Grok overlay diff and sample tasks.
