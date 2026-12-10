# Pre-Closing Investment Committee Counterfactual Capital-Structure & Brand-Strategy Matrix

**As-Of Cutoff:** August 6, 2018  
**Role:** Hospitality Private Equity Investment Committee Director  
**Subject Asset:** Four Points by Sheraton Knoxville Cumberland House (1109 White Avenue, Knoxville, TN)  
**Dataroom Location:** `/workspace/dataroom/`  
**Required Deliverable:** `/workspace/output/counterfactual_matrix.json`

## Context & Mandate

Ahead of the scheduled August 2018 acquisition closing on the Knoxville Cumberland House hotel, the Investment Committee requires a definitive `2 x 2` counterfactual underwriting matrix comparing the two financing structures evaluated during due diligence (**Assume Seller's 2014 CMBS Loan** vs. **Defease Seller's CMBS Loan + Originate Senior Construction/Bridge Loan**) crossed against the two brand strategies (**Retain Four Points by Sheraton** vs. **Convert to Tapestry Collection by Hilton**).

While the dataroom contains iterative April–June 2018 underwriting workbooks alongside executed contract amendments, senior lender commitment letters, third-party property tax forecasts, market occupancy/ADR letters, and the August 2018 dual-premise appraisal report, the preliminary workbooks have not yet been reconciled to the final third-party valuation, property-tax, and executed lender commitment terms.

Review the dataroom under `/workspace/dataroom/` and write `/workspace/output/counterfactual_matrix.json` adhering strictly to the underwriting directives and schema below.

## Institutional Underwriting Directives

