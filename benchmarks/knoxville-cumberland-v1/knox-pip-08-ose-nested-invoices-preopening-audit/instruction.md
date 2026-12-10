# Pre-Opening OS&E Invoice Eligibility, Payment-Channel Routing & Draw #14 Reconciliation Audit

**Review Date:** February 10, 2021  
**Role:** Hotel Pre-Opening Controller & Construction Loan Draw Auditor, Peachtree Hotel Group  
**Property:** The Cumberland House, Tapestry Collection by Hilton (`PHVIF II Knoxville, LLC` — 1109 White Avenue, Knoxville, TN 37916)

## Situation

The hotel pre-opening team and construction draw accounting team have compiled multi-vendor Operating Supplies & Equipment (`OS&E`) and pre-opening expense trackers, vendor order acknowledgements, an earlier OS&E submittal workbook, a draft Draw #14 schedule, historical construction draw schedules through Draw #14, and a nested Draw #14 invoice archive inside `/workspace/dataroom/`.

Before finalizing Draw #14 OS&E funding, closing out open vendor payables, and clearing card/hotel-operations reimbursement requests, perform a four-part forensic audit across `/workspace/dataroom/`.

## Scope of Audit

1. **Pre-Opening Tracker Eligibility, Case-Sensitivity & Non-OS&E Reclassification Audit:**
   - Locate the latest revised pre-opening invoice tracker in `/workspace/dataroom/`. Report its total invoice row count and gross dollar total.
   - Partition all rows by normalized project classification into three mutually exclusive buckets:
     1. Rows coded to OS&E (count and gross USD).
     2. Non-capitalized hotel operating expenses coded with uppercase versus mixed-case operating project codes (report uppercase count and USD, mixed-case count and USD, and combined non-capex operating USD).
     3. Capital renovation rows belonging to other PIP construction budget categories outside OS&E (count and combined USD). Consolidate any naming variants for miscellaneous construction into a single combined total (`misc_construction_consolidated_total_usd`).
   - Identify any rows explicitly marked as unapproved in the approval column (count and USD) and any rows noted as taken from a vendor statement without an underlying invoice (USD).

2. **Multi-Channel Payment Routing & Prior-Draw Reconciliation:**
   - Reconcile all payment-status channels in the pre-opening tracker against prior OS&E submittals, vendor order acknowledgements, and prior construction draws (`Draws #9–#13`):
     - Gross total marked as still needing payment (`needs_to_be_paid_gross_total_usd`).
     - Partner corporate card (AMEX) charges in the pre-opening tracker versus the cumulative partner-card OS&E prepayment previously funded in Draw #10 (cross-checked against the vendor's paired order acknowledgements), and the uninvoiced residual (`prepayment minus tracker total`).
     - Earlier autumn OS&E submittal total reconciled to Draw #11 OS&E funding and the corresponding tracker rows (`Already Paid` plus `Paid Via Check`).
     - Individual corporate Visa (`DP Visa`) gross charges, offsetting vendor credit memo (signed negative USD), and net reimbursement.
     - Unreimbursed named-cardholder corporate bank Visa (`CNB Visa-TeDra`) gross total and its OS&E-eligible subset.
     - General hotel-operations check payments listed in the tracker (`hotel_check_tracker_total_usd`) and the portion thereof already funded in a prior construction draw under a different construction line item (`hotel_check_already_funded_prior_draw_usd`).
     - Combined total of rows already routed to prior/scheduled monthly construction draws (`In Dec. Draw` plus `In Jan. Draw`).

