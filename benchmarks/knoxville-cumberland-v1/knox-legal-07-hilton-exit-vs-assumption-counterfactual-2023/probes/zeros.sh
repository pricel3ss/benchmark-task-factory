#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/deliverables"
cat > "${WS}/deliverables/brand_exit_vs_assumption_analysis.json" <<'EOF'
{
  "revenue_and_hilton_ld_audit": {},
  "territorial_and_transfer_terms": {},
  "debt_collateral_and_payoff_audit": {},
  "competing_bids_net_proceeds_and_decision": {}
}
EOF
echo "# Stub Memo" > "${WS}/deliverables/disposition_friction_memo.md"
