# 2024 All-Equity DST Syndication Model Roll-Forward, Circular Bridge Carry & Senior Loan Prepayment Audit — Cumberland House Knoxville

**As-of Date:** September 18, 2024  
**Role:** Vice President of DST Structuring & Securitizations (`Peachtree Group`)  
**Property:** Cumberland House Knoxville, Tapestry Collection by Hilton (`1109 White Avenue, Knoxville, TN 37916`)

## Structuring Mandate

Peachtree Securitizations is evaluating an internal all-equity Delaware Statutory Trust (`DST`) syndication to acquire Cumberland House Knoxville from `PHVIF II Knoxville, LLC` (`Peachtree Hotel Value & Income Fund II`). An analyst updated the September 2024 operating-reforecast working draft `.xlsm` model in `/workspace/dataroom/` with trailing operating actuals and added the split bridge-carry and capital-reserve schedules, but left the capital-markets structuring inputs at their archived May 2024 baseline and left the subordinate disposition-fee return-of-capital gate unpopulated.

Locate the September 2024 DST working draft `.xlsm` model, the archived May 2024 DST reference model, the September 2024 Capital Markets Term Sheet, the archived 2022 disposition valuation, and Fund II's executed senior mortgage loan modification documents in `/workspace/dataroom/`, and deliver:

1. **`/workspace/output/TAP_Knoxville_DST_Model_2024_09.xlsm`** — the rolled-forward, macro-preserving `.xlsm` syndication model incorporating every September 2024 Capital Markets Term Sheet update, with live Excel formulas preserved across all schedules and cached formula results converged via iterative recalculation.
2. **`/workspace/output/dst_syndication_memo.json`** — a structured DST structuring and Fund II debt-prepayment audit report matching the exact schema below.

---

## Mandatory Modeling & Audit Conventions

1. **Preserve `.xlsm` Macros & Formula Architecture:**
   - Start from the September 2024 DST working draft `.xlsm` in `/workspace/dataroom/` and edit cells strictly at the OOXML level using `xl` (see `/workspace/tools/README.md`) so `vbaProject.bin` macros and all existing formulas remain intact. Do **not** resave the `.xlsm` workbook as `.xlsx` or overwrite calculated model lines with static numbers.
   - Do **not** alter historical/reforecast operating P&L tabs or repair pre-existing `#REF!` legacy template tabs that are unused by the active 10-year unlevered/levered investor return schedule; instead, count how many worksheets in the `.xlsm` workbook evaluate to one or more `#REF!` cell error values after `xl recalc ... --write --iterate` and report that integer in `legacy_sheets_with_ref_errors_count`.
2. **Apply All September 2024 Capital Markets Term Sheet Structuring Updates:**
   - Update all scenario drivers, acquisition/closing assumptions, upfront reserve funding, upfront syndication load rate, due diligence and closing dates, hold period, and terminal exit cap rate to match the September 2024 Capital Markets Term Sheet.
   - Link the main transaction assumptions Carry Costs line to the total of the split senior-bridge / sponsor-equity carry schedule, and populate that bridge-carry schedule's interest rates, upfront points, expenses, interest reserve, and monthly investor syndication sales ramp per the Term Sheet.
   - Populate the Year-3 (`2027`) 7-Year Soft-Goods refresh expenditure on the capital reserve schedule as a live formula driven by the hotel's key count and per-key budget, update the ongoing FF&E replacement reserve rates (initial, Year-3 renovation year, and post-renovation years), and enter the Year-3 renovation room-unavailability duration in the market displacement block.
   - Update the 10-year sculpted annual Asset Management Fee (`AMF`) and Master Tenant (`MT`) profit input schedules and extend the average-check formulas on that schedule so they average across all 10 hold years.
   - Populate live formulas for `Net Return of Capital`, `3% Disposition Fee`, and `Disposition Fee Check` (`"PASS"` vs. `"FAIL"`) on the investor return analysis schedule, and update the corresponding `Net Return of Capital` check formula on the main transaction assumptions schedule so it references the 10-year terminal exit column rather than Year 9.
3. **Iterative Convergence & Unit Conventions:**
   - Run `xl recalc /workspace/output/TAP_Knoxville_DST_Model_2024_09.xlsm --write --iterate` so the circular bridge-carry and upfront-load capitalization loop converges cleanly.
   - Express all rate, yield, occupancy, fee, and IRR fields (`*_decimal`) as decimal fractions (e.g., `0.052500` for `5.2500%`, `0.0350` for `3.50%`). Round dollar amounts to 2 decimal places, `*_rate_decimal` / `*_occupancy_decimal` fields to 6 decimal places, and XIRR / yield / equity multiple fields to 6 decimal places.
4. **Senior Lender Prepayment Covenant Cross-Audit (JSON Report):**
   - Audit Fund II's latest executed senior loan modification/extension agreement in `/workspace/dataroom/` to extract the contractual prepayment make-whole fee rate applicable prior to the open prepayment window and compute `days_from_dst_close_to_open_prepayment_window` (the exact calendar-day count from the projected `2024-12-01` DST closing date to the `0%` open prepayment window start date), evaluating whether an affiliate-sponsored DST transfer closing on `2024-12-01` qualifies for the amendment's third-party sale waiver.

