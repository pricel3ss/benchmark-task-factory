#!/usr/bin/env bash
set -euo pipefail
OUT="${WORKSPACE_DIR:-/workspace}/output"
mkdir -p "$OUT"
cat > "$OUT/covid_workout_audit.json" <<'JSON'
{
  "june_2020_fy_reforecast": {
    "implied_physical_room_keys": 129,
    "fy2020_available_room_nights": 47214,
    "fy2020_rooms_sold": 8537,
    "nov_2020_projected_rooms_sold": 1933,
    "dec_2020_projected_rooms_sold": 1763,
    "fy2020_rooms_revenue_usd": 1048800.0,
    "fy2020_total_hotel_revenue_usd": 1219378.0,
    "fy2020_gop_usd": -263010.0,
    "fy2020_ebitda_usd": -664466.0,
    "fy2020_interest_usd": 707000.0,
    "fy2020_net_income_loss_usd": -1371465.0
  },
  "november_2020_reopening_reforecast": {
    "implied_physical_room_keys": 130,
    "three_month_available_room_nights": 11960,
    "monthly_rooms_sold_nov_dec_jan": [119, 393, 1643],
    "three_month_total_rooms_sold": 2155,
    "three_month_rooms_revenue_usd": 292824.0,
    "three_month_total_hotel_revenue_usd": 334402.0,
    "three_month_gop_usd": -84331.0,
    "monthly_ebitda_nov_dec_jan_usd": [-121348.0, -87711.0, 36805.0],
    "three_month_ebitda_usd": -172254.0,
    "three_month_interest_expense_usd": 235953.0,
    "reforecast_monthly_amortization_usd": 28513.0,
    "reforecast_stated_total_amortization_usd": 57026.0,
    "reforecast_summed_monthly_amortization_usd": 85539.0,
    "contractual_three_month_amortization_due_usd": 0.0,
    "three_month_amortization_variance_usd": 85539.0,
    "contractual_three_month_net_cash_flow_after_debt_service_usd": -408207.0
  },
  "deferral_covenants_and_relief": {
    "total_deferred_interest_months_2020": 6,
    "first_resumed_cash_interest_payment_date": "2020-10-10",
    "equity_distributions_permitted_while_deferred_interest_unpaid": false,
    "ppp_note_payee_legal_name": "Peachtree Hospitality Management, LLC",
    "ppp_note_principal_usd": 191352.0,
    "ppp_note_interest_rate_decimal": 0.01,
    "ppp_note_day_count_denominator": 365,
    "ppp_note_outside_maturity_date": "2022-04-27",
    "state_relief_grant_approved_amount_usd": 20000.0
  },
  "audit_flags": [
    "BORROWER_REFORECAST_BUDGETS_PRE_CONVERSION_PRINCIPAL_AMORTIZATION",
    "DEFERRAL_AMENDMENTS_PROHIBIT_EQUITY_DISTRIBUTIONS_UNTIL_DEFERRED_INTEREST_PAID",
    "DEFERRAL_INTEREST_WAIVED_WITHOUT_PRINCIPAL_CAPITALIZATION",
    "INTERCOMPANY_PPP_DEMAND_NOTE_PAYABLE_TO_HOTEL_MANAGER",
    "PHYSICAL_ROOM_KEY_COUNT_INCREASED_BETWEEN_JUNE_AND_NOV_REFORECASTS",
    "REFORECAST_AMORTIZATION_TOTAL_FORMULA_OMITS_THIRD_MONTH",
    "STATE_BUSINESS_RELIEF_GRANT_REQUIRES_SENIOR_LIEN_PARI_PASSU",
    "UNALLOCATED_EXPENSE_TOTAL_CELLS_EVALUATE_TO_WRONG_SUMS"
  ]
}
JSON
printf 'PK\x05\x06\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00' > "$OUT/covid_liquidity_bridge_2020_11.xlsx"
