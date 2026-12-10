# FF&E Legacy `.xls` Closeout, Tennessee Use-Tax Self-Assessment, Vendor Bankruptcy & Multi-Ledger Casualty Audit

**Review Date:** December 5, 2021  
**Role:** Senior Hospitality FF&E Cost Controller & State Use-Tax Auditor, Peachtree Hotel Group  
**Property:** The Cumberland House, Tapestry Collection by Hilton (`PHVIF II Knoxville, LLC` — 1109 White Avenue, Knoxville, TN 37916)

## Situation

The third-party FF&E purchasing agent has delivered its updated 2021 closeout package—spanning legacy binary `.xls` item-by-item actuals/accruals ledgers, project accounting and reconciliation summaries, check registers, and state sales/use-tax statements—alongside receiving logs, Damage & Loss (`D&L`) trackers, outstanding delivery trackers, flooring estimating `.xlsm` sheets, 3PL warehouse records, interior general contractor change-order logs, and construction draw records in `/workspace/dataroom/`.

Before remitting self-assessed Tennessee use tax to the Tennessee Department of Revenue and releasing final FF&E closeout sign-off, perform a four-part forensic audit across `/workspace/dataroom/`.

## Scope of Audit

1. **Purchasing Agent Final Closeout & Cash Draw Reconciliation:**
   - From the purchasing agent's latest 2021 closeout package and binary `.xls` budget-to-actuals ledger, extract final merchandise subtotals for Guestrooms & Corridors (combining Guestrooms/Guest Baths and Corridors), Public Space & Back-of-House, and total FF&E merchandise, together with final actual taxable freight, sales tax invoiced and paid directly to vendors, and total expenses paid to vendors.
   - Reconcile total purchasing-agent cash draws funded by the Owner (reporting the count of purchasing-agent draws and cumulative cash received) against total expenses paid to vendors, determining the exact cash refund balance owed back to the Owner and identifying the mattress/bedding manufacturer credit line in the `.xls` ledger that generated that cash surplus. Also report the purchasing agent's total contractual procurement management fee per its executed agreement and accounting summary.
2. **Freight & Tennessee Sales/Use-Tax Assumption Drift & Self-Assessment Discrepancy:**
   - Trace how estimated freight and sales-tax assumptions in the purchasing agent's binary `.xls` budgets evolved from the February 2020 baseline `.xls` budget (reporting freight `%` rate, freight `$`, tax `%` rate, and tax `$`) to the latest 2020 `.xls` budget (reporting revised freight `%` rate, freight `$`, tax `%` rate, and tax `$`), then to the preliminary spring 2021 closeout package's accrued use-tax figure, and finally to the latest 2021 closeout package.
   - Audit the internal discrepancy inside the latest 2021 closeout package between the estimated accrued sales/use tax reported on the Project Accounting Summary Sheet (and `.xls` closeout ledger) versus the estimated accrued sales tax due the State Department of Revenue reported on the formal Sales Tax Statement (and Project Reconciliation Summary), plus compute the theoretical statutory tax obligation on final merchandise plus actual taxable freight at the final `.xls` statutory tax percentage rate.
3. **Vendor Bankruptcy, Multi-Ledger Sleeper-Sofa Sizing Error & Open D&L / Delivery Audit:**
   - **Lighting Vendor Bankruptcy:** Identify the decorative lighting vendor that entered bankruptcy after receiving purchase-order deposits, and compute from the final `.xls` closeout ledger (and interim budget tracker notes) the bankrupt vendor's original purchase-order total across guestroom, prefunction, and public-restroom fixtures, the unpaid balance credited off, the forfeited deposit absorbed by the Owner, the replacement lamp vendor's fixture cost (excluding separate LED bulb lines), and the net incremental cost overrun above the original bankrupt-vendor purchase-order total.
   - **Multi-Ledger Guestroom Sleeper-Sofa Sizing Error:** Reconcile the guestroom sleeper-sofa sizing error across three project ledgers: (a) the reordered sleeper-sofa quantity and FF&E replacement cost (sofa units plus required replacement upholstery fabrics), (b) the interior general contractor's approved change order to swap out the misfitting sofa units, and (c) the architect's construction draw credit/refund for the sizing error—computing gross multi-ledger error cost and net unrecovered Owner loss.
   - **Unreported D&L & Undelivered FF&E Holdbacks:** Inspect the Running Damage & Loss (`D&L`) log for any damaged casegood item explicitly marked `"Not reported as D&L"` (reporting its item spec code and affected unit quantity), and inspect the latest 2021 Outstanding FF&E tracker for the only furniture item still awaiting remaining unit deliveries (reporting its item spec code and remaining quantity still needed).