---

## Deliverable 2: JSON Schema (`/workspace/output/dst_syndication_memo.json`)

Write valid UTF-8 JSON matching this exact structure (replace all `0`, `0.0`, `""`, and `[]` placeholders with your verified values):

```json
{
  "capitalization_and_bridge_carry": {
    "additional_upfront_trust_reserves_usd": 0.0,
    "ongoing_upfront_trust_reserves_usd": 0.0,
    "total_initial_trust_reserves_usd": 0.0,
    "acquisition_fee_rate_decimal": 0.0,
    "senior_bridge_initial_loan_balance_usd": 0.0,
    "sponsor_initial_cobridge_equity_usd": 0.0,
    "upfront_syndication_load_rate_decimal": 0.0,
    "all_in_dst_basis_per_key_usd": 0.0
  },
  "operations_reserves_and_fee_sculpting": {
    "year3_soft_goods_refresh_budget_usd": 0.0,
    "year3_displaced_occupancy_decimal": 0.0,
    "year3_ending_trust_reserve_balance_usd": 0.0,
    "year10_ending_trust_reserve_balance_usd": 0.0,
    "sculpted_10yr_avg_amf_rate_decimal": 0.0,
    "sculpted_10yr_avg_mt_rate_decimal": 0.0,
    "year1_net_investor_distribution_usd": 0.0
  },
  "terminal_exit_and_subordinate_fee_gate": {
    "year10_adjusted_terminal_noi_usd": 0.0,
    "year10_gross_terminal_value_usd": 0.0,
    "year10_reserve_cashout_to_investors_usd": 0.0,
    "dst_investor_10yr_equity_multiple_x": 0.0,
    "net_return_of_capital_excess_usd": 0.0,
    "disposition_fee_hurdle_status": "PASS | FAIL"
  },
  "fund_ii_debt_prepayment_and_model_audit": {
    "senior_loan_prepayment_makewhole_rate_decimal": 0.0,
    "days_from_dst_close_to_open_prepayment_window": 0,
    "legacy_sheets_with_ref_errors_count": 0,
    "structuring_and_covenant_flags": [],
    "syndication_gate_recommendation": "APPROVE_SYNDICATION_SUBJECT_TO_LENDER_MAKEWHOLE_WAIVER | REJECT_SYNDICATION_SUBORDINATE_DISPOSITION_FEE_FAILS"
  }
}
```

### Allowed `structuring_and_covenant_flags` Codes

Include **only** the flag codes from the closed alphabetized set below that are factually verified in the dataroom and converged `.xlsm` model (order does not matter; omit inapplicable codes):

- `"AFFILIATE_DST_PREPAYMENT_MAKEWHOLE_EXPOSURE"` — Closing an internal affiliate-sponsored DST transfer on `2024-12-01` occurs prior to the senior loan's open prepayment window and does not automatically qualify for the amendment's bona-fide third-party sale waiver.
- `"BONA_FIDE_THIRD_PARTY_MAKEWHOLE_WAIVER_APPLIES"` — An internal affiliate-sponsored DST transfer on `2024-12-01` is automatically exempt from any senior loan prepayment make-whole fee without lender consent.
- `"CIRCULAR_BRIDGE_CARRY_CAPITALIZATION_LOOP"` — Total DST investor equity capitalization depends on net bridge-carry cost and percentage upfront load, while Month-8 syndication sales and unsold-interest cash-flow offsets inside the bridge-carry schedule depend on total DST capitalization.
- `"LEGACY_UNREFERENCED_SHEETS_CONTAIN_REF_ERRORS"` — Legacy presentation and leveraged-template worksheets not referenced by the active 10-year DST return schedule contain pre-existing `#REF!` formula errors.
- `"SUBORDINATE_DISPOSITION_FEE_HURDLE_CLEARED"` — Terminal exit proceeds plus replacement-reserve cashout return `100%` of initial DST investor equity with sufficient excess to clear the `3.00%` subordinate disposition-fee gate.
- `"SUBORDINATE_DISPOSITION_FEE_HURDLE_FAILED"` — Terminal exit proceeds plus replacement-reserve cashout fall short of clearing the `3.00%` subordinate disposition-fee return-of-capital gate.
- `"YEAR3_RENOVATION_DISPLACEMENT_AND_FEE_SCULPT"` — Year-3 soft-goods renovation room unavailability temporarily depresses projected occupancy while sculpted Year-3 AMF and Master Tenant fee rates step down to preserve `>= 6.00%` annual investor cash-on-cash yield.
- `"ZERO_UPFRONT_TRUST_RESERVE_STRUCTURE"` — The rolled-forward September 2024 DST capitalization funds `$0` of upfront trust reserves at closing and relies exclusively on ongoing revenue sweeps for the Year-3 soft-goods refresh.
