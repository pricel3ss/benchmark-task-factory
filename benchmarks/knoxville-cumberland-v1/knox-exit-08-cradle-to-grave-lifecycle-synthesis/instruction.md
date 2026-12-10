# Cradle-to-Grave Deal Post-Mortem & Cross-Era Variance Attribution (2018–2025)

**Review Date:** October 23, 2025  
**Role:** Managing Principal & Portfolio Controller, Peachtree Group  
**Property:** The Cumberland House, Tapestry Collection by Hilton (formerly Four Points by Sheraton Knoxville — `PHVIF II Knoxville, LLC`, 1109 White Avenue, Knoxville, TN 37916)

## Situation

Following the disposition of Cumberland House Knoxville, the Investment Committee and LP Investor Relations team require a fully auditable, cradle-to-grave (2018–2025) deal post-mortem spanning all five lifecycle eras in `/workspace/dataroom/`:

1. **Acquisition & Initial Underwriting (2018):** Executed acquisition settlement statement and closing underwriting `.xlsm` model.
2. **Franchise Conversion & Revised Underwriting (2019):** Executed prior-brand termination promissory note, new-brand franchise agreement, and updated 2019 underwriting `.xlsm` model.
3. **Renovation, COVID Distress & Bank Debt Modifications (2020–2023):** Sequential senior loan amendments through the Fifth Amendment.
4. **Interim Disposition Alternatives (2022–2024):** Archived 2022 sale analysis and 2024 all-equity Delaware Statutory Trust (DST) syndication models.
5. **Operating Transformation & Final Exit (2021–2025):** Multi-year STR competitive set reports, annual/T-12 hotel operating statements, executed sale PSA, executed final exit closing statement, and final sales analysis workbook.

Your assignment is to compute **cross-era derived attribution metrics** reconciling hold-period timing, multi-amendment senior debt evolution, peak equity outlay, underwritten-versus-realized performance spreads, multi-year STR/P&L transformation, and interim exit-path comparisons—plus identify material cross-era audit exceptions.

## Scope of Synthesis

1. **Lifecycle Hold-Period Timing & Cross-Era Senior Debt Trajectory:**
   - Reconcile exact calendar-day intervals (`end_date - start_date`, non-inclusive) across the executed transaction documents:
     - Acquisition closing date to final exit closing date (`exact_acquisition_to_exit_hold_days` and Actual/365 `exact_acquisition_to_exit_hold_years_act365`).
     - Difference between the `Days Held` figure reported in the final sales analysis workbook and the true acquisition-to-exit calendar day count (`sales_analysis_vs_closing_hold_days_delta`, signed: workbook minus true closing-to-closing days).
     - Calendar days held beyond the 5-year anniversary of the acquisition closing date (`hold_extension_beyond_5yr_base_days`).
     - Calendar days from acquisition closing to execution of the prior-brand termination promissory note (`days_acquisition_to_marriott_note_execution`), from acquisition closing to execution of the Fifth Loan Amendment (`days_acquisition_to_mod5_extension`), from the Fifth Loan Amendment to exit closing (`days_mod5_extension_to_exit`), and from the prior-brand termination promissory note maturity date to exit closing (`days_marriott_note_maturity_to_exit`).
   - Compute the cross-era senior loan evolution across the initial 2018 facility, the 2018 closing-funded advance, the April 2020 upsized commitment (Second Amendment / Amendment 1 folder), the July 2023 Fifth Amendment principal balance, and the actual exit closing-statement wire payoff to the senior lender:
     - Net funded debt expansion from 2018 closing-funded advance to April 2020 upsized commitment (`debt_net_funded_expansion_close_to_mod1_usd`).
     - Principal reduction from April 2020 peak commitment to July 2023 Fifth Amendment balance (`debt_deleveraging_mod1_peak_to_mod5_usd`, positive magnitude).
     - Net debt reduction from July 2023 Fifth Amendment principal balance to the actual exit closing wire payoff (`debt_net_paydown_mod5_to_exit_wire_usd`, positive magnitude), and cumulative reduction from April 2020 peak commitment to the exit closing wire payoff (`debt_total_paydown_mod1_peak_to_exit_wire_usd`, positive magnitude).
     - Fixed interest-rate change in basis points from the 2018 closing model to the Fifth Amendment (`senior_rate_change_acq_to_mod5_bps`, signed: Fifth Amendment minus 2018).
     - Closing-funded acquisition LTV (`closing_funded_debt / acquisition_purchase_price`, as a decimal ratio `0.0–1.0`), exit wire payoff LTV (`exit_wire_payoff / gross_sale_price`, decimal ratio), and lifecycle LTV change in basis points (`(exit_ltv - acq_ltv) * 10000`, signed).

