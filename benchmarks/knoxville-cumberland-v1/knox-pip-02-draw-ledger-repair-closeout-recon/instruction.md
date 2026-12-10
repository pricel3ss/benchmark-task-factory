# 22-Draw Construction Ledger Repair & Final PIP Closeout Reconciliation

**Review Date:** February 15, 2022  
**Role:** VP of Project Accounting, Peachtree Hotel Group  
**Property:** The Cumberland House, Tapestry Collection by Hilton (`PHVIF II Knoxville, LLC` — 1109 White Avenue, Knoxville, TN 37916)

## Situation

Sponsor Draw #22 has just been assembled in the latest 2022 Draw Schedule workbook under `/workspace/dataroom/PIP & Renovation/Draws/`, and Project Management has delivered the final closeout renovation budget under `/workspace/dataroom/PIP & Renovation/Estimates/` alongside closing statements and vendor/FF&E closeout packages in `/workspace/dataroom/`.

Before delivering the final closeout workbook and accounting sign-off memo to Cadence Bank and the investment committee, you must:
1. Audit and repair formula, range, and capital-stack defects in the live 5-sheet Draw Schedule workbook and save the repaired live workbook to `/workspace/output/draw_schedule_repaired.xlsx`.
2. Reconcile the repaired capital stack and every category-level variance between the final closeout renovation budget and the Draw Schedule's PIP renovation lines in `/workspace/output/closeout_reconciliation.json`.

A headless LibreOffice spreadsheet inspection helper is pre-installed at `xl` (`/opt/xl/xl.py`). Preserve live Excel/Calc formulas across the workbook—never replace working or repaired formulas with hardcoded static numbers.

---

## Part 1: Live Workbook Repairs (`/workspace/output/draw_schedule_repaired.xlsx`)

Starting from the latest 2022 Draw Schedule workbook in `/workspace/dataroom/PIP & Renovation/Draws/`, perform the following three repairs while leaving all valid historical vendor invoice rows in `Draw Detail`, `Adjustments`, and `OS&E BreakDown (D14)` intact:

1. **`Summary` Full-Range `Draw Detail` Aggregation:**
   - Audit the `SUMIFS` lookup ranges across all draw columns on `Summary` (`Closing` and all Sponsor Draws) and repair any earlier draw columns whose `Draw Detail` row ranges were truncated shorter than the later draw columns, so every draw column aggregates uniformly across the same full `Draw Detail` row range used by the later draws.
2. **Loan Modification Draw Capital-Stack Reconciliation:**
   - Reconcile the Loan Modification draw on `Summary` and its corresponding capital-source entries in `Draw Detail` against the executed **Loan Modification Closing Statement** in `/workspace/dataroom/PIP & Renovation/Draws/`:
     - The Loan Modification draw's gross loan advance on `Summary` must equal the exact total loan proceeds disbursed on the Loan Modification Closing Statement, and cumulative loan advances to date on `Summary` must use a clean horizontal `=SUM(...)` across the draw columns with **no** duplicate addition of Loan Modification closing fees.
     - Update the Loan Modification draw's `Equity Increase` entry in `Draw Detail` so that `Summary` reflects the exact net cash balance wired to Borrower's operating account after Loan Modification closing fees (rather than the gross loan advance).
     - Restore the `Total` Sources cell for the Loan Modification draw on `Summary` to a standard vertical `=SUM(...)` across the three capital-source rows (matching the other draw columns) and verify that every `Check: Should be Zero` cell (`Sources - Uses`) on `Summary` evaluates to `0.00`.
3. **Rebuild the Broken `LENDER` Executive Summary Sheet (`0` Formula Errors):**
   - Replace all `#REF!` and broken legacy template links on `LENDER` with live formulas referencing `Summary` (and clean `=SUM(...)` / arithmetic totals) so the entire 5-sheet workbook recalculates with **zero formula errors**, conforming strictly to the partition-complete layout below (`Row 25` and `Cell L32` cleared):
   - **Columns (`Row 7` & `Row 15` headers; Column `L` remains a blank spacer):**
     - `C`: `Original Budget` (`Summary` Column `C`)
     - `D`: `Adjustments` (`Summary` Column `D`)
     - `E`: `Adjusted Budget` (`=C+D` or `Summary` Column `E`)
     - `F`: `Closing` (`Summary` Column `F`)
     - `G`: `Equity Draws (1-2)` (sum of `Summary` Columns `G:H`, Sponsor Draws 1–2)
     - `H`: `Loan Mod (Draw 3)` (`Summary` Column `I`, Sponsor Draw 3)
     - `I`: `2020 Draws (4-13)` (sum of `Summary` Columns `J:S`, Sponsor Draws 4–13)
     - `J`: `2021 Draws (14-21)` (sum of `Summary` Columns `T:AA`, Sponsor Draws 14–21)
     - `K`: `Final Draw (22)` (`Summary` Column `AB`, Sponsor Draw 22)
     - `M`: `Spent to Date` (`=SUM(F...:K...)` or `Summary` Column `AD`)
     - `N`: `Remaining` (`=E...-M...` or `Summary` Column `AE`)
   - **Rows (`Column B` labels and `Summary` row mappings across Columns `C..K, M, N`):**
     - `Row 8`: `Equity Increase` → `Summary` Row `8`
     - `Row 9`: `Lender - State Bank and Trust Company` → `Summary` Row `9`
     - `Row 10`: `Equity - PHVIF II Knoxville, LLC` → `Summary` Row `10`
     - `Row 11`: `Total` → `=SUM(col8:col10)`
     - `Row 17`: `Acquisition` → sum of `Summary` Rows `15:16` (`Purchase Price` + `Closing Costs`)
     - `Row 18`: `Construction & Deferred Maintenance` → sum of `Summary` Rows `19:22` (`GC - Rooms/Public Space`, `General Contractor`, `Misc. Construction`, `Deferred Maintenance`)
     - `Row 19`: `Operating Equipment (OSE)` → `Summary` Row `38`
     - `Row 20`: `FF&E, Equipment, Signage & Tech` → sum of `Summary` Rows `25:37` (all FF&E/Equipment/Signage/Technology lines from `FF&E` through `Interior Signage`)
     - `Row 22`: `Professional Fees` → sum of `Summary` Rows `41:44` (`Project Management`, `Architecture and Design`, `Branding Consultant`, `Misc. Reimburseables`)
     - `Row 23`: `Defeasance & Liquidated Damages` → sum of `Summary` Rows `45:46`
     - `Row 24`: `Working Capital & Contingency` → sum of `Summary` Rows `49:50`
     - `Row 25`: *(blank — clear legacy `#REF!` cells)*
     - `Row 27`: `Total Project Cost` → `=SUM(col17:col26)`
     - `Row 28` (`Cols F..K, M, N`): `% of Adjusted Budget` → `=col27/$E$27`
     - `Row 32` (`Cols C..K, M, N`): `Check vs Summary` → `Summary` Row `52` minus `LENDER` Row `27` (must evaluate to `0.00` in every column).

