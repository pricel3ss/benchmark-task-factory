# Cross-Modal MEP, PCA, Zoning & Deferred-Maintenance CapEx Reconciliation

## Role & Deal Context

You are the **VP of Technical Services & Construction Underwriting** at the acquiring sponsor reviewing third-party technical diligence for the acquisition of the **Four Points by Sheraton — Knoxville Cumberland House** (`1109 White Avenue, Knoxville, TN 37916`).

Today is **August 7, 2018** (prior to target loan and acquisition closing). Third-party consultant deliverables have been uploaded to `/workspace/dataroom/`, alongside earlier `Archive/` drafts, internal deferred-maintenance pricing workbooks, property insurance COPE schedules, preliminary brand PIPs, lender commitment letters, and the Debt Memo conversion budget.

Before locking final technical underwriting sign-off, the Investment Committee requires a cross-discipline audit reconciling:
1. Specialist mechanical engineering rough-order-of-magnitude (`ROM`) budgets (`Allana Buick & Bers`) vs. the internal deferred-maintenance workbook vs. the Debt Memo conversion budget placeholder — filtering out any non-subject-property worksheets embedded inside multi-tab spreadsheets.
2. Direct physical and cost contradictions between the specialist mechanical assessment and the general Property Condition Assessment (`Terracon PCA`) across public-area split-system HVAC inventory/tonnage, operational vs. out-of-service mechanical equipment, and life-safety fire-pump propulsion.
3. Physical building scale and municipal zoning compliance contradictions across the Zoning Report (`Partner Engineering`), Property COPE insurance schedules, Certificate of Occupancy records, and the PCA — including legal nonconforming parking deficit math and municipal casualty-reconstruction forfeiture thresholds.

---

## Assignment

Audit all technical, zoning, insurance, and budget documents in `/workspace/dataroom/` as of **August 7, 2018**, and write your structured technical reconciliation report to:

`/workspace/output/engineering_capex_reconciliation.json`

### Governing Audit Rules & Conventions

1. **Document Authority & Decoy Filtering:**
   - Prioritize **FINAL** executed third-party reports over superseded `Archive/` drafts.
   - Inspect every worksheet header in multi-tab `.xlsx` workbooks before aggregating costs. Do **not** include budgets or general-ledger tabs belonging to other hotel properties in Knoxville totals; separately isolate and report the total development budget, room/key count, and gross square footage of the largest wrong-property decoy worksheet discovered inside the deferred-maintenance workbook.
2. **MEP Budget Reconciliation (`mep_budget_reconciliation`):**
   - `abb_base_mep_total_usd`: Sum of all fixed-dollar line-item `ROM` budget estimates in the specialist mechanical report's recommendation and split-system cost schedules for the **base scope** (excluding the listed `Alternate` domestic hot water system option and excluding the per-room guestroom PTAC allowance).
   - `abb_alternate_dhw_option_mep_total_usd`: Total mechanical `ROM` budget when substituting the specialist report's `Alternate` guestroom domestic hot water replacement option in place of the corresponding multi-year guestroom water-heater/secondary-tank replacement line item (still excluding the per-room guestroom PTAC allowance, while retaining all immediate repair items and primary tank replacement).
   - `abb_guestroom_ptac_allowance_usd`: Total guestroom PTAC replacement allowance (`per-room ROM unit allowance * subject hotel current operating guestroom count`).
   - `dm_workbook_subject_summary_total_usd`: Total Knoxville deferred-maintenance budget on the subject-property summary tab of the deferred-maintenance workbook.
   - `dm_workbook_vs_abb_base_delta_usd`: `dm_workbook_subject_summary_total_usd - abb_base_mep_total_usd`.
   - `dm_workbook_omitted_abb_line_item_usd`: Dollar amount of the specific fixed-dollar mechanical recommendation item in the specialist mechanical `ROM` table that was omitted as a line item on the deferred-maintenance workbook's Knoxville summary tab.
   - `debt_memo_dm_placeholder_usd`: Deferred Maintenance line-item amount carried in the Debt Memo Conversion Budget.
   - `debt_memo_vs_dm_summary_overstatement_usd`: `debt_memo_dm_placeholder_usd - dm_workbook_subject_summary_total_usd`.
   - `largest_wrong_property_decoy_tab_total_usd`, `largest_wrong_property_decoy_keys`, `largest_wrong_property_decoy_sf`: Total project cost (`USD`), key count, and gross square footage printed on the largest non-Knoxville decoy worksheet inside the deferred-maintenance workbook.
