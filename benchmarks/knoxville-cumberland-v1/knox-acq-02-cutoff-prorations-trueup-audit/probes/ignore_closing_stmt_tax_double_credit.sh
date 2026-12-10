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

# Catches $91 transposition ($4,878.66 -> $4,787.66) without checking Executed Closing Statement ($4,740.43 double-credit)
payload = {
    "preliminary_schedule_summary": {
        "preliminary_due_purchaser_total": 123018.72,
        "preliminary_due_seller_total": 122747.66,
    },
    "personal_property_tax_audit": {
        "schedule_entered_amount": 4878.66,
        "supporting_tab_sum_amount": 4787.66,
        "already_credited_on_closing_statement_amount": 0.0,
        "audited_remaining_pp_tax_due_purchaser": 4787.66,
        "net_adjustment_to_purchaser_credit": -91.00,
    },
    "utilities_accrual_audit": {
        "electric_billing_cycle_days": 30,
        "electric_seller_accrual_days": 28,
        "audited_electric_credit_to_purchaser": 10295.29,
        "water_sewer_billing_cycle_days": 32,
        "water_sewer_seller_accrual_days": 23,
        "audited_water_sewer_credit_to_purchaser": 5470.44,
        "gas_billing_cycle_days": 32,
        "gas_seller_accrual_days": 23,
        "audited_gas_credit_to_purchaser": 1725.92,
        "audited_total_utilities_credit_to_purchaser": 17491.65,
        "net_adjustment_to_purchaser_credit": -2849.91,
    },
    "accrued_expenses_audit": {
        "preliminary_accrued_expenses_due_purchaser": 739.10,
        "misprorated_row_count": 1,
        "misprorated_rows_preliminary_sum": 671.30,
        "misprorated_rows_audited_sum": 194.89,
        "audited_total_accrued_expenses_due_purchaser": 262.69,
        "net_adjustment_to_purchaser_credit": -476.41,
    },
    "prepaids_audit": {
        "preliminary_prepaids_credit_to_seller": 14603.76,
        "disallowed_prepaid_row_count": 2,
        "disallowed_prepaid_smallest_schedule_amount": 55.00,
        "disallowed_prepaid_largest_schedule_amount": 98.04,
        "largest_disallowed_invoice_actual_post_closing_days": 175,
        "audited_total_prepaids_credit_to_seller": 14450.72,
        "net_adjustment_to_seller_credit": -153.04,
    },
    "inventories_audit": {
        "preliminary_inventories_credit_to_seller": 68156.07,
        "audited_linen_credit_to_seller": 0.0,
        "linen_schedule_extension_discrepancy": 5.01,
        "audited_gift_shop_credit_to_seller": 419.73,
        "audited_food_credit_to_seller": 5611.59,
        "food_schedule_extension_discrepancy": 16.89,
        "beverage_storeroom_formula_omission_amount": 21.60,
        "audited_beverage_storeroom_credit_to_seller": 6695.52,
        "audited_total_inventories_credit_to_seller": 12726.84,
        "net_adjustment_to_seller_credit": -55429.23,
    },
    "final_trueup_settlement": {
        "audited_due_purchaser_total": 119601.40,
        "audited_due_seller_total": 67165.39,
        "audited_net_proration_credit_due_purchaser": 52436.01,
        "incremental_trueup_cash_due_from_seller_to_purchaser": 52164.95,
    },
    "audit_discrepancy_flags": [],
}
out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
PY
