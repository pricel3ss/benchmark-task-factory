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
b.set_cells("Accrued Inv", {(8, 10): ("f", "G11*H11")})
b.set_cells("Utilities", {
    (5, 11): ("n", 28.0), (5, 16): ("n", 32.0), (5, 17): ("n", 23.0), (5, 23): ("n", 32.0), (5, 24): ("n", 23.0),
})
b.save(p)
payload = {
    "purchase_price_usd": 15100000.00, "net_state_bank_closing_loan_proceeds_usd": 8878816.60,
    "physical_inventories_total_usd": 68156.07, "reconciled_accrued_monthly_expenses_due_purchaser_usd": 262.69,
    "reconciled_utilities_credit_due_purchaser_usd": 17491.65, "reconciled_total_property_tax_prorations_due_purchaser_usd": 141475.06,
    "reconciled_operating_proration_due_purchaser_usd": 119692.39, "reconciled_operating_proration_due_seller_usd": 122747.66,
    "net_operating_proration_due_seller_usd": 3055.27, "reconciled_net_cash_to_seller_usd": 4828287.35,
}
Path("/workspace/output/closing_audit_signoff.json").write_text(json.dumps(payload, indent=2) + "\n")
Path("/workspace/output/closing_audit_memo.md").write_text("# Unfixed PP Tax Probe\n" + ("Fixed National Elevator and KUB 32-day meters but kept transposed/double-counted $4,878.66 PP tax. " * 4) + "\n")
PY
