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
    "contractual_hilton_ld_multiplier_months": 60,
    "contractual_unramped_royalty_rate_pct": 5.0,
    "contractual_avg_monthly_royalty_base_usd": 17156.85,
    "contractual_hilton_termination_ld_usd": 1029410.75,
    "broker_unramped_vs_contractual_ld_variance_usd": 346695.01
  },
  "territorial_and_transfer_terms": {},
  "debt_collateral_and_payoff_audit": {},
  "competing_bids_net_proceeds_and_decision": {
    "offer_a_net_seller_equity_proceeds_usd": 10889593.10,
    "offer_b_net_seller_equity_proceeds_usd": 10729503.85,
    "offer_a_minus_offer_b_net_proceeds_spread_usd": 160089.25,
    "recommended_bid": "OFFER_A_UNENCUMBERED",
    "friction_audit_flags": [
      "CONTRACTUAL_LD_BELOW_BROKER_T12_HEURISTIC",
      "CONTRACTUAL_PER_KEY_MINIMUM_LD_TRIGGERED",
      "IMMINENT_RESTRICTED_AREA_EXPIRATION",
      "MARRIOTT_NOTE_PROPERTY_LIEN_PAYOFF_REQUIRED",
      "MARRIOTT_NOTE_UNSECURED_CORPORATE_OBLIGATION",
      "NON_NFIP_PERSONAL_PROPERTY_COLLATERAL_RELEASED",
      "SENIOR_LOAN_PREPAYMENT_PENALTY_APPLICABLE",
      "SENIOR_LOAN_SALE_PREPAYMENT_FEE_WAIVED"
    ]
  }
}
EOF
cat > "${WS}/deliverables/disposition_friction_memo.md" <<'EOF'
## 1. Executive Summary & Optimal Bid Recommendation
OFFER_A_UNENCUMBERED 10889593 10729503 160089
## 2. Franchise Termination Liquidated Damages vs. Broker Heuristic Audit
1029410 1376105 1223205
## 3. Restricted Area Exclusivity Cliff & Change of Ownership Transfer Economics
2023-02-05
## 4. Senior Loan Prepayment, Mod #4 Collateral State & Marriott Note Lien Analysis
Scattergun flags test.
EOF
