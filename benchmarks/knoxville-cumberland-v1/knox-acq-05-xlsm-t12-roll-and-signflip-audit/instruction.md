# Pre-IC Underwriting `.xlsm` Roll, T-12 Financial Reconciliation & Debt-Sizing Audit — Four Points Knoxville (Tapestry Conversion)

**Date:** August 6, 2018  
**Sponsor / Purchaser:** PHVIF II Knoxville, LLC  
**Property:** Four Points by Sheraton Knoxville Cumberland House Hotel, 1109 White Avenue, Knoxville, TN (129 keys, planned conversion to Tapestry Collection by Hilton)

Review the internal underwriting assignment memo at `/workspace/deal/Underwriting_Transmittal_2018_08_06.txt` and the supporting financial, market, third-party, PSA, defeasance, and senior lender documents staged under `/workspace/deal/`.

Copy the baseline 33-worksheet underwriting model `/workspace/deal/model/working_model.xlsm` to `/workspace/output/working_model.xlsm` (do **not** modify any files under `/workspace/deal/`), roll the live `.xlsm` model forward as of August 6, 2018 while preserving its formula architecture (see `/workspace/tools/README.md` for `xl` / `/opt/xl` usage), and write your companion audit summary to `/workspace/output/t12_model_audit.json`.

## Scope of Underwriting Model Roll & Audit

1. **Historical Financial Statements Roll (`CF Analysis - Input` & `historical_pnl_reconciliation`):**
   - Reconcile the `YE 2017` historical column on `CF Analysis - Input` against Seller's restated `12/31/2017` Full Service Profit and Loss Statement in `Due Diligence/Financials/` (updating any restated revenue or fixed operating-expense lines relative to the earlier preliminary `12/31/2017` P&L while preserving the workbook's standardized `4%` Property Management Fee and `4%` Replacement Reserve formulas and its combined `Real Estate + Personal Property Tax` convention on `Property Tax Bill`). Report the restated `YE 2017` Total Revenues, GOP, and dollar restatement deltas (`restated - preliminary`) in `historical_pnl_reconciliation`.
   - Roll the trailing-twelve historical column on `CF Analysis - Input` forward to `'June 2018 T-12'` using Seller's actual `6/30/2018` Full Service Trailing Twelve statement in `Due Diligence/Financials/` — updating room nights sold, departmental revenues, departmental and undistributed operating expenses (carefully translating Seller's non-USALI P&L summary and departmental schedules into USALI revenues and expenses), fixed operating expenses (preserving the `4%` Property Management Fee and `4%` Replacement Reserve formulas), and `Property Tax Bill` (combining Real Estate and Personal Property Taxes consistent with prior historical columns).
   - Audit the scratch June 2018 T-12 Gross Operating Profit figure quoted in `/workspace/deal/Underwriting_Transmittal_2018_08_06.txt` and report `june2018_t12_transmittal_draft_gop_variance_usd` defined as `june2018_t12_audited_gop_usd` minus the transmittal's scratch GOP figure.

2. **STR Competitive-Set Market Benchmarking Roll (`Market Performance - Input` & `str_june2018_t12_benchmark`):**
   - Roll the T-12 as-of end date (`2018-06-30`) and the three-year (`2016`, `2017`, `2018`) Running 12-Month Competitive Set benchmarking input block (`Occupancy`, `ADR`, and `RevPAR` levels, indices, ranks, and percent changes) on `Market Performance - Input` forward using the June 2018 Knoxville STAR report in `Due Diligence/STR/`.

3. **Renovation & Defeasance Budget Update (`Renovation & AP` & `capitalization_and_return_outputs`):**
   - Update the `Deferred Maintenance` line on `Renovation & AP` to match the approved Deferred Maintenance budget in the executed July 18, 2018 senior loan commitment letter (`Lender/`), and update the `Defeasance` line on `Renovation & AP` to match the total estimated defeasance penalty (defeasance premium plus estimated third-party fees) in the June 19, 2018 Defeasance Fee Estimate Letter (`Lender/CMBS Defeasance/`). Leave all other `Renovation & AP` line items and formulas intact.

4. **Executed Senior Debt Terms & Dynamic Amortization Audit (`Scenarios`, `Amort` & `capitalization_and_return_outputs`):**
   - Update the active `Fund` scenario's senior loan interest rate, amortization years, and loan origination fee percentage on `Scenarios` to match the executed July 18, 2018 senior loan commitment letter, keeping the active scenario's `70.0%` Loan-to-Cost sizing ratio on the workbook's Total Purchase Price (`70.0%` binds beneath the commitment letter's `$19,440,000` dollar cap and `65%` As-Stabilized appraised value cap).
   - Audit the senior loan amortization tab (`Amort`) to ensure the Facility A amortization term dynamically links to the active scenario's amortization period rather than any legacy CMBS table reference, then run iterative recalculation (`xl recalc /workspace/output/working_model.xlsm --write --iterate`) so all circular closing-fee, debt-sizing, cash-flow, and IRR tabs converge cleanly.