3. **Mechanical vs. PCA Technical Contradictions (`mechanical_and_pca_contradictions`):**
   - Reconcile public-area split-system HVAC unit counts, total cooling tonnage, and replacement budgets between the specialist mechanical report (`abb_split_unit_count`, `abb_split_total_tons`, `abb_split_replacement_budget_usd`) and the Final PCA (`pca_reported_split_unit_count`, `pca_reported_split_total_tons`, `pca_split_reserve_budget_usd`), computing `split_system_tonnage_understatement_tons` (`abb - pca`) and `split_system_budget_understatement_usd` (`abb - pca`).
   - Record the Final PCA's total Immediate Repairs cost (`pca_immediate_repairs_total_usd`), reserve evaluation term in years (`pca_reserve_term_years`), total uninflated replacement reserve (`pca_uninflated_reserve_total_usd`), total inflated replacement reserve (`pca_inflated_reserve_total_usd`), and total PTAC unit quantity budgeted in the PCA replacement reserve table (`pca_ptac_reserve_unit_count`).
   - Identify the single mechanical unit that the specialist mechanical engineer actually observed **Out of Service** during the site visit: report its equipment tag as cited in the specialist report's section narrative (`abb_out_of_service_narrative_tag`), the tag printed for that same unit in the report's equipment schedule table (`abb_out_of_service_table_tag`), and its rated heat input in BTUH (`abb_out_of_service_btu_input`).
   - Record the fire-pump driver/propulsion type (`"diesel"` or `"electric"`) reported by the specialist mechanical engineer (`abb_fire_pump_driver_type`) versus the Final PCA (`pca_reported_fire_pump_driver_type`).
4. **Physical Scale & Municipal Zoning Reconciliation (`physical_and_zoning_reconciliation`):**
   - Compare building story counts (`authoritative_story_count` confirmed across the mechanical assessment, Certificate of Occupancy / Final Zoning Report, and insurance COPE schedule vs. `pca_reported_story_count` in the Final PCA narrative) and total building square footage (`insured_cope_square_feet` on the property insurance COPE schedule vs. `pca_reported_gross_sf` on the Final PCA summary).
   - From the Final Zoning Report, extract the municipal zoning district short code (`zoning_district_code`, without the descriptive district title), the room count approved on the Certificate of Occupancy (`co_approved_room_count`), total surveyed parking spaces (`partner_surveyed_total_parking_spaces`) broken down into first-floor level spaces including handicapped (`partner_first_floor_parking_spaces`) and underground garage spaces including handicapped (`partner_underground_parking_spaces`), the conflicting total parking count reported in the Final PCA (`pca_reported_parking_spaces`), minimum parking spaces required under the Knoxville Zoning Ordinance (`kzo_minimum_required_parking_spaces`), the resulting legal nonconforming parking deficiency (`legal_nonconforming_parking_deficit_spaces`), the casualty damage percentage-of-value threshold above which legal nonconforming reconstruction rights are forfeited (`casualty_reconstruction_forfeiture_cliff_pct`, in percentage points, e.g., `25.0` for `25%`), and the maximum completion window in years allowed to repair/reconstruct when casualty damage is below that threshold (`casualty_repair_completion_deadline_years`).