3. **Draw #14 Draft-to-Final Bridge, Itemized Breakdown Exceptions & Nested Archive Verification:**
   - Compare the earlier January draft draw schedule against the submitted Draw #14 itemized OS&E breakdown tab: report the draft Draw #14 OS&E total, the net reduction from draft to submitted OS&E breakdown, the submitted OS&E breakdown row count and gross total, and its `Need to pay vendor` and `Reimb Ops` subtotals.
   - Reconcile the tracker's `Needs to be paid` OS&E rows against the submitted Draw #14 itemized OS&E breakdown to isolate the four exact line-item bridge adjustments (each reported as a positive magnitude in USD):
     - A vendor invoice left marked `Needs to be paid` in the tracker that was already funded in a prior draw (`prior_draw_funded_vendor_left_open_usd`).
     - A vendor invoice present in the draft schedule that was omitted from the submitted Draw #14 breakdown and remains unfunded through Draw #14 (`omitted_unfunded_vendor_invoice_usd`).
     - A single vendor invoice whose booked amount in the submitted Draw #14 breakdown exceeds the amount recorded in the pre-opening tracker (`tracker_vs_draw14_invoice_amount_delta_usd`).
     - A vendor invoice coded `Needs to be paid` in the tracker that was shifted into the `Reimb Ops` reimbursement bucket on the Draw #14 breakdown (`reclassified_to_reimb_ops_invoice_usd`).
   - Identify the tracker row carrying an inline revision note in the rightmost notes column: report its booked gross amount, its revised amount per the note, the resulting overstatement carried into the submitted Draw #14 breakdown (`inline_revised_invoice_overstatement_usd`), the secondary row repeating that same invoice number under a different payment channel (`duplicate_invoice_number_secondary_row_usd`), and the corrected Draw #14 OS&E breakdown total net of that unapplied revision (`draw14_ose_breakdown_corrected_net_of_revision_usd`).
   - Open the nested Draw #14 invoice archive (`.zip`) and verify the standalone OS&E vendor invoice PDFs billed directly on the Draw #14 detail schedule (count and combined USD) as well as the non-OS&E tracker invoices reclassified and billed under other construction categories in Draw #14 (combined USD).
   - Report the total submitted Draw #14 OS&E line (itemized breakdown plus standalone Draw #14 OS&E invoices), cumulative OS&E funded through Draw #14, the adjusted OS&E line-item budget, and the remaining OS&E budget immediately after Draw #14.

4. **Material Audit Exceptions (`audit_flags`):**
   - Evaluate every condition in the 10-code catalog below against `/workspace/dataroom/`. Include ONLY conditions verified as actual exceptions present in the records (do NOT include codes where the underlying records reconcile cleanly). Each entry must supply `code`, `dollar_impact_usd` (positive USD magnitude of the verified exception), and a brief `evidence` note.
   - **Catalog (alphabetical):**
     - `CASE_SENSITIVE_OPS_FILTER_OMISSION`: Mixed-case non-capex operating rows omitted by a case-sensitive uppercase `OPS` filter (`dollar_impact_usd` = sum of missed mixed-case operating rows).
     - `DRAFT_DRAW14_PARTNER_CARD_DOUBLE_COUNT`: Draft Draw #14 schedule re-submitting partner-card OS&E invoices already funded via prepayment in a prior draw (`dollar_impact_usd` = duplicated partner-card total in draft).
     - `DRAW11_SUBMITTAL_CHECK_DISCREPANCY`: Unreconciled dollar variance between the autumn OS&E submittal schedule and Draw #11 OS&E funding (`dollar_impact_usd` = absolute variance).
     - `DRAW12_TABLEWARE_INVOICE_OVERBILLING`: Overbilling between executed tableware vendor invoice PDFs and the amounts funded in Draw #12 (`dollar_impact_usd` = absolute overbilling variance).
     - `DRAW9_AMENITY_EQUIPMENT_INVOICE_MISMATCH`: Dollar variance between the amenity equipment vendor invoice PDF and the amount funded in Draw #9 (`dollar_impact_usd` = absolute variance).
     - `DUPLICATE_INVOICE_NUMBER_ACROSS_CHANNELS`: Identical vendor invoice number appearing on two distinct tracker rows under different payment channels (`dollar_impact_usd` = amount of the secondary row).
     - `HOTEL_CHECK_ALREADY_FUNDED_PRIOR_DRAW`: Tracker row marked as paid via hotel check that was already funded in a prior construction draw (`dollar_impact_usd` = previously funded amount).
     - `INLINE_REVISION_NOTE_UNAPPLIED_IN_DRAW14`: Tracker invoice carrying a lower revised invoice amount in its notes column that was still booked at the unrevised amount in Draw #14 (`dollar_impact_usd` = unapplied overstatement).
     - `PRIOR_DRAW_PAID_VENDOR_LEFT_OPEN_IN_TRACKER`: Vendor invoice still marked as needing payment in the pre-opening tracker despite already being funded in an earlier draw (`dollar_impact_usd` = already-funded invoice amount).
     - `STANDALONE_DRAW14_ZIP_INVOICE_MISMATCH`: Dollar variance between standalone OS&E vendor invoice PDFs inside the Draw #14 archive and the amounts posted on Draw #14 Detail (`dollar_impact_usd` = absolute variance).

