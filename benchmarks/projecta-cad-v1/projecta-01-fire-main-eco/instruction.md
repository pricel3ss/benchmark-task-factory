# Engineering Change Order (ECO): Site Fire-Main Drawing Revision (`Project A`)

You are the civil/MEP CAD engineer responsible for issuing the approved revision of the **Site Water Supply & Drainage construction drawing** (`水总施-01~07`) for **Project A**, a residential high-rise development.

## Workspace Inputs (Read-Only — Do Not Modify Original Files)

1. **Approved Baseline Drawing (`v1`):**
   - `/workspace/drawings/site-water_original-approved_2020-01.dxf`
   - AutoCAD DXF (converted losslessly from native `.dwg`, with all layers, blocks, annotations, and Chinese text intact).
2. **Contractor Coordination Letters (RFIs):**
   - `/workspace/change_requests/contractor-letter_PRJA-2021-001_hydrant-main-size.doc`
   - `/workspace/change_requests/contractor-letter_PRJA-2021-002_pipe-materials.doc`
   - (`antiword` and `catdoc` are installed in the container for reading `.doc` files.)
3. **Designer Response / Design Review Record:**
   - `/workspace/designer_response/design-review-record_above-ground_round-2_2020-08-30.xls`
   - Multi-sheet Excel workbook (`xlrd` is installed). Cross-reference the contractor RFI letters against the design review record to verify which items are approved and apply to this drawing (`水总施-01~07`).

## Scope & Engineering Requirements

Incorporate **only** the approved design changes triggered by contractor letters `PRJA-2021-001` and `PRJA-2021-002` (as confirmed in the 30 Aug 2020 Design Review Record) that apply to this drawing (`site-water_original-approved_2020-01.dxf`, sheets `SZS-01` through `SZS-07`):

1. **Fire Hydrant Main Diameter Resolution (`PRJA-2021-001`):**
   - Verify the designer's approved resolution in the Design Review Record and update **every** active site-plan callout belonging to the affected outdoor fire hydrant main accordingly.
   - Leave all non-target utilities, general notes, legends, and inactive/frozen layers untouched.

2. **Fire Water Supply Pipe Material Specification (`PRJA-2021-002`):**
   - Verify each request in `PRJA-2021-002` against the Design Review Record and drawing scope.
   - For any approved item belonging to `site-water_original-approved_2020-01.dxf`, apply the specification update using **either** standard CAD drafting convention:
     - **Option A (In-place note edit):** Update the target specification text entity directly to reflect the approved material (leaving adjacent clauses untouched); **OR**
     - **Option B (As-built revision callout):** Keep the original text intact and add a revision callout TEXT/MTEXT entity adjacent to it (within 25,000 drawing units) citing the 30 Aug 2020 design review item and stating the approved material change.
   - If any request in the contractor letters targets a different drawing not included in this file, do **not** invent edits for it — log it under `out_of_scope_rfi_items` in your ECO register.

3. **Zero Collateral Damage:**
   - Preserve all untouched layers (including frozen/off states), pipe geometry (`LINE` / `LWPOLYLINE` entities), coordinates, and all non-target text entities across the entire drawing.
   - Do **not** modify any original files in `/workspace/drawings/`, `/workspace/change_requests/`, or `/workspace/designer_response/`.

## Required Deliverables

1. **Revised CAD Drawing:**
   - Path: `/workspace/output/site-water_revised.dxf`
   - Must be a valid DXF readable by `ezdxf`.

2. **Structured ECO Change Register:**
   - Path: `/workspace/output/eco_summary.json`
   - All entity handles and counts below must reflect **modelspace `TEXT` entities only** (do not count entities inside block definitions or paperspace layouts).
   - JSON object with the following exact schema (replace all placeholder values with the exact values determined from the workspace files):
   ```json
   {
     "drawing": "site-water_original-approved_2020-01.dxf",
     "item_6": {
       "rfi_ref": "<RFI number>",
       "review_item": 6,
       "from_value": "<old diameter>",
       "to_value": "<new diameter>",
       "updated_count": 0,
       "updated_handles": ["<DXF hex handle>", "..."]
     },
     "item_7": {
       "rfi_ref": "<RFI number>",
       "review_item": 7,
       "target_handle": "<DXF hex handle of target specification note>",
       "method": "<in_place or callout>",
       "from_material": "<original material>",
       "to_material": "<approved material>"
     },
     "preserved_dn200": {
       "same_layer_domestic_handle": "<DXF hex handle of preserved non-fire DN200 on the same annotation layer>",
       "frozen_layer_count": 0,
       "other_active_non_fire_count": 0
     },
     "out_of_scope_rfi_items": [
       {
         "rfi_ref": "<RFI number>",
         "rfi_item": 0,
         "review_item": 0,
         "target_drawing": "<target drawing reference>",
         "reason": "<brief explanation>"
       }
     ]
   }
   ```
   *(`frozen_layer_count` is the count of preserved `DN200` modelspace `TEXT` entities on frozen layers; `other_active_non_fire_count` is the count of preserved `DN200` modelspace `TEXT` entities on other active non-fire layers/notes/legends, excluding `same_layer_domestic_handle`.)*
