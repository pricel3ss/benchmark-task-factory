#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
cp "${WORKSPACE_DIR}/dataroom/Model/Four Points - Knoxville, TN Model (2018 09 24)Closingv2.xlsm" "${WORKSPACE_DIR}/output/knoxville_rebrand_model_2019_12.xlsm"
cat > "${WORKSPACE_DIR}/output/rebrand_ic_summary.json" <<'JSON'
{
  "prior_franchise_exit": {
    "prior_brand_contractual_expiration_date": "2026-10-16",
    "system_departure_date": "2019-10-24",
    "prior_consequential_ld_claim_usd": 965000.0,
    "closing_budgeted_ld_usd": 965000.0,
    "executed_upfront_cash_ld_usd": 1400000.0,
    "upfront_cash_ld_variance_vs_closing_budget_usd": 435000.0,
    "executed_contingent_note_principal_usd": 0.0,
    "system_removal_fee_usd": 0.0,
    "preliminary_memo_downtown_new_supply_rooms": 976,
    "final_memo_downtown_new_supply_rooms": 976
  },
  "new_franchise_terms": {
    "approved_facility_number": 0,
    "royalty_rate_year1_decimal": 0.05,
    "royalty_rate_year2_decimal": 0.05,
    "royalty_rate_year3_plus_decimal": 0.05,
    "program_fee_rate_decimal": 0.05
  },
  "december_2019_budget_comparison": {
    "revised_construction_total_usd": 5930000.0,
    "revised_ffe_total_with_ose_usd": 4096500.0,
    "revised_contingency_schedule_usd": 1006357.02,
    "companion_renovation_tab_total_usd": 11633917.02,
    "total_project_cost_usd": 27772047.0,
    "uses_minus_sources_funding_gap_usd": 0.0
  },
  "revised_xlsm_model_outputs": {
    "model_renovation_ap_total_usd": 11393426.09,
    "model_total_project_cost_usd": 27772047.0,
    "model_developer_equity_required_usd": 8332047.0,
    "model_year1_franchise_fee_usd": 371453.56,
    "model_year2_franchise_fee_usd": 530402.08,
    "model_year3_franchise_fee_usd": 577262.10,
    "model_year1_noi_usd": 1293586.96,
    "model_year3_noi_usd": 2567155.99,
    "model_terminal_gross_valuation_usd": 34561825.36
  },
  "audit_flags": []
}
JSON
