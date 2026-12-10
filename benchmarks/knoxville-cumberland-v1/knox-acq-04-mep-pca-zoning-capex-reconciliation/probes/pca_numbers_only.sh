#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
cat <<'EOF' > "${WORKSPACE_DIR}/output/engineering_capex_reconciliation.json"
{
  "mep_budget_reconciliation": {
    "abb_base_mep_total_usd": 72800.0,
    "abb_alternate_dhw_option_mep_total_usd": 72800.0,
    "abb_guestroom_ptac_allowance_usd": 139500.0,
    "dm_workbook_subject_summary_total_usd": 402000.0,
    "dm_workbook_vs_abb_base_delta_usd": 329200.0,
    "dm_workbook_omitted_abb_line_item_usd": 0.0,
    "debt_memo_dm_placeholder_usd": 550000.0,
    "debt_memo_vs_dm_summary_overstatement_usd": 148000.0,
    "largest_wrong_property_decoy_tab_total_usd": 0.0,
    "largest_wrong_property_decoy_keys": 0,
    "largest_wrong_property_decoy_sf": 0
  },
  "mechanical_and_pca_contradictions": {
    "abb_split_unit_count": 14,
    "abb_split_total_tons": 52.0,
    "abb_split_replacement_budget_usd": 72800.0,
    "pca_reported_split_unit_count": 14,
    "pca_reported_split_total_tons": 52.0,
    "pca_split_reserve_budget_usd": 72800.0,
    "split_system_tonnage_understatement_tons": 0.0,
    "split_system_budget_understatement_usd": 0.0,
    "pca_immediate_repairs_total_usd": 5000.0,
    "pca_reserve_term_years": 12,
    "pca_uninflated_reserve_total_usd": 1678400.0,
    "pca_inflated_reserve_total_usd": 1904681.0,
    "pca_ptac_reserve_unit_count": 155,
    "abb_out_of_service_narrative_tag": "RTU1",
    "abb_out_of_service_table_tag": "RTU1",
    "abb_out_of_service_btu_input": 0,
    "abb_fire_pump_driver_type": "electric",
    "pca_reported_fire_pump_driver_type": "electric"
  },
  "physical_and_zoning_reconciliation": {
    "authoritative_story_count": 4,
    "pca_reported_story_count": 4,
    "insured_cope_square_feet": 80872,
    "pca_reported_gross_sf": 80872,
    "zoning_district_code": "C-2",
    "co_approved_room_count": 129,
    "partner_surveyed_total_parking_spaces": 79,
    "partner_first_floor_parking_spaces": 0,
    "partner_underground_parking_spaces": 79,
    "pca_reported_parking_spaces": 79,
    "kzo_minimum_required_parking_spaces": 129,
    "legal_nonconforming_parking_deficit_spaces": 50,
    "casualty_reconstruction_forfeiture_cliff_pct": 0.0,
    "casualty_repair_completion_deadline_years": 0
  },
  "contradiction_and_decoy_flags": []
}
EOF
