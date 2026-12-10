# Post-Closing Net Working Capital Double-Count, Trial-Balance & Utility True-Up Audit — Cumberland House Knoxville

**As-of Date:** October 23, 2025  
**Role:** Fund II Controller (`Peachtree Group`)  
**Property:** Cumberland House Knoxville, Tapestry Collection by Hilton (`1109 White Avenue, Knoxville, TN 37916`)

## Audit Mandate

Following the sale of Cumberland House Knoxville, an investment analyst prepared `Cumberland House - Final Sales Analysis.xlsx` inside `/workspace/dataroom/` to size final Fund II cash distributions. On the `SALES ANALYSIS` tab, the `Net Working Capital Estimate` line aggregates book `'PS BS'` accounts tagged `"Asset"` minus accounts tagged `"Liability"` directly on top of the Closing Statement proceeds lines.

Before authorizing final cash distributions to Fund II partnerships and preparing the post-closing proration true-up, cross-audit `Cumberland House - Final Sales Analysis.xlsx` against the executed closing documents, purchase agreement, and operational/utility records in `/workspace/dataroom/` and deliver:

1. **`/workspace/output/Cumberland_House_Restated_Sales_Analysis.xlsx`** — a restated, live-formula copy of `Cumberland House - Final Sales Analysis.xlsx` recording three controller restatement adjustments in the first three `(SPARE)` rows immediately below `Net Working Capital Estimate` on the `SALES ANALYSIS` tab (putting descriptive row labels in the label column and formulas/values in the amount column) so that `Available Proceeds`, `Net Available Proceeds`, the final cash-flow schedule row, and the realized deal `IRR` and `Equity Multiple` recalculate dynamically.
2. **`/workspace/output/nwc_restatement_audit.json`** — a structured forensic controller audit report matching the exact schema below.

---

## Accounting & Restatement Conventions

1. **Preserve Existing Closing Statement Lines, `'PS BS'`, and `Net Working Capital Estimate`:** Do **not** alter any cell on tab `'PS BS'`, and do **not** alter the existing Closing Statement lines, the `Net Working Capital Estimate` formula row, the `General Holdback` line, or historical pre-exit cash-flow rows on `SALES ANALYSIS`. Enter all workbook adjustments strictly in the **first three `(SPARE)` rows immediately below `Net Working Capital Estimate`** on the `SALES ANALYSIS` tab (in exact order below) so the controller audit trail remains transparent and responsive to `'PS BS'` balance changes.
2. **First `(SPARE)` Row Below `Net Working Capital Estimate` — NWC Asset Double-Count Reversal (Negative Live Formula):**
   - Audit every `'PS BS'` account tagged `"Asset"` included in `Net Working Capital Estimate` against the executed Closing Statement, Schedule A prorations/conveyances, and the purchase agreement's working-capital, receivable-aging, and cut-off provisions.
   - Enter a **live negative Excel formula** in the amount column of the first `(SPARE)` row referencing the relevant `'PS BS'` Ending Balance cells to reverse book asset amounts (or the conveyed portion thereof where an asset account is only partially conveyed at Closing) that were **already conveyed to or settled with Buyer on the Closing Statement / Schedule A**, while leaving Seller-retained cash, deposits, cancelable policies, and retained receivables intact.
3. **Second `(SPARE)` Row Below `Net Working Capital Estimate` — NWC Liability Double-Deduction Add-Back (Positive Live Formula):**
   - Audit every `'PS BS'` account tagged `"Liability"` deducted inside `Net Working Capital Estimate` against the executed Closing Statement, Schedule A credits, and the purchase agreement.
   - Enter a **live positive Excel formula** in the amount column of the second `(SPARE)` row referencing the relevant `'PS BS'` Ending Balance cells to add back accrued or deferred liabilities that were **already settled or credited to Buyer on the Closing Statement / Schedule A**, while leaving unsettled pre-closing Seller trade, tax, payroll, insurance, and franchise obligations deducted.
