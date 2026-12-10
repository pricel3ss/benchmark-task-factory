# Pre-IC Underwriting Model Roll & Audit — Four Points Knoxville (Tapestry Conversion)

**From:** Managing Director, Acquisitions (`Peachtree Group`)  
**To:** Acquisitions Vice President / Underwriting Lead  
**Date:** August 6, 2018  
**Re:** Final Pre-IC Underwriting Roll & Sign-Off — PHVIF II Knoxville, LLC (`1109 White Avenue, Knoxville, TN`, 129 keys)

Ahead of Investment Committee sign-off on our acquisition and Hilton Tapestry conversion of Four Points Knoxville, please roll our June 25 baseline 33-worksheet underwriting workbook (`/workspace/dataroom/Model/working_model.xlsm`) fully up to date as of **August 6, 2018** for the active **`Fund`** scenario using the latest authoritative financial, STR market, defeasance, and executed senior debt documents in `/workspace/dataroom/`. Do not modify any files inside `/workspace/dataroom/`.

## Scope & Modeling Guidelines

1. **Historical Financials (`CF Analysis - Input`):** Reconcile the `YE 2017` historical column and roll the trailing-twelve column forward to Seller's latest restated annual and actual trailing-twelve P&L statements, preserving the workbook's standardized `4%` Property Management Fee and `4%` Replacement Reserve formulas and its combined Real Estate + Personal Property Tax convention.
2. **Market Benchmarking (`Market Performance - Input`):** Roll the T-12 as-of end date and historical 3-year Running 12-Month STR competitive-set benchmark block forward to the latest monthly Knoxville STAR report.
3. **Capital Budget & Defeasance (`Renovation & AP` & `Assumptions`):** Keep our itemized PIP/FF&E renovation lines and `Assumptions` non-debt closing costs (`Franchise Fees`, `Working Capital`, `Taxes and Prorations`, `Acquisition`, `Closing`, and `Placement` fees) unchanged; update only `Deferred Maintenance` to the lender-approved deferred maintenance budget in our executed senior loan commitment and `Defeasance` to our engaged defeasance consultant's formal fee estimate letter.
4. **Senior Debt & Model Integrity (`Scenarios` & Downstream Tabs):** Update the active `Fund` scenario's senior loan terms to match the executed senior loan commitment (retaining `70.0%` LTC sizing on the workbook's Total Purchase Price), and audit all downstream debt-service, amortization, cash-flow, and return tabs so every formula flows dynamically through iterative recalculation.

## Deliverables

1. **`/workspace/output/working_model.xlsm`**  
   Copy `/workspace/dataroom/Model/working_model.xlsm` and mutate OOXML directly via `xl` (`/opt/xl`, see `/workspace/tools/README.md`) — never save `.xlsm` through LibreOffice export. Recalculate and write cached values with `xl recalc /workspace/output/working_model.xlsm --write --iterate`.

2. **`/workspace/output/ic_underwriting_signoff.json`**  
   Write valid UTF-8 JSON matching this exact structure (USD rounded to 2 decimal places; `leveraged_irr_decimal` as a decimal fraction e.g. `0.250000` for `25.0000%`, rounded to 6 decimal places; `equity_multiple_x` rounded to 6 decimal places):

```json
{
  "t12_as_of_date": "YYYY-MM-DD",
  "t12_total_revenues_usd": 0.0,
  "t12_audited_gop_usd": 0.0,
  "t12_audited_noi_usd": 0.0,
  "total_project_basis_usd": 0.0,
  "sized_senior_loan_usd": 0.0,
  "leveraged_irr_decimal": 0.0,
  "equity_multiple_x": 0.0
}
```

3. **`/workspace/output/ic_underwriting_memo.md`**  
   Write a concise IC underwriting memo documenting every material historical restatement, accounting or model-link anomaly, capital-budget update, and senior-debt revision identified during your roll, with exact dollar impacts and source citations.
