#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/output"
cat > "${WS}/output/signage_zoning_and_buyout_audit.json" <<'EOF'
{
  "geometry_and_zoning_audit": {},
  "structural_hoist_and_outdated_contract_audit": {},
  "primary_sign_vendor_split_and_deposit_audit": {},
  "multi_ledger_signage_spend_reconciliation": {
    "exterior_signage_draw_ledger_paid_total_usd": 69871.8,
    "exterior_signage_interim_budget_invoiced_total_usd": 69871.8,
    "exterior_signage_interim_budget_overstatement_usd": 0.0,
    "exterior_signage_interim_budget_contracted_total_usd": 69871.8,
    "exterior_signage_contracted_minus_paid_gap_usd": 0.0,
    "temporary_gobo_projection_total_paid_usd": 4352.84,
    "signage_demolition_vendor_paid_usd": 3560.0,
    "uncollected_temporary_signage_credit_usd": 0.0,
    "interior_signage_draw_ledger_paid_total_usd": 51041.32,
    "cross_ledger_gc_front_desk_sign_install_usd": 0.0,
    "cross_ledger_branding_consultant_signage_co_usd": 0.0
  }
}
EOF
