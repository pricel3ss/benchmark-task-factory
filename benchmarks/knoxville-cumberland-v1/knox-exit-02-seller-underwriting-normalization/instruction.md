# Buyer Investment Committee Underwriting Audit — Cumberland House Knoxville (`T0 = 2025-08-20`)

You are the Acquisitions Underwriting Director for a prospective institutional buyer evaluating **Cumberland House Knoxville, Tapestry Collection by Hilton** (`1109 White Avenue, Knoxville, TN`) during Initial Due Diligence as of **August 20, 2025**.

Your Investment Committee is underwriting an offer at an assumed purchase price of **$37,000,000** using a **3.0%** base management fee and a **4.0%** FF&E replacement reserve (both as percentages of Total Hotel Operating Revenue). Seller's broker has posted the Initial Due Diligence dataroom under `/workspace/dataroom/`, and your team's blank underwriting workpaper template is staged at `/workspace/templates/buyer_t12_bridge_template.xlsx`.

Do not modify any file under `/workspace/dataroom/` or `/workspace/templates/`.

---

## Scope of Work

1. **Authoritative Latest Trailing-12 Operating & STR Selection**:
   - Locate the most current actual Trailing-12-Month (`T-12`) operating P&L statement and the matching Running-12-Month STR STAR report as of **August 20, 2025** across `/workspace/dataroom/` (superseding earlier archive or spring T-12 snapshots, budgets, or partial-year forecasts).
   - Spread the 12 monthly actual columns into `Monthly_T12_Spread` (`Cols C:N`) of the buyer underwriting template. Where Seller's printed T-12 summary total column differs by `$1`–`$2` from the sum of whole-dollar rounded monthly figures, enter that rounding delta in `Col P` (`Printed T-12 Rounding Adj`) so `Col Q` (`Reported T-12 Total`) ties to the printed T-12 statement totals.

2. **Property Tax Accrual & Statutory Run-Rate Normalization**:
   - Reconcile the T-12 P&L's monthly and total property tax expense against the county and municipal property tax records and assessment appeal documentation in `/workspace/dataroom/`.
   - Populate the Real Property rows on `Property_Tax_Schedule` (`Knox County - Real Property` and `City of Knoxville - Real Property`), accounting for both the **gross statutory annual levy** and any **early-payment discount** offered on the municipal tax statement. Keep the two pre-populated Personal Property rows (`Knox County - Personal Property` and `City of Knoxville - Personal Property`) and all locked driver cells (`Executive_Summary!C5:C7`) intact.
   - Quantify any negative monthly `Total Taxes` entries inside the T-12 window, compute the T-12 property tax understatement under both the early-payment discounted statutory basis and the gross statutory basis, and determine Normalized T-12 NOI and Normalized Entry Cap Rate at `$37,000,000` on both bases.

3. **Occupancy Denominator & USALI Departmental Regime Audit**:
   - Reconcile T-12 physical room-nights, rooms sold, and occupancy between the Seller T-12 P&L and the STR STAR report (`0–100` percentage scale, e.g. `65.0` for `65.0%`), along with the Running-12-Month STR competitive indices (`MPI`, `ARI`, `RGI`).
   - Inspect departmental operating expenses across the T-12 window to diagnose the accounting regime shift in `Other Operated Expense` where `Cost of Sales - Parking` (`Monthly_T12_Spread` Row 22) shifted from gross accounting (pre-shift months with positive `Cost of Sales - Parking`) to net accounting (post-shift months with zero `Cost of Sales - Parking`).

---

## Required Deliverables

### 1. `/workspace/output/buyer_t12_bridge.xlsx`
Save your completed workbook from `/workspace/templates/buyer_t12_bridge_template.xlsx` to `/workspace/output/buyer_t12_bridge.xlsx`:
- Preserve all 3 sheet names (`Executive_Summary`, `Monthly_T12_Spread`, `Property_Tax_Schedule`), locked assumptions (`Executive_Summary!C5:C7`, `Property_Tax_Schedule` Personal Property rows `7:8`), and live Excel `<f>` formulas (do not paste static values over formula cells; recalculation in LibreOffice must produce zero `#REF!`, `#NAME?`, `#VALUE!`, or `#N/A` errors).
- After editing XML/cells if using `/usr/local/bin/xl`, run `xl recalc /workspace/output/buyer_t12_bridge.xlsx --write` (or recalculate via LibreOffice) so cached formula values are fresh.

