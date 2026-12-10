# Closing Settlement, CMBS Defeasance & Senior Loan Funding Audit — Four Points Knoxville

**Date:** August 10, 2018 (Morning of Closing)  
**Buyer:** PHVIF II Knoxville, LLC (assignee of PHG Acquisitions, LLC)  
**Seller:** White Avenue Hotel Partners, LLC  
**Property:** Four Points by Sheraton Knoxville Cumberland House Hotel, 1109 White Avenue, Knoxville, TN

First American Title Insurance Company just circulated its August 10, 2018 morning draft Settlement Statement (`9:46 AM` print timestamp) in `/workspace/deal/Closing/Closing Statement/Archive/` ahead of today's wire cutoff. The closing room in `/workspace/deal/` contains the executed Purchase and Sale Agreement, Amendments, and Assignment (`PSA/`), Seller's 2014 CMBS loan documents and defeasance files (`Due Diligence/Sellers Debt/`, `Lender/CMBS Defeasance/`), the final executed defeasance securities portfolio and cost statements (`Closing/`), the executed senior bridge loan closing statement and loan documents (`Lender/`), the closing-day operating proration workbook (`Closing/Prorations/`), executed closing agreements (`Closing/Closing Documents/`), and the closing invoice packet (`Closing/Invoices/`).

Before authorizing wires, perform a complete forensic audit of the August 10, 2018 morning draft Settlement Statement against the executed transaction, debt, defeasance, and invoice documents in `/workspace/deal/`, and write your structured audit report to `/workspace/output/closing_settlement_audit.json`.

## Audit Scope & Reconciliation Rules

1. **Morning Draft Baseline (`morning_draft_baseline`):**
   - Extract the baseline figures printed on First American Title's August 10, 2018 (`9:46 AM`) draft Settlement Statement: contractual Purchase Price, Earnest Money deposit in escrow, Buyer's staged equity wire (`Equity from Buyer`), the `Acquisition Advance` amount erroneously entered in the Buyer Charge column, the resulting overstated `Cash From Buyer` line, and Seller's unadjusted net cash proceeds (`Cash To Seller`).

2. **Syndicated Senior Loan Funding (`senior_loan_funding_reconciliation`):**
   - Reconcile the syndicated senior loan from the executed August 10, 2018 Loan Closing Statement, Loan Agreement, and Promissory Notes: total facility commitment, individual note principal amounts and pro-rata shares (`%`, rounded to 6 decimal places, e.g. `60.123456`) for State Bank and Trust Company (`SBT`) and Atlantic Capital Bank (`ACB`), undistributed PIP/renovation loan proceeds held back at closing, gross loan proceeds disbursed at closing, total origination fee, total lender closing deductions (`Items A–G` retained/disbursed at loan closing), and the net `Acquisition Advance` wired to First American Title (`Item H`).

3. **2014 CMBS Defeasance & August Interest Audit (`cmbs_defeasance_and_interest_audit`):**
   - From Seller's 2014 CMBS Promissory Note, Loan Agreement, and servicing/defeasance records, determine the original principal balance, note interest rate (`%`), scheduled monthly P&I payment, contractual monthly Payment Date (day of month as an integer), and exact unpaid principal balance immediately after the August 2018 monthly Payment Date (`Actual/360` amortization).
   - From the Final Executed Defeasance Portfolio workbook and AST Final Statement of Costs, determine the number of pledged securities (`CUSIP` count), securities principal cost, securities accrued interest, total securities cost, cash deposit, total portfolio cost (`securities + cash`), third-party defeasance transaction fees excluding the cash deposit (including local counsel / opinion disbursements shown on Seller's defeasance section of the draft statement, excluding Glankler Brown's separate legal invoice), Title's draft `Reimbursement of Defeasance Fees`, and the cash deposit dollar amount double-counted across Title's draft `Reimbursement of Defeasance Fees` and `Reimbursement of Defeasance Premium`.
   - Evaluate August 2018 CMBS interest under **both** frameworks:
     - **Title's morning-draft calendar pre-closing August Seller interest:** Report Seller's calendar pre-closing August day count and interest amount printed on Title's morning draft, and the adjusted closing-day `Reimbursement of Defeasance Premium` after offsetting that morning-draft pre-closing Seller interest against Title's morning draft Defeasance Premium (leaving `Reimbursement of Defeasance Fees` and the `Remaining 22 days of Aug Interest` line at their draft amounts subject to the post-closing true-up reserved in the Post-Closing Matters Agreement, and removing the duplicate Seller disbursement of pre-closing August interest `to TBD`).
     - **Contractual CMBS Loan Agreement Interest Period pre-closing Seller accrual:** Report Seller's actual unpaid pre-closing day count and `Actual/360` interest accrual under the 2014 CMBS Loan Agreement's contractual Interest Period definition on the August 2018 Payment Date principal balance for the September 2018 Payment Date covered by the defeasance portfolio.

