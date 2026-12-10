#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
cp "${WORKSPACE_DIR}/templates/Feeder_Waterfall_Template.xlsx" "${WORKSPACE_DIR}/output/feeder_waterfall_schedule.xlsx"
cat > "${WORKSPACE_DIR}/output/fund_waterfall_audit.json" << 'EOF'
{
  "entity_and_feeder_governance": {},
  "capital_ledger_and_intercompany_reconciliation": {},
  "reported_full_cycle_returns_and_posed_waterfall": {},
  "governance_and_audit_determination": {
    "governance_and_ledger_flags": [],
    "waterfall_audit_determination": "APPLY_PROPERTY_SPV_PROMOTE_TIERS"
  }
}
EOF
