#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/output"
cat > "${WS}/output/ffe_closeout_and_tax_audit.json" <<'EOF'
{
  "purchasing_agent_closeout_and_cash_reconciliation": {},
  "freight_and_tennessee_use_tax_drift_audit": {},
  "casualty_bankruptcy_and_architect_error_audit": {},
  "flooring_takeoff_and_warehouse_overrun_audit": {}
}
EOF
