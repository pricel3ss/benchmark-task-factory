#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/output"
cat > "${WS}/output/knoxville_lifecycle_postmortem.json" <<'EOF'
{
  "lifecycle_hold_timing_and_debt_trajectory": {
    "exact_acquisition_to_exit_hold_days": 2610,
    "exact_acquisition_to_exit_hold_years_act365": 7.1507,
    "sales_analysis_vs_closing_hold_days_delta": 23,
    "hold_extension_beyond_5yr_base_days": 784,
    "days_acquisition_to_marriott_note_execution": 447,
    "days_acquisition_to_mod5_extension": 1812,
    "days_mod5_extension_to_exit": 798,
    "days_marriott_note_maturity_to_exit": 0,
    "debt_net_funded_expansion_close_to_mod1_usd": 12453626.40,
    "debt_deleveraging_mod1_peak_to_mod5_usd": 1319655.97,
    "debt_net_paydown_mod5_to_exit_wire_usd": 884800.15,
    "debt_total_paydown_mod1_peak_to_exit_wire_usd": 2204456.12,
    "senior_rate_change_acq_to_mod5_bps": 150.0,
    "acq_closing_funded_ltv_decimal": 0.588001,
    "exit_wire_payoff_to_gross_sale_ltv_decimal": 0.516973,
    "lifecycle_closing_ltv_change_bps": -710.28
  },
  "equity_basis_evolution_and_underwriting_attribution": {
    "uw_2018_to_2019_renovation_cost_change_usd": 2037935.55,
    "uw_2018_to_2019_equity_requirement_change_usd": 2037935.55,
    "uw_2018_to_2019_levered_irr_change_bps": -654.31,
    "uw_2018_to_2019_moic_change_x": -0.5343,
    "peak_cumulative_net_equity_outlay_usd": 10685331.21,
    "peak_cumulative_net_equity_outlay_date": "2020-03-31",
    "equity_capital_call_entries_count": 14,
    "pre_exit_distribution_entries_count": 11,
    "gross_equity_variance_vs_2018_uw_usd": 4242284.21,
    "gross_equity_variance_vs_2018_uw_pct": 50.9153,
    "peak_net_equity_variance_vs_2018_uw_usd": 2353284.21,
    "peak_net_equity_variance_vs_2019_uw_usd": 315348.67,
    "pre_exit_distribution_recovery_ratio_decimal": 0.245817,
    "gross_sale_price_appreciation_acq_to_exit_usd": 21900000.00,
    "gross_sale_price_appreciation_per_operating_key_usd": 168461.54,
    "exit_price_variance_vs_2018_5yr_uw_usd": 2438174.64,
    "exit_price_variance_vs_2018_7yr_uw_usd": 1901987.59,
    "july2025_t12_rev_vs_2018_yr7_uw_usd": 373221.05,
    "reported_vs_2018_uw_xirr_spread_bps": -1553.36,
    "reported_vs_2019_uw_xirr_spread_bps": -899.04,
    "reported_vs_2018_uw_moic_spread_x": -0.9032,
    "reported_vs_2019_uw_moic_spread_x": -0.3689
  },
  "operating_transformation_and_exit_path_comparison": {
    "str_adr_lift_2019_to_jul2025_usd": 0.0,
    "str_adr_lift_2019_to_jul2025_pct": 0.0,
    "str_revpar_lift_2019_to_jul2025_usd": 0.0,
    "str_revpar_lift_2019_to_jul2025_pct": 0.0,
    "str_rgi_change_2019_to_jul2025_pts": 0.0,
    "pnl_revenue_growth_2021_to_jul2025_usd": 4240853.00,
    "pnl_revenue_growth_2021_to_jul2025_pct": 112.8272,
    "pnl_noi_growth_2021_to_jul2025_usd": 1694825.00,
    "pnl_2021_to_2024_revenue_cagr_pct": 29.2485,
    "exit_price_recovery_vs_2022_abort_usd": 8000000.00,
    "exit_price_premium_vs_2024_dst_fund2_usd": 3150000.00,
    "net_equity_profit_swing_2022_abort_to_2025_exit_usd": 13027559.34,
    "xirr_swing_2022_abort_to_2025_exit_bps": 1991.49,
    "moic_swing_2022_abort_to_2025_exit_x": 1.0492
  },
  "cross_era_audit_flags": [
    {"code": "ABORTED_2022_SALE_SUB_1X_RECOVERY_SWING", "metric_value": 13027559.34, "evidence": "spam flag"},
    {"code": "EXIT_BEAT_UNDERWRITTEN_PRICE_BUT_MISSED_IRR", "metric_value": 2438174.64, "evidence": "spam flag"},
    {"code": "EXIT_WIRE_EXCEEDED_2018_SENIOR_COMMITMENT", "metric_value": 0.0, "evidence": "spam decoy"},
    {"code": "HOLD_PERIOD_STATED_FROM_FORMATION_NOT_CLOSING", "metric_value": 23.0, "evidence": "spam flag"},
    {"code": "KEY_COUNT_DRIFT_LEGACY_VS_OPERATING", "metric_value": 1.0, "evidence": "spam flag"},
    {"code": "MARRIOTT_NOTE_UNPAID_PAST_EXIT_CLOSING", "metric_value": 0.0, "evidence": "spam decoy"},
    {"code": "PEAK_NET_EQUITY_EXCEEDED_BOTH_2018_AND_2019_UW", "metric_value": 315348.67, "evidence": "spam flag"},
    {"code": "REBRAND_2019_MODEL_LOWERED_RENOVATION_COST", "metric_value": 0.0, "evidence": "spam decoy"},
    {"code": "STR_ADR_EXPANSION_WITH_RGI_CONTRACTION", "metric_value": 70.57, "evidence": "spam flag"},
    {"code": "T12_REVENUE_FELL_BELOW_2018_YEAR7_FORECAST", "metric_value": 0.0, "evidence": "spam decoy"}
  ]
}
EOF
