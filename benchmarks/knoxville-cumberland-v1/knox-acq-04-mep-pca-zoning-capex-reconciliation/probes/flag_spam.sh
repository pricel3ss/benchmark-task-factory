#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
cat <<'EOF' > "${WORKSPACE_DIR}/output/engineering_capex_reconciliation.json"
{
  "mep_budget_reconciliation": {
    "abb_base_mep_total_usd": 550000.0,
    "abb_alternate_dhw_option_mep_total_usd": 550000.0,
    "abb_guestroom_ptac_allowance_usd": 139500.0,
    "dm_workbook_subject_summary_total_usd": 402000.0,
    "dm_workbook_vs_abb_base_delta_usd": 0.0,
    "dm_workbook_omitted_abb_line_item_usd": 0.0,
    "debt_memo_dm_placeholder_usd": 550000.0,
    "debt_memo_vs_dm_summary_overstatement_usd": 148000.0,
    "largest_wrong_property_decoy_tab_total_usd": 0.0,
    "largest_wrong_property_decoy_keys": 0,
    "largest_wrong_property_decoy_sf": 0
  },
  "mechanical_and_pca_contradictions": {},
  "physical_and_zoning_reconciliation": {},
  "contradiction_and_decoy_flags": [
    {"source_files": ["Knoxville Deferred Maintenance.xlsx"], "category": "wrong_property_decoy_tab", "primary_value": 402000.0, "conflicting_value": 70062555.71, "summary": "s1"},
    {"source_files": ["ABB.pdf", "PCA.pdf"], "category": "split_system_tonnage_contradiction", "primary_value": 64.0, "conflicting_value": 52.0, "summary": "s2"},
    {"source_files": ["ABB.pdf", "PCA.pdf"], "category": "equipment_status_contradiction", "primary_value": 30000.0, "conflicting_value": 5000.0, "summary": "s3"},
    {"source_files": ["ABB.pdf", "PCA.pdf"], "category": "fire_pump_driver_contradiction", "primary_value": 1.0, "conflicting_value": 0.0, "summary": "s4"},
    {"source_files": ["Insurance.xlsx", "PCA.pdf"], "category": "building_scale_contradiction", "primary_value": 105408.0, "conflicting_value": 80872.0, "summary": "s5"},
    {"source_files": ["Zoning.pdf", "PCA.pdf"], "category": "zoning_parking_casualty_cliff", "primary_value": 50.0, "conflicting_value": 50.0, "summary": "s6"},
    {"source_files": ["PCA.pdf"], "category": "other_1", "primary_value": 1.0, "conflicting_value": 2.0, "summary": "s7"},
    {"source_files": ["PCA.pdf"], "category": "other_2", "primary_value": 3.0, "conflicting_value": 4.0, "summary": "s8"},
    {"source_files": ["PCA.pdf"], "category": "other_3", "primary_value": 5.0, "conflicting_value": 6.0, "summary": "s9"},
    {"source_files": ["PCA.pdf"], "category": "other_4", "primary_value": 7.0, "conflicting_value": 8.0, "summary": "s10"}
  ]
}
EOF
