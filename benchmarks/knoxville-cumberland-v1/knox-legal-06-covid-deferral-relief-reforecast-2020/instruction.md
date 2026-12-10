# COVID-19 Deferral Workout, Relief Instruments & Reopening Liquidity Bridge Audit

You are a Special Assets & Workout Credit Officer at **Cadence Bank, N.A.**, Administrative Agent for the syndicated senior mortgage loan to **PHVIF II Knoxville, LLC** (Cumberland House Knoxville, Tapestry Collection by Hilton). Today is **November 10, 2020**.

Following expiration of the 2020 interest-deferral period and receipt of the borrower's updated 3-month reopening forecast (`November 2020 – January 2021`), Special Assets Credit Committee has requested a formal workout liquidity audit comparing the borrower's June 2020 full-year reforecast against the November 2020 3-month reopening reforecast, reconciling contractual senior debt-service obligations across all executed 2018–2020 loan agreements and amendments, and cataloging relief instruments and distribution covenants.

All loan agreements, 2020 loan modifications/deferrals, retainage escrow agreements, operating reforecasts, relief promissory notes, state grant filings, and hotel management agreements available through November 10, 2020 are located in `/workspace/dataroom/`. Rely strictly on **executed** legal agreements and official approvals over unexecuted drafts or erroneous borrower spreadsheet assumptions.

## Required Deliverables

### 1. Repaired Reopening Liquidity Bridge Workbook: `/workspace/output/covid_liquidity_bridge_2020_11.xlsx`
Create an Excel workbook containing a sheet named **`Liquidity_Bridge`** with exact column structure (`Column A` = `Metric`, `Column B` = `Nov_2020`, `Column C` = `Dec_2020`, `Column D` = `Jan_2021`, `Column E` = `Three_Month_Total`) and exact row layout below (express interest and principal debt-service lines as non-negative `$` amounts, while operating profit/EBITDA/cash-flow rows carry their signed `$` values):

| Row | Column A (`Metric`) | Columns B, C, D (`Nov_2020`, `Dec_2020`, `Jan_2021`) | Column E (`Three_Month_Total`) |
|---:|---|---|---|
| 1 | `Metric` | Header strings: `"Nov_2020"`, `"Dec_2020"`, `"Jan_2021"` | Header string: `"Three_Month_Total"` |
| 2 | `Available Room Nights` | Numeric input (integer room-nights) | **Live Excel formula** (`SUM` across Columns B..D) |
| 3 | `Rooms Sold` | Numeric input (integer rooms sold) | **Live Excel formula** (`SUM` across Columns B..D) |
| 4 | `Occupancy Ratio` | **Live Excel formula** (Row 3 divided by Row 2, decimal) | **Live Excel formula** (Column E Row 3 divided by Column E Row 2, decimal) |
| 5 | `Rooms Revenue` | Numeric input (`$`) | **Live Excel formula** (`SUM` across Columns B..D) |
| 6 | `Total Hotel Revenue` | Numeric input (`$`) | **Live Excel formula** (`SUM` across Columns B..D) |
| 7 | `Gross Operating Profit` | Numeric input (signed `$`) | **Live Excel formula** (`SUM` across Columns B..D) |
| 8 | `EBITDA` | Numeric input (signed `$`) | **Live Excel formula** (`SUM` across Columns B..D) |
| 9 | `Forecast Cash Interest Expense` | Numeric input (non-negative `$`) | **Live Excel formula** (`SUM` across Columns B..D) |
| 10 | `Borrower Reforecast Principal Amortization` | Numeric input (non-negative `$` shown on borrower Nov 2020 forecast) | **Live Excel formula** (`SUM` across Columns B..D) |
| 11 | `Contractual Required Principal Amortization` | Numeric input (non-negative `$` required under executed Loan Amendments for each month) | **Live Excel formula** (`SUM` across Columns B..D) |
| 12 | `Principal Amortization Variance (Reforecast minus Contractual)` | **Live Excel formula** (Row 10 minus Row 11) | **Live Excel formula** (`SUM` across Columns B..D) |
| 13 | `Borrower Forecast Net Cash Flow After Principal` | **Live Excel formula** (Row 8 minus Row 9 minus Row 10) | **Live Excel formula** (`SUM` across Columns B..D) |
| 14 | `Contractual Net Cash Flow After Debt Service` | **Live Excel formula** (Row 8 minus Row 9 minus Row 11) | **Live Excel formula** (`SUM` across Columns B..D) |

All formula cells (`B4:E4`, `E2:E3`, `E5:E11`, `B12:E14`) must contain live Excel `<f>` formulas and cleanly recalculated cached values.

### 2. Structured Workout & Relief Audit JSON: `/workspace/output/covid_workout_audit.json`
Write valid UTF-8 JSON conforming to the exact schema below (round dollar amounts to 2 decimals, express rates as exact decimals such as `0.025` for `2.5%`, and format dates as `YYYY-MM-DD`):

