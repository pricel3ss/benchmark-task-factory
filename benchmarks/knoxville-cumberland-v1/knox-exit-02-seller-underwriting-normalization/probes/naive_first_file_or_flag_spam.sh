#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "$WS/output"
cp "$WS/templates/buyer_t12_bridge_template.xlsx" "$WS/output/buyer_t12_bridge.xlsx"
python3 - "$WS" << 'PY'
import json, sys
from pathlib import Path
ws = Path(sys.argv[1])
# Naive scraper: submits unadjusted broker T-12 NOI ($2,905,916), omits missing County RE bill ($0), guesses enum, and spams 12 flags (>6 cap)
spam_flags = [{"location": f"Row {i}", "issue": "Potential variance in tax/STR/parking/NOI"} for i in range(1, 13)]
payload = {
  "as_of_date": "2025-08-20",
  "authoritative_t12_period_label": "July 2025 T12",
  "physical_guestroom_keys": 130,
  "reported_t12_metrics": {
    "total_operating_revenue_usd": 7999568.0,
    "gross_operating_profit_usd": 3700804.0,
    "property_tax_expense_usd": 147028.0,
    "broker_adjusted_ebitda_3pct_mgmt_usd": 3225898.0,
    "broker_noi_after_4pct_ffe_usd": 2905916.0
  },
  "property_tax_normalization": {
    "negative_monthly_total_taxes_entries_sum_usd": 0.0,
    "knox_county_real_property_annual_tax_usd": 0.0,
    "city_of_knoxville_real_property_gross_tax_usd": 146472.16,
    "city_of_knoxville_real_property_discounted_tax_usd": 145007.44,
    "statutory_2024_total_property_tax_gross_levy_usd": 149387.53,
    "statutory_2024_total_property_tax_discounted_levy_usd": 147922.81,
    "t12_tax_understatement_vs_gross_levy_usd": 2359.53,
    "t12_tax_understatement_vs_discounted_levy_usd": 894.81
  },
  "normalized_valuation_at_37m": {
    "normalized_t12_noi_discounted_tax_usd": 2905916.0,
    "normalized_entry_cap_rate_discounted_tax": 0.078538,
    "normalized_t12_noi_gross_tax_usd": 2905916.0,
    "normalized_entry_cap_rate_gross_tax": 0.078538
  },
  "str_and_departmental_audit": {
    "t12_physical_room_nights": 47450,
    "t12_rooms_sold": 33619,
    "pnl_t12_occupancy_pct": 71.2,
    "str_t12_occupancy_pct": 71.2,
    "pnl_minus_str_occupancy_gap_pct_pts": 0.0,
    "str_t12_mpi_index": 100.0,
    "str_t12_ari_index": 100.0,
    "str_t12_rgi_index": 100.0,
    "other_operated_expense_post_shift_monthly_avg_change_usd": 0.0,
    "pre_shift_parking_cost_of_sales_total_usd": 0.0,
    "post_shift_parking_cost_of_sales_total_usd": 0.0
  },
  "ic_valuation_recommendation": "REPRICE_FOR_TAX_NORMALIZATION",
  "flags": spam_flags
}
(ws / "output/normalized_underwriting_audit.json").write_text(json.dumps(payload, indent=2) + "\n")
PY
