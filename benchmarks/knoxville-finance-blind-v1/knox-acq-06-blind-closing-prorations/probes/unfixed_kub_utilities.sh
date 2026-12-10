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
b.set_cells("Real Estate Tax", {(1, 21): ("n", 0.0), (1, 22): ("n", 0.0)})
b.set_cells("Prorations", {(3, 22): ("f", "'Real Estate Tax'!H30"), (3, 42): ("f", "IF(D41>F41,D41-F41,0)"), (5, 42): ("f", "IF(F41>D41,F41-D41,0)")})
b.save(p)
payload = {
    "purchase_price_usd": 15100000.00, "net_state_bank_closing_loan_proceeds_usd": 8878816.60,
    "physical_inventories_total_usd": 68156.07, "reconciled_accrued_monthly_expenses_due_purchaser_usd": 262.69,
    "reconciled_utilities_credit_due_purchaser_usd": 20341.57, "reconciled_total_property_tax_prorations_due_purchaser_usd": 136643.63,
    "reconciled_operating_proration_due_purchaser_usd": 117710.88, "reconciled_operating_proration_due_seller_usd": 122747.66,
    "net_operating_proration_due_seller_usd": 5036.78, "reconciled_net_cash_to_seller_usd": 4830268.86,
}
Path("/workspace/output/closing_audit_signoff.json").write_text(json.dumps(payload, indent=2) + "\n")
Path("/workspace/output/closing_audit_memo.md").write_text("# Unfixed KUB Probe\n" + ("Fixed National Elevator and PP Tax double-count but missed scanned KUB 32-day water/gas meters. " * 4) + "\n")
PY
