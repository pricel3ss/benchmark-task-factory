#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/output"
cat > "${WS}/output/retainage_escrow_disbursement_gate.json" <<'EOF'
{
  "draw_form_vs_funded_audit": {
    "lender_draw_1_sponsor_draw_num": 4,
    "lender_draw_12_sponsor_draw_num": 15,
    "adjusted_prior_lender_draw_num": 2,
    "adjusted_prior_lender_draw_requested_on_form_usd": 1396699.48,
    "adjusted_prior_lender_draw_actual_funded_usd": 638135.48,
    "adjusted_prior_lender_draw_payment_reduction_usd": 758564.0,
    "adjusted_prior_lender_draw_rejected_gross_billing_usd": 798488.42,
    "cumulative_lender_draws_1_to_11_funded_usd": 9851275.6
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
    "final_pay_app_new_work_component_usd": 300651.0,
    "final_pay_app_retainage_release_component_usd": 258624.0
  },
  "retainage_escrow_waterfall": {
    "statutory_retainage_rate_pct": 5.0,
    "peak_retainage_pay_app_num": 9,
    "peak_retainage_held_usd": 330666.0,
    "first_partial_retainage_release_pay_app_num": 10,
    "first_partial_retainage_release_usd": 88322.0,
    "post_first_release_retainage_held_usd": 242344.0,
    "stale_exhibit_a_anchor_pay_app_num": 12,
    "stale_exhibit_a_anchor_retainage_held_usd": 274877.0,
    "second_partial_retainage_release_pay_app_num": 13,
    "second_partial_retainage_release_usd": 16254.0,
    "true_remaining_escrow_principal_before_final_pay_app_usd": 258623.0,
    "exhibit_a_requested_escrow_release_usd": 274877.0,
    "exhibit_a_escrow_overrelease_usd": 16254.0
  },
  "lender_draw_12_disbursement_gate": {
    "submitted_lender_draw_12_request_usd": 630399.86,
    "non_ra_lin_draw_12_invoices_total_usd": 71124.86,
    "approved_escrow_principal_release_to_ra_lin_usd": 258623.0,
    "approved_net_new_loan_advance_usd": 371776.86,
    "total_overpayment_prevented_usd": 274877.0,
    "gate_action": "HOLD_AND_ADJUST"
  },
  "execution_and_compliance_defects": {
    "mismatched_draw_request_lender_draw_num": 1,
    "mismatched_draw_request_signature_entity": "PHVIF II Savannah, LLC",
    "g704_substantial_completion_date": "2020-11-06",
    "g704_architect_block_signer_name": "Sean Hondorf",
    "g704_signed_by_architect_of_record": false,
    "curative_flags": [
      "STALE_ESCROW_RELEASE_AMOUNT",
      "DUPLICATE_RETAINAGE_IN_LOAN_DRAW",
      "PRIOR_REJECTED_STORED_MATERIALS",
      "BORROWER_AFFILIATE_ENTITY_MISMATCH",
      "G704_MISSING_ARCHITECT_OF_RECORD_CERTIFICATION",
      "LOAN_COMMITMENT_CEILING_BREACHED",
      "RETAINAGE_RATE_EXCEEDS_STATUTORY_CAP",
      "UNSIGNED_EXHIBIT_F_DRAW_12_REQUEST",
      "UNEXECUTED_BASE_GC_CONTRACT",
      "OPEN_G704_PUNCHLIST_HOLDBACK_DAYS"
    ]
  }
}
EOF
