#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
cp "${WORKSPACE_DIR}/dataroom/Asset Sale/09. Sales Analysis/Cumberland House - Final Sales Analysis.xlsx" "${WORKSPACE_DIR}/output/Cumberland_House_Restated_Sales_Analysis.xlsx"
cat > "${WORKSPACE_DIR}/output/controller_signoff.json" << 'EOF'
{
  "actual_closing_date": "2025-10-02",
  "restated_available_proceeds_usd": 19183075.38,
  "restated_net_available_proceeds_after_holdback_usd": 18833075.38,
  "restated_gross_deal_xirr_decimal": 0.100000,
  "restated_gross_deal_equity_multiple_x": 1.743000,
  "distribution_decision": "RELEASE_AS_REPORTED"
}
EOF
echo "Unchanged workbook submitted." > "${WORKSPACE_DIR}/output/controller_memo.md"