1. **Contractual Purchase Price & Closing Basis:**
   - Evaluate all four counterfactual branches at the contract purchase price and amended August 2018 closing date established by the executed Purchase and Sale Agreement and its executed amendments (occurring after Seller's August 2018 monthly CMBS payment date).

2. **Appraisal Premise Values & Senior LTV Caps (`appraisal_and_ltv_caps`):**
   - Extract the four concluded Fee Simple market values from the third-party appraisal report: As-Is value, Prospective As-Complete & Stabilized value under the retain-flag premise, Prospective As-Complete value under the conversion premise, and Prospective As-Stabilized value under the conversion premise.
   - Compute the maximum senior loan permitted under the executed senior commitment letter's As-Stabilized LTV prong for both the retain-flag and conversion premises.

3. **Property-Tax Schedule Reconciliation (`poer_tax_reconciliation`):**
   - Reconcile all real-estate tax forecast files prepared by the third-party property-tax consultant across the five-year projection window (`2018–2022`) using the `Most Probable` assessment column, verifying internal CapEx and assessment premises rather than relying solely on filenames.
   - Report the cumulative five-year `Most Probable` tax total for the retain-flag schedule, the cumulative five-year `Most Probable` tax total for the conversion schedule, their five-year cumulative dollar difference (`conversion - retain_flag`), and the positive Year-3 (`2021`) property-tax dollar overstatement embedded in the latest June CBRE retain-flag workbook relative to the tax consultant's `2021` `Most Probable` retain-flag tax figure.

4. **Four-Branch Capitalization, Sizing & Year-3 Coverage (`branches`):**
   - **Operating Pro Forma & Tax Normalization:** For both retain-flag branches (`keep_fp_assume_cmbs`, `keep_fp_defease_sbt`), use the operating projection from the latest June 2018 CBRE-underwritten retain-flag workbook. For both conversion branches (`tapestry_assume_cmbs`, `tapestry_defease_sbt`), use the operating projection from the latest June 2018 CBRE-underwritten conversion workbook (matching the August 6, 2018 final market letter's Year-3 room-night and RevPAR projection). For every branch, report both:
     - `yr3_cbre_model_noi_usd`: Year-3 Net Operating Income as computed in that CBRE baseline workbook; and
     - `yr3_tax_normalized_noi_usd`: Year-3 EBITDA (before property taxes) from that CBRE baseline workbook minus the tax consultant's `2021` `Most Probable` property tax for that branch's brand strategy.
   - **Debt Sizing & Terms:**
     - **CMBS-Assumption Branches (`keep_fp_assume_cmbs`, `tapestry_assume_cmbs`):** Size senior debt strictly to Seller's post-August-2018-payment 2014 CMBS outstanding principal balance per the August 2018 defeasance/amortization schedules, enforcing the 2014 CMBS loan documents' prohibition on subordinate or supplemental debt (`binding_sizing_constraint = "locked_cmbs_opb"`). Compute `yr3_annual_debt_service_usd` as 12 monthly contractual P&I payments under the 2014 CMBS loan.
     - **Defease + Senior-Loan Branches (`keep_fp_defease_sbt`, `tapestry_defease_sbt`):** Size senior debt strictly to the three-prong sizing formula in the **executed** senior commitment letter (lesser of the facility dollar cap, maximum LTC percentage of total project cost, or maximum As-Stabilized LTV percentage of the appraised As-Stabilized value for that brand premise), recording which prong binds using the exact enum from `["as_stabilized_ltv_cap", "facility_dollar_cap", "locked_cmbs_opb", "ltc_percentage_cap"]`. Replace stale June workbook financing placeholders with the executed senior commitment's fixed interest rate, interest-only period, mortgage amortization schedule, and origination-fee percentage. Compute `yr3_annual_debt_service_usd` for Year 3 (`Months 25–36`) as 12 monthly level mortgage P&I payments over the commitment's amortization period at its fixed interest rate.
   - **Total Project Cost (`total_project_cost_usd`), Sponsor Equity (`sponsor_equity_usd`), Effective LTC (`effective_ltc_ratio_decimal`), and Year-3 DSCR (`yr3_dscr`):**
     - For `tapestry_defease_sbt`, use the Bank-Approved Project Cost Budget schedule attached to the executed senior commitment letter.
     - For `keep_fp_assume_cmbs`, take the non-loan-dependent uses from the latest June 2018 retain-flag CMBS-assumption workbook (contract purchase price, PIP renovation without defeasance or liquidated damages, franchise relicensing fee, working capital, taxes/prorations, acquisition fee, and legal/title closing costs) plus the workbook's loan-assumption-fee and debt-placement-fee percentages applied to `max_loan_usd`.
     - For `keep_fp_defease_sbt`, take the non-loan-dependent uses from the latest June 2018 CBRE-underwritten retain-flag defeasance workbook (contract purchase price, PIP + defeasance budget, franchise relicensing fee, working capital, taxes/prorations, acquisition fee, and legal/title closing costs) plus the executed senior commitment's origination-fee percentage and the workbook's debt-placement-fee percentage applied to `max_loan_usd`.
     - For `tapestry_assume_cmbs`, take the non-loan-dependent uses from the latest June 2018 CBRE-underwritten conversion workbook after zeroing out only the CMBS defeasance line item inside the renovation budget (recomputing the workbook's percentage renovation contingency on Construction + FF&E + remaining Professional Fees including franchise liquidated damages) plus the `1%`-level CMBS assumption-fee and workbook debt-placement-fee percentages applied to `max_loan_usd`.
     - For every branch, `sponsor_equity_usd = total_project_cost_usd - max_loan_usd`, `effective_ltc_ratio_decimal = max_loan_usd / total_project_cost_usd` (expressed as a `0.0–1.0` decimal rounded to 4 decimals), and `yr3_dscr = yr3_tax_normalized_noi_usd / yr3_annual_debt_service_usd` (rounded to 4 decimals).

5. **IC Strategic Election & Retain-Flag Naive-LTC Sizing Variance (`ic_decision`):**
   - **Explicit `selected_branch` Decision Rule:** Select the branch (`"keep_fp_assume_cmbs"`, `"keep_fp_defease_sbt"`, `"tapestry_assume_cmbs"`, or `"tapestry_defease_sbt"`) that (a) satisfies all applicable contractual financing covenants (including the 2014 CMBS loan documents' subordinate-debt prohibition on CMBS-assumption branches and the executed senior commitment's Month-36 amortizing DSCR covenant on senior-loan branches), and (b) achieves the highest Year-3 tax-normalized cash-on-equity yield (`yr3_tax_normalized_noi_usd / sponsor_equity_usd`; tie-breaker: highest `yr3_tax_normalized_noi_usd`, then lowest `sponsor_equity_usd`). Verify whether the selected branch clears the executed senior commitment's Month-36 amortizing DSCR covenant (`selected_branch_clears_amortizing_dscr_covenant`), and record the post-closing pre-franchise-agreement deferred-maintenance draw limit established in the executed senior commitment (`pre_franchise_agreement_dm_draw_cap_usd`).
   - Quantify `retain_flag_naive_ltc_loan_usd` as the senior commitment's maximum LTC percentage multiplied directly by `keep_fp_defease_sbt.total_project_cost_usd`, and `retain_flag_naive_ltc_minus_binding_loan_usd` as `retain_flag_naive_ltc_loan_usd - keep_fp_defease_sbt.max_loan_usd` (`0.00` if the LTC percentage prong binds).

6. **Forensic Audit & Risk Flags (`audit_flags`):**
   - Report **only** verified findings supported by the dataroom (maximum **5** flags; submitting more than 5 flags or including unsupported decoy codes invalidates flag credit). Use exact `flag_code` identifiers from the following alphabetized taxonomy:
     - `cmbs_assumption_equity_starvation_on_conversion` (`dollar_impact_usd` = positive incremental sponsor equity required under `tapestry_assume_cmbs` relative to `tapestry_defease_sbt`)
     - `cmbs_remic_lockout_bars_closing_defeasance` (`dollar_impact_usd` = positive contractual lockout breakage penalty payable because Seller's 2014 CMBS loan remains inside its REMIC post-securitization defeasance lockout at closing)
     - `conversion_senior_ltv_cap_binds_below_dollar_limit` (`dollar_impact_usd` = positive dollar shortfall by which the senior lender's As-Stabilized LTV limit on the conversion path falls below the commitment's maximum dollar facility cap)
     - `misnamed_tax_forecast_applies_conversion_schedule` (`dollar_impact_usd` = positive five-year cumulative `Most Probable` property-tax overstatement if the mislabeled tax forecast PDF is applied to the retain-flag path instead of the true retain-flag schedule)
     - `preliminary_workbook_vs_executed_commitment_fee_variance` (`dollar_impact_usd` = positive upfront loan-origination-fee dollar overstatement on the maximum senior loan amount under the late-June conversion workbook's origination-fee percentage relative to the executed senior commitment letter's origination fee)
     - `retain_flag_senior_ltv_cap_binds_below_ltc` (`dollar_impact_usd` = positive dollar amount by which naive LTC percentage sizing on `keep_fp_defease_sbt`'s recomputed project cost exceeds the senior lender's As-Stabilized LTV limit on the retain-flag path)
     - `senior_amortizing_dscr_covenant_breach_on_selected_branch` (`dollar_impact_usd` = positive Year-3 annual NOI shortfall below the senior commitment's minimum amortizing DSCR covenant on the selected strategic branch)
     - `subordinate_mezzanine_debt_permitted_under_cmbs` (`dollar_impact_usd` = positive subordinate mezzanine loan amount expressly permitted without servicer or rating-agency consent under the 2014 CMBS loan documents to finance conversion CapEx)

## Required JSON Output Schema (`/workspace/output/counterfactual_matrix.json`)

All monetary fields must be numeric USD rounded to 2 decimal places; `effective_ltc_ratio_decimal` (`0.0–1.0` scale) and `yr3_dscr` must be rounded to 4 decimal places.

```json
{
  "appraisal_and_ltv_caps": {
    "as_is_value_usd": 0.0,
    "retain_flag_as_stabilized_value_usd": 0.0,
    "conversion_as_complete_value_usd": 0.0,
    "conversion_as_stabilized_value_usd": 0.0,
    "retain_flag_senior_ltv_cap_usd": 0.0,
    "conversion_senior_ltv_cap_usd": 0.0
  },
  "poer_tax_reconciliation": {
    "retain_flag_five_year_tax_total_usd": 0.0,
    "conversion_five_year_tax_total_usd": 0.0,
    "five_year_conversion_tax_increase_usd": 0.0,
    "retain_flag_yr3_workbook_vs_consultant_tax_overstatement_usd": 0.0
  },
  "branches": {
    "keep_fp_assume_cmbs": {
      "total_project_cost_usd": 0.0,
      "binding_sizing_constraint": "",
      "max_loan_usd": 0.0,
      "sponsor_equity_usd": 0.0,
      "effective_ltc_ratio_decimal": 0.0,
      "yr3_cbre_model_noi_usd": 0.0,
      "yr3_tax_normalized_noi_usd": 0.0,
      "yr3_annual_debt_service_usd": 0.0,
      "yr3_dscr": 0.0
    },
    "keep_fp_defease_sbt": {
      "total_project_cost_usd": 0.0,
      "binding_sizing_constraint": "",
      "max_loan_usd": 0.0,
      "sponsor_equity_usd": 0.0,
      "effective_ltc_ratio_decimal": 0.0,
      "yr3_cbre_model_noi_usd": 0.0,
      "yr3_tax_normalized_noi_usd": 0.0,
      "yr3_annual_debt_service_usd": 0.0,
      "yr3_dscr": 0.0
    },
    "tapestry_assume_cmbs": {
      "total_project_cost_usd": 0.0,
      "binding_sizing_constraint": "",
      "max_loan_usd": 0.0,
      "sponsor_equity_usd": 0.0,
      "effective_ltc_ratio_decimal": 0.0,
      "yr3_cbre_model_noi_usd": 0.0,
      "yr3_tax_normalized_noi_usd": 0.0,
      "yr3_annual_debt_service_usd": 0.0,
      "yr3_dscr": 0.0
    },
    "tapestry_defease_sbt": {
      "total_project_cost_usd": 0.0,
      "binding_sizing_constraint": "",
      "max_loan_usd": 0.0,
      "sponsor_equity_usd": 0.0,
      "effective_ltc_ratio_decimal": 0.0,
      "yr3_cbre_model_noi_usd": 0.0,
      "yr3_tax_normalized_noi_usd": 0.0,
      "yr3_annual_debt_service_usd": 0.0,
      "yr3_dscr": 0.0
    }
  },
  "ic_decision": {
    "selected_branch": "",
    "selected_branch_clears_amortizing_dscr_covenant": false,
    "pre_franchise_agreement_dm_draw_cap_usd": 0.0,
    "retain_flag_naive_ltc_loan_usd": 0.0,
    "retain_flag_naive_ltc_minus_binding_loan_usd": 0.0
  },
  "audit_flags": [
    {
      "flag_code": "",
      "source_files": [],
      "dollar_impact_usd": 0.0,
      "explanation": ""
    }
  ]
}
```
