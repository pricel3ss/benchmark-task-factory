#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/output"
cat > "${WS}/output/ose_preopening_reconciliation.json" <<'EOF'
{
  "preopening_tracker_eligibility_and_reclassification": {
    "tracker_total_row_count": 0,
    "tracker_gross_total_usd": 0.0,
    "ose_coded_row_count": 0,
    "ose_coded_gross_total_usd": 0.0,
    "non_capex_ops_uppercase_row_count": 0,
    "non_capex_ops_uppercase_total_usd": 0.0,
    "non_capex_ops_mixedcase_row_count": 0,
    "non_capex_ops_mixedcase_total_usd": 0.0,
    "non_capex_ops_combined_total_usd": 0.0,
    "other_pip_categories_row_count": 0,
    "other_pip_categories_total_usd": 0.0,
    "misc_construction_consolidated_total_usd": 0.0,
    "unapproved_row_count": 0,
    "unapproved_total_usd": 0.0,
    "statement_only_no_invoice_total_usd": 0.0
  },
  "payment_channel_and_prior_draw_reconciliation": {
    "needs_to_be_paid_gross_total_usd": 0.0,
    "partner_amex_tracker_total_usd": 0.0,
    "draw10_partner_amex_prepayment_total_usd": 0.0,
    "partner_amex_prepayment_vs_tracker_residual_usd": 0.0,
    "prior_submittal_and_draw11_total_usd": 0.0,
    "dp_visa_gross_charges_usd": 0.0,
    "dp_visa_credit_refund_usd": 0.0,
    "dp_visa_net_reimbursement_usd": 0.0,
    "cnb_visa_tedra_total_usd": 0.0,
    "cnb_visa_tedra_ose_eligible_usd": 0.0,
    "hotel_check_tracker_total_usd": 0.0,
    "hotel_check_already_funded_prior_draw_usd": 0.0,
    "prior_scheduled_draws_dec_and_jan_total_usd": 0.0
  },
  "draw14_draft_to_final_and_zip_reconciliation": {
    "draft_draw14_ose_total_usd": 0.0,
    "draft_vs_submitted_ose_breakdown_delta_usd": 0.0,
    "draw14_ose_breakdown_row_count": 0,
    "draw14_ose_breakdown_submitted_total_usd": 0.0,
    "draw14_ose_breakdown_need_to_pay_usd": 0.0,
    "draw14_ose_breakdown_reimb_ops_usd": 0.0,
    "prior_draw_funded_vendor_left_open_usd": 0.0,
    "omitted_unfunded_vendor_invoice_usd": 0.0,
    "tracker_vs_draw14_invoice_amount_delta_usd": 0.0,
    "reclassified_to_reimb_ops_invoice_usd": 0.0,
    "inline_revised_invoice_booked_usd": 0.0,
    "inline_revised_invoice_corrected_usd": 0.0,
    "inline_revised_invoice_overstatement_usd": 0.0,
    "duplicate_invoice_number_secondary_row_usd": 0.0,
    "draw14_ose_breakdown_corrected_net_of_revision_usd": 0.0,
    "draw14_standalone_ose_zip_invoices_count": 0,
    "draw14_standalone_ose_zip_invoices_total_usd": 0.0,
    "draw14_total_ose_submitted_usd": 0.0,
    "draw14_reclassified_non_ose_tracker_zip_invoices_total_usd": 0.0,
    "cumulative_ose_funded_through_draw14_usd": 0.0,
    "ose_adjusted_budget_usd": 0.0,
    "ose_remaining_budget_after_draw14_usd": 0.0
  },
  "audit_flags": [
    {
      "code": "",
      "dollar_impact_usd": 0.0,
      "evidence": ""
    }
  ]
}
EOF
