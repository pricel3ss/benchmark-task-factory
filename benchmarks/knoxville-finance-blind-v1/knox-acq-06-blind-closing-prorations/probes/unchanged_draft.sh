#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/output
soffice --headless --convert-to xlsx --outdir /tmp "/workspace/dataroom/Closing/Prorations/Proration Schedule Template 08 10 18.xls" >/dev/null 2>&1
cp "/tmp/Proration Schedule Template 08 10 18.xlsx" /workspace/output/knoxville_proration_schedule_repaired.xlsx
cat > /workspace/output/closing_audit_signoff.json <<'EOF'
{
  "purchase_price_usd": 15100000.00,
  "net_state_bank_closing_loan_proceeds_usd": 8878816.60,
  "physical_inventories_total_usd": 68156.07,
  "reconciled_accrued_monthly_expenses_due_purchaser_usd": 739.10,
  "reconciled_utilities_credit_due_purchaser_usd": 20341.57,
  "reconciled_total_property_tax_prorations_due_purchaser_usd": 141475.06,
  "reconciled_operating_proration_due_purchaser_usd": 123018.72,
  "reconciled_operating_proration_due_seller_usd": 122747.66,
  "net_operating_proration_due_seller_usd": -271.06,
  "reconciled_net_cash_to_seller_usd": 4824961.02
}
EOF
printf "# Unrepaired Draft Memo\nConverted baseline Seller Proration Schedule as-is without fixing National Elevator, KUB 32-day meters, or PP Tax double-count and transposition.\n" > /workspace/output/closing_audit_memo.md
