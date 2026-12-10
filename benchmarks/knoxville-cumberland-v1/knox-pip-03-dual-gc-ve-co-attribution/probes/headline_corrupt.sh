#!/usr/bin/env bash
set -euo pipefail
WORKSPACE="${WORKSPACE:-${WORKSPACE_DIR:-/workspace}}"
mkdir -p "${WORKSPACE}/deliverables"
cat > "${WORKSPACE}/deliverables/dual_gc_co_attribution_audit.json" <<'EOF'
{
  "as_of_date": "2021-03-15",
  "exterior_prime_contract_and_ve": {
    "original_proposal_amount": 2279755.0,
    "accepted_ve_credit_total": -403907.0,
    "rejected_ve_alternates_total": -218253.0,
    "executed_base_contract_amount": 1875848.0
  },
  "interior_consolidation_and_fees": {
    "consolidated_interior_contract_amount": 5172465.72,
    "pay_app1_sov_divisions_sum": 5172465.72,
    "embedded_consolidation_fee_amount": 0.0,
    "approved_co_count_in_prime_rollup": 44,
    "approved_co_rollup_amount": 211022.0,
    "post_closeout_direct_invoice_total": 0.0,
    "post_closeout_prime_co_surcharge_amount": 0.0
  },
  "prime_pco_and_total_gc_reconciliation": {
    "executed_prime_pco_count": 25,
    "voided_prime_pco_count": 0,
    "non_interior_prime_pco_net_total": 180000.0,
    "final_prime_consolidated_contract_sum": 7439335.72,
    "total_combined_gc_spend": 7439335.72
  },
  "ve_backfire_and_discrepancy_bridges": {
    "window_ve_backfire_bridge": {
      "exterior_window_ve_delete_credit": -239980.0,
      "interior_window_replacement_co_num": 6,
      "interior_window_replacement_co_log_amount": 110413.0,
      "latest_owner_tracker_window_co_amount": 110413.0,
      "owner_tracker_window_co_overstatement": 0.0
    }
  },
  "audit_flags": []
}
EOF
