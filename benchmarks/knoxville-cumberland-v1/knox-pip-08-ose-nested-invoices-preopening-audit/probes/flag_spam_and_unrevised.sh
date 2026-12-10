#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/output"
cat > "${WS}/output/ose_preopening_reconciliation.json" <<'EOF'
{
  "preopening_tracker_eligibility_and_reclassification": {
    "tracker_total_row_count": 189,
    "tracker_gross_total_usd": 249802.23,
    "ose_coded_row_count": 161,
    "ose_coded_gross_total_usd": 224690.18,
    "non_capex_ops_uppercase_row_count": 9,
    "non_capex_ops_uppercase_total_usd": 1448.59,
    "non_capex_ops_mixedcase_row_count": 6,
    "non_capex_ops_mixedcase_total_usd": 376.04,
    "non_capex_ops_combined_total_usd": 1824.63,
    "other_pip_categories_row_count": 13,
    "other_pip_categories_total_usd": 23287.42,
    "misc_construction_consolidated_total_usd": 1647.81,
    "unapproved_row_count": 1,
    "unapproved_total_usd": 30.00,
    "statement_only_no_invoice_total_usd": 64.51
  },
  "payment_channel_and_prior_draw_reconciliation": {
    "needs_to_be_paid_gross_total_usd": 38817.32,
    "partner_amex_tracker_total_usd": 166679.15,
    "draw10_partner_amex_prepayment_total_usd": 167522.67,
    "partner_amex_prepayment_vs_tracker_residual_usd": 843.52,
    "prior_submittal_and_draw11_total_usd": 9757.81,
    "dp_visa_gross_charges_usd": 7586.22,
    "dp_visa_credit_refund_usd": -87.16,
    "dp_visa_net_reimbursement_usd": 7499.06,
    "cnb_visa_tedra_total_usd": 4970.70,
    "cnb_visa_tedra_ose_eligible_usd": 4205.20,
    "hotel_check_tracker_total_usd": 693.44,
    "hotel_check_already_funded_prior_draw_usd": 680.22,
    "prior_scheduled_draws_dec_and_jan_total_usd": 21008.71
  },
  "draw14_draft_to_final_and_zip_reconciliation": {
    "draft_draw14_ose_total_usd": 208353.09,
    "draft_vs_submitted_ose_breakdown_delta_usd": 167595.39,
    "draw14_ose_breakdown_row_count": 78,
    "draw14_ose_breakdown_submitted_total_usd": 40757.70,
    "draw14_ose_breakdown_need_to_pay_usd": 32986.52,
    "draw14_ose_breakdown_reimb_ops_usd": 272.12,
    "prior_draw_funded_vendor_left_open_usd": 2075.67,
    "omitted_unfunded_vendor_invoice_usd": 916.24,
    "tracker_vs_draw14_invoice_amount_delta_usd": 381.81,
    "reclassified_to_reimb_ops_invoice_usd": 258.90,
    "inline_revised_invoice_booked_usd": 2337.58,
    "inline_revised_invoice_corrected_usd": 2337.58,
    "inline_revised_invoice_overstatement_usd": 0.0,
    "duplicate_invoice_number_secondary_row_usd": 59.05,
    "draw14_ose_breakdown_corrected_net_of_revision_usd": 40757.70,
    "draw14_standalone_ose_zip_invoices_count": 5,
    "draw14_standalone_ose_zip_invoices_total_usd": 10388.10,
    "draw14_total_ose_submitted_usd": 51145.80,
    "draw14_reclassified_non_ose_tracker_zip_invoices_total_usd": 3826.14,
    "cumulative_ose_funded_through_draw14_usd": 266914.82,
    "ose_adjusted_budget_usd": 300000.00,
    "ose_remaining_budget_after_draw14_usd": 33085.18
  },
  "audit_flags": [
    {"code": "CASE_SENSITIVE_OPS_FILTER_OMISSION", "dollar_impact_usd": 376.04, "evidence": "spam flag test"},
    {"code": "DRAFT_DRAW14_PARTNER_CARD_DOUBLE_COUNT", "dollar_impact_usd": 166679.15, "evidence": "spam flag test"},
    {"code": "DRAW11_SUBMITTAL_CHECK_DISCREPANCY", "dollar_impact_usd": 0.0, "evidence": "spam decoy"},
    {"code": "DRAW12_TABLEWARE_INVOICE_OVERBILLING", "dollar_impact_usd": 0.0, "evidence": "spam decoy"},
    {"code": "DRAW9_AMENITY_EQUIPMENT_INVOICE_MISMATCH", "dollar_impact_usd": 0.0, "evidence": "spam decoy"},
    {"code": "DUPLICATE_INVOICE_NUMBER_ACROSS_CHANNELS", "dollar_impact_usd": 59.05, "evidence": "spam flag test"},
    {"code": "HOTEL_CHECK_ALREADY_FUNDED_PRIOR_DRAW", "dollar_impact_usd": 680.22, "evidence": "spam flag test"},
    {"code": "INLINE_REVISION_NOTE_UNAPPLIED_IN_DRAW14", "dollar_impact_usd": 132.85, "evidence": "spam flag test"},
    {"code": "PRIOR_DRAW_PAID_VENDOR_LEFT_OPEN_IN_TRACKER", "dollar_impact_usd": 2075.67, "evidence": "spam flag test"},
    {"code": "STANDALONE_DRAW14_ZIP_INVOICE_MISMATCH", "dollar_impact_usd": 0.0, "evidence": "spam decoy"}
  ]
}
EOF
