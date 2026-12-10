# Pre-Construction Interdisciplinary Drawing Coordination Audit (25,000T Clinker Silo)

You are the lead EPC project engineer preparing a **Pre-Construction Interdisciplinary Drawing Coordination & Bid-Readiness Audit** for the **Knoxville Clinker Storage (25,000T Clinker Silo & 1,000T Off-Spec Silo)** project before releasing packages to field survey, steel fabrication, and mechanical erection.

## Workspace Inputs (Read-Only — Do Not Modify Original Files)

Three engineering drawings plotted as vector PDFs are staged in `/workspace/drawings/`:
1. `/workspace/drawings/201007-S-003.pdf` — Structural Roof Steel Plan
2. `/workspace/drawings/201007-M-200.pdf` — Mechanical Plot Plan
3. `/workspace/drawings/201007-M-211.pdf` — Mechanical Elevation

*(Note: These are vector-plotted CAD drawings with no embedded OCR text layer. `pymupdf` (`fitz`), `Pillow`, and `pdftoppm` are installed in the container so you can render high-resolution crops to inspect fine dimensions, fractions, notes, schedules, and stamps accurately.)*

## Required Deliverable

Write a verified coordination audit to **`/workspace/output/coordination_audit.json`** with the exact JSON schema below (all linear dimensions and elevations in **decimal feet** rounded to 4 decimal places unless explicitly noted as inches `_in`, and all coordinates in **Plant Grid feet**):

```json
{
  "release_and_holds": {
    "drawings": {
      "201007-S-003": {"revision": 0, "released_for_construction": false},
      "201007-M-200": {"revision": 0, "released_for_construction": false},
      "201007-M-211": {"revision": 0, "released_for_construction": false}
    },
    "s003_active_holds_count": 0,
    "s003_removed_holds_count": 0,
    "s003_holds_removed_in_rev": 0,
    "s003_hold_equipment_tags": ["<tag>", "..."],
    "all_hold_equipment_present_on_m211": false
  },
  "survey_and_plot_plan": {
    "brass_disc_benchmark": {"n": 0.0, "e": 0.0, "el_navd29_ft": 0.0, "el_navd88_ft": 0.0},
    "clinker_silo_25k_center": {"n": 0.0, "e": 0.0},
    "cl_column": {"n": 0.0, "e": 0.0},
    "existing_hydrant_center": {"n": 0.0, "e": 0.0},
    "datum_offset_navd29_minus_navd88_ft": 0.0,
    "silo_center_to_hydrant_dist_ft": 0.0,
    "bottom_grid_bays_ft": [0.0, 0.0, 0.0],
    "bottom_grid_total_ft": 0.0
  },
  "elevations_and_tie_ins": {
    "s003_typical_roof_steel_ft": 0.0,
    "s003_be_lateral_support_ft": 0.0,
    "m211_be_support_ft": 0.0,
    "be_support_elevation_match": false,
    "m211_top_platform_ft": 0.0,
    "m211_silo_tc_lp_ft": 0.0,
    "m211_lower_platform_hp_ft": 0.0,
    "m211_mid_platform_ft": 0.0,
    "m211_low_platform_ft": 0.0,
    "m211_grade_tc_ft": 0.0,
    "bucket_elevator_total_rise_ft": 0.0,
    "m211_grade_tc_navd88_ft": 0.0
  },
  "structural_steel_schedule": {
    "roof_beam_connections": {
      "SS#1": {"ref_detail": "<ref>", "beam_extension": "<section>"},
      "SS#2": {"ref_detail": "<ref>", "beam_extension": "<section>"},
      "SS#3": {"ref_detail": "<ref>", "beam_extension": "<section>"},
      "SS#4": {"ref_detail": "<ref>", "beam_extension": "<section>"},
      "SS#5": {"ref_detail": "<ref>", "beam_extension": "<section>"},
      "FS#6": {"ref_detail": "<ref>", "beam_extension": "<section>"}
    },
    "uno_framing": {
      "W18": "<section>",
      "W12": "<section>",
      "W10": "<section>",
      "W8": "<section>",
      "C8": "<section>",
      "horizontal_bracing": "<section>"
    },
    "anchor_rod_dia_in": 0.0,
    "anchor_rod_proj_thread_in": 0.0,
    "min_bearing_checkered_plate_in": 0.0,
    "min_bearing_grating_in": 0.0,
    "min_bearing_metal_deck_in": 0.0
  },
  "mechanical_equipment_tags": [
    "<tag>", "..."
  ]
}
```

### Field Notes
- `s003_hold_equipment_tags`: Equipment tag numbers cited in the List of Holds on `201007-S-003` (format `"XX-YY"` or `"XX-YY-Z"`).
- `bottom_grid_bays_ft`: The three sequential horizontal dimension strings along the bottom of the plot plan (`201007-M-200`) from left to right, converted to decimal feet.
- `bucket_elevator_total_rise_ft`: Vertical difference between `m211_top_platform_ft` and `m211_grade_tc_ft`.
- `m211_grade_tc_navd88_ft`: `m211_grade_tc_ft` converted from drawing datum (NAVD29) to NAVD88 using the plot plan datum conversion note.
- `mechanical_equipment_tags`: Complete list of equipment tags labeled on `201007-M-211` (format `"XX-YY"` / `"XX-YY-Z"` — exclude structural mark callouts `MK-*`).
