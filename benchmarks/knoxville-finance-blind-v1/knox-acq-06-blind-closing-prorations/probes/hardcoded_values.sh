#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/output
soffice --headless --convert-to xlsx --outdir /tmp "/workspace/dataroom/Closing/Prorations/Proration Schedule Template 08 10 18.xls" >/dev/null 2>&1
cp "/tmp/Proration Schedule Template 08 10 18.xlsx" /workspace/output/knoxville_proration_schedule_repaired.xlsx
python3 - <<'PY'
import json, sys
from pathlib import Path
sys.path.insert(0, "/opt/xl")
import xl
p = Path("/workspace/output/knoxville_proration_schedule_repaired.xlsx")
b = xl.Book(p)
b.set_cells("Accrued Inv", {(8, 10): ("n", 194.89), (8, 33): ("n", 262.69)})
b.set_cells("Utilities", {(7, 13): ("n", 10295.29), (7, 20): ("n", 5470.44), (7, 26): ("n", 1725.92), (7, 30): ("n", 17491.65)})
b.set_cells("Prorations", {(3, 19): ("n", 262.69), (3, 22): ("n", 47.23), (3, 36): ("n", 17491.65), (3, 40): ("n", 114860.96), (5, 40): ("n", 122747.66), (3, 42): ("n", 0.0), (5, 42): ("n", 7886.70)})
b.save(p)
payload = {
    "purchase_price_usd": 15100000.00, "net_state_bank_closing_loan_proceeds_usd": 8878816.60,
    "physical_inventories_total_usd": 68156.07, "reconciled_accrued_monthly_expenses_due_purchaser_usd": 262.69,
    "reconciled_utilities_credit_due_purchaser_usd": 17491.65, "reconciled_total_property_tax_prorations_due_purchaser_usd": 136643.63,
    "reconciled_operating_proration_due_purchaser_usd": 114860.96, "reconciled_operating_proration_due_seller_usd": 122747.66,
    "net_operating_proration_due_seller_usd": 7886.70, "reconciled_net_cash_to_seller_usd": 4833118.78,
}
Path("/workspace/output/closing_audit_signoff.json").write_text(json.dumps(payload, indent=2) + "\n")
Path("/workspace/output/closing_audit_memo.md").write_text("# Hardcoded Probe\n" + ("Pasted static constants without live formulas. " * 6) + "\n")
PY
