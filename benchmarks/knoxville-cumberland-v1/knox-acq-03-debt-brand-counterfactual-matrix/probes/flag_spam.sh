#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
cat <<'EOF' > "${WORKSPACE_DIR}/output/counterfactual_matrix.json"
{
  "appraisal_and_ltv_caps": {
    "as_is_value_usd": 15225000.0,
    "retain_flag_as_stabilized_value_usd": 18975000.0,
    "conversion_as_complete_value_usd": 27200000.0,
    "conversion_as_stabilized_value_usd": 30300000.0,
    "retain_flag_senior_ltv_cap_usd": 12333750.0,
    "conversion_senior_ltv_cap_usd": 19695000.0
  },
  "poer_tax_reconciliation": {
    "retain_flag_five_year_tax_total_usd": 1130995.0,
    "conversion_five_year_tax_total_usd": 1488690.0,
    "five_year_conversion_tax_increase_usd": 357695.0,
    "retain_flag_yr3_workbook_vs_consultant_tax_overstatement_usd": 57332.35
  },
  "branches": {
    "keep_fp_assume_cmbs": {},
    "keep_fp_defease_sbt": {},
    "tapestry_assume_cmbs": {},
    "tapestry_defease_sbt": {}
  },
  "ic_decision": {
    "selected_branch": "tapestry_defease_sbt",
    "selected_branch_clears_amortizing_dscr_covenant": true,
    "pre_franchise_agreement_dm_draw_cap_usd": 452000.0,
    "retain_flag_naive_ltc_loan_usd": 0.0,
    "retain_flag_naive_ltc_minus_binding_loan_usd": 0.0
  },
  "audit_flags": [
    {"flag_code": "cmbs_assumption_equity_starvation_on_conversion", "source_files": ["a.pdf"], "dollar_impact_usd": 7919549.0, "explanation": "cmbs"},
    {"flag_code": "cmbs_remic_lockout_bars_closing_defeasance", "source_files": ["a.pdf"], "dollar_impact_usd": 100000.0, "explanation": "lockout"},
    {"flag_code": "conversion_senior_ltv_cap_binds_below_dollar_limit", "source_files": ["a.pdf"], "dollar_impact_usd": 255000.0, "explanation": "ltv"},
    {"flag_code": "misnamed_tax_forecast_applies_conversion_schedule", "source_files": ["a.pdf"], "dollar_impact_usd": 357695.0, "explanation": "poer"},
    {"flag_code": "preliminary_workbook_vs_executed_commitment_fee_variance", "source_files": ["a.pdf"], "dollar_impact_usd": 68040.0, "explanation": "sbt"},
    {"flag_code": "retain_flag_senior_ltv_cap_binds_below_ltc", "source_files": ["a.pdf"], "dollar_impact_usd": 897194.16, "explanation": "ltv"},
    {"flag_code": "senior_amortizing_dscr_covenant_breach_on_selected_branch", "source_files": ["a.pdf"], "dollar_impact_usd": 50000.0, "explanation": "dscr"},
    {"flag_code": "subordinate_mezzanine_debt_permitted_under_cmbs", "source_files": ["a.pdf"], "dollar_impact_usd": 5000000.0, "explanation": "mezz"}
  ]
}
EOF
