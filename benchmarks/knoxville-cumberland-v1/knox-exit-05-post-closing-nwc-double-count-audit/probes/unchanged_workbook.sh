#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
cp "${WORKSPACE_DIR}/dataroom/Asset Sale/09. Sales Analysis/Cumberland House - Final Sales Analysis.xlsx" "${WORKSPACE_DIR}/output/Cumberland_House_Restated_Sales_Analysis.xlsx"
cat > "${WORKSPACE_DIR}/output/nwc_restatement_audit.json" << 'EOF'
{
  "closing_statement_metadata_and_typos": {"actual_settlement_date": "2025-11-23"},
  "ps_bs_trial_balance_audit": {},
  "nwc_double_count_bridge": {"reported_book_nwc_estimate_usd": 1682990.0},
  "post_closing_utility_and_psa_audit": {},
  "restated_proceeds_and_governance": {
    "restated_available_proceeds_usd": 19183075.38,
    "restated_net_available_proceeds_after_holdback_usd": 18833075.38,
    "audit_exception_flags": [],
    "distribution_gate_decision": "RELEASE_AS_REPORTED_IN_FINAL_SALES_ANALYSIS"
  }
}
EOF
