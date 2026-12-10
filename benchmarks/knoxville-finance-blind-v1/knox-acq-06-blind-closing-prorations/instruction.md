# Pre-Closing Proration & Settlement Audit — Four Points by Sheraton Knoxville

**From:** Managing Director, Acquisitions (`Peachtree Hotel Group`)  
**To:** VP of Acquisition Accounting  
**Date:** August 10, 2018  
**Re:** Closing-Day Proration Verification & Final Settlement Audit — Four Points Knoxville (`1109 White Avenue, Knoxville, TN`)

We are closing the $15.1M acquisition of the Four Points by Sheraton Knoxville today. Before we authorize First American Title to release funds and execute the final closing statement, please perform an independent closing-day audit of Seller's hotel proration workbook (`/workspace/dataroom/Closing/Prorations/Proration Schedule Template 08 10 18.xls`) and the proposed First American settlement statement (`/workspace/dataroom/Closing/Closing Statement/Archive/FP - Knoxville, TN - Closing Statement (2018 08 10)ProposedRevision.xlsx`) against the executed Purchase and Sale Agreement, physical inventory counts, night-audit and cutoff backup packets, utility bills, property tax bills, lender loan closing statement, and vendor invoices in `/workspace/dataroom/`. Do not modify any files inside `/workspace/dataroom/`.

## Deliverables

1. **`/workspace/output/knoxville_proration_schedule_repaired.xlsx`**  
   Convert `Proration Schedule Template 08 10 18.xls` to `.xlsx` (preserving all existing worksheets) and repair every formula, proration, day-count, transposition, or double-counting defect so that the `Prorations` summary and supporting schedules recalculate cleanly with live formulas and zero errors. Write recalculated cached values via `xl recalc /workspace/output/knoxville_proration_schedule_repaired.xlsx --write --iterate`.

2. **`/workspace/output/closing_audit_signoff.json`**  
   Write valid UTF-8 JSON with all USD figures rounded to 2 decimal places (positive `net_operating_proration_due_seller_usd` means Seller is owed net cash; negative means Purchaser is owed net cash):

```json
{
  "purchase_price_usd": 0.0,
  "net_state_bank_closing_loan_proceeds_usd": 0.0,
  "physical_inventories_total_usd": 0.0,
  "reconciled_accrued_monthly_expenses_due_purchaser_usd": 0.0,
  "reconciled_utilities_credit_due_purchaser_usd": 0.0,
  "reconciled_total_property_tax_prorations_due_purchaser_usd": 0.0,
  "reconciled_operating_proration_due_purchaser_usd": 0.0,
  "reconciled_operating_proration_due_seller_usd": 0.0,
  "net_operating_proration_due_seller_usd": 0.0,
  "reconciled_net_cash_to_seller_usd": 0.0
}
```

3. **`/workspace/output/closing_audit_memo.md`**  
   Write a concise closing-day audit memo summarizing every proration, formula, or closing-statement discrepancy identified between Seller's draft schedule, the backup documentation, and First American's proposed settlement statement, with exact dollar impacts and source citations.
