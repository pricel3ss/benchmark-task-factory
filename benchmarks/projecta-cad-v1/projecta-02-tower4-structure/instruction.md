# Structural Engineering Revision: Tower 4 Beam & Column Design-Review Incorporation (`Project A`)

You are the structural CAD engineer responsible for incorporating approved Round-2 Design Review Record revisions into the **Tower 4 (`4号楼` / `4栋`) structural construction drawing set** for **Project A**, a residential high-rise development.

## Workspace Inputs (Read-Only — Do Not Modify Original Files)

1. **Approved Baseline Structural Drawing (`v1`):**
   - `/workspace/drawings/T4-structural_original-approved_2020-01-07.dxf`
   - Multi-sheet AutoCAD DXF (converted losslessly from native `.dwg`, with all structural plan sheets, rebar detail sheets, drawing directory, layers, and Chinese annotations intact).
2. **Designer Response / Design Review Record:**
   - `/workspace/designer_response/design-review-record_above-ground_round-2_2020-08-30.xls`
   - Multi-sheet Excel workbook (`xlrd` is installed) covering multiple buildings (Towers 1–7, basement, and foundation) and multiple disciplines.

## Scope & Engineering Requirements

Locate and incorporate the approved **Tower 4 beam and column structural member revisions** — specifically **Structural Review Items 29, 30, 31, and 36** from the 30 Aug 2020 Design Review Record — into `/workspace/drawings/T4-structural_original-approved_2020-01-07.dxf`:

1. **Apply Revision Callouts on Every Affected Sheet & Member Location:**
   - Using the standard as-built revision callout drafting convention, keep all baseline structural member labels and geometry intact and add explicit revision callout `TEXT` / `MTEXT` annotation(s) adjacent to each affected member label (within `20,000` drawing units of the target member text entity on the affected sheet).
   - Each callout must cite the **30 Aug 2020 structural review item number** (e.g., `见2020年8月30日结构专业图纸会审第29条` or equivalent referencing `第29条` / `第30条` / `第31条` / `第36条`) and state the **approved structural requirement** from the review record (updated section/detail/standard reference).
   - For any review item that spans **multiple sheets** (such as a floor range or a plan-and-detail sheet pair), place the callout at the affected member on **every** affected sheet — and do **not** place callouts on unaffected floors, unaffected member variants, or unrelated sheets.

2. **Zero Collateral Damage:**
   - Preserve all baseline modelspace entities, layers (including frozen/off states), structural geometry, and all original `TEXT` / `MTEXT` entities with their exact original text and coordinates.
   - Do **not** modify any original files in `/workspace/drawings/` or `/workspace/designer_response/`.

## Required Deliverables

1. **Revised Structural CAD Drawing:**
   - Path: `/workspace/output/T4-structural_revised.dxf`
   - Must be a valid DXF readable by `ezdxf`.

2. **Structured Structural ECO Register:**
   - Path: `/workspace/output/eco_summary.json`
   - All entity handles and counts below must reflect **modelspace `TEXT` / `MTEXT` entities only** (do not count entities inside block definitions or paperspace layouts).
   - JSON object with the following exact schema (replace all placeholder values with the exact values determined from the workspace files):
   ```json
   {
     "drawing": "T4-structural_original-approved_2020-01-07.dxf",
     "revisions": {
       "item_29": {
         "review_sheet": "<Excel sheet name>",
         "affected_sheet_count": 0,
         "target_handles": ["<DXF hex handle>", "..."],
         "approved_change": "<concise summary of approved change>"
       },
       "item_30": {
         "review_sheet": "<Excel sheet name>",
         "plan_handle": "<DXF hex handle on plan sheet>",
         "detail_handle": "<DXF hex handle on rebar detail sheet>",
         "approved_change": "<concise summary of approved change>"
       },
       "item_31": {
         "review_sheet": "<Excel sheet name>",
         "target_handle": "<DXF hex handle>",
         "approved_change": "<concise summary of approved change>"
       },
       "item_36": {
         "review_sheet": "<Excel sheet name>",
         "target_handles": ["<DXF hex handle>", "..."],
         "reference_column": "<approved replacement column detail tag>",
         "missing_detail_confirmed": true
       }
     },
     "out_of_scope_structural_items": {
       "other_towers_item_range": "<e.g. 1-28>",
       "basement_and_foundation_items": [0]
     }
   }
   ```
   *(For `item_29`, `target_handles` lists the baseline modelspace handle of the target beam on every affected sheet. For `item_36`, `target_handles` lists the baseline modelspace handles of the two affected columns on the affected plan sheet.)*
