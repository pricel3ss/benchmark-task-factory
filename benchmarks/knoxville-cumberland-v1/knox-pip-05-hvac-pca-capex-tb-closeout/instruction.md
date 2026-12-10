# Mechanical PCA-to-Closeout CapEx, Commissioning & Deferred Maintenance Ledger Audit

## Engagement Brief

**Effective Audit Date:** August 15, 2021  
**Client:** PHVIF II Knoxville, LLC (Sponsor Technical Services & Asset Management)  
**Property:** The Cumberland House Knoxville, Tapestry Collection by Hilton (1109 White Avenue, Knoxville, TN)  
**Role:** Hospitality Technical Services & Capital Expenditure Closeout Auditor

Following receipt of the mechanical engineering consultant's project completion package, revised air test-and-balance (T&B) commissioning report, and the August 2021 construction loan draw package, sponsor asset management has engaged you to audit the hotel's mechanical and deferred-maintenance capital program from its pre-acquisition baseline through closeout.

Using the documents staged under `/workspace/deal/`, prepare the deterministic JSON audit deliverable at:

```
/workspace/deliverables/hvac_pca_to_closeout_audit.json
```

---

## Audit Scope & Accounting Conventions

1. **Sign & Rounding Conventions:** Round monetary amounts to **2 decimal places** (`float`) and unit counts / cubic-feet-per-minute (`CFM`) airflows to integers (`int`). Report budget adjustments that reduce a loan budget allocation as **negative** numbers, and report airflow variances as `actual_cfm - design_cfm` (positive when actual exceeds design; negative when actual is below design). All cost subtotals, omitted amounts, excluded decoy-tab totals, and positive discrepancy magnitudes are reported as **positive** numbers.
2. **Pre-Acquisition Mechanical PCA & Deferred Maintenance Baseline:**
   - Reconcile the pre-acquisition Deferred Maintenance pricing workbook against the pre-acquisition Mechanical Assessment report. Report the valid subject-property Deferred Maintenance pricing total (`valid_subject_property_dm_pricing_budget`), while identifying and excluding any leftover general-ledger tab in that workbook belonging to an unrelated hotel property (`wrong_property_decoy_tab_amount_excluded`).
   - From the Mechanical Assessment's split-system cost exhibit, report the count of public-space split systems (`pca_split_system_exhibit_count`) and the exact sum of their individual rough-order-of-magnitude replacement estimates (`pca_split_system_exhibit_rom_sum`).
3. **Guestroom PTAC Replacement, Cleaning & Field Survey Audit:**
   - Reconcile the total guestroom PTAC equipment purchase and installation spend funded in the Deferred Maintenance ledger (`ptac_equipment_and_install_total_cost`) and the separate guestroom PTAC deep-cleaning spend across the cleaning invoices (`ptac_cleaning_invoices_total_cost`).
   - From the room-by-room PTAC cleaning survey workbook, report the total number of surveyed PTAC units (`surveyed_ptac_unit_count`), the count of surveyed units whose wall sleeve was recorded as **not level** (`surveyed_unlevel_sleeve_count`), and the count of surveyed units whose sleeve was recorded as **rusted or leaking into walls** (`surveyed_rusted_or_leaking_sleeve_count`).
4. **Major Mechanical Consultant Closeout Package Audit:**
   - Audit the mechanical engineering consultant's Final Project Cost Summary (superseding earlier interim project summaries) against the underlying consultant and installing-subcontractor invoices and the completion package cover-sheet invoice reconciliation table.
   - Report the stated project budget (`closeout_summary_project_budget`), the `Equipment` section subtotal (`closeout_equipment_section_subtotal`), the **printed** `Installing Contractors` section subtotal (`closeout_installing_contractors_printed_subtotal`), the **true** `Installing Contractors` section sum including every line listed under that header (`closeout_installing_contractors_true_subtotal`), the positive dollar amount omitted from the printed `Installing Contractors` subtotal (`closeout_installing_contractors_omitted_line_amount`), the unprinted `Engineering and Construction Management` section sum (`closeout_engineering_and_cm_section_true_subtotal`), the true invoice total verified across the actual closeout invoices and Final Cost Summary (`closeout_verified_invoice_total`), and the positive dollar rounding discrepancy between that verified invoice total and the completion package cover-page invoice reconciliation table (`cover_page_invoice_table_discrepancy`).
