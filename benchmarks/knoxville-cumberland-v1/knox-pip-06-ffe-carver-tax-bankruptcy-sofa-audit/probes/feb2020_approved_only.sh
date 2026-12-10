#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/output"
cat > "${WS}/output/ffe_closeout_and_tax_audit.json" <<'EOF'
{
  "purchasing_agent_closeout_and_cash_reconciliation": {
    "final_guestrooms_and_corridors_merchandise_usd": 0.0,
    "final_public_space_and_boh_merchandise_usd": 0.0,
    "final_total_ffe_merchandise_usd": 2709669.16,
    "final_actual_taxable_freight_usd": 0.0,
    "final_vendor_invoiced_sales_tax_paid_usd": 0.0,
    "final_total_paid_to_vendors_usd": 2709669.16,
    "purchasing_agent_contract_fee_total_usd": 75000.0,
    "purchasing_agent_draw_count": 8,
    "purchasing_agent_total_cash_draws_received_usd": 2510000.0,
    "purchasing_agent_cash_refund_due_owner_usd": 0.0,
    "refund_source_vendor_credit_manufacturer": ""
  },
  "freight_and_tennessee_use_tax_drift_audit": {},
  "casualty_bankruptcy_and_architect_error_audit": {},
  "flooring_takeoff_and_warehouse_overrun_audit": {
    "field_carpet_net_square_yards": 3654.0,
    "guestroom_lvt_net_square_feet": 9923.0,
    "guestroom_lvt_embedded_overage_pct": 5.0,
    "warehouse_3pl_vendor_name": "AJ Logistics",
    "warehouse_approved_feb_2020_budget_usd": 87805.0,
    "warehouse_actual_cumulative_paid_usd": 117738.24,
    "warehouse_cost_overrun_usd": 29933.24
  }
}
EOF
