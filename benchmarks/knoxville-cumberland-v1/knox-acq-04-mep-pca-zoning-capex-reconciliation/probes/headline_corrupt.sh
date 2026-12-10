#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
cat <<'EOF' > "${WORKSPACE_DIR}/output/engineering_capex_reconciliation.json"
{
  "mep_budget_reconciliation": {
    "abb_base_mep_total_usd": 494000.0,
    "abb_alternate_dhw_option_mep_total_usd": 494000.0,
    "abb_guestroom_ptac_allowance_usd": 116100.0,
    "dm_workbook_subject_summary_total_usd": 402000.0,
    "dm_workbook_vs_abb_base_delta_usd": -92000.0,
    "dm_workbook_omitted_abb_line_item_usd": 500.0,
    "debt_memo_dm_placeholder_usd": 550000.0,
    "debt_memo_vs_dm_summary_overstatement_usd": 148000.0,
    "largest_wrong_property_decoy_tab_total_usd": 70062555.71,
    "largest_wrong_property_decoy_keys": 272,
    "largest_wrong_property_decoy_sf": 146707
  },
  "mechanical_and_pca_contradictions": {
    "abb_split_unit_count": 16,
    "abb_split_total_tons": 64.0,
    "abb_split_replacement_budget_usd": 162000.0,
    "pca_reported_split_unit_count": 14,
    "pca_reported_split_total_tons": 52.0,
    "pca_split_reserve_budget_usd": 72800.0,
    "split_system_tonnage_understatement_tons": 12.0,
    "split_system_budget_understatement_usd": 89200.0,
    "pca_immediate_repairs_total_usd": 5000.0,
    "pca_reserve_term_years": 12,
    "pca_uninflated_reserve_total_usd": 1678400.0,
    "pca_inflated_reserve_total_usd": 1904681.0,
    "pca_ptac_reserve_unit_count": 155,
    "abb_out_of_service_narrative_tag": "WH3",
    "abb_out_of_service_table_tag": "WH3",
    "abb_out_of_service_btu_input": 199000,
    "abb_fire_pump_driver_type": "diesel",
    "pca_reported_fire_pump_driver_type": "electric"
  },
  "physical_and_zoning_reconciliation": {
    "authoritative_story_count": 7,
    "pca_reported_story_count": 4,
    "insured_cope_square_feet": 105408,
    "pca_reported_gross_sf": 80872,
    "zoning_district_code": "O-1",
    "co_approved_room_count": 129,
    "partner_surveyed_total_parking_spaces": 82,
    "partner_first_floor_parking_spaces": 21,
    "partner_underground_parking_spaces": 57,
    "pca_reported_parking_spaces": 79,
    "kzo_minimum_required_parking_spaces": 129,
    "legal_nonconforming_parking_deficit_spaces": 47,
    "casualty_reconstruction_forfeiture_cliff_pct": 50.0,
    "casualty_repair_completion_deadline_years": 1
  },
  "contradiction_and_decoy_flags": []
}
EOF
