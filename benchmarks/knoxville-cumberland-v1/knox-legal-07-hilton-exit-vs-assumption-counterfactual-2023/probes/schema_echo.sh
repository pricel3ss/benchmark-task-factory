#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/deliverables"
cat > "${WS}/deliverables/brand_exit_vs_assumption_analysis.json" <<'EOF'
{
  "revenue_and_hilton_ld_audit": {
    "fy2021_gross_rooms_revenue_usd": 0.0,
    "fy2022_gross_rooms_revenue_usd": 0.0,
    "trailing_24m_gross_rooms_revenue_usd": 0.0,
    "broker_36m_t12_ramped_combined_ld_usd": 0.0,
    "broker_36m_t12_unramped_combined_ld_usd": 0.0,
    "broker_36m_t12_ramp_spread_usd": 0.0,
    "contractual_hilton_ld_multiplier_months": 0,
    "contractual_unramped_royalty_rate_pct": 0.0,
    "contractual_avg_monthly_royalty_base_usd": 0.0,
    "contractual_hilton_termination_ld_usd": 0.0,
    "broker_unramped_vs_contractual_ld_variance_usd": 0.0
  },
  "territorial_and_transfer_terms": {
    "restricted_area_radius_miles": 0.0,
    "restricted_area_applies_solely_to_tapestry_brand": false,
    "restricted_area_expiration_date": "",
    "restricted_area_remaining_days_from_t0": 0,
    "transferee_change_of_ownership_application_fee_usd": 0.0,
    "seller_paid_hilton_pip_preparation_fee_usd": 0.0
  },
  "debt_collateral_and_payoff_audit": {
    "mod4_effective_date": "",
    "mod4_released_non_nfip_personal_property_ffe": false,
    "cadence_prepayment_makewhole_pct": 0.0,
    "cadence_prepayment_makewhole_fee_usd": 0.0,
    "senior_loan_accrued_interest_usd": 0.0,
    "senior_loan_total_payoff_at_closing_usd": 0.0,
    "marriott_note_property_lien_payoff_required_at_sale_usd": 0.0
  },
  "competing_bids_net_proceeds_and_decision": {
    "offer_a_net_seller_equity_proceeds_usd": 0.0,
    "offer_b_net_seller_equity_proceeds_usd": 0.0,
    "offer_a_minus_offer_b_net_proceeds_spread_usd": 0.0,
    "recommended_bid": "",
    "friction_audit_flags": []
  }
}
EOF
cat > "${WS}/deliverables/disposition_friction_memo.md" <<'EOF'
## 1. Executive Summary & Optimal Bid Recommendation
Schema echo.
## 2. Franchise Termination Liquidated Damages vs. Broker Heuristic Audit
Schema echo.
## 3. Restricted Area Exclusivity Cliff & Change of Ownership Transfer Economics
Schema echo.
## 4. Senior Loan Prepayment, Mod #4 Collateral State & Marriott Note Lien Analysis
Schema echo.
EOF
