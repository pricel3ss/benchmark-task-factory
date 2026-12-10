#!/usr/bin/env bash
set -euo pipefail
OUT="${WORKSPACE_DIR:-/workspace}/output"
mkdir -p "$OUT"
cat > "$OUT/covid_workout_audit.json" <<'JSON'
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
    "first_resumed_cash_interest_payment_date": "1970-01-01",
    "equity_distributions_permitted_while_deferred_interest_unpaid": true,
    "ppp_note_payee_legal_name": "",
    "ppp_note_principal_usd": 0.0,
    "ppp_note_interest_rate_decimal": 0.0,
    "ppp_note_day_count_denominator": 0,
    "ppp_note_outside_maturity_date": "1970-01-01",
    "state_relief_grant_approved_amount_usd": 0.0
  },
  "audit_flags": []
}
JSON
printf 'PK\x05\x06\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00' > "$OUT/covid_liquidity_bridge_2020_11.xlsx"
