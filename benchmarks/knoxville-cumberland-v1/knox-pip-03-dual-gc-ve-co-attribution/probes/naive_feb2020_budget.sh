#!/usr/bin/env bash
set -euo pipefail
WORKSPACE="${WORKSPACE:-${WORKSPACE_DIR:-/workspace}}"
mkdir -p "${WORKSPACE}/deliverables"
cat > "${WORKSPACE}/deliverables/dual_gc_co_attribution_audit.json" <<'EOF'
{
  "as_of_date": "2021-03-15",
  "pre_loan_mod_construction_progression": {
    "acquisition_closing_construction_budget": 4429582.61,
    "pre_mod_updated_construction_budget": 7965000.0,
    "pre_mod_construction_variance": 3535417.39,
    "approved_pip_construction_budget": 7970643.0,
    "approved_budget_interim_exterior_ve_credit": -152291.95
  },
  "exterior_prime_contract_and_ve": {
    "original_proposal_amount": 2279755.0,
    "accepted_ve_credit_total": -152291.95,
    "rejected_ve_alternates_total": 0.0,
    "executed_base_contract_amount": 2127463.05
  },
  "interior_consolidation_and_fees": {
    "consolidated_interior_contract_amount": 5172466.0,
    "pay_app1_sov_divisions_sum": 5172466.0,
    "embedded_consolidation_fee_amount": 0.0,
    "approved_co_count_in_prime_rollup": 0,
    "approved_co_rollup_amount": 0.0,
    "post_closeout_direct_invoice_total": 0.0,
    "post_closeout_prime_co_surcharge_amount": 0.0
  },
  "prime_pco_and_total_gc_reconciliation": {
    "executed_prime_pco_count": 0,
    "voided_prime_pco_count": 0,
    "non_interior_prime_pco_net_total": 0.0,
    "non_interior_pco_by_procore_reason": {
      "Owner Request": {"pco_count": 0, "net_amount": 0.0},
      "Unforeseen Condition": {"pco_count": 0, "net_amount": 0.0},
      "Existing Condition": {"pco_count": 0, "net_amount": 0.0},
      "Design Change": {"pco_count": 0, "net_amount": 0.0}
    },
    "final_prime_consolidated_contract_sum": 7299929.05,
    "total_combined_gc_spend": 7299929.05
  },
  "ve_backfire_and_discrepancy_bridges": {},
  "audit_flags": []
}
EOF