5. **Consultant Contradiction & Decoy Flags (Capped at 8):**
   - Populate `contradiction_and_decoy_flags` with **at most `8`** structured findings (submitting more than `8` flags forfeits all flag credit). Use these exact `category` values and supply the governing primary and conflicting/secondary numeric figures in `primary_value` and `conflicting_value`:
     - `"wrong_property_decoy_tab"`: Largest wrong-property development budget tab inside the deferred-maintenance workbook (`primary_value`: Knoxville summary tab total USD; `conflicting_value`: decoy tab total project cost USD).
     - `"split_system_tonnage_contradiction"`: Public-area split-system total tonnage discrepancy (`primary_value`: specialist mechanical report total split-system tons; `conflicting_value`: Final PCA reported split-system tons).
     - `"equipment_status_contradiction"`: Equipment operational-status discrepancy between the Final PCA Immediate Repairs table and the specialist mechanical site inspection (`primary_value`: specialist mechanical replacement budget USD for the unit flagged as an Immediate Repair in the PCA; `conflicting_value`: Final PCA Immediate Repair allowance USD for that unit).
     - `"fire_pump_driver_contradiction"`: Fire-pump propulsion discrepancy between the specialist mechanical report and the Final PCA (encode `"diesel"` = `1`, `"electric"` = `0`; set `primary_value` to the specialist mechanical report's encoded driver type and `conflicting_value` to the Final PCA's encoded driver type).
     - `"building_scale_contradiction"`: Building gross square footage discrepancy (`primary_value`: Insurance COPE square feet; `conflicting_value`: Final PCA reported gross SF).
     - `"zoning_parking_casualty_cliff"`: Legal nonconforming parking deficit and casualty reconstruction cliff (`primary_value`: legal nonconforming parking deficit in spaces; `conflicting_value`: casualty forfeiture threshold percentage).

---

## Required Output Schema (`/workspace/output/engineering_capex_reconciliation.json`)

Write valid UTF-8 JSON matching this exact structure (all `0`, `0.0`, `""`, `[]` values below are schema placeholders only):

```json
{
  "mep_budget_reconciliation": {
    "abb_base_mep_total_usd": 0.0,
    "abb_alternate_dhw_option_mep_total_usd": 0.0,
    "abb_guestroom_ptac_allowance_usd": 0.0,
    "dm_workbook_subject_summary_total_usd": 0.0,
    "dm_workbook_vs_abb_base_delta_usd": 0.0,
    "dm_workbook_omitted_abb_line_item_usd": 0.0,
    "debt_memo_dm_placeholder_usd": 0.0,
    "debt_memo_vs_dm_summary_overstatement_usd": 0.0,
    "largest_wrong_property_decoy_tab_total_usd": 0.0,
    "largest_wrong_property_decoy_keys": 0,
    "largest_wrong_property_decoy_sf": 0
  },
  "mechanical_and_pca_contradictions": {
    "abb_split_unit_count": 0,
    "abb_split_total_tons": 0.0,
    "abb_split_replacement_budget_usd": 0.0,
    "pca_reported_split_unit_count": 0,
    "pca_reported_split_total_tons": 0.0,
    "pca_split_reserve_budget_usd": 0.0,
    "split_system_tonnage_understatement_tons": 0.0,
    "split_system_budget_understatement_usd": 0.0,
    "pca_immediate_repairs_total_usd": 0.0,
    "pca_reserve_term_years": 0,
    "pca_uninflated_reserve_total_usd": 0.0,
    "pca_inflated_reserve_total_usd": 0.0,
    "pca_ptac_reserve_unit_count": 0,
    "abb_out_of_service_narrative_tag": "",
    "abb_out_of_service_table_tag": "",
    "abb_out_of_service_btu_input": 0,
    "abb_fire_pump_driver_type": "",
    "pca_reported_fire_pump_driver_type": ""
  },
  "physical_and_zoning_reconciliation": {
    "authoritative_story_count": 0,
    "pca_reported_story_count": 0,
    "insured_cope_square_feet": 0,
    "pca_reported_gross_sf": 0,
    "zoning_district_code": "",
    "co_approved_room_count": 0,
    "partner_surveyed_total_parking_spaces": 0,
    "partner_first_floor_parking_spaces": 0,
    "partner_underground_parking_spaces": 0,
    "pca_reported_parking_spaces": 0,
    "kzo_minimum_required_parking_spaces": 0,
    "legal_nonconforming_parking_deficit_spaces": 0,
    "casualty_reconstruction_forfeiture_cliff_pct": 0.0,
    "casualty_repair_completion_deadline_years": 0
  },
  "contradiction_and_decoy_flags": [
    {
      "source_files": [],
      "category": "",
      "primary_value": 0.0,
      "conflicting_value": 0.0,
      "summary": ""
    }
  ]
}
```
