# Engineering Change Order — Tower 4 Ground-Floor Sprinkler Layout Revision (`ProjectA / 水施-11`)

## Role & Context
You are the senior Fire Protection / MEP CAD Engineer responsible for revising the approved Tower 4 above-ground automatic sprinkler CAD drawing in response to a field contractor change request and the designer's official Round-2 Design Review Record (`施工图设计文件会审记录（二）`).

## Workspace Inputs (Read-Only — Do Not Modify)
- `/workspace/drawings/T4-sprinkler_original-approved_2020-04.dxf` — Approved original Tower 4 above-ground automatic sprinkler CAD drawing (modelspace units: mm).
- `/workspace/change_request/contractor-letter_PRJA-2022-002_sprinklers.doc` — Field contractor coordination letter (`PRJA-2022-002`).
- `/workspace/designer_response/design-review-record_above-ground_round-2_2020-08-30.xls` — Official multi-discipline Round-2 Design Review Record.

## Task Objectives
1. **Reconcile Scope Across the Contractor Letter & Design Review Record:**
   - Read `contractor-letter_PRJA-2022-002_sprinklers.doc` (e.g. via `antiword` or Python) and the MEP sheets (`给排水电气01`, `给排水电气02`) of `design-review-record_above-ground_round-2_2020-08-30.xls`.
   - Identify which requested change(s) are **in scope** for this Tower 4 ground-floor (`水施-11`) sprinkler drawing and which requested change(s) are **out of scope** (belonging to a different building level / drawing set).
2. **Synthesize the New Ground-Floor Shop Sprinkler Network in CAD (`/workspace/output/T4-sprinkler_revised.dxf`):**
   - Locate the newly converted ground-floor bay on Tower 4 1F (`水施-11`, Grid `4A-8～9` × `4A-A～B`, originally an open landscaped leisure bay adjacent to the existing ground-floor commercial shop).
   - Inspect the **adjacent existing ground-floor commercial shop bay** in `T4-sprinkler_original-approved_2020-04.dxf` to match its exact CAD conventions:
     - Same sprinkler-head block definition (`INSERT`) and sprinkler-head layer.
     - Same sprinkler-pipe entity type (`LWPOLYLINE` or `LINE`) and sprinkler-pipe layer.
     - Same pipe-diameter annotation layer (`TEXT`).
     - Same structural bay pitch (`+8000 mm` along X from the adjacent shop bay) and grid spacing (`3` columns × `5` rows, `2900 mm` / `2600 mm` horizontal spacing and `3200 mm` vertical spacing), keeping full clearance from the `PF` exhaust shaft and structural columns.
   - **Required CAD geometry additions in the converted bay:**
     1. **Horizontal header extension:** Extend the existing horizontal sprinkler header into the new bay to feed the new vertical sub-main (topologically connected to the existing header).
     2. **Vertical distribution sub-main:** Route the vertical sub-main connecting all 5 horizontal branch rows in the new bay.
     3. **Five horizontal branch lines:** Route all 5 branch lines across the 3 sprinkler columns, connected to the vertical sub-main.
     4. **Sprinkler heads:** Place all **15** new sprinkler head `INSERT`s on the 3×5 grid in the new bay, each connected to its branch pipe.
     5. **Hydraulic pipe-size annotations (`TEXT`):** Add `DN25`, `DN32`, and `DN50` pipe diameter labels on the sprinkler-text layer matching the adjacent shop bay's hydraulic sizing convention.
3. **Preserve All Existing Drawing Content:**
   - Every existing entity in `T4-sprinkler_original-approved_2020-04.dxf` (all other floors, bays, existing sprinklers, pipes, walls, and annotations) MUST remain intact and unmodified.
   - Do not modify any file in `/workspace/drawings/`, `/workspace/change_request/`, or `/workspace/designer_response/`.

## Deliverables
Write both files under `/workspace/output/`:

1. `/workspace/output/T4-sprinkler_revised.dxf` — Valid DXF containing all original entities plus the complete new ground-floor shop sprinkler network.
2. `/workspace/output/sprinkler_revision_report.json` — Structured JSON report with the following schema:
```json
{
  "in_scope_review_item": 0,
  "out_of_scope_review_items": [0],
  "target_sheet": "<sheet code>",
  "sprinkler_block_name": "<block name>",
  "sprinkler_head_layer": "<layer name>",
  "sprinkler_pipe_layer": "<layer name>",
  "sprinkler_text_layer": "<layer name>",
  "added_sprinkler_heads_count": 0,
  "added_sprinkler_heads_xy": [[0.0, 0.0]],
  "added_pipe_segments_count": 0,
  "header_tie_in_xy": [0.0, 0.0],
  "submain_x": 0.0,
  "pipe_diameter_label_counts": {
    "DN25": 0,
    "DN32": 0,
    "DN50": 0
  }
}
```
