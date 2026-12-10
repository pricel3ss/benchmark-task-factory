#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/output"
cat > "${WS}/output/ose_preopening_reconciliation.json" <<'EOF'
{
  "preopening_tracker_eligibility_and_reclassification": {},
  "payment_channel_and_prior_draw_reconciliation": {},
  "draw14_draft_to_final_and_zip_reconciliation": {},
  "audit_flags": []
}
EOF
