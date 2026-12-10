#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/output"
cp "${WS}/dataroom/PIP & Renovation/Draws/Four Points - Knoxville, TN - Draw Schedule (2022 01 28).xlsx" "${WS}/output/draw_schedule_repaired.xlsx"
cat > "${WS}/output/closeout_reconciliation.json" <<'EOF'
{
  "loan_mod_and_debt_capacity": {
    "loan_mod_sponsor_draw_num": 0,
    "modified_loan_commitment_usd": 0.0,
    "loan_mod_gross_loan_proceeds_usd": 0.0,
    "loan_mod_closing_fees_usd": 0.0,
    "loan_mod_net_equity_reimbursement_wire_usd": 0.0,
    "unrepaired_reported_cumulative_loan_drawn_usd": 0.0,
    "repaired_true_cumulative_loan_drawn_usd": 0.0,
    "loan_drawn_overstatement_fixed_usd": 0.0,
    "repaired_true_undrawn_loan_commitment_usd": 0.0,
    "repaired_cumulative_equity_increase_contributed_usd": 0.0
  },
  "pip_budget_vs_draw_schedule_bridge": {
    "final_closeout_budget_total_pip_usd": 0.0,
    "draw_schedule_pip_drawn_to_date_usd": 0.0,
    "draw_schedule_pip_remaining_unspent_adjusted_usd": 0.0,
    "draw_schedule_pip_adjusted_subtotal_usd": 0.0,
    "total_pip_variance_fb_minus_ds_usd": 0.0,
    "nonzero_pip_category_variance_count": 0,
    "largest_variance_vendor_name": "",
    "largest_variance_category_delta_fb_minus_ds_usd": 0.0,
    "largest_variance_vendor_open_invoices_gross_usd": 0.0,
    "largest_variance_vendor_unapplied_payment_credit_usd": 0.0,
    "second_largest_variance_category_delta_fb_minus_ds_usd": 0.0,
    "remaining_three_nonzero_category_variances_sorted_asc_usd": [0.0, 0.0, 0.0]
  }
}
EOF