5. **Commissioning & Test-and-Balance (T&B) Audit:**
   - Compare the initial T&B report bundled inside the completion package against the authoritative **revised** T&B report (which corrected unit-to-area misassociations and re-balanced the corridor makeup air unit).
   - From the authoritative **revised** T&B report, report:
     - New corridor makeup air unit: `corridor_mau_design_cfm`, `corridor_mau_actual_cfm`, and `corridor_mau_variance_cfm` (`actual - design`).
     - New corridor/elevator-lobby rooftop unit: `corridor_rtu_design_total_cfm` and `corridor_rtu_actual_total_cfm`.
     - Existing kitchen hood exhaust fan: `kitchen_hood_exhaust_design_cfm`, `kitchen_hood_exhaust_actual_cfm`, and `kitchen_hood_exhaust_variance_cfm` (`actual - design`).
     - Existing kitchen hood makeup air system: `kitchen_hood_makeup_design_cfm`, `kitchen_hood_makeup_actual_cfm`, and `kitchen_hood_makeup_variance_cfm` (`actual - design`).
     - `corridor_mau_and_rtu_balancing_dampers_present`: boolean (`true` or `false`) indicating whether manual air-outlet balancing dampers were present on the corridor makeup air and rooftop unit outlet runs.
6. **Deferred Maintenance Loan Draw Ledger Reconciliation:**
   - From the latest staged construction loan draw schedule (`Summary`, `Adjustments`, and `Draw Detail`), report the original Deferred Maintenance loan budget (`original_loan_dm_budget`), cumulative net budget adjustments (`cumulative_dm_budget_adjustments`, negative), resulting adjusted budget (`adjusted_loan_dm_budget`), and cumulative funded Deferred Maintenance spend through the latest staged draw (`cumulative_funded_dm_ledger_total`).
   - Audit every funded `Draw Detail` entry coded to `Deferred Maintenance` (cross-referencing the staged vendor invoices) to separate genuine building HVAC and domestic-hot-water mechanical systems from commingled **non-HVAC / non-domestic-hot-water** capital repairs (such as commercial foodservice/ice refrigeration equipment or building-envelope repairs). Report the count of non-HVAC/non-DHW `Draw Detail` entries (`non_hvac_draw_detail_entry_count`), their individual funded dollar amounts sorted in ascending order (`non_hvac_entry_amounts_sorted_asc`), their sum (`non_hvac_charges_subtotal`), and the resulting net true HVAC and domestic-hot-water funded spend (`true_hvac_and_dhw_funded_spend = cumulative_funded_dm_ledger_total - non_hvac_charges_subtotal`).
