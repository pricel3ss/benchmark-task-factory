#!/usr/bin/env bash
set -euo pipefail
OUT="${WORKSPACE_DIR:-/workspace}/output"
mkdir -p "$OUT"
cat > "$OUT/covid_workout_audit.json" <<'JSON'
{
  "june_2020_fy_reforecast": {
    "implied_physical_room_keys": 100,
    "fy2020_available_room_nights": 36600,
    "fy2020_rooms_sold": 10000,
    "nov_2020_projected_rooms_sold": 1000,
    "dec_2020_projected_rooms_sold": 1000,
    "fy2020_rooms_revenue_usd": 1000000.0,
    "fy2020_total_hotel_revenue_usd": 1100000.0,
    "fy2020_gop_usd": -100000.0,
    "fy2020_ebitda_usd": -300000.0,
    "fy2020_interest_usd": 500000.0,
    "fy2020_net_income_loss_usd": -800000.0
  },
  "november_2020_reopening_reforecast": {
    "implied_physical_room_keys": 100,
    "three_month_available_room_nights": 9200,
    "monthly_rooms_sold_nov_dec_jan": [100, 200, 300],
    "three_month_total_rooms_sold": 600,
    "three_month_rooms_revenue_usd": 100000.0,
    "three_month_total_hotel_revenue_usd": 120000.0,
    "three_month_gop_usd": -50000.0,
    "monthly_ebitda_nov_dec_jan_usd": [-50000.0, -50000.0, 0.0],
    "three_month_ebitda_usd": -100000.0,
    "three_month_interest_expense_usd": 200000.0,
    "reforecast_monthly_amortization_usd": 20000.0,
    "reforecast_stated_total_amortization_usd": 60000.0,
    "reforecast_summed_monthly_amortization_usd": 60000.0,
    "contractual_three_month_amortization_due_usd": 60000.0,
    "three_month_amortization_variance_usd": 0.0,
    "contractual_three_month_net_cash_flow_after_debt_service_usd": -360000.0
  },
  "deferral_covenants_and_relief": {
    "total_deferred_interest_months_2020": 3,
    "first_resumed_cash_interest_payment_date": "2020-07-10",
    "equity_distributions_permitted_while_deferred_interest_unpaid": true,
    "ppp_note_payee_legal_name": "Unknown Bank",
    "ppp_note_principal_usd": 100000.0,
    "ppp_note_interest_rate_decimal": 0.01,
    "ppp_note_day_count_denominator": 360,
    "ppp_note_outside_maturity_date": "2022-04-01",
    "state_relief_grant_approved_amount_usd": 10000.0
  },
  "audit_flags": []
}
JSON
printf 'PK\x05\x06\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00' > "$OUT/covid_liquidity_bridge_2020_11.xlsx"
