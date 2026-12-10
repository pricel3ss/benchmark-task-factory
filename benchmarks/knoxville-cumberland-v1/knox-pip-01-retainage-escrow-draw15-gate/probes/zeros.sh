#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/output"
cat > "${WS}/output/retainage_escrow_disbursement_gate.json" <<'EOF'
{
  "draw_form_vs_funded_audit": {},
  "ra_lin_pay_app_ledger": {},
  "retainage_escrow_waterfall": {},
  "lender_draw_12_disbursement_gate": {},
  "execution_and_compliance_defects": {}
}
EOF
