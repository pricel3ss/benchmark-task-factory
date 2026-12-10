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
  "audit_flags": [
    "CLOSING_MODEL_EXPIRATION_DATE_FORMULA_OFF_BY_ONE_MONTH",
    "CONTINGENT_TERMINATION_NOTE_SECURED_BY_SENIOR_DEED_OF_TRUST",
    "DEFERRED_TERMINATION_NOTE_ACCRUES_CURRENT_COUPON_PRE_MATURITY",
    "MISLABELED_LEGAL_FOLDER_TERMINATION_DRAFT_WRONG_PROPERTY_REF",
    "NEW_FRANCHISE_EXCLUSIVITY_COVERS_ALL_FRANCHISOR_BRANDS",
    "REVISED_BUDGET_UPSIZES_SENIOR_LOAN_COMMITMENT_IN_SOURCES",
    "TERMINATION_AGREEMENT_WAIVES_SYSTEM_REMOVAL_FEE"
  ]
}
JSON
