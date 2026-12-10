#!/usr/bin/env bash
set -euo pipefail
WORKSPACE="${WORKSPACE:-${WORKSPACE_DIR:-/workspace}}"
mkdir -p "${WORKSPACE}/deliverables"
cat > "${WORKSPACE}/deliverables/hvac_pca_to_closeout_audit.json" <<'EOF'
{
  "as_of_date": "2021-08-15",
  "pca_and_deferred_maintenance_baseline": {
    "valid_subject_property_dm_pricing_budget": 452000.0,
    "wrong_property_decoy_tab_amount_excluded": 40046.37
  },
  "ptac_replacement_and_survey_audit": {
    "ptac_equipment_and_install_total_cost": 112047.26,
    "surveyed_ptac_unit_count": 140
  },
  "major_mep_consultant_closeout_audit": {
    "closeout_installing_contractors_true_subtotal": 61912.5,
    "closeout_verified_14_invoice_total": 161635.34
  },
  "revised_tab_commissioning_audit": {
    "corridor_mau_design_cfm": 3360,
    "corridor_mau_actual_cfm": 3618,
    "corridor_mau_variance_cfm": 258,
    "corridor_rtu_design_total_cfm": 3400,
    "corridor_rtu_actual_total_cfm": 3127,
    "kitchen_hood_exhaust_design_cfm": 4200,
    "kitchen_hood_exhaust_actual_cfm": 1802,
    "kitchen_hood_exhaust_variance_cfm": -2398,
    "kitchen_hood_makeup_design_cfm": 0,
    "kitchen_hood_makeup_actual_cfm": 0,
    "kitchen_hood_makeup_variance_cfm": 0,
    "corridor_mau_and_rtu_balancing_dampers_present": true
  },
  "deferred_maintenance_draw_ledger_reconciliation": {
    "cumulative_funded_dm_ledger_total": 354606.06
  },
  "audit_flags": []
}
EOF