2. **Equity Basis Evolution & Underwritten-vs.-Realized Return Attribution:**
   - Quantify the underwriting revision from the 2018 closing `.xlsm` model to the July 2019 updated `.xlsm` model:
     - Renovation budget change (`uw_2018_to_2019_renovation_cost_change_usd`, signed: 2019 minus 2018), total developer equity requirement change (`uw_2018_to_2019_equity_requirement_change_usd`, signed), base levered IRR shift in basis points (`uw_2018_to_2019_levered_irr_change_bps`, signed: 2019 minus 2018), and base equity multiple shift (`uw_2018_to_2019_moic_change_x`, signed).
   - Trace the running cumulative net equity cash-flow curve across every dated cash flow in the final sales analysis capital ledger:
     - Maximum cumulative net equity outlay at its deepest point (`peak_cumulative_net_equity_outlay_usd`, positive USD magnitude) and the ISO date `YYYY-MM-DD` on which that peak occurred (`peak_cumulative_net_equity_outlay_date`).
     - Count of equity contribution entries (`equity_capital_call_entries_count`) and count of pre-exit distribution entries strictly prior to the exit closing date (`pre_exit_distribution_entries_count`).
     - Gross equity contribution variance versus 2018 underwritten equity (`gross_equity_variance_vs_2018_uw_usd` and percentage `gross_equity_variance_vs_2018_uw_pct`, where `25.5%` is `25.5`, not `0.255`).
     - Peak cumulative net equity outlay variance versus 2018 underwritten equity (`peak_net_equity_variance_vs_2018_uw_usd`, signed: peak minus 2018 UW) and versus 2019 updated underwritten equity (`peak_net_equity_variance_vs_2019_uw_usd`, signed: peak minus 2019 UW).
     - Pre-exit cash-on-cash distribution recovery ratio (`total_pre_exit_distributions / total_gross_contributions`, decimal `0.0–1.0`).
   - Compute realized-versus-underwritten attribution metrics comparing the realized exit and final sales analysis reported returns against both the 2018 closing model and 2019 updated model:
     - Gross price appreciation from 2018 acquisition contract price to 2025 gross sale price (`gross_sale_price_appreciation_acq_to_exit_usd`) and per operating key using the exit room count (`gross_sale_price_appreciation_per_operating_key_usd`).
     - Realized gross sale price variance versus the 2018 closing model's 5-year terminal gross sale price (`exit_price_variance_vs_2018_5yr_uw_usd`) and 7-year terminal gross sale price (`exit_price_variance_vs_2018_7yr_uw_usd`).
     - Trailing-12-month total hotel revenue (July 2025 T-12) variance versus Year 7 underwritten total revenue in the 2018 closing model (`july2025_t12_rev_vs_2018_yr7_uw_usd`).
     - Reported realized deal XIRR spread in basis points versus 2018 closing underwritten levered IRR (`reported_vs_2018_uw_xirr_spread_bps`, signed: realized minus underwritten) and versus 2019 updated underwritten levered IRR (`reported_vs_2019_uw_xirr_spread_bps`), plus the corresponding equity multiple spreads (`reported_vs_2018_uw_moic_spread_x` and `reported_vs_2019_uw_moic_spread_x`).