5. **Discrepancy Flags (`audit_discrepancy_flags`):**
   - Report one concise, distinct entry in `audit_discrepancy_flags` per material accounting error, historical restatement, formula-link defect, or stale budget placeholder uncovered during your roll (`<= 8` entries total), citing the absolute numeric impact (`numeric_impact`) and relative file path under `/workspace/deal/` (or `"model/working_model.xlsm"` for baseline workbook defects).

## Formatting & Unit Conventions

- Do **not** save `/workspace/output/working_model.xlsm` directly through LibreOffice GUI/writer export; mutate cells via `xl` (`/opt/xl`) so all 33 worksheets, macros, shared formulas, and defined names remain intact and formula-driven.
- In `/workspace/output/t12_model_audit.json`:
  - All `*_usd` fields are plain numbers in USD rounded to `2` decimal places (`0.01`).
  - All `*_ratio` fields (occupancies, cap rates, LTVs, IRRs) are decimals on the `[0, 1]` scale rounded to `6` decimal places (e.g., `8.15%` is `0.081500`, **not** `8.15`).
  - All `*_index` fields (`MPI`, `ARI`, `RGI`) are on the standard STR `100.0` parity scale rounded to `2` decimal places (e.g., `104.25`).
  - `equity_multiple_x` is a plain numeric multiple rounded to `6` decimal places (e.g., `2.500000`).

## Required JSON Schema (`/workspace/output/t12_model_audit.json`)

Write valid JSON matching the exact structure and key names below (all `0`, `0.0`, and `null` values below are schema placeholders):

```json
{
  "historical_pnl_reconciliation": {
    "ye2017_restated_total_revenues_usd": 0.0,
    "ye2017_restated_gop_usd": 0.0,
    "ye2017_revenue_restatement_delta_usd": 0.0,
    "ye2017_fixed_other_restatement_delta_usd": 0.0,
    "june2018_t12_room_nights_sold": 0,
    "june2018_t12_rooms_revenue_usd": 0.0,
    "june2018_t12_fb_revenue_usd": 0.0,
    "june2018_t12_other_operated_revenue_usd": 0.0,
    "june2018_t12_misc_revenue_usd": 0.0,
    "june2018_t12_total_revenues_usd": 0.0,
    "june2018_t12_total_operating_expenses_pre_gop_usd": 0.0,
    "june2018_t12_audited_gop_usd": 0.0,
    "june2018_t12_transmittal_draft_gop_variance_usd": 0.0,
    "june2018_t12_total_fixed_expenses_usd": 0.0,
    "june2018_t12_property_tax_bill_usd": 0.0,
    "june2018_t12_audited_noi_usd": 0.0,
    "purchase_price_t12_cap_rate_ratio": 0.0
  },
  "str_june2018_t12_benchmark": {
    "subject_t12_occupancy_ratio": 0.0,
    "compset_t12_occupancy_ratio": 0.0,
    "t12_mpi_index": 0.0,
    "subject_t12_adr_usd": 0.0,
    "compset_t12_adr_usd": 0.0,
    "t12_ari_index": 0.0,
    "subject_t12_revpar_usd": 0.0,
    "compset_t12_revpar_usd": 0.0,
    "t12_rgi_index": 0.0
  },
  "capitalization_and_return_outputs": {
    "updated_defeasance_penalty_estimate_usd": 0.0,
    "updated_total_renovation_expense_usd": 0.0,
    "updated_total_purchase_price_basis_usd": 0.0,
    "sized_senior_loan_facility_usd": 0.0,
    "required_developer_equity_usd": 0.0,
    "loan_origination_fee_usd": 0.0,
    "year1_forecast_total_revenue_usd": 0.0,
    "year1_forecast_noi_usd": 0.0,
    "exit_loan_balance_usd": 0.0,
    "exit_ltv_ratio": 0.0,
    "unleveraged_irr_ratio": 0.0,
    "leveraged_irr_ratio": 0.0,
    "equity_multiple_x": 0.0
  },
  "audit_discrepancy_flags": [
    {
      "flag_id": null,
      "category": null,
      "numeric_impact": 0.0,
      "source_file": null,
      "explanation": null
    }
  ]
}
```