### 2. `/workspace/output/normalized_underwriting_audit.json`
Write a UTF-8 JSON report matching this exact schema (replace `0`, `0.0`, `""`, and `[]` placeholders with your audited values):

```json
{
  "as_of_date": "2025-08-20",
  "authoritative_t12_period_label": "",
  "physical_guestroom_keys": 0,
  "reported_t12_metrics": {
    "total_operating_revenue_usd": 0.0,
    "gross_operating_profit_usd": 0.0,
    "property_tax_expense_usd": 0.0,
    "broker_adjusted_ebitda_3pct_mgmt_usd": 0.0,
    "broker_noi_after_4pct_ffe_usd": 0.0
  },
  "property_tax_normalization": {
    "negative_monthly_total_taxes_entries_sum_usd": 0.0,
    "knox_county_real_property_annual_tax_usd": 0.0,
    "city_of_knoxville_real_property_gross_tax_usd": 0.0,
    "city_of_knoxville_real_property_discounted_tax_usd": 0.0,
    "statutory_2024_total_property_tax_gross_levy_usd": 0.0,
    "statutory_2024_total_property_tax_discounted_levy_usd": 0.0,
    "t12_tax_understatement_vs_gross_levy_usd": 0.0,
    "t12_tax_understatement_vs_discounted_levy_usd": 0.0
  },
  "normalized_valuation_at_37m": {
    "normalized_t12_noi_discounted_tax_usd": 0.0,
    "normalized_entry_cap_rate_discounted_tax": 0.0,
    "normalized_t12_noi_gross_tax_usd": 0.0,
    "normalized_entry_cap_rate_gross_tax": 0.0
  },
  "str_and_departmental_audit": {
    "t12_physical_room_nights": 0,
    "t12_rooms_sold": 0,
    "pnl_t12_occupancy_pct": 0.0,
    "str_t12_occupancy_pct": 0.0,
    "pnl_minus_str_occupancy_gap_pct_pts": 0.0,
    "str_t12_mpi_index": 0.0,
    "str_t12_ari_index": 0.0,
    "str_t12_rgi_index": 0.0,
    "other_operated_expense_post_shift_monthly_avg_change_usd": 0.0,
    "pre_shift_parking_cost_of_sales_total_usd": 0.0,
    "post_shift_parking_cost_of_sales_total_usd": 0.0
  },
  "ic_valuation_recommendation": "",
  "flags": [
    {
      "location": "",
      "issue": ""
    }
  ]
}
```

### Field & Convention Rules
- **Dollar amounts (`*_usd`)**: Numeric (`float`/`int`) in USD rounded to 2 decimal places (or exact integers where whole dollars). Sign conventions:
  - `negative_monthly_total_taxes_entries_sum_usd` is signed **negative** (sum of the negative monthly `Total Taxes` summary-line entries in the T-12 window).
  - `t12_tax_understatement_vs_*_usd` is signed **positive** (`Statutory Annual Levy - Reported T-12 Property Tax Expense`).
  - `other_operated_expense_post_shift_monthly_avg_change_usd` is `mean(post-shift months Other Operated Expense) - mean(pre-shift months Other Operated Expense)` (signed **negative** for an expense drop).
- **Cap rates (`normalized_entry_cap_rate_*`)**: Decimal fraction in `[0, 1]` (e.g., `0.075000` for `7.50%`), rounded to 6 decimal places.
- **Occupancy percentages (`pnl_t12_occupancy_pct`, `str_t12_occupancy_pct`)**: Expressed on a `0–100` percentage scale (e.g., `65.0` and `65.0000`), and `pnl_minus_str_occupancy_gap_pct_pts` is `pnl_t12_occupancy_pct - str_t12_occupancy_pct` in percentage points.
- **`ic_valuation_recommendation`**: Must be one of:
  - `"ACCEPT_BROKER_T12_NOI_AS_REPORTED"` (if reported T-12 property taxes are within `$10,000` of statutory annual tax bills)
  - `"REPRICE_FOR_TAX_NORMALIZATION"` (if reported T-12 NOI is materially overstated by `>$50,000` due to property tax accrual reversals/understatement, while normalized T-12 NOI remains positive)
  - `"REJECT_DEAL_NEGATIVE_CASH_FLOW"` (if normalized T-12 NOI is `<= $0`)
- **`flags`**: Include up to **6** distinct material audit findings (`{"location": "<file or schedule location>", "issue": "<concise description>"}`). Submitting more than **6** flags scores `0` flag points (anti-scattergunning cap).