3. **Multi-Year Operating Transformation & Interim Exit-Path Comparison:**
   - Compare the full-year 2019 pre-conversion STR Running-12-Month performance against the July 2025 Running-12-Month STR performance:
     - Subject ADR dollar lift (`str_adr_lift_2019_to_jul2025_usd`) and percentage lift (`str_adr_lift_2019_to_jul2025_pct`, where `40.25%` is `40.25`).
     - Subject RevPAR dollar lift (`str_revpar_lift_2019_to_jul2025_usd`) and percentage lift (`str_revpar_lift_2019_to_jul2025_pct`).
     - Subject RevPAR Index (`RGI`) point change (`str_rgi_change_2019_to_jul2025_pts`, signed: July 2025 T-12 minus FY 2019).
   - Compare annual operating P&Ls from 2021 actuals through 2024 actuals and the July 2025 T-12 P&L:
     - Total hotel revenue dollar growth from 2021 actual to July 2025 T-12 (`pnl_revenue_growth_2021_to_jul2025_usd`) and percentage growth (`pnl_revenue_growth_2021_to_jul2025_pct`).
     - NOI dollar growth from 2021 actual to July 2025 T-12 (`pnl_noi_growth_2021_to_jul2025_usd`).
     - 3-year compound annual growth rate (CAGR, percentage scale) of total hotel revenue from FY 2021 actual to FY 2024 actual (`pnl_2021_to_2024_revenue_cagr_pct`).
   - Compare the realized 2025 third-party exit against the two archived interim disposition paths (the 2022 revised sale analysis `v2` and the latest September 2024 DST syndication model):
     - Gross sale price recovery above the 2022 archived sale price (`exit_price_recovery_vs_2022_abort_usd`).
     - Gross sale price premium above the September 2024 DST Fund II purchase price (`exit_price_premium_vs_2024_dst_fund2_usd`).
     - Net equity profit swing from the 2022 archived sale analysis (`Available to Distribute`) to the 2025 final sales analysis reported net profit (`net_equity_profit_swing_2022_abort_to_2025_exit_usd`), XIRR swing in basis points (`xirr_swing_2022_abort_to_2025_exit_bps`), and equity multiple swing (`moic_swing_2022_abort_to_2025_exit_x`).

4. **Cross-Era Audit Findings (`cross_era_audit_flags`):**
   - Evaluate every condition in the 10-code catalog below against `/workspace/dataroom/`. Include ONLY conditions verified as true from the executed documents and financial records (omit any condition contradicted by the records). Each entry must include `code`, `metric_value` (positive numeric magnitude defined below), and a brief `evidence` note.
   - **Catalog (alphabetical):**
     - `ABORTED_2022_SALE_SUB_1X_RECOVERY_SWING`: Holding past a sub-1.0x 2022 sale scenario produced a positive net equity profit recovery swing at the 2025 exit (`metric_value` = net equity profit swing in USD).
     - `EXIT_BEAT_UNDERWRITTEN_PRICE_BUT_MISSED_IRR`: Realized gross sale price exceeded the 2018 5-year underwritten gross sale price while reported levered XIRR still fell below 2018 underwriting (`metric_value` = positive gross sale price beat in USD).
     - `EXIT_WIRE_EXCEEDED_2018_SENIOR_COMMITMENT`: The 2025 senior lender closing wire payoff exceeded the original 2018 senior loan commitment (`metric_value` = positive excess in USD).
     - `HOLD_PERIOD_STATED_FROM_FORMATION_NOT_CLOSING`: The final sales analysis workbook calculates `Days Held` from the LLC operating agreement formation date rather than the executed acquisition closing date (`metric_value` = positive day difference).
     - `KEY_COUNT_DRIFT_LEGACY_VS_OPERATING`: Legacy underwriting/sale workbooks report a lower guestroom key count than the operating room count in the 2024 DST and 2025 exit records (`metric_value` = absolute key count difference).
     - `MARRIOTT_NOTE_UNPAID_PAST_EXIT_CLOSING`: The prior-brand termination promissory note maturity date fell after the executed 2025 exit closing date (`metric_value` = calendar days past exit closing).
     - `PEAK_NET_EQUITY_EXCEEDED_BOTH_2018_AND_2019_UW`: Peak cumulative net equity outlay exceeded both the 2018 closing equity budget and the July 2019 revised equity budget (`metric_value` = positive excess over the July 2019 equity budget in USD).
     - `REBRAND_2019_MODEL_LOWERED_RENOVATION_COST`: The July 2019 updated underwriting model reduced total renovation expense relative to the 2018 closing model (`metric_value` = positive reduction in USD).
     - `STR_ADR_EXPANSION_WITH_RGI_CONTRACTION`: Subject ADR expanded materially from 2019 to July 2025 T-12 while Subject RevPAR Index (RGI) contracted relative to the competitive set (`metric_value` = positive ADR dollar lift in USD).
     - `T12_REVENUE_FELL_BELOW_2018_YEAR7_FORECAST`: July 2025 T-12 total hotel revenue fell short of Year 7 total revenue underwritten in the 2018 closing model (`metric_value` = positive revenue shortfall in USD).

## Deliverable Format

