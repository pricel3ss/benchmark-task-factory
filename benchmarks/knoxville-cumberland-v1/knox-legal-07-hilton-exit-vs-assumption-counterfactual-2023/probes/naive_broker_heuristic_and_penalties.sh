#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/deliverables"
cat > "${WS}/deliverables/brand_exit_vs_assumption_analysis.json" <<'EOF'
{
  "revenue_and_hilton_ld_audit": {
    "fy2021_gross_rooms_revenue_usd": 3138598.0,
    "fy2022_gross_rooms_revenue_usd": 5096688.0,
    "trailing_24m_gross_rooms_revenue_usd": 8235286.0,
    "broker_36m_t12_ramped_combined_ld_usd": 1223205.12,
    "broker_36m_t12_unramped_combined_ld_usd": 1376105.76,
    "broker_36m_t12_ramp_spread_usd": 152900.64,
    "contractual_hilton_ld_multiplier_months": 36,
    "contractual_unramped_royalty_rate_pct": 9.0,
    "contractual_avg_monthly_royalty_base_usd": 38225.16,
    "contractual_hilton_termination_ld_usd": 1376105.76,
    "broker_unramped_vs_contractual_ld_variance_usd": 0.0
  },
  "territorial_and_transfer_terms": {
    "restricted_area_radius_miles": 3.0,
    "restricted_area_applies_solely_to_tapestry_brand": false,
    "restricted_area_expiration_date": "2039-02-06",
    "restricted_area_remaining_days_from_t0": 5866,
    "transferee_change_of_ownership_application_fee_usd": 75000.0,
    "seller_paid_hilton_pip_preparation_fee_usd": 0.0
  },
  "debt_collateral_and_payoff_audit": {
    "mod4_effective_date": "2023-01-06",
    "mod4_released_non_nfip_personal_property_ffe": false,
    "cadence_prepayment_makewhole_pct": 1.0,
    "cadence_prepayment_makewhole_fee_usd": 202264.50,
    "senior_loan_accrued_interest_usd": 13853.73,
    "senior_loan_total_payoff_at_closing_usd": 20443318.23,
    "marriott_note_property_lien_payoff_required_at_sale_usd": 950000.0
  },
  "competing_bids_net_proceeds_and_decision": {
    "offer_a_net_seller_equity_proceeds_usd": 9390825.99,
    "offer_b_net_seller_equity_proceeds_usd": 9584931.77,
    "offer_a_minus_offer_b_net_proceeds_spread_usd": -194105.78,
    "recommended_bid": "OFFER_B_HILTON_ASSUMPTION",
    "friction_audit_flags": [
      "MARRIOTT_NOTE_PROPERTY_LIEN_PAYOFF_REQUIRED",
      "SENIOR_LOAN_PREPAYMENT_PENALTY_APPLICABLE"
    ]
  }
}
EOF
cat > "${WS}/deliverables/disposition_friction_memo.md" <<'EOF'
## 1. Executive Summary & Optimal Bid Recommendation
Naive broker heuristic recommends OFFER_B_HILTON_ASSUMPTION.
## 2. Franchise Termination Liquidated Damages vs. Broker Heuristic Audit
Assumes 36x 9% = $1,376,105.76.
## 3. Restricted Area Exclusivity Cliff & Change of Ownership Transfer Economics
Assumes $75,000 fee.
## 4. Senior Loan Prepayment, Mod #4 Collateral State & Marriott Note Lien Analysis
Deducts 1% penalty and $950,000 Marriott Note.
EOF
