#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
cat <<'EOF' > "${WORKSPACE_DIR}/output/counterfactual_matrix.json"
{
  "appraisal_and_ltv_caps": {
    "as_is_value_usd": 15100000.0,
    "retain_flag_as_stabilized_value_usd": 19300824.65,
    "conversion_as_complete_value_usd": 27171675.85,
    "conversion_as_stabilized_value_usd": 34561825.36,
    "retain_flag_senior_ltv_cap_usd": 12313675.03,
    "conversion_senior_ltv_cap_usd": 19020173.09
  },
  "poer_tax_reconciliation": {
    "retain_flag_five_year_tax_total_usd": 1348527.11,
    "conversion_five_year_tax_total_usd": 1629268.73,
    "five_year_conversion_tax_increase_usd": 280741.62,
    "retain_flag_yr3_workbook_vs_consultant_tax_overstatement_usd": 0.0
  },
  "branches": {
    "keep_fp_assume_cmbs": {
      "total_project_cost_usd": 17870401.51,
      "binding_sizing_constraint": "locked_cmbs_opb",
      "max_loan_usd": 9697285.62,
      "sponsor_equity_usd": 8173115.89,
      "effective_ltc_ratio_decimal": 0.5426,
      "yr3_cbre_model_noi_usd": 1532283.89,
      "yr3_tax_normalized_noi_usd": 1532283.89,
      "yr3_annual_debt_service_usd": 629204.08,
      "yr3_dscr": 2.4353
    },
    "keep_fp_defease_sbt": {
      "total_project_cost_usd": 18944115.43,
      "binding_sizing_constraint": "ltc_percentage_cap",
      "max_loan_usd": 12313675.03,
      "sponsor_equity_usd": 6630440.4,
      "effective_ltc_ratio_decimal": 0.65,
      "yr3_cbre_model_noi_usd": 1588169.15,
      "yr3_tax_normalized_noi_usd": 1588169.15,
      "yr3_annual_debt_service_usd": 885472.99,
      "yr3_dscr": 1.7936
    },
    "tapestry_assume_cmbs": {
      "total_project_cost_usd": 24869107.29,
      "binding_sizing_constraint": "locked_cmbs_opb",
      "max_loan_usd": 9680174.71,
      "sponsor_equity_usd": 15188932.59,
      "effective_ltc_ratio_decimal": 0.3892,
      "yr3_cbre_model_noi_usd": 2222313.41,
      "yr3_tax_normalized_noi_usd": 2222313.41,
      "yr3_annual_debt_service_usd": 631681.45,
      "yr3_dscr": 3.5403
    },
    "tapestry_defease_sbt": {
      "total_project_cost_usd": 27171675.85,
      "binding_sizing_constraint": "ltc_percentage_cap",
      "max_loan_usd": 19020173.09,
      "sponsor_equity_usd": 8151502.75,
      "effective_ltc_ratio_decimal": 0.7,
      "yr3_cbre_model_noi_usd": 2567155.99,
      "yr3_tax_normalized_noi_usd": 2567155.99,
      "yr3_annual_debt_service_usd": 1351315.74,
      "yr3_dscr": 1.8997
    }
  },
  "ic_decision": {
    "selected_branch": "tapestry_defease_sbt",
    "selected_branch_clears_amortizing_dscr_covenant": true,
    "pre_franchise_agreement_dm_draw_cap_usd": 550000.0,
    "retain_flag_naive_ltc_loan_usd": 12313675.03,
    "retain_flag_naive_ltc_minus_binding_loan_usd": 0.0
  },
  "audit_flags": []
}
EOF