## Deliverable Format

Write `/workspace/output/ose_preopening_reconciliation.json` (valid JSON, under 200 KB). Report all monetary values as plain USD numbers rounded to 2 decimal places (`float`) and counts as integers (`int`). Use the exact schema below:

```json
{
  "preopening_tracker_eligibility_and_reclassification": {
    "tracker_total_row_count": 0,
    "tracker_gross_total_usd": 0.0,
    "ose_coded_row_count": 0,
    "ose_coded_gross_total_usd": 0.0,
    "non_capex_ops_uppercase_row_count": 0,
    "non_capex_ops_uppercase_total_usd": 0.0,
    "non_capex_ops_mixedcase_row_count": 0,
    "non_capex_ops_mixedcase_total_usd": 0.0,
    "non_capex_ops_combined_total_usd": 0.0,
    "other_pip_categories_row_count": 0,
    "other_pip_categories_total_usd": 0.0,
    "misc_construction_consolidated_total_usd": 0.0,
    "unapproved_row_count": 0,
    "unapproved_total_usd": 0.0,
    "statement_only_no_invoice_total_usd": 0.0
  },
  "payment_channel_and_prior_draw_reconciliation": {
    "needs_to_be_paid_gross_total_usd": 0.0,
    "partner_amex_tracker_total_usd": 0.0,
    "draw10_partner_amex_prepayment_total_usd": 0.0,
    "partner_amex_prepayment_vs_tracker_residual_usd": 0.0,
    "prior_submittal_and_draw11_total_usd": 0.0,
    "dp_visa_gross_charges_usd": 0.0,
    "dp_visa_credit_refund_usd": 0.0,
    "dp_visa_net_reimbursement_usd": 0.0,
    "cnb_visa_tedra_total_usd": 0.0,
    "cnb_visa_tedra_ose_eligible_usd": 0.0,
    "hotel_check_tracker_total_usd": 0.0,
    "hotel_check_already_funded_prior_draw_usd": 0.0,
    "prior_scheduled_draws_dec_and_jan_total_usd": 0.0
  },
  "draw14_draft_to_final_and_zip_reconciliation": {
    "draft_draw14_ose_total_usd": 0.0,
    "draft_vs_submitted_ose_breakdown_delta_usd": 0.0,
    "draw14_ose_breakdown_row_count": 0,
    "draw14_ose_breakdown_submitted_total_usd": 0.0,
    "draw14_ose_breakdown_need_to_pay_usd": 0.0,
    "draw14_ose_breakdown_reimb_ops_usd": 0.0,
    "prior_draw_funded_vendor_left_open_usd": 0.0,
    "omitted_unfunded_vendor_invoice_usd": 0.0,
    "tracker_vs_draw14_invoice_amount_delta_usd": 0.0,
    "reclassified_to_reimb_ops_invoice_usd": 0.0,
    "inline_revised_invoice_booked_usd": 0.0,
    "inline_revised_invoice_corrected_usd": 0.0,
    "inline_revised_invoice_overstatement_usd": 0.0,
    "duplicate_invoice_number_secondary_row_usd": 0.0,
    "draw14_ose_breakdown_corrected_net_of_revision_usd": 0.0,
    "draw14_standalone_ose_zip_invoices_count": 0,
    "draw14_standalone_ose_zip_invoices_total_usd": 0.0,
    "draw14_total_ose_submitted_usd": 0.0,
    "draw14_reclassified_non_ose_tracker_zip_invoices_total_usd": 0.0,
    "cumulative_ose_funded_through_draw14_usd": 0.0,
    "ose_adjusted_budget_usd": 0.0,
    "ose_remaining_budget_after_draw14_usd": 0.0
  },
  "audit_flags": [
    {
      "code": "",
      "dollar_impact_usd": 0.0,
      "evidence": ""
    }
  ]
}
```