Write `/workspace/output/knoxville_lifecycle_postmortem.json` (valid JSON, under 200 KB). Use plain numeric values (USD rounded to 2 decimals, basis points to 2 decimals, percentage-scale values like `42.15` for `42.15%` to 4 decimals, decimal ratios like `0.5500` for `55.00%` to 6 decimals, multiples `_x` to 4 decimals, and counts/days as integers). Use the exact schema below:

```json
{
  "lifecycle_hold_timing_and_debt_trajectory": {
    "exact_acquisition_to_exit_hold_days": 0,
    "exact_acquisition_to_exit_hold_years_act365": 0.0,
    "sales_analysis_vs_closing_hold_days_delta": 0,
    "hold_extension_beyond_5yr_base_days": 0,
    "days_acquisition_to_marriott_note_execution": 0,
    "days_acquisition_to_mod5_extension": 0,
    "days_mod5_extension_to_exit": 0,
    "days_marriott_note_maturity_to_exit": 0,
    "debt_net_funded_expansion_close_to_mod1_usd": 0.0,
    "debt_deleveraging_mod1_peak_to_mod5_usd": 0.0,
    "debt_net_paydown_mod5_to_exit_wire_usd": 0.0,
    "debt_total_paydown_mod1_peak_to_exit_wire_usd": 0.0,
    "senior_rate_change_acq_to_mod5_bps": 0.0,
    "acq_closing_funded_ltv_decimal": 0.0,
    "exit_wire_payoff_to_gross_sale_ltv_decimal": 0.0,
    "lifecycle_closing_ltv_change_bps": 0.0
  },
  "equity_basis_evolution_and_underwriting_attribution": {
    "uw_2018_to_2019_renovation_cost_change_usd": 0.0,
    "uw_2018_to_2019_equity_requirement_change_usd": 0.0,
    "uw_2018_to_2019_levered_irr_change_bps": 0.0,
    "uw_2018_to_2019_moic_change_x": 0.0,
    "peak_cumulative_net_equity_outlay_usd": 0.0,
    "peak_cumulative_net_equity_outlay_date": "",
    "equity_capital_call_entries_count": 0,
    "pre_exit_distribution_entries_count": 0,
    "gross_equity_variance_vs_2018_uw_usd": 0.0,
    "gross_equity_variance_vs_2018_uw_pct": 0.0,
    "peak_net_equity_variance_vs_2018_uw_usd": 0.0,
    "peak_net_equity_variance_vs_2019_uw_usd": 0.0,
    "pre_exit_distribution_recovery_ratio_decimal": 0.0,
    "gross_sale_price_appreciation_acq_to_exit_usd": 0.0,
    "gross_sale_price_appreciation_per_operating_key_usd": 0.0,
    "exit_price_variance_vs_2018_5yr_uw_usd": 0.0,
    "exit_price_variance_vs_2018_7yr_uw_usd": 0.0,
    "july2025_t12_rev_vs_2018_yr7_uw_usd": 0.0,
    "reported_vs_2018_uw_xirr_spread_bps": 0.0,
    "reported_vs_2019_uw_xirr_spread_bps": 0.0,
    "reported_vs_2018_uw_moic_spread_x": 0.0,
    "reported_vs_2019_uw_moic_spread_x": 0.0
  },
  "operating_transformation_and_exit_path_comparison": {
    "str_adr_lift_2019_to_jul2025_usd": 0.0,
    "str_adr_lift_2019_to_jul2025_pct": 0.0,
    "str_revpar_lift_2019_to_jul2025_usd": 0.0,
    "str_revpar_lift_2019_to_jul2025_pct": 0.0,
    "str_rgi_change_2019_to_jul2025_pts": 0.0,
    "pnl_revenue_growth_2021_to_jul2025_usd": 0.0,
    "pnl_revenue_growth_2021_to_jul2025_pct": 0.0,
    "pnl_noi_growth_2021_to_jul2025_usd": 0.0,
    "pnl_2021_to_2024_revenue_cagr_pct": 0.0,
    "exit_price_recovery_vs_2022_abort_usd": 0.0,
    "exit_price_premium_vs_2024_dst_fund2_usd": 0.0,
    "net_equity_profit_swing_2022_abort_to_2025_exit_usd": 0.0,
    "xirr_swing_2022_abort_to_2025_exit_bps": 0.0,
    "moic_swing_2022_abort_to_2025_exit_x": 0.0
  },
  "cross_era_audit_flags": [
    {
      "code": "",
      "metric_value": 0.0,
      "evidence": ""
    }
  ]
}
```
