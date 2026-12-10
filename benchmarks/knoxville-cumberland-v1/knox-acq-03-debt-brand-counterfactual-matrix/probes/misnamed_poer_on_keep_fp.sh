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
    "retain_flag_five_year_tax_total_usd": 1488690.0,
    "conversion_five_year_tax_total_usd": 1488690.0,
    "five_year_conversion_tax_increase_usd": 0.0,
    "retain_flag_yr3_workbook_vs_consultant_tax_overstatement_usd": -57747.65
  },
  "branches": {
    "keep_fp_assume_cmbs": {
      "total_project_cost_usd": 17870111.06,
      "binding_sizing_constraint": "locked_cmbs_opb",
      "max_loan_usd": 9682763.06,
      "sponsor_equity_usd": 8187348.0,
      "effective_ltc_ratio_decimal": 0.5418,
      "yr3_cbre_model_noi_usd": 1588169.15,
      "yr3_tax_normalized_noi_usd": 1530421.5,
      "yr3_annual_debt_service_usd": 629204.08,
      "yr3_dscr": 2.4323
    },
    "keep_fp_defease_sbt": {
      "total_project_cost_usd": 18901348.8,
      "binding_sizing_constraint": "as_stabilized_ltv_cap",
      "max_loan_usd": 12333750.0,
      "sponsor_equity_usd": 6567598.8,
      "effective_ltc_ratio_decimal": 0.6525,
      "yr3_cbre_model_noi_usd": 1588169.15,
      "yr3_tax_normalized_noi_usd": 1530421.5,
      "yr3_annual_debt_service_usd": 865222.49,
      "yr3_dscr": 1.7688
    },
    "tapestry_assume_cmbs": {
      "total_project_cost_usd": 25934359.06,
      "binding_sizing_constraint": "locked_cmbs_opb",
      "max_loan_usd": 9682763.06,
      "sponsor_equity_usd": 16251596.0,
      "effective_ltc_ratio_decimal": 0.3734,
      "yr3_cbre_model_noi_usd": 2567155.99,
      "yr3_tax_normalized_noi_usd": 2567155.99,
      "yr3_annual_debt_service_usd": 629204.08,
      "yr3_dscr": 4.08
    },
    "tapestry_defease_sbt": {
      "total_project_cost_usd": 27772047.0,
      "binding_sizing_constraint": "facility_dollar_cap",
      "max_loan_usd": 19440000.0,
      "sponsor_equity_usd": 8332047.0,
      "effective_ltc_ratio_decimal": 0.7,
      "yr3_cbre_model_noi_usd": 2567155.99,
      "yr3_tax_normalized_noi_usd": 2567155.99,
      "yr3_annual_debt_service_usd": 1363731.65,
      "yr3_dscr": 1.8824
    }
  },
  "ic_decision": {
    "selected_branch": "tapestry_defease_sbt",
    "selected_branch_clears_amortizing_dscr_covenant": true,
    "pre_franchise_agreement_dm_draw_cap_usd": 452000.0,
    "retain_flag_naive_ltc_loan_usd": 13230944.16,
    "retain_flag_naive_ltc_minus_binding_loan_usd": 897194.16
  },
  "audit_flags": []
}
EOF