4. **Line-Item Updates & Reconciled Closing Settlement (`line_item_adjustments` & `reconciled_closing_settlement`):**
   - Replace Title's `$1.00` / `$0.00` placeholders and omitted contractual charges using the executed transaction agreements, proration schedule, and closing invoices:
     - Rely on the closing-day agreed summary figure from the August 10, 2018 Proration Schedule workbook for `Hotel Operating Prorations` without re-auditing underlying hotel inventory sub-schedules (which are subject to post-closing true-up).
     - Allocate counsel invoices between Buyer and Seller in accordance with the executed PSA amendments and legal invoices on file; do not add separate Title disbursements for legal prebills already covered by Buyer's existing Working Capital reserve lines.
     - Include any contractual Seller indemnity escrow holdback required under the executed Purchase Agreement and Escrow Holdback Agreement, adjust the Wells Fargo cash loan-payoff line to reflect the defeasance structure, and remove the duplicate `TBD` pre-closing August Seller interest disbursement once offset against the Defeasance Premium.
   - Using the closing-day calendar Defeasance Premium offset basis described in Section 3 above, compute:
     - `buyer_total_charges_before_surplus_sweep`: total adjusted Buyer charges (including Title's six existing Working Capital reserve lines, before sweeping any excess staged Buyer equity).
     - `buyer_non_equity_credits_total`: sum of Earnest Money, adjusted Hotel Operating Prorations, Defeasance Deposit reimbursement credit, all four County/City Real Estate & Personal Property tax credits, and the reconciled SBT net `Acquisition Advance` wire.
     - `buyer_net_equity_required_at_closing`: `buyer_total_charges_before_surplus_sweep - buyer_non_equity_credits_total`.
     - `buyer_staged_equity_wire`: Buyer's staged `Equity from Buyer` credit line from the morning draft statement, and `buyer_equity_surplus_available_for_working_capital` (`buyer_staged_equity_wire - buyer_net_equity_required_at_closing`).
     - `seller_adjusted_total_credits`, `seller_adjusted_total_charges` (excluding final net `Cash To Seller`), and `seller_adjusted_net_cash_proceeds` (`seller_adjusted_total_credits - seller_adjusted_total_charges`).

5. **Invoice & Statement Discrepancy Flags (`invoice_and_statement_discrepancy_flags`):**
   - Flag material billing, statement, or accounting discrepancies discovered across `Closing/Invoices/` and the morning draft statement (such as wrong-property vendor/legal invoices, duplicate expense items billed across affiliate reimbursement invoices, double-counted defeasance items, and draft statement column-placement or contractual interest-period discrepancies), citing the disputed/erroneous dollar amount and relative file path under `/workspace/deal/`.
   - Do not pad the list with speculative or immaterial flags. Keep every numeric dollar amount rounded to 2 decimal places (`0.01`). Do not modify any files under `/workspace/deal/`.

## Required Output Schema (`/workspace/output/closing_settlement_audit.json`)

Write valid JSON matching the exact structure and key names below (all `0`, `0.0`, and `null` values below are schema placeholders):

```json
{
  "morning_draft_baseline": {
    "purchase_price": 0.0,
    "earnest_money_deposit": 0.0,
    "draft_buyer_staged_equity_wire": 0.0,
    "draft_acquisition_advance_misplaced_in_buyer_charge": 0.0,
    "draft_false_additional_cash_from_buyer": 0.0,
    "draft_seller_net_cash_proceeds": 0.0
  },
  "senior_loan_funding_reconciliation": {
    "total_loan_commitment": 0.0,
    "sbt_note_principal": 0.0,
    "acb_note_principal": 0.0,
    "sbt_pro_rata_share_pct": 0.0,
    "acb_pro_rata_share_pct": 0.0,
    "undistributed_pip_loan_proceeds": 0.0,
    "gross_closing_disbursement": 0.0,
    "origination_fee_total": 0.0,
    "total_lender_closing_deductions": 0.0,
    "net_acquisition_advance_wire_to_title": 0.0
  },
  "cmbs_defeasance_and_interest_audit": {
    "cmbs_original_principal": 0.0,
    "cmbs_note_rate_pct": 0.0,
    "cmbs_monthly_pi_payment": 0.0,
    "cmbs_payment_day_of_month": 0,
    "cmbs_august_2018_payment_date_principal_balance": 0.0,
    "defeasance_cusip_count": 0,
    "defeasance_securities_principal": 0.0,
    "defeasance_securities_accrued_interest": 0.0,
    "defeasance_securities_total_cost": 0.0,
    "defeasance_cash_deposit": 0.0,
    "defeasance_portfolio_total_cost": 0.0,
    "third_party_defeasance_fees_ex_cash_deposit": 0.0,
    "draft_defeasance_fees_reimbursement": 0.0,
    "cash_deposit_double_count_amount": 0.0,
    "draft_defeasance_premium_reimbursement": 0.0,
    "title_calendar_preclosing_seller_days": 0,
    "title_calendar_preclosing_seller_interest": 0.0,
    "closing_defeasance_premium_after_calendar_offset": 0.0,
    "note_interest_period_preclosing_seller_days": 0,
    "note_interest_period_preclosing_seller_accrual": 0.0
  },
  "line_item_adjustments": {
    "hotel_operating_prorations_credit_to_buyer": 0.0,
    "glankler_brown_buyer_defeasance_opinion_fee": 0.0,
    "glankler_brown_seller_legal_fee": 0.0,
    "baker_mckenzie_marriott_relicensing_fee_buyer": 0.0,
    "escrow_holdback_seller_charge": 0.0,
    "wells_fargo_cash_payoff_adjusted_amount": 0.0
  },
  "reconciled_closing_settlement": {
    "buyer_total_charges_before_surplus_sweep": 0.0,
    "buyer_non_equity_credits_total": 0.0,
    "buyer_net_equity_required_at_closing": 0.0,
    "buyer_staged_equity_wire": 0.0,
    "buyer_equity_surplus_available_for_working_capital": 0.0,
    "seller_adjusted_total_credits": 0.0,
    "seller_adjusted_total_charges": 0.0,
    "seller_adjusted_net_cash_proceeds": 0.0
  },
  "invoice_and_statement_discrepancy_flags": [
    {
      "flag_id": null,
      "vendor_or_party": null,
      "disputed_or_erroneous_amount": 0.0,
      "source_file": null,
      "explanation": null
    }
  ]
}
```