---

## Part 2: Closeout Reconciliation JSON (`/workspace/output/closeout_reconciliation.json`)

Write a valid JSON report to `/workspace/output/closeout_reconciliation.json` matching the exact schema below.

- Currency values should be rounded to 2 decimal places (`USD`); draw indices and counts are integers.
- In `pip_budget_vs_draw_schedule_bridge`, compare the final closeout renovation budget (Total Revised Budget across Construction, FF&E, and Professional Fees) against the Draw Schedule's Adjusted Budget across the corresponding PIP renovation lines (`Summary` Construction, FF&E, and non-financing Professional Fee categories, excluding Acquisition, Defeasance, Liquidated Damages, Working Capital, and Contingency).
- Evaluate the two General Contractor lines (`GC - Rooms/Public Space` plus `GC - Exterior` / `General Contractor`) as a single combined General Contractor category (because the Draw Schedule consolidates direct interior and exterior GC spend onto one line), yielding 21 comparable PIP renovation categories across Construction, FF&E/OS&E, and non-financing Professional Fees.
- Report signed category variances using the sign convention **`Final_Budget_Revised - Draw_Schedule_Adjusted`**, counting a category as having a non-zero variance if its 2-decimal-place rounded magnitude is at least `$0.01` (`|delta| >= 0.01`). Report the total count of non-zero categories in `nonzero_pip_category_variance_count`, the largest and second-largest category variances (by absolute dollar magnitude) in their dedicated fields, and the remaining non-zero signed category variances sorted in ascending algebraic order in `remaining_three_nonzero_category_variances_sorted_asc_usd`.
- Identify the vendor aging statement in `/workspace/dataroom/` that explains the single largest category dollar variance between the final closeout renovation budget and the Draw Schedule, reporting the vendor's name, gross open unpaid invoices on that statement, and any unapplied prior payment credit appearing on that statement (both as positive unsigned dollar magnitudes).
- Report `loan_drawn_overstatement_fixed_usd`, `loan_mod_closing_fees_usd`, and `loan_mod_net_equity_reimbursement_wire_usd` as positive unsigned dollar magnitudes.

```json
{
  "loan_mod_and_debt_capacity": {
    "loan_mod_sponsor_draw_num": 0,
    "modified_loan_commitment_usd": 0.0,
    "loan_mod_gross_loan_proceeds_usd": 0.0,
    "loan_mod_closing_fees_usd": 0.0,
    "loan_mod_net_equity_reimbursement_wire_usd": 0.0,
    "unrepaired_reported_cumulative_loan_drawn_usd": 0.0,
    "repaired_true_cumulative_loan_drawn_usd": 0.0,
    "loan_drawn_overstatement_fixed_usd": 0.0,
    "repaired_true_undrawn_loan_commitment_usd": 0.0,
    "repaired_cumulative_equity_increase_contributed_usd": 0.0
  },
  "pip_budget_vs_draw_schedule_bridge": {
    "final_closeout_budget_total_pip_usd": 0.0,
    "draw_schedule_pip_drawn_to_date_usd": 0.0,
    "draw_schedule_pip_remaining_unspent_adjusted_usd": 0.0,
    "draw_schedule_pip_adjusted_subtotal_usd": 0.0,
    "total_pip_variance_fb_minus_ds_usd": 0.0,
    "nonzero_pip_category_variance_count": 0,
    "largest_variance_vendor_name": "",
    "largest_variance_category_delta_fb_minus_ds_usd": 0.0,
    "largest_variance_vendor_open_invoices_gross_usd": 0.0,
    "largest_variance_vendor_unapplied_payment_credit_usd": 0.0,
    "second_largest_variance_category_delta_fb_minus_ds_usd": 0.0,
    "remaining_three_nonzero_category_variances_sorted_asc_usd": [
      0.0,
      0.0,
      0.0
    ]
  }
}
```