4. **Flooring Estimating `.xlsm` Takeoff & 3PL Warehouse Overrun Audit:**
   - From the carpet/flooring manufacturer's macro-enabled estimating workbook (`.xlsm`), extract the Field Carpet net square yards (`SY`), the Guestroom LVT net square feet (`SF`), and the embedded LVT overage percentage noted on the cover sheet.
   - Reconcile the 3PL FF&E warehouse vendor's name, approved February 2020 baseline renovation budget allocation, actual cumulative warehouse spend disbursed across the construction draws / interim budget tracker, and total dollar warehouse cost overrun.

## Required Deliverable

Write a single valid JSON document to:

```text
/workspace/output/ffe_closeout_and_tax_audit.json
```

Round currency and area/yardage figures to 2 decimal places (`USD`, `SY`, `SF`); express percentage rates in percentage points (e.g., `12.5` for `12.5%`); report counts/quantities as integers; report credits, refunds, forfeited deposits, discrepancies, and net losses/overruns as positive unsigned magnitudes:

```json
{
  "purchasing_agent_closeout_and_cash_reconciliation": {
    "final_guestrooms_and_corridors_merchandise_usd": 0.0,
    "final_public_space_and_boh_merchandise_usd": 0.0,
    "final_total_ffe_merchandise_usd": 0.0,
    "final_actual_taxable_freight_usd": 0.0,
    "final_vendor_invoiced_sales_tax_paid_usd": 0.0,
    "final_total_paid_to_vendors_usd": 0.0,
    "purchasing_agent_contract_fee_total_usd": 0.0,
    "purchasing_agent_draw_count": 0,
    "purchasing_agent_total_cash_draws_received_usd": 0.0,
    "purchasing_agent_cash_refund_due_owner_usd": 0.0,
    "refund_source_vendor_credit_manufacturer": ""
  },
  "freight_and_tennessee_use_tax_drift_audit": {
    "baseline_feb_2020_estimated_freight_rate_pct": 0.0,
    "baseline_feb_2020_estimated_freight_usd": 0.0,
    "baseline_feb_2020_estimated_sales_tax_rate_pct": 0.0,
    "baseline_feb_2020_estimated_sales_tax_usd": 0.0,
    "year_end_2020_revised_freight_rate_pct": 0.0,
    "year_end_2020_revised_freight_usd": 0.0,
    "year_end_2020_revised_sales_tax_rate_pct": 0.0,
    "year_end_2020_revised_sales_tax_usd": 0.0,
    "preliminary_2021_closeout_accrued_use_tax_usd": 0.0,
    "final_2021_accounting_summary_accrued_use_tax_usd": 0.0,
    "final_2021_sales_tax_statement_accrued_use_tax_usd": 0.0,
    "internal_accrued_use_tax_discrepancy_usd": 0.0,
    "theoretical_statutory_total_tax_on_merchandise_plus_freight_usd": 0.0
  },
  "casualty_bankruptcy_and_architect_error_audit": {
    "bankrupt_lighting_vendor_name": "",
    "bankrupt_lighting_vendor_original_po_total_usd": 0.0,
    "bankrupt_lighting_vendor_unpaid_balance_credit_usd": 0.0,
    "bankrupt_lighting_vendor_forfeited_deposit_usd": 0.0,
    "replacement_lighting_vendor_fixture_cost_usd": 0.0,
    "lighting_bankruptcy_net_incremental_overrun_usd": 0.0,
    "sofa_error_reorder_qty": 0,
    "sofa_error_ffe_replacement_cost_usd": 0.0,
    "sofa_error_interior_gc_swap_co_usd": 0.0,
    "sofa_error_gross_cost_usd": 0.0,
    "sofa_error_architect_refund_credit_usd": 0.0,
    "sofa_error_net_unrecovered_owner_loss_usd": 0.0,
    "unreported_dl_item_spec_code": "",
    "unreported_dl_item_qty": 0,
    "undelivered_ffe_item_spec_code": "",
    "undelivered_ffe_item_remaining_needed_qty": 0
  },
  "flooring_takeoff_and_warehouse_overrun_audit": {
    "field_carpet_net_square_yards": 0.0,
    "guestroom_lvt_net_square_feet": 0.0,
    "guestroom_lvt_embedded_overage_pct": 0.0,
    "warehouse_3pl_vendor_name": "",
    "warehouse_approved_feb_2020_budget_usd": 0.0,
    "warehouse_actual_cumulative_paid_usd": 0.0,
    "warehouse_cost_overrun_usd": 0.0
  }
}
```