7. **Material Audit Flags (Strict Cap — Maximum 6 Flags):**
   - Populate `audit_flags` with **only verified material findings** using canonical `code` values from the alphabetized audit taxonomy below (**maximum 6 entries**; submitting more than 6 entries or including unsubstantiated codes forfeits credit on `audit_flags`):
     - `CLOSEOUT_SUBTOTAL_OMITS_LINE_ITEM` (`quantified_impact` = positive dollar line item omitted from the printed `Installing Contractors` subtotal on the final cost summary)
     - `DUPLICATE_PTAC_CLEANING_INVOICE_FUNDED` (`quantified_impact` = positive duplicate dollar amount funded twice across PTAC cleaning invoices in the draw ledger)
     - `EXCEEDED_ADJUSTED_DM_LOAN_ALLOCATION` (`quantified_impact` = positive dollar overrun by which cumulative funded Deferred Maintenance draws exceeded the adjusted loan allocation)
     - `KITCHEN_HOOD_MAKEUP_AIR_CFM_DEFICIT` (`quantified_impact` = positive CFM shortfall magnitude `design - actual` on the existing kitchen hood makeup air system in the revised T&B report)
     - `NON_HVAC_CAPITAL_CHARGES_IN_DM_LEDGER` (`quantified_impact` = positive total dollar sum of non-HVAC/non-DHW charges funded inside the Deferred Maintenance draw line)
     - `PTAC_SLEEVE_CORROSION_AND_LEAK_DEFECTS` (`quantified_impact` = integer count of surveyed PTAC sleeves flagged as rusted or leaking into walls)
     - `SALES_TAX_OVERCHARGE_ON_EQUIPMENT_RESALE` (`quantified_impact` = positive sales tax overcharge billed above the statutory Tennessee tax rate on equipment resale invoices)
     - `SUPERSEDED_TAB_MAU_CFM_REDUCTION` (`quantified_impact` = positive CFM reduction on the new corridor makeup air unit between the superseded initial T&B report and the revised T&B report)
     - `UNEXECUTED_MECHANICAL_SUBCONTRACT_FUNDED` (`quantified_impact` = positive dollar sum funded to the mechanical installing subcontractor without an executed subcontract on file)
     - `WRONG_PROPERTY_CIP_TAB_EXCLUDED` (`quantified_impact` = positive dollar total of the excluded wrong-property CIP ledger tab in the pre-acquisition DM pricing workbook)

---

## Required JSON Output Schema

```json
{
  "as_of_date": "2021-08-15",
  "pca_and_deferred_maintenance_baseline": {
    "valid_subject_property_dm_pricing_budget": 0.0,
    "wrong_property_decoy_tab_amount_excluded": 0.0,
    "pca_split_system_exhibit_count": 0,
    "pca_split_system_exhibit_rom_sum": 0.0
  },
  "ptac_replacement_and_survey_audit": {
    "ptac_equipment_and_install_total_cost": 0.0,
    "ptac_cleaning_invoices_total_cost": 0.0,
    "surveyed_ptac_unit_count": 0,
    "surveyed_unlevel_sleeve_count": 0,
    "surveyed_rusted_or_leaking_sleeve_count": 0
  },
  "major_mep_consultant_closeout_audit": {
    "closeout_summary_project_budget": 0.0,
    "closeout_equipment_section_subtotal": 0.0,
    "closeout_installing_contractors_printed_subtotal": 0.0,
    "closeout_installing_contractors_true_subtotal": 0.0,
    "closeout_installing_contractors_omitted_line_amount": 0.0,
    "closeout_engineering_and_cm_section_true_subtotal": 0.0,
    "closeout_verified_invoice_total": 0.0,
    "cover_page_invoice_table_discrepancy": 0.0
  },
  "revised_tab_commissioning_audit": {
    "corridor_mau_design_cfm": 0,
    "corridor_mau_actual_cfm": 0,
    "corridor_mau_variance_cfm": 0,
    "corridor_rtu_design_total_cfm": 0,
    "corridor_rtu_actual_total_cfm": 0,
    "kitchen_hood_exhaust_design_cfm": 0,
    "kitchen_hood_exhaust_actual_cfm": 0,
    "kitchen_hood_exhaust_variance_cfm": 0,
    "kitchen_hood_makeup_design_cfm": 0,
    "kitchen_hood_makeup_actual_cfm": 0,
    "kitchen_hood_makeup_variance_cfm": 0,
    "corridor_mau_and_rtu_balancing_dampers_present": false
  },
  "deferred_maintenance_draw_ledger_reconciliation": {
    "original_loan_dm_budget": 0.0,
    "cumulative_dm_budget_adjustments": 0.0,
    "adjusted_loan_dm_budget": 0.0,
    "cumulative_funded_dm_ledger_total": 0.0,
    "non_hvac_draw_detail_entry_count": 0,
    "non_hvac_entry_amounts_sorted_asc": [],
    "non_hvac_charges_subtotal": 0.0,
    "true_hvac_and_dhw_funded_spend": 0.0
  },
  "audit_flags": [
    {
      "code": "",
      "quantified_impact": 0.0,
      "primary_source": ""
    }
  ]
}
```
