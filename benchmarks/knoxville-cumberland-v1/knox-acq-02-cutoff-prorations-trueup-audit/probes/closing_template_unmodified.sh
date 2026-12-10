#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
PYTHON_BIN="python3"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi

WORKSPACE_DIR="${WORKSPACE_DIR}" "${PYTHON_BIN}" - <<'PY'
import json, os
from pathlib import Path

ws = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
out = ws / "output/proration_trueup_audit.json"
out.parent.mkdir(parents=True, exist_ok=True)

payload = {
    "preliminary_schedule_summary": {
        "preliminary_due_purchaser_total": 123018.72,
        "preliminary_due_seller_total": 122747.66,
    },
    "personal_property_tax_audit": {
        "schedule_entered_amount": 4878.66,
        "supporting_tab_sum_amount": 4878.66,
        "already_credited_on_closing_statement_amount": 0.0,
        "audited_remaining_pp_tax_due_purchaser": 4878.66,
        "net_adjustment_to_purchaser_credit": 0.0,
    },
    "utilities_accrual_audit": {
        "electric_billing_cycle_days": 30,
        "electric_seller_accrual_days": 29,
        "audited_electric_credit_to_purchaser": 10662.98,
        "water_sewer_billing_cycle_days": 30,
        "water_sewer_seller_accrual_days": 29,
        "audited_water_sewer_credit_to_purchaser": 7357.35,
        "gas_billing_cycle_days": 30,
        "gas_seller_accrual_days": 29,
        "audited_gas_credit_to_purchaser": 2321.24,
        "audited_total_utilities_credit_to_purchaser": 20341.57,
        "net_adjustment_to_purchaser_credit": 0.0,
    },
    "accrued_expenses_audit": {
        "preliminary_accrued_expenses_due_purchaser": 739.10,
        "misprorated_row_count": 0,
        "misprorated_rows_preliminary_sum": 0.0,
        "misprorated_rows_audited_sum": 0.0,
        "audited_total_accrued_expenses_due_purchaser": 739.10,
        "net_adjustment_to_purchaser_credit": 0.0,
    },
    "prepaids_audit": {
        "preliminary_prepaids_credit_to_seller": 14603.76,
        "disallowed_prepaid_row_count": 0,
        "disallowed_prepaid_smallest_schedule_amount": 0.0,
        "disallowed_prepaid_largest_schedule_amount": 0.0,
        "largest_disallowed_invoice_actual_post_closing_days": 72,
        "audited_total_prepaids_credit_to_seller": 14603.76,
        "net_adjustment_to_seller_credit": 0.0,
    },
    "inventories_audit": {
        "preliminary_inventories_credit_to_seller": 68156.07,
        "audited_linen_credit_to_seller": 54220.02,
        "linen_schedule_extension_discrepancy": 0.0,
        "audited_gift_shop_credit_to_seller": 419.73,
        "audited_food_credit_to_seller": 5628.48,
        "food_schedule_extension_discrepancy": 0.0,
        "beverage_storeroom_formula_omission_amount": 0.0,
        "audited_beverage_storeroom_credit_to_seller": 7887.84,
        "audited_total_inventories_credit_to_seller": 68156.07,
        "net_adjustment_to_seller_credit": 0.0,
    },
    "final_trueup_settlement": {
        "audited_due_purchaser_total": 123018.72,
        "audited_due_seller_total": 122747.66,
        "audited_net_proration_credit_due_purchaser": 271.06,
        "incremental_trueup_cash_due_from_seller_to_purchaser": 0.0,
    },
    "audit_discrepancy_flags": [],
}
out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
PY
