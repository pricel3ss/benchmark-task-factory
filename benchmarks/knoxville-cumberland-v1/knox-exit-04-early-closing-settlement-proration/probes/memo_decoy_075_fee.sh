#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
cp "${WORKSPACE_DIR}/templates/Settlement_Workpaper_Template.xlsx" "${WORKSPACE_DIR}/output/closing_settlement_workpaper.xlsx"
cat > "${WORKSPACE_DIR}/output/pre_closing_settlement_schedule.json" << 'EOF'
{
  "deal_terms_and_allocation": {
    "seller_entity": "PHVIF II Knoxville, LLC",
    "purchaser_entity": "The 9 Group",
    "escrow_title_company": "First American Title Company",
    "psa_effective_date": "2024-08-12",
    "accelerated_closing_date": "2025-10-02",
    "cutoff_date": "2025-10-02",
    "gross_purchase_price_usd": 37000000.0,
    "irc_1060_real_property_allocation_usd": 37000000.0,
    "irc_1060_ffe_personal_property_allocation_usd": 0.0,
    "tn_recordation_transfer_tax_usd": 136900.0,
    "tn_recordation_transfer_tax_payer": "SELLER",
    "earnest_money_posted_at_early_close_usd": 870000.0,
    "additional_deposit_bypassed_usd": 0.0
  },
  "broker_fee_reconciliation": {
    "authoritative_broker_name": "Hodges Ward Elliott",
    "authoritative_fee_rate_decimal": 0.0075,
    "authoritative_fee_usd": 277500.0,
    "internal_memo_fee_rate_decimal": 0.0075,
    "internal_memo_fee_usd": 277500.0,
    "broker_fee_variance_usd": 0.0
  },
  "property_tax_proration_2025": {},
  "senior_debt_payoff_cadence": {},
  "settlement_summary_and_governance": {
    "pre_operational_net_seller_proceeds_usd": 17404202.07,
    "curative_and_conflict_flags": [],
    "escrow_release_recommendation": "AUTHORIZE_PER_INTERNAL_CONTRACT_REQUEST_MEMO"
  }
}
EOF
