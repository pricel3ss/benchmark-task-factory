#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/output"
cat > "${WS}/output/knoxville_lifecycle_postmortem.json" <<'EOF'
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
EOF
