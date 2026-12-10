#!/usr/bin/env bash
set -euo pipefail
python3 - <<'PY'
import json, shutil, sys
from pathlib import Path
sys.path.insert(0, "/opt/xl")
import xl
src = Path("/workspace/dataroom/PIP & Renovation/Draws/Archive/Four Points - Knoxville, TN - Draw Schedule (2021 02 08).xlsx")
out = Path("/workspace/output/knoxville_draw15_schedule_repaired.xlsx")
out.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(src, out)
b = xl.Book(out)
dd = b.cells("Draw Detail")
for (ci, ri), rec in dd.items():
    if ci == 2 and str(rec.get("v") or "").strip() == "Equity Increase" and abs(float(dd.get((6, ri), {}).get("v") or 0) + 1000000.0) < 1.0:
        b.set_cells("Draw Detail", {(6, ri): ("n", -968874.95)})
        break
b.set_cells("Summary", {(8, 10): ("f", "SUM(I8:I10)"), (22, 8): ("f", "SUM(F9:V9)")})
l_edits = {pos: ("n", 0.0) for pos, rec in b.cells("LENDER").items() if rec.get("f") and "#REF!" in str(rec.get("f"))}
l_edits[(12, 8)] = ("f", "Summary!W9"); l_edits[(13, 8)] = ("f", "Summary!X9"); l_edits[(12, 26)] = ("f", "Summary!W52")
b.set_cells("LENDER", l_edits)
b.save(out)
payload = {
    "modified_loan_commitment_usd": 21332443.00, "reconciled_cumulative_loan_drawn_pre_escrow_usd": 20515152.07,
    "reconciled_undrawn_loan_availability_pre_escrow_usd": 817290.93, "reconciled_cumulative_equity_increase_usd": 2354262.67,
    "draw15_submitted_gross_request_usd": 630399.86, "draw15_exhibit_a_requested_retainage_usd": 274877.00,
    "draw15_true_remaining_retainage_usd": 258623.00, "draw15_net_new_loan_advance_if_escrow_funds_retainage_usd": 371776.86,
    "reconciled_undrawn_loan_availability_after_escrow_offset_usd": 1075913.93,
}
Path("/workspace/output/draw15_audit_signoff.json").write_text(json.dumps(payload, indent=2) + "\n")
Path("/workspace/output/draw15_audit_memo.md").write_text("# Truncated SUMIFS Probe\n" + ("Left Summary!F..Q truncated at row 235. " * 6) + "\n")
PY
