# Post-Closing Hotel Prorations & Cut-Off True-Up Audit — Four Points Knoxville

**Date:** August 15, 2018  
**Purchaser:** PHVIF II Knoxville, LLC  
**Seller:** White Avenue Hotel Partners, LLC  
**Property:** Four Points by Sheraton Knoxville Cumberland House Hotel, 1109 White Avenue, Knoxville, TN

At the August 10, 2018 closing, Seller's manager (`Maximum Hospitality`) delivered a preliminary hotel operating proration workbook (`Closing/Prorations/Proration Schedule Template 08 10 18.xls`), and First American Title applied that workbook's preliminary net credit on the executed Closing Statement (`Closing/Closing Statement/`). Under the post-closing re-adjustment provisions of the executed Purchase and Sale Agreement (`PSA/`), Purchaser and Seller have a post-closing window to audit all preliminary operating prorations, utility estimates, contract prepayments/accruals, tax prorations, and physical inventory counts and settle the net cash true-up.

Audit the August 10, 2018 operating proration workbook against all executed agreements, closing statements, scanned utility and invoice backup packets, inventory count workbooks, and due-diligence files in `/workspace/deal/`, and write your structured true-up report to `/workspace/output/proration_trueup_audit.json`.

## Audit Scope & Governing Accounting Rules

1. **Verified Baseline Items (Unchanged):**
   - Seller and Purchaser have jointly verified and frozen the PMS Night Audit control items (`Guest Ledger`, `Advance Deposit Ledger`, `1/2 of Room Revenue`, and `1/2 of Room Taxes`), `Postage Meter`, `House Banks (Cash on Hand)` (supported by `Bank Counts.pdf`), `Prorata Monthly Expenses` (supported by `Pro Rata.pdf`), and `Gift Shop` retail resale merchandise (`Gift Shop Inventory.xls`). Retain those items at their preliminary schedule amounts.

2. **Personal Property & Real Estate Tax Proration (`personal_property_tax_audit`):**
   - Reconcile the summary proration sheet's tax proration line against its supporting tax tab in the proration workbook and against the executed August 10, 2018 Closing Statement, eliminating any double-credited tax items already settled on Title's executed Closing Statement while retaining uncredited tangible personal property sub-assessments not included on Title's Closing Statement.

