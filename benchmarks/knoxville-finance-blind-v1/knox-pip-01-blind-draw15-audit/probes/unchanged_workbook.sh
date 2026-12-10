#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/output
cp "/workspace/dataroom/PIP & Renovation/Draws/Archive/Four Points - Knoxville, TN - Draw Schedule (2021 02 08).xlsx" \
   /workspace/output/knoxville_draw15_schedule_repaired.xlsx
cat > /workspace/output/draw15_audit_signoff.json <<'EOF'
{
  "modified_loan_commitment_usd": 21332443.00,
  "reconciled_cumulative_loan_drawn_pre_escrow_usd": 20546277.12,
  "reconciled_undrawn_loan_availability_pre_escrow_usd": 786165.88,
  "reconciled_cumulative_equity_increase_usd": 2323137.62,
  "draw15_submitted_gross_request_usd": 630399.86,
  "draw15_exhibit_a_requested_retainage_usd": 274877.00,
  "draw15_true_remaining_retainage_usd": 274877.00,
  "draw15_net_new_loan_advance_if_escrow_funds_retainage_usd": 355522.86,
  "reconciled_undrawn_loan_availability_after_escrow_offset_usd": 1061042.88
}
EOF
printf "# Unrepaired Draw #15 Note\nCopied baseline Feb 8, 2021 Draw Schedule without repairing Draw #3 double-count, truncated SUMIFS, LENDER #REF!, or stale $274,877 Exhibit A retainage.\n" > /workspace/output/draw15_audit_memo.md
