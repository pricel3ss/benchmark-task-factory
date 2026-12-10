#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
cp "${WORKSPACE_DIR}/templates/Settlement_Workpaper_Template.xlsx" "${WORKSPACE_DIR}/output/closing_settlement_workpaper.xlsx"
cat > "${WORKSPACE_DIR}/output/pre_closing_settlement_schedule.json" << 'EOF'
{
  "deal_terms_and_allocation": {},
  "broker_fee_reconciliation": {},
  "property_tax_proration_2025": {},
  "senior_debt_payoff_cadence": {},
  "settlement_summary_and_governance": {
    "curative_and_conflict_flags": [],
    "escrow_release_recommendation": "AUTHORIZE_WITH_CURATIVE_ADJUSTMENTS"
  }
}
EOF
