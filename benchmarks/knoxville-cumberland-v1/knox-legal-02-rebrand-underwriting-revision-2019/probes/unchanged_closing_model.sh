#!/usr/bin/env bash
set -euo pipefail
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WORKSPACE_DIR}/output"
cp "${WORKSPACE_DIR}/dataroom/Model/Four Points - Knoxville, TN Model (2018 09 24)Closingv2.xlsm" "${WORKSPACE_DIR}/output/knoxville_rebrand_model_2019_12.xlsm"
cat > "${WORKSPACE_DIR}/output/rebrand_ic_summary.json" <<'JSON'
{
  "prior_franchise_exit": {},
  "new_franchise_terms": {},
  "december_2019_budget_comparison": {},
  "revised_xlsm_model_outputs": {},
  "audit_flags": []
}
JSON
