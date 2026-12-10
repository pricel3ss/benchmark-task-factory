#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/output"
cat > "${WS}/output/retainage_escrow_disbursement_gate.json" <<'EOF'
{
  "draw_form_vs_funded_audit": {
    "lender_draw_1_sponsor_draw_num": 1,
    "lender_draw_12_sponsor_draw_num": 12,
    "adjusted_prior_lender_draw_num": 0,
    "adjusted_prior_lender_draw_requested_on_form_usd": 1396699.48,
    "adjusted_prior_lender_draw_actual_funded_usd": 1396699.48,
    "adjusted_prior_lender_draw_payment_reduction_usd": 0.0,
    "adjusted_prior_lender_draw_rejected_gross_billing_usd": 0.0,
    "cumulative_lender_draws_1_to_11_funded_usd": 20546277.12
  },
  "ra_lin_pay_app_ledger": {
    "original_contract_sum_usd": 1875848.0,
    "net_change_orders_prior_to_final_co_usd": 5390518.69,
    "final_owner_co_num": 8,
    "final_owner_co_amount_usd": 300650.44,
    "final_contract_sum_usd": 7567017.13,
    "prior_pay_apps_cumulative_paid_usd": 7007743.0,
    "final_pay_app_num": 14,
    "final_pay_app_gross_payment_due_usd": 559275.0,
    "final_pay_app_new_work_component_usd": 559275.0,
    "final_pay_app_retainage_release_component_usd": 0.0
  },
  "retainage_escrow_waterfall": {
    "statutory_retainage_rate_pct": 5.0,
    "peak_retainage_pay_app_num": 14,
    "peak_retainage_held_usd": 274877.0,
    "first_partial_retainage_release_pay_app_num": 0,
    "first_partial_retainage_release_usd": 0.0,
    "post_first_release_retainage_held_usd": 274877.0,
    "stale_exhibit_a_anchor_pay_app_num": 14,
    "stale_exhibit_a_anchor_retainage_held_usd": 274877.0,
    "second_partial_retainage_release_pay_app_num": 0,
    "second_partial_retainage_release_usd": 0.0,
    "true_remaining_escrow_principal_before_final_pay_app_usd": 274877.0,
    "exhibit_a_requested_escrow_release_usd": 274877.0,
    "exhibit_a_escrow_overrelease_usd": 0.0
  },
  "lender_draw_12_disbursement_gate": {
    "submitted_lender_draw_12_request_usd": 630399.86,
    "non_ra_lin_draw_12_invoices_total_usd": 71124.86,
    "approved_escrow_principal_release_to_ra_lin_usd": 274877.0,
    "approved_net_new_loan_advance_usd": 630399.86,
    "total_overpayment_prevented_usd": 0.0,
    "gate_action": "APPROVE_AS_SUBMITTED"
  },
  "execution_and_compliance_defects": {
    "mismatched_draw_request_lender_draw_num": 0,
    "mismatched_draw_request_signature_entity": "PHVIF II Knoxville, LLC",
    "g704_substantial_completion_date": "2020-11-06",
    "g704_architect_block_signer_name": "Sean Hondorf",
    "g704_signed_by_architect_of_record": true,
    "curative_flags": []
  }
}
EOF