4. **Third `(SPARE)` Row Below `Net Working Capital Estimate` — Unaccrued Municipal Utility Auto-Draft & Pre-Cutoff Stub Reserve (Negative Adjustment):**
   - Audit `'PS BS'` utility accruals, Schedule A utility proration lines, and the Knoxville Utilities Board (`KUB`) invoices. Deduct in the amount column of the third `(SPARE)` row (as a negative amount) the sum of:
     - the full scheduled post-closing KUB bank auto-draft covering pre-closing billed service, **plus**
     - the estimated unbilled Seller KUB stub liability through the contractual proration Cut-Off Time (`11:59 p.m.` on the night preceding Closing), computed separately for the **Electric** meter billing period and for the combined **Non-Electric** meter billing period by multiplying each group's billed charges by `Unbilled_Seller_Days / Elapsed_Billing_Days` (each group rounded to 2 decimal places), where `Elapsed_Billing_Days` is `(Billing_Period_End_Date - Billing_Period_Start_Date)` in calendar days and `Unbilled_Seller_Days` is the inclusive calendar-day count from the day after `Billing_Period_End_Date` through the Cut-Off Date.
5. **Trash Vendor Proration Audit (Reported in JSON Only — Do Not Adjust `SALES ANALYSIS`):**
   - Because vendor trade invoices dated prior to Closing may already reside inside `'PS BS'` Accounts Payable Trade, do **not** add a trash-vendor adjustment row on `SALES ANALYSIS`. Instead, audit the trash vendor invoices against Schedule A's monthly trash contract proration in `nwc_restatement_audit.json`, reporting total account balance due, prior unpaid balance, any non-proratable prior-period Seller charge included inside prorated current invoice charges, and any resulting dollar over-credit to Seller on Schedule A.
6. **Recalculate Workbook Cache & Rate Units:** After editing the first three `(SPARE)` rows below `Net Working Capital Estimate`, run `xl recalc /workspace/output/Cumberland_House_Restated_Sales_Analysis.xlsx --write` (see `/workspace/tools/README.md`). Express `restated_gross_deal_xirr_decimal` as a decimal fraction rounded to 6 decimal places (e.g., `0.120000` for `12.0000%`).

---

## Deliverable 2: JSON Schema (`/workspace/output/nwc_restatement_audit.json`)

Write valid UTF-8 JSON matching this exact structure (replace all `0`, `0.0`, `""`, and `[]` placeholders with your verified values; round dollar amounts to 2 decimal places, sort `*_amounts_sorted_asc_usd` arrays in ascending numeric order rounded to 2 decimal places, and round `restated_gross_deal_xirr_decimal` and `restated_gross_deal_equity_multiple_x` to 6 decimal places):

