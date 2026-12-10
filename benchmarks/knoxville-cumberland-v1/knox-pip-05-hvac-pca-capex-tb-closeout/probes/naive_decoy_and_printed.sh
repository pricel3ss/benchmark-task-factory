#!/usr/bin/env bash
set -euo pipefail
WORKSPACE="${WORKSPACE:-${WORKSPACE_DIR:-/workspace}}"
mkdir -p "${WORKSPACE}/deliverables"
cat > "${WORKSPACE}/deliverables/hvac_pca_to_closeout_audit.json" <<'EOF'
{
  "as_of_date": "2021-08-15",
  "pca_and_deferred_maintenance_baseline": {
    "valid_subject_property_dm_pricing_budget": 492046.37,
    "wrong_property_decoy_tab_amount_excluded": 0.0,
    "pca_split_system_exhibit_count": 16,
    "pca_split_system_exhibit_rom_sum": 180000.0
  },
  "ptac_replacement_and_survey_audit": {
    "ptac_equipment_and_install_total_cost": 112047.26,
    "ptac_cleaning_invoices_total_cost": 6278.79,
    "surveyed_ptac_unit_count": 129,
    "surveyed_unlevel_sleeve_count": 0,
    "surveyed_rusted_or_leaking_sleeve_count": 0
  },
  "major_mep_consultant_closeout_audit": {
    "closeout_summary_project_budget": 165251.0,
    "closeout_equipment_section_subtotal": 63521.61,
    "closeout_installing_contractors_printed_subtotal": 60350.0,
    "closeout_installing_contractors_true_subtotal": 60350.0,
    "closeout_installing_contractors_omitted_line_amount": 0.0,
    "closeout_verified_14_invoice_total": 161635.35
  },
  "revised_tab_commissioning_audit": {},
  "deferred_maintenance_draw_ledger_reconciliation": {
    "cumulative_funded_dm_ledger_total": 354606.06,
    "true_hvac_and_dhw_funded_spend": 354606.06
  },
  "audit_flags": []
}
EOF