3. **Municipal Utilities Accrual (`utilities_accrual_audit`):**
   - Reconcile each utility meter (`Electric`, `Water / Sewer`, and `Gas`) on the `Utilities` tab against the actual most recent municipal utility bill in `Closing/Prorations/utilities.pdf`.
   - Prorate each meter's `Utilities` tab prior bill dollar amount using the actual prior billing-period start date, end date, and billing-cycle day count from `utilities.pdf` strictly up to the Purchase Agreement's Cut-Off Time (so that Seller is charged only for elapsed days after each meter's prior bill end date through the day immediately preceding the Closing Date).

4. **Accrued Monthly Vendor Expenses (`accrued_expenses_audit`):**
   - Audit all formulas, service periods, and entries on the `Accrued Inv` tab under the Purchase Agreement's Cut-Off Time proration rules. Report the count of any misprorated vendor rows (`misprorated_row_count`), along with those rows' preliminary schedule sum (`misprorated_rows_preliminary_sum`) and audited sum (`misprorated_rows_audited_sum`).

5. **Prepaid Contracts, Memberships & Event Deposits (`prepaids_audit`):**
   - Audit all entries, service periods, and contract-assumption eligibility on the `Prepaids` tab against the scanned backup invoices in `Closing/Prorations/Prepaids.pdf`, the Purchase Agreement, and Purchaser's final Contract Assumption schedule in `Due Diligence/Contracts/`.
   - Disallow any claimed prepaid rows that do not represent valid post-closing prepayments under assumed obligations or active post-closing operations/group bookings, reporting the count of disallowed rows (`disallowed_prepaid_row_count`), the smallest and largest disallowed row schedule credits (`disallowed_prepaid_smallest_schedule_amount` and `disallowed_prepaid_largest_schedule_amount`), and the actual number of post-closing days (inclusive of the Closing Date through the invoice's printed coverage end date) shown on the backup invoice corresponding to the largest disallowed prepaid credit (`largest_disallowed_invoice_actual_post_closing_days`).

6. **Consumables, Linen, Food & Beverage Inventories (`inventories_audit`):**
   - Apply the Purchase Agreement's §1.1 `Operating Equipment` definition (including reserve-storage par turn requirements) versus §6.1(i) unopened `Consumables` / `Inventory` proration rules across the closing-eve inventory count sheets (`Linen Storage Inventory.xlsx`, `Food Inventory.xlsx`, and `Beverage Inventory.xls`), valuing unopened storeroom beverage stock rather than open bar stock, using the consolidated closing-eve food count rather than unlinked template tabs, and correcting any formula or row-extension discrepancies in the supporting sheets (reporting the absolute dollar discrepancies found on the supporting linen, food, and storeroom beverage schedules as `linen_schedule_extension_discrepancy`, `food_schedule_extension_discrepancy`, and `beverage_storeroom_formula_omission_amount`).

7. **Final True-Up Settlement & Discrepancy Flags (`final_trueup_settlement` & `audit_discrepancy_flags`):**
   - Compute `audited_due_purchaser_total`, `audited_due_seller_total`, `audited_net_proration_credit_due_purchaser` (`audited_due_purchaser_total - audited_due_seller_total`), and `incremental_trueup_cash_due_from_seller_to_purchaser` (net additional cash payment owed by Seller to Purchaser after accounting for the preliminary proration credit already applied on the executed August 10, 2018 Closing Statement).
   - Report one concise, distinct entry in `audit_discrepancy_flags` per material audit adjustment category discovered (`<= 10`), citing the dollar impact and relative file path under `/workspace/deal/`. Round all dollar outputs to 2 decimal places (`0.01`). Do not modify any files under `/workspace/deal/`.

## Required Output Schema (`/workspace/output/proration_trueup_audit.json`)

Write valid JSON matching the exact structure and key names below (all `0`, `0.0`, and `null` values below are schema placeholders):

```json
{
  "preliminary_schedule_summary": {
    "preliminary_due_purchaser_total": 0.0,
    "preliminary_due_seller_total": 0.0
  },
  "personal_property_tax_audit": {
    "schedule_entered_amount": 0.0,
    "supporting_tab_sum_amount": 0.0,
    "already_credited_on_closing_statement_amount": 0.0,
    "audited_remaining_pp_tax_due_purchaser": 0.0,
    "net_adjustment_to_purchaser_credit": 0.0
  },
  "utilities_accrual_audit": {
    "electric_billing_cycle_days": 0,
    "electric_seller_accrual_days": 0,
    "audited_electric_credit_to_purchaser": 0.0,
    "water_sewer_billing_cycle_days": 0,
    "water_sewer_seller_accrual_days": 0,
    "audited_water_sewer_credit_to_purchaser": 0.0,
    "gas_billing_cycle_days": 0,
    "gas_seller_accrual_days": 0,
    "audited_gas_credit_to_purchaser": 0.0,
    "audited_total_utilities_credit_to_purchaser": 0.0,
    "net_adjustment_to_purchaser_credit": 0.0
  },
  "accrued_expenses_audit": {
    "preliminary_accrued_expenses_due_purchaser": 0.0,
    "misprorated_row_count": 0,
    "misprorated_rows_preliminary_sum": 0.0,
    "misprorated_rows_audited_sum": 0.0,
    "audited_total_accrued_expenses_due_purchaser": 0.0,
    "net_adjustment_to_purchaser_credit": 0.0
  },
  "prepaids_audit": {
    "preliminary_prepaids_credit_to_seller": 0.0,
    "disallowed_prepaid_row_count": 0,
    "disallowed_prepaid_smallest_schedule_amount": 0.0,
    "disallowed_prepaid_largest_schedule_amount": 0.0,
    "largest_disallowed_invoice_actual_post_closing_days": 0,
    "audited_total_prepaids_credit_to_seller": 0.0,
    "net_adjustment_to_seller_credit": 0.0
  },
  "inventories_audit": {
    "preliminary_inventories_credit_to_seller": 0.0,
    "audited_linen_credit_to_seller": 0.0,
    "linen_schedule_extension_discrepancy": 0.0,
    "audited_gift_shop_credit_to_seller": 0.0,
    "audited_food_credit_to_seller": 0.0,
    "food_schedule_extension_discrepancy": 0.0,
    "beverage_storeroom_formula_omission_amount": 0.0,
    "audited_beverage_storeroom_credit_to_seller": 0.0,
    "audited_total_inventories_credit_to_seller": 0.0,
    "net_adjustment_to_seller_credit": 0.0
  },
  "final_trueup_settlement": {
    "audited_due_purchaser_total": 0.0,
    "audited_due_seller_total": 0.0,
    "audited_net_proration_credit_due_purchaser": 0.0,
    "incremental_trueup_cash_due_from_seller_to_purchaser": 0.0
  },
  "audit_discrepancy_flags": [
    {
      "flag_id": null,
      "category": null,
      "dollar_impact": 0.0,
      "source_file": null,
      "explanation": null
    }
  ]
}
```