```json
{
  "closing_statement_metadata_and_typos": {
    "actual_settlement_date": "YYYY-MM-DD",
    "escrow_file_number": "",
    "page3_transfer_tax_re_price_label_typo_usd": 0.0,
    "closing_statement_net_wire_to_seller_usd": 0.0
  },
  "ps_bs_trial_balance_audit": {
    "total_assets_ending_usd": 0.0,
    "total_liabilities_and_equity_ending_usd": 0.0,
    "trial_balance_imbalance_l_and_e_minus_assets_usd": 0.0,
    "ps_bs_net_profit_line_usd": 0.0,
    "peachtree_recorded_net_profit_line_usd": 0.0
  },
  "nwc_double_count_bridge": {
    "reported_book_nwc_estimate_usd": 0.0,
    "double_counted_asset_account_count": 0,
    "double_counted_asset_amounts_sorted_asc_usd": [],
    "partially_conveyed_receivable_retained_portion_usd": 0.0,
    "total_double_counted_assets_usd": 0.0,
    "double_deducted_liability_account_count": 0,
    "double_deducted_liability_amounts_sorted_asc_usd": [],
    "total_double_deducted_liabilities_usd": 0.0,
    "net_pre_utility_nwc_overstatement_usd": 0.0,
    "retained_bank_and_reserve_cash_accounts_usd": 0.0
  },
  "post_closing_utility_and_psa_audit": {
    "kub_scheduled_autodraft_date": "YYYY-MM-DD",
    "kub_scheduled_autodraft_amount_usd": 0.0,
    "kub_electric_elapsed_billing_days": 0,
    "kub_electric_unbilled_seller_days": 0,
    "kub_electric_unbilled_stub_estimate_usd": 0.0,
    "kub_nonelectric_elapsed_billing_days": 0,
    "kub_nonelectric_unbilled_seller_days": 0,
    "kub_nonelectric_unbilled_stub_estimate_usd": 0.0,
    "total_unaccrued_kub_reserve_usd": 0.0,
    "trash_vendor_total_account_balance_due_usd": 0.0,
    "trash_vendor_prior_unpaid_balance_usd": 0.0,
    "trash_vendor_nonproratable_charge_in_current_bill_usd": 0.0,
    "schedule_a_trash_proration_seller_overcredit_usd": 0.0,
    "psa_seller_post_closing_liability_cap_usd": 0.0,
    "psa_liability_survival_days": 0,
    "schedule_a_proration_true_up_date": "YYYY-MM-DD"
  },
  "restated_proceeds_and_governance": {
    "restated_available_proceeds_usd": 0.0,
    "restated_net_available_proceeds_after_holdback_usd": 0.0,
    "restated_gross_deal_xirr_decimal": 0.0,
    "restated_gross_deal_equity_multiple_x": 0.0,
    "audit_exception_flags": [],
    "distribution_gate_decision": "HOLD_AND_RESTATE_BEFORE_DISTRIBUTION | RELEASE_AS_REPORTED_IN_FINAL_SALES_ANALYSIS"
  }
}
```

### Allowed `audit_exception_flags` Codes

Include **only** the flag codes from the closed alphabetized set below that are factually verified in the dataroom (order does not matter; omit inapplicable codes):

- `"FULL_CITY_LEDGER_CONVEYED_AT_CLOSING"` — 100% of book City Ledger accounts receivable (both current and aged balances) was conveyed to Buyer at Closing.
- `"GENERAL_HOLDBACK_EXCEEDS_CONTRACTUAL_CAP"` — The General Holdback deducted on `SALES ANALYSIS` exceeds Seller's aggregate post-closing survival Liability Cap in the purchase agreement.
- `"NOVEMBER_DELAYED_SETTLEMENT_DATE"` — Closing and escrow disbursement occurred in November 2025 rather than early October 2025.
- `"PARTIAL_CITY_LEDGER_RECEIVABLE_DOUBLE_COUNT"` — Book City Ledger accounts receivable included in `Net Working Capital Estimate` commingles conveyed receivables settled on Schedule A with retained receivables excluded from conveyance.
- `"SETTLED_CLOSING_LIABILITIES_DOUBLE_DEDUCTED"` — Accrued or deferred liabilities already settled on the Closing Statement / Schedule A are deducted a second time inside `Net Working Capital Estimate`.
- `"TRASH_PRORATION_INCLUDES_PRIOR_LATE_CHARGE"` — Schedule A's monthly trash contract proration credits Seller for Buyer's share of current invoice charges that include a non-proratable prior-period charge.
- `"TRIAL_BALANCE_NET_PROFIT_IMBALANCE"` — The exported trial balance on tab `'PS BS'` fails to balance between Total Assets and Total Equity & Liabilities due to a mismatch between its two net profit rows.
- `"UNACCRUED_UTILITY_DRAFT_AND_STUB_OBLIGATION"` — `'PS BS'` carries no ending utility accrual despite an unrecorded post-closing municipal utility auto-draft for pre-closing service and unbilled pre-cutoff meter usage deferred to the post-closing true-up.
