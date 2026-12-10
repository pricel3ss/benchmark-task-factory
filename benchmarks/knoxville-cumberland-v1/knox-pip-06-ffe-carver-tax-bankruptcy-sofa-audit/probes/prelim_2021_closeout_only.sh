#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/output"
cat > "${WS}/output/ffe_closeout_and_tax_audit.json" <<'EOF'
{
  "purchasing_agent_closeout_and_cash_reconciliation": {
    "final_guestrooms_and_corridors_merchandise_usd": 0.0,
    "final_public_space_and_boh_merchandise_usd": 0.0,
    "final_total_ffe_merchandise_usd": 2305530.06,
    "final_actual_taxable_freight_usd": 93278.59,
    "final_vendor_invoiced_sales_tax_paid_usd": 105939.56,
    "final_total_paid_to_vendors_usd": 2504748.21,
    "purchasing_agent_contract_fee_total_usd": 75000.0,
    "purchasing_agent_draw_count": 8,
    "purchasing_agent_total_cash_draws_received_usd": 2510000.0,
    "purchasing_agent_cash_refund_due_owner_usd": 5251.79,
    "refund_source_vendor_credit_manufacturer": ""
  },
  "freight_and_tennessee_use_tax_drift_audit": {
    "preliminary_2021_closeout_accrued_use_tax_usd": 115950.24,
    "final_2021_accounting_summary_accrued_use_tax_usd": 115950.24,
    "final_2021_sales_tax_statement_accrued_use_tax_usd": 115950.24,
    "internal_accrued_use_tax_discrepancy_usd": 0.0,
    "theoretical_statutory_total_tax_on_merchandise_plus_freight_usd": 221889.80
  },
  "casualty_bankruptcy_and_architect_error_audit": {},
  "flooring_takeoff_and_warehouse_overrun_audit": {}
}
EOF
