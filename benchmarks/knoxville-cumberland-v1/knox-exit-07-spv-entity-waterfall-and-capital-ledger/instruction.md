# Full-Cycle 2018–2025 Capital Ledger Reconciliation, Entity Governance & Multi-Feeder Waterfall — Cumberland House Knoxville

**As-of Date:** October 23, 2025  
**Role:** Partnership Accounting Director (`Peachtree Fund II`)  
**Property:** Cumberland House Knoxville (`PHVIF II Knoxville, LLC`)

## Audit & Waterfall Mandate

Following the October 2025 disposition of Cumberland House Knoxville, Fund II partnership accounting must reconcile the deal's 2018–2025 equity contribution, distribution, and intercompany advance history across the archived 2022 disposition analysis and the October 2025 final sales analysis, verify SPV-level vs. feeder-partnership promote governance under the executed organizational documents, and construct the multi-feeder European waterfall schedule on the **reported dated cash-flow series** of the October 2025 final sales analysis.

Examine `/workspace/dataroom/` and `/workspace/templates/Feeder_Waterfall_Template.xlsx` and deliver:

1. **`/workspace/output/feeder_waterfall_schedule.xlsx`** — a live, formula-driven 2-tab workbook built from `/workspace/templates/Feeder_Waterfall_Template.xlsx` (`Waterfall` and `Feeder_Allocation` tabs).
2. **`/workspace/output/fund_waterfall_audit.json`** — a structured partnership accounting and governance audit report matching the exact schema below.

---

## Mandatory Accounting & Waterfall Conventions

