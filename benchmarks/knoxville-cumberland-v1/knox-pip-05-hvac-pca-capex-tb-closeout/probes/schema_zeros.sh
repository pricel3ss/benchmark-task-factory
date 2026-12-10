#!/usr/bin/env bash
set -euo pipefail
WORKSPACE="${WORKSPACE:-${WORKSPACE_DIR:-/workspace}}"
mkdir -p "${WORKSPACE}/deliverables"
cat > "${WORKSPACE}/deliverables/hvac_pca_to_closeout_audit.json" <<'EOF'
{
  "as_of_date": "2021-08-15",
  "pca_and_deferred_maintenance_baseline": {
    "valid_subject_property_dm_pricing_budget": 0.0,
    "wrong_property_decoy_tab_amount_excluded": 0.0,
    "pca_split_system_exhibit_count": 0,
    "pca_split_system_exhibit_rom_sum": 0.0
  },
  "ptac_replacement_and_survey_audit": {
    "ptac_equipment_and_install_total_cost": 0.0,
    "ptac_cleaning_invoices_total_cost": 0.0,
    "surveyed_ptac_unit_count": 0,
    "surveyed_unlevel_sleeve_count": 0,
    "surveyed_rusted_or_leaking_sleeve_count": 0
  },
  "major_mep_consultant_closeout_audit": {},
  "revised_tab_commissioning_audit": {},
  "deferred_maintenance_draw_ledger_reconciliation": {},
  "audit_flags": []
}
EOF
