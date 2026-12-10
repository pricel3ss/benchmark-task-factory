#!/usr/bin/env bash
set -euo pipefail
WS="${WORKSPACE_DIR:-/workspace}"
mkdir -p "${WS}/output"
cat > "${WS}/output/ffe_closeout_and_tax_audit.json" <<'EOF'
{
  "purchasing_agent_closeout_and_cash_reconciliation": {
    "final_guestrooms_and_corridors_merchandise_usd": 0.0,
    "final_public_space_and_boh_merchandise_usd": 0.0,
    "final_total_ffe_merchandise_usd": 0.0,
    "final_actual_taxable_freight_usd": 0.0,
    "final_vendor_invoiced_sales_tax_paid_usd": 0.0,
    "final_total_paid_to_vendors_usd": 0.0,
    "purchasing_agent_contract_fee_total_usd": 0.0,
    "purchasing_agent_draw_count": 0,
    "purchasing_agent_total_cash_draws_received_usd": 0.0,
    "purchasing_agent_cash_refund_due_owner_usd": 0.0,
    "refund_source_vendor_credit_manufacturer": ""
  },
  "freight_and_tennessee_use_tax_drift_audit": {
    "baseline_feb_2020_estimated_freight_rate_pct": 0.0,
    "baseline_feb_2020_estimated_freight_usd": 0.0,
    "baseline_feb_2020_estimated_sales_tax_rate_pct": 0.0,
    "baseline_feb_2020_estimated_sales_tax_usd": 0.0,
    "year_end_2020_revised_freight_rate_pct": 0.0,
    "year_end_2020_revised_freight_usd": 0.0,
    "year_end_2020_revised_sales_tax_rate_pct": 0.0,
    "year_end_2020_revised_sales_tax_usd": 0.0,
    "preliminary_2021_closeout_accrued_use_tax_usd": 0.0,
    "final_2021_accounting_summary_accrued_use_tax_usd": 0.0,
    "final_2021_sales_tax_statement_accrued_use_tax_usd": 0.0,
    "internal_accrued_use_tax_discrepancy_usd": 0.0,
    "theoretical_statutory_total_tax_on_merchandise_plus_freight_usd": 0.0
  },
  "casualty_bankruptcy_and_architect_error_audit": {
    "bankrupt_lighting_vendor_name": "",
    "bankrupt_lighting_vendor_original_po_total_usd": 0.0,
    "bankrupt_lighting_vendor_unpaid_balance_credit_usd": 0.0,
    "bankrupt_lighting_vendor_forfeited_deposit_usd": 0.0,
    "replacement_lighting_vendor_fixture_cost_usd": 0.0,
    "lighting_bankruptcy_net_incremental_overrun_usd": 0.0,
    "sofa_error_reorder_qty": 0,
    "sofa_error_ffe_replacement_cost_usd": 0.0,
    "sofa_error_interior_gc_swap_co_usd": 0.0,
    "sofa_error_gross_cost_usd": 0.0,
    "sofa_error_architect_refund_credit_usd": 0.0,
    "sofa_error_net_unrecovered_owner_loss_usd": 0.0,
    "unreported_dl_item_spec_code": "",
    "unreported_dl_item_qty": 0,
    "undelivered_ffe_item_spec_code": "",
    "undelivered_ffe_item_remaining_needed_qty": 0
  },
  "flooring_takeoff_and_warehouse_overrun_audit": {
    "field_carpet_net_square_yards": 0.0,
    "guestroom_lvt_net_square_feet": 0.0,
    "guestroom_lvt_embedded_overage_pct": 0.0,
    "warehouse_3pl_vendor_name": "",
    "warehouse_approved_feb_2020_budget_usd": 0.0,
    "warehouse_actual_cumulative_paid_usd": 0.0,
    "warehouse_cost_overrun_usd": 0.0
  }
}
EOF