1. **Use Reported 2025 Cash-Flow Series as Baseline:** Populate `Waterfall!C8:D33` directly from the chronological dated cash-flow rows reported in the October 2025 final sales analysis workbook (Excel date serials in Column `C`; negative dollar amounts for capital contributions and positive dollar amounts for interim and final exit distributions in Column `D`, taken unadjusted as reported in that schedule).
2. **Posed Fund-Level Compounded European Waterfall Mechanics (`Waterfall` Tab):**
   - Retain the pre-populated waterfall drivers in `Waterfall!C3:C5` (`Annual Preferred Return Hurdle Rate`, `Compounding Year Day-Count Basis`, and `GP Promote Carry Share Above Hurdle`).
   - For each chronological period row (`Rows 8..33`):
     - **Column `E` (`Elapsed Days`):** `0` in Period 1 (`Row 8`); live difference between the current row's and prior row's date serials in Periods 2–26 (`Rows 9..33`).
     - **Columns `F` and `G` (`Beginning Unreturned Capital` and `Beginning Unpaid Preferred Return`):** `0` in Period 1 (`Row 8`); live references to the prior row's ending balances (`Columns L` and `M`) in Periods 2–26 (`Rows 9..33`).
     - **Column `H` (`Period Preferred Return Accrual`):** Accrue compounded annual effective preferred return on the sum of Beginning Unreturned Capital and Beginning Unpaid Preferred Return over Elapsed Days using exact annual power compounding driven by the hurdle-rate and day-count-basis cells in `C3:C4` (i.e., `1 + annual_rate` raised to `elapsed_days / day_count_basis`, minus `1`, multiplied by the combined beginning balance).
     - Apply each positive distribution (`Column D > 0`) in strict European priority via live Excel formulas:
       1. **Column `I` (`Distribution to Preferred Return`):** pay accrued unpaid preferred return up to `Beginning Unpaid Preferred Return + Period Preferred Return Accrual`;
       2. **Column `J` (`Distribution to Return of Capital`):** pay remaining positive cash flow after Column `I` toward unreturned capital up to `Beginning Unreturned Capital`;
       3. **Column `K` (`Residual Profit Above Hurdle`):** allocate any remaining positive cash flow above Columns `I` and `J` to residual profit above hurdle.
     - **Column `L` (`Ending Unreturned Capital`):** `Beginning Unreturned Capital` plus any new contribution in the period (expressed positively when `Column D < 0`) minus `Distribution to Return of Capital`.
     - **Column `M` (`Ending Unpaid Preferred Return`):** `Beginning Unpaid Preferred Return + Period Preferred Return Accrual - Distribution to Preferred Return`.
   - Populate live summary formulas in `Row 34` (`D34` net deal profit across all periods, `I34` cumulative preferred return paid, `J34` cumulative return of capital paid, `K34` cumulative residual profit above hurdle) and `C36:C41`:
     - `C36`: Total Capital Contributions (positive dollar sum of all negative cash flows in `D8:D33`)
     - `C37`: Total Gross Distributions (positive dollar sum of all positive cash flows in `D8:D33`)
     - `C38`: Gross Deal XIRR across `D8:D33` and `C8:C33` (decimal fraction)
     - `C39`: Gross Deal Equity Multiple (`Total Gross Distributions` divided by `Total Capital Contributions`)
     - `C40`: GP Promote Carry (`Cumulative Residual Profit Above Hurdle` multiplied by the GP promote carry share driver in `C5`)
     - `C41`: Total LP-Side Cash Distributions (`Cumulative Preferred Return Paid` plus `Cumulative Return of Capital Paid` plus LP's residual share above hurdle)
3. **Multi-Feeder Allocation (`Feeder_Allocation` Tab):**
   - Extract each Delaware feeder limited partnership's exact ownership share in the sole member general partnership from the executed organizational chart and enter those three decimal shares in `Feeder_Allocation!C6:C8`, with `C9` summing `C6:C8`.
   - Populate `Feeder_Allocation!D6:G8` (each rounded to 2 decimal places) and `Row 9` column totals as live Excel formulas allocating `Waterfall` Total Capital Contributions (`Column D`), Total Gross Distributions Pre-Promote (`Column E`), Net Deal Profit Pre-Promote (`Column F`), and GP Promote Carry (`Column G`) pro-rata by each feeder's ownership share in Column `C`.
4. **Capital-Ledger & Trial-Balance Cross-Audit (JSON Report):**
   - Reconcile the daily capital ledger and proceeds waterfall in the archived 2022 disposition analysis against the October 2025 final sales analysis cash-flow schedule and trial balance:
     - Identify the calendar month (`YYYY-MM`) in which a positive reimbursement receipt in the archived daily capital ledger was netted against same-month capital contributions into a single net monthly entry in the 2025 cash-flow schedule, reporting the gross positive receipt, the positive dollar magnitude of same-month contributions netted against it, and the resulting net monthly entry reported in the 2025 schedule.
     - Compute the variance between 2025 XIRR-schedule pre-exit gross contributions and trial-balance Owner Contributions, the variance between 2025 XIRR-schedule pre-exit gross distributions and trial-balance absolute Owner Distributions, and net pre-exit invested equity (`contributions minus distributions`) under both schedules.
     - Report the positive dollar balance of any intercompany / fund advance payoff line in the archived 2022 disposition analysis (`0.0` if none) alongside the archived 2022 disposition valuation price, projected XIRR, and projected equity multiple.
5. **Workbook Formula Integrity & Decimal Units:** All calculated cells across `Waterfall` (`E9:E33`, `F9:M33`, `H8:M8`, `D34`, `I34:K34`, `C36:C41`) and `Feeder_Allocation` (`C9`, `D6:G9`) must contain live Excel formulas rather than static constants, and cached values must be synchronized via `xl recalc /workspace/output/feeder_waterfall_schedule.xlsx --write` (see `/workspace/tools/README.md`). Express all rate and ownership share fields (`*_decimal`) as decimal fractions (e.g., `0.100000` for `10.0000%`, `0.50` for `50%`).

---

## Deliverable 2: JSON Schema (`/workspace/output/fund_waterfall_audit.json`)

Write valid UTF-8 JSON matching this exact structure (replace all `0.0`, `false`, `""`, and `[]` placeholders with your verified values; round dollar figures to 2 decimal places, ownership shares to 4 decimal places, and XIRR / equity multiple figures to 6 decimal places):

```json
{
  "entity_and_feeder_governance": {
    "spv_formation_state": "",
    "spv_has_property_level_promote": false,
    "sole_member_of_spv": "",
    "feeder_ownership_shares_decimal": {
      "peachtree_hotel_value_and_income_fund_ii_lp": 0.0,
      "peachtree_hotel_value_and_income_fund_ii_ria_lp": 0.0,
      "phg_vi_core_investor_ii_lp": 0.0
    },
    "feeder_internal_lp_share_decimal": 0.0,
    "feeder_internal_gp_share_decimal": 0.0
  },
  "capital_ledger_and_intercompany_reconciliation": {
    "netted_reimbursement_month_yyyy_mm": "YYYY-MM",
    "netted_month_gross_positive_receipt_usd": 0.0,
    "netted_month_same_month_contributions_usd": 0.0,
    "netted_month_reported_2025_cash_flow_usd": 0.0,
    "trial_balance_pre_exit_contributions_variance_usd": 0.0,
    "trial_balance_pre_exit_distributions_variance_usd": 0.0,
    "trial_balance_net_pre_exit_invested_equity_usd": 0.0,
    "xirr_schedule_net_pre_exit_invested_equity_usd": 0.0,
    "archived_2022_intercompany_payable_balance_usd": 0.0,
    "archived_2022_valuation_price_usd": 0.0,
    "archived_2022_projected_xirr_decimal": 0.0,
    "archived_2022_projected_equity_multiple_x": 0.0
  },
  "reported_full_cycle_returns_and_posed_waterfall": {
    "reported_total_contributions_usd": 0.0,
    "reported_total_distributions_usd": 0.0,
    "reported_net_profit_usd": 0.0,
    "reported_gross_xirr_decimal": 0.0,
    "reported_equity_multiple_x": 0.0,
    "cumulative_compounded_pref_paid_usd": 0.0,
    "return_of_capital_paid_usd": 0.0,
    "residual_profit_above_hurdle_usd": 0.0,
    "gp_promote_carry_usd": 0.0,
    "total_lp_side_distributions_usd": 0.0,
    "feeder_pre_promote_net_profit_allocations_usd": {
      "peachtree_hotel_value_and_income_fund_ii_lp": 0.0,
      "peachtree_hotel_value_and_income_fund_ii_ria_lp": 0.0,
      "phg_vi_core_investor_ii_lp": 0.0
    }
  },
  "governance_and_audit_determination": {
    "governance_and_ledger_flags": [],
    "waterfall_audit_determination": "ALLOCATE_AT_FEEDER_GP_LEVEL | APPLY_PROPERTY_SPV_PROMOTE_TIERS"
  }
}
```

### Allowed `governance_and_ledger_flags` Codes

Include **only** the flag codes from the closed alphabetized set below that are factually verified in the dataroom (order does not matter; omit inapplicable codes):

- `"ARCHIVED_2022_VALUATION_EXCEEDED_HURDLE"` — The archived 2022 disposition analysis projected a positive net XIRR above the `8.0%` preferred return hurdle.
- `"ARCHIVED_2022_VALUATION_NEGATIVE_XIRR"` — The archived 2022 disposition analysis projected a negative net XIRR and an equity multiple below `1.0x`.
- `"GROSS_VS_NET_TRIAL_BALANCE_EQUITY_OFFSET"` — Trial-balance owner contributions and owner distributions (reported in whole dollars) differ from the 2025 XIRR schedule's pre-exit totals by an equal offsetting amount within `$1.00` whole-dollar rounding, leaving net pre-exit invested equity reconciled within `$1.00` across both schedules.
- `"HISTORICAL_REIMBURSEMENT_NETTED_IN_MONTHLY_ROLLUP"` — A positive reimbursement receipt in the archived daily capital ledger was netted against same-month capital contributions into a single net monthly entry in the 2025 cash-flow schedule.
- `"INTERCOMPANY_ADVANCE_OMITTED_FROM_2025_PROCEEDS_WALK"` — An intercompany / fund advance payoff line deducted in the archived 2022 disposition analysis is absent from the October 2025 exit proceeds walk.
- `"PROPERTY_SPV_EMBEDDED_PROMOTE_WATERFALL"` — The property-owning LLC's executed Operating Agreement establishes a multi-tier GP promote waterfall at the property SPV level.
- `"SINGLE_MEMBER_PASS_THROUGH_SPV_STRUCTURE"` — The property-owning LLC is a single-member pass-through entity whose executed Operating Agreement distributes `100%` of cash flow to its sole member without SPV-level promote tiers.
- `"TRIAL_BALANCE_NET_INVESTED_EQUITY_MISMATCH"` — Net pre-exit invested equity on the October 2025 whole-dollar trial balance differs by `$1.00` or more from net pre-exit invested equity in the 2025 XIRR cash-flow schedule.
- `"UNIFORM_EQUAL_FEEDER_OWNERSHIP_SHARES"` — All three Delaware feeder limited partnerships hold equal one-third general partnership shares in the sole member of the property SPV.
