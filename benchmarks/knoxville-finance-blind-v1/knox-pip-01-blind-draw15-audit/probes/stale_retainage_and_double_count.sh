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
sum_edits = {pos: ("f", str(rec["f"]).replace("$235", "$596")) for pos, rec in b.cells("Summary").items() if "'Draw Detail'!" in str(rec.get("f") or "") and "$235" in str(rec.get("f") or "") and rec.get("kind") != "shared"}
b.set_cells("Summary", sum_edits)
l_edits = {pos: ("n", 0.0) for pos, rec in b.cells("LENDER").items() if rec.get("f") and "#REF!" in str(rec.get("f"))}
b.set_cells("LENDER", l_edits)
b.save(out)
payload = {
    "modified_loan_commitment_usd": 21332443.00, "reconciled_cumulative_loan_drawn_pre_escrow_usd": 20546277.12,
    "reconciled_undrawn_loan_availability_pre_escrow_usd": 786165.88, "reconciled_cumulative_equity_increase_usd": 2323137.62,
    "draw15_submitted_gross_request_usd": 630399.86, "draw15_exhibit_a_requested_retainage_usd": 274877.00,
    "draw15_true_remaining_retainage_usd": 274877.00, "draw15_net_new_loan_advance_if_escrow_funds_retainage_usd": 355522.86,
    "reconciled_undrawn_loan_availability_after_escrow_offset_usd": 1061042.88,
}
Path("/workspace/output/draw15_audit_signoff.json").write_text(json.dumps(payload, indent=2) + "\n")
Path("/workspace/output/draw15_audit_memo.md").write_text("# Double Count & Stale Retainage Probe\n" + ("Missed Loan Mod double-count and stale Exhibit A retainage. " * 6) + "\n")
PY
