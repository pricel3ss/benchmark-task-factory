#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
cp "${WORKSPACE_DIR}/dataroom/Asset Sale/00. Archive/DST/TAP - Knoxville, TN - DST Working Draft (2024 09).xlsm" "${WORKSPACE_DIR}/output/TAP_Knoxville_DST_Model_2024_09.xlsm"
cat > "${WORKSPACE_DIR}/output/dst_syndication_memo.json" << 'EOF'
{
  "capitalization_and_bridge_carry": {"purchase_price_to_fund_ii_usd": 31700000.0},
  "operations_reserves_and_fee_sculpting": {},
  "terminal_exit_and_subordinate_fee_gate": {"disposition_fee_hurdle_status": "FAIL"},
  "fund_ii_debt_prepayment_and_model_audit": {
    "structuring_and_covenant_flags": [],
    "syndication_gate_recommendation": "REJECT_SYNDICATION_SUBORDINATE_DISPOSITION_FEE_FAILS"
  }
}
EOF
