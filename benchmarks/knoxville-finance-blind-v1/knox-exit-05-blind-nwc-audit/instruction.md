# Pre-Distribution Controller Audit — Cumberland House Knoxville

**From:** Managing Director, Fund II Asset Management (`Peachtree Group`)  
**To:** Fund II Controller  
**Date:** October 23, 2025  
**Re:** Sign-Off on Final Sales Analysis & Fund II Cash Distributions — Cumberland House Knoxville (`1109 White Avenue, Knoxville, TN`)

Following the sale of Cumberland House Knoxville, our deal team circulated `/workspace/dataroom/Asset Sale/09. Sales Analysis/Cumberland House - Final Sales Analysis.xlsx` to size final Fund II cash distributions.

Before I authorize wires to our LPs, please perform an independent pre-distribution controller audit of that workbook against the executed closing records, purchase agreement, and property operating/billing records in `/workspace/dataroom/`. Do not alter any files inside `/workspace/dataroom/`.

## Deliverables

1. **`/workspace/output/Cumberland_House_Restated_Sales_Analysis.xlsx`**  
   - Copy `Cumberland House - Final Sales Analysis.xlsx` and record any required controller restatement adjustments in the open `(SPARE)` rows below `Net Working Capital Estimate` on `SALES ANALYSIS` (with clear row labels and live Excel formulas linked to `'PS BS'` wherever book balances drive an adjustment) so that `Available Proceeds`, `Net Available Proceeds`, the final exit cash-flow row, and the realized deal `IRR` and `Equity Multiple` reflect true economic distributable proceeds.
   - Preserve `'PS BS'`, all existing Closing Statement lines, the `Net Working Capital Estimate` formula row, the `General Holdback` line, and all historical pre-exit cash-flow rows untouched.
   - *Standing Fund II Accounting Policy:* Accrue any unrecorded pre-cutoff operating obligations omitted from `'PS BS'` (using exact daily pro-rata rates from the latest billing cycle where statements straddle the contractual cutoff); leave vendor trade payables already captured inside A/P Trade untouched.
   - Recalculate and write cached formula values via `xl recalc /workspace/output/Cumberland_House_Restated_Sales_Analysis.xlsx --write` (see `/workspace/tools/README.md`).

2. **`/workspace/output/controller_signoff.json`**  
   Write valid UTF-8 JSON matching this exact structure (dollar amounts rounded to 2 decimal places; `restated_gross_deal_xirr_decimal` as a decimal fraction e.g. `0.120000` for `12.0000%`, rounded to 6 decimal places):

```json
{
  "actual_closing_date": "YYYY-MM-DD",
  "restated_available_proceeds_usd": 0.0,
  "restated_net_available_proceeds_after_holdback_usd": 0.0,
  "restated_gross_deal_xirr_decimal": 0.0,
  "restated_gross_deal_equity_multiple_x": 0.0,
  "distribution_decision": "HOLD_AND_RESTATE | RELEASE_AS_REPORTED"
}
```

3. **`/workspace/output/controller_memo.md`**  
   Write a concise controller memo documenting every material discrepancy, contract/proration exception, or trial-balance issue you identified, with exact dollar impacts and source citations.
