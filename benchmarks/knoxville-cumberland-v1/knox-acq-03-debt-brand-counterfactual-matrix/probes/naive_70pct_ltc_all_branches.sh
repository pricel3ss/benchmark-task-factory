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
    "retain_flag_senior_ltv_cap_usd": 13230944.16,
    "conversion_senior_ltv_cap_usd": 19695000.0
  },
  "poer_tax_reconciliation": {
    "retain_flag_five_year_tax_total_usd": 1130995.0,
    "conversion_five_year_tax_total_usd": 1488690.0,
    "five_year_conversion_tax_increase_usd": 357695.0,
    "retain_flag_yr3_workbook_vs_consultant_tax_overstatement_usd": 0.0
  },
  "branches": {
    "keep_fp_assume_cmbs": {
      "total_project_cost_usd": 17870401.51,
      "binding_sizing_constraint": "ltc_percentage_cap",
      "max_loan_usd": 12509281.06,
      "sponsor_equity_usd": 5361120.45,
      "effective_ltc_ratio_decimal": 0.7,
      "yr3_cbre_model_noi_usd": 1588169.15,
      "yr3_tax_normalized_noi_usd": 1588169.15,
      "yr3_annual_debt_service_usd": 877544.44,
      "yr3_dscr": 1.8098
    },
    "keep_fp_defease_sbt": {
      "total_project_cost_usd": 18916325.48,
      "binding_sizing_constraint": "ltc_percentage_cap",
      "max_loan_usd": 13241427.84,
      "sponsor_equity_usd": 5674897.64,
      "effective_ltc_ratio_decimal": 0.7,
      "yr3_cbre_model_noi_usd": 1588169.15,
      "yr3_tax_normalized_noi_usd": 1645501.5,
      "yr3_annual_debt_service_usd": 928896.81,
      "yr3_dscr": 1.7715
    },
    "tapestry_assume_cmbs": {
      "total_project_cost_usd": 25934359.06,
      "binding_sizing_constraint": "ltc_percentage_cap",
      "max_loan_usd": 18154051.34,
      "sponsor_equity_usd": 7780307.72,
      "effective_ltc_ratio_decimal": 0.7,
      "yr3_cbre_model_noi_usd": 2567155.99,
      "yr3_tax_normalized_noi_usd": 2567155.99,
      "yr3_annual_debt_service_usd": 1273521.4,
      "yr3_dscr": 2.0158
    },
    "tapestry_defease_sbt": {
      "total_project_cost_usd": 27772047.0,
      "binding_sizing_constraint": "ltc_percentage_cap",
      "max_loan_usd": 19440432.9,
      "sponsor_equity_usd": 8331614.1,
      "effective_ltc_ratio_decimal": 0.7,
      "yr3_cbre_model_noi_usd": 2567155.99,
      "yr3_tax_normalized_noi_usd": 2567155.99,
      "yr3_annual_debt_service_usd": 1363762.02,
      "yr3_dscr": 1.8824
    }
  },
  "ic_decision": {
    "selected_branch": "tapestry_defease_sbt",
    "selected_branch_clears_amortizing_dscr_covenant": true,
    "pre_franchise_agreement_dm_draw_cap_usd": 452000.0,
    "retain_flag_naive_ltc_loan_usd": 13241427.84,
    "retain_flag_naive_ltc_minus_binding_loan_usd": 0.0
  },
  "audit_flags": []
}
EOF
