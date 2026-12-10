#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
cp "${WORKSPACE_DIR}/templates/Settlement_Workpaper_Template.xlsx" "${WORKSPACE_DIR}/output/closing_settlement_workpaper.xlsx"
cat > "${WORKSPACE_DIR}/output/pre_closing_settlement_schedule.json" << 'EOF'
{
  "deal_terms_and_allocation": {
    "gross_purchase_price_usd": 37000000.0,
    "tn_recordation_transfer_tax_usd": 136900.0,
    "tn_recordation_transfer_tax_payer": "SELLER"
  },
  "property_tax_proration_2025": {
    "seller_proration_days": 275,
    "tax_year_days": 365,
    "total_seller_tax_proration_debit_discounted_city_usd": 192102.50
  },
  "senior_debt_payoff_cadence": {
    "total_payoff_wire_for_2025_10_03_receipt_usd": 19124547.30
  },
  "settlement_summary_and_governance": {
    "curative_and_conflict_flags": [
      "BROKER_COMMISSION_RATE_CONFLICT",
      "ESCROW_AGENT_DESIGNATION_CONFLICT",
      "INTERNAL_MEMO_DATE_ANACHRONISM",
      "POST_INSPECTION_DEPOSIT_SUPERSEDED",
      "WIRE_CUTOFF_PER_DIEM_ADJUSTMENT",
      "CORPORATE_CONSENT_UNDATED",
      "LOAN_PREPAYMENT_MAKEWHOLE_APPLICABLE",
      "SELLER_RECORDATION_TAX_DEDUCTION"
    ],
    "escrow_release_recommendation": "AUTHORIZE_WITH_CURATIVE_ADJUSTMENTS"
  }
}
EOF