```json
{
  "june_2020_fy_reforecast": {
    "implied_physical_room_keys": 0,
    "fy2020_available_room_nights": 0,
    "fy2020_rooms_sold": 0,
    "nov_2020_projected_rooms_sold": 0,
    "dec_2020_projected_rooms_sold": 0,
    "fy2020_rooms_revenue_usd": 0.0,
    "fy2020_total_hotel_revenue_usd": 0.0,
    "fy2020_gop_usd": 0.0,
    "fy2020_ebitda_usd": 0.0,
    "fy2020_interest_usd": 0.0,
    "fy2020_net_income_loss_usd": 0.0
  },
  "november_2020_reopening_reforecast": {
    "implied_physical_room_keys": 0,
    "three_month_available_room_nights": 0,
    "monthly_rooms_sold_nov_dec_jan": [0, 0, 0],
    "three_month_total_rooms_sold": 0,
    "three_month_rooms_revenue_usd": 0.0,
    "three_month_total_hotel_revenue_usd": 0.0,
    "three_month_gop_usd": 0.0,
    "monthly_ebitda_nov_dec_jan_usd": [0.0, 0.0, 0.0],
    "three_month_ebitda_usd": 0.0,
    "three_month_interest_expense_usd": 0.0,
    "reforecast_monthly_amortization_usd": 0.0,
    "reforecast_stated_total_amortization_usd": 0.0,
    "reforecast_summed_monthly_amortization_usd": 0.0,
    "contractual_three_month_amortization_due_usd": 0.0,
    "three_month_amortization_variance_usd": 0.0,
    "contractual_three_month_net_cash_flow_after_debt_service_usd": 0.0
  },
  "deferral_covenants_and_relief": {
    "total_deferred_interest_months_2020": 0,
    "first_resumed_cash_interest_payment_date": "",
    "equity_distributions_permitted_while_deferred_interest_unpaid": false,
    "ppp_note_payee_legal_name": "",
    "ppp_note_principal_usd": 0.0,
    "ppp_note_interest_rate_decimal": 0.0,
    "ppp_note_day_count_denominator": 0,
    "ppp_note_outside_maturity_date": "",
    "state_relief_grant_approved_amount_usd": 0.0
  },
  "audit_flags": []
}
```

Populate `"audit_flags"` using **only** the verified codes from the alphabetized list below that actually apply to the staged documents and reforecast workbooks (do not guess or pad with inapplicable codes):
- `"BORROWER_REFORECAST_BUDGETS_PRE_CONVERSION_PRINCIPAL_AMORTIZATION"` — The November 2020 3-month forecast schedules monthly principal amortization during months that remain inside the extended interest-only period under the executed Loan Agreement amendments.
- `"DEFERRAL_AMENDMENTS_PROHIBIT_EQUITY_DISTRIBUTIONS_UNTIL_DEFERRED_INTEREST_PAID"` — The executed 2020 COVID interest-deferral amendments bar Borrower from paying cash distributions on membership interests so long as capitalized Deferred Interest remains unpaid.
- `"DEFERRAL_INTEREST_WAIVED_WITHOUT_PRINCIPAL_CAPITALIZATION"` — The 2020 COVID deferral amendments permanently forgave deferred 2020 accrued interest rather than capitalizing Deferred Interest into loan principal at the end of each Deferment Period.
- `"INTERCOMPANY_PPP_DEMAND_NOTE_PAYABLE_TO_HOTEL_MANAGER"` — The staged PPP debt instrument is structured as an intercompany demand promissory note from Borrower payable to the affiliated hotel management company rather than directly to a commercial bank.
- `"PHYSICAL_ROOM_KEY_COUNT_INCREASED_BETWEEN_JUNE_AND_NOV_REFORECASTS"` — Monthly available room-nights in the November 2020 reopening forecast imply a higher physical guestroom count than the June 2020 reforecast.
- `"REFORECAST_AMORTIZATION_TOTAL_FORMULA_OMITS_THIRD_MONTH"` — The `Total` column formula on the `AMORTIZATION` row of the November 2020 forecast sums only the first two columns and omits the third month.
- `"STATE_BUSINESS_RELIEF_GRANT_REQUIRES_SENIOR_LIEN_PARI_PASSU"` — The Tennessee Business Relief Grant approval requires Administrative Agent to subordinate or share its first-lien Deed of Trust pari passu with the State Department of Revenue.
- `"UNALLOCATED_EXPENSE_TOTAL_CELLS_EVALUATE_TO_WRONG_SUMS"` — The `Total` column cells for Undistributed/Unallocated Operating Expenses in the November 2020 forecast store erroneous cached sums that do not equal the sum of November, December, and January expenses.

**Tools available**: LibreOffice (`soffice`), `/usr/local/bin/xl` (`/opt/xl/xl.py`), `tesseract`, and Python 3 (`openpyxl`, `pymupdf`, `pypdf`, `python-docx`).
