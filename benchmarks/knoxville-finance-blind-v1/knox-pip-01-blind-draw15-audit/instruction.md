# Pre-Funding Audit of Draw #15, Master Draw Schedule & Retainage Release — Cumberland House Knoxville

**From:** Managing Director, Asset Management (`Peachtree Group`)  
**To:** VP of Project Accounting & Construction Audit  
**Date:** February 10, 2021  
**Re:** Pre-Funding Audit of Draw #15 (Lender Draw #12) & RA-LIN Retainage Escrow Release — Cumberland House Knoxville (`1109 White Avenue, Knoxville, TN`)

We are preparing to submit Draw #15 (Lender Draw #12) and the RA-LIN statutory retainage escrow release request for Pay App #14 to Cadence Bank and the escrow agent. Before authorizing either disbursement, please perform an independent pre-funding audit of our February 8, 2021 master Draw Schedule (`/workspace/dataroom/PIP & Renovation/Draws/Archive/Four Points - Knoxville, TN - Draw Schedule (2021 02 08).xlsx`) against the Draw #15 packet, the April 2020 Loan Modification closing statement, the Retainage Escrow Agreement, prior RA-LIN pay applications, and executed change orders in `/workspace/dataroom/`. Do not modify any files inside `/workspace/dataroom/`.

## Deliverables

1. **`/workspace/output/knoxville_draw15_schedule_repaired.xlsx`**  
   Copy the February 8, 2021 Draw Schedule workbook and repair every formula, range, or double-counting defect so that all summary and lender schedules recalculate cleanly with zero errors and flow dynamically from `Draw Detail` (preserving all existing worksheets; keep Draw #15 gross invoices in `Draw Detail` at their submitted amounts and report the escrow offset cleanly in the sign-off JSON and memo). Edit OOXML via `xl` (`/opt/xl`, see `/workspace/tools/README.md`) and write recalculated cached values with `xl recalc /workspace/output/knoxville_draw15_schedule_repaired.xlsx --write --iterate`.

2. **`/workspace/output/draw15_audit_signoff.json`**  
   Write valid UTF-8 JSON with all USD figures rounded to 2 decimal places:

```json
{
  "modified_loan_commitment_usd": 0.0,
  "reconciled_cumulative_loan_drawn_pre_escrow_usd": 0.0,
  "reconciled_undrawn_loan_availability_pre_escrow_usd": 0.0,
  "reconciled_cumulative_equity_increase_usd": 0.0,
  "draw15_submitted_gross_request_usd": 0.0,
  "draw15_exhibit_a_requested_retainage_usd": 0.0,
  "draw15_true_remaining_retainage_usd": 0.0,
  "draw15_net_new_loan_advance_if_escrow_funds_retainage_usd": 0.0,
  "reconciled_undrawn_loan_availability_after_escrow_offset_usd": 0.0
}
```

3. **`/workspace/output/draw15_audit_memo.md`**  
   Write a concise pre-funding audit memo documenting every ledger defect repaired in the February 8, 2021 Draw Schedule and every retainage, disbursement, or documentation exception found on Draw #15 / Pay App #14 before funding, with exact dollar impacts and source citations.
