#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
cat <<'EOF' > "${WORKSPACE_DIR}/output/engineering_capex_reconciliation.json"
{
  "mep_budget_reconciliation": {
    "abb_base_mep_total_usd": 402000.0,
    "abb_alternate_dhw_option_mep_total_usd": 522000.0,
    "abb_guestroom_ptac_allowance_usd": 116100.0,
    "dm_workbook_subject_summary_total_usd": 70504602.08,
    "dm_workbook_vs_abb_base_delta_usd": 70102602.08,
    "dm_workbook_omitted_abb_line_item_usd": 0.0,
    "debt_memo_dm_placeholder_usd": 550000.0,
    "debt_memo_vs_dm_summary_overstatement_usd": -69954602.08,
    "largest_wrong_property_decoy_tab_total_usd": 0.0,
    "largest_wrong_property_decoy_keys": 0,
    "largest_wrong_property_decoy_sf": 0
  },
  "mechanical_and_pca_contradictions": {},
  "physical_and_zoning_reconciliation": {},
  "contradiction_and_decoy_flags": []
}
EOF
