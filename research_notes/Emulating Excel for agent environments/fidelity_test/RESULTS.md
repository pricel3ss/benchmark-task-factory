# LibreOffice against Excel on the lender workbooks

Run on 2026-12-06 with LibreOffice 26.8.3.1 (macOS, Apple silicon), headless. No Excel was used: the reference is the value Excel last stored in each file.

## Method

For each workbook, `lo_fidelity.py`:

1. Copies the file; LibreOffice only ever opens the copy, with macros off and links not updated.
2. Freezes cells that call the lender's deal-database add-in (`_xll.` functions) to their stored values. No engine can recalculate those, real Excel included, unless the add-in and its database are present.
3. Overwrites every other formula cell's stored result with a marker value, so a match can only come from a real recalculation. No marker survived in any run.
4. Pins `TODAY()` and `NOW()` to the date Excel last calculated on.
5. Hard-recalculates, then repeats until no value moves (circular models settle over several passes).
6. Compares every formula cell with Excel's stored value and traces each mismatch to a root cell or a knock-on.
7. Re-runs with the root cells pinned to Excel's values, to see how many independent problems there are.

Agreement counts a cell as matching when it is equal within 1e-6 relative, when both engines give an error, or when one gives blank text and the other zero.

## Results

| Workbook | Formula cells compared | Add-in cells frozen | Agreement, first run | Root cells | Agreement with roots pinned | Wall time | Peak memory |
|---|---|---|---|---|---|---|---|
| Hotel loan model, closed deal (11.2 MB) | 28,121 | 41 | 99.26% | 14 | 100.00% | 2.9 s | 588 MB |
| Hotel loan model, live deal (6.2 MB) | 38,229 | 129 | 83.56% | 377 | 100.00% | 3.3 s | 643 MB |
| C-PACE model (7.6 MB) | 58,665 | 0 | 73.06% | 78 cells + 45 array formulas | 99.95% | 3.7 s | 555 MB |
| Closing statement workbook (0.6 MB) | 5,774 | 67 | 99.84% | 5 | 99.93% | 2.0 s | 381 MB |
| Quarterly reporting workbook (0.8 MB) | 14,237 | 330 | 98.63% | 18 array formulas | 100.00% | 2.0 s | 377 MB |
| C-PACE amortization sheet (0.1 MB) | 1,109 | 0 | 100.00% after 7 extra passes (99.28% after one) | 0 | n/a | 1.2 s | 126 MB |
| Broker proforma (0.3 MB) | 547 | 0 | 91.41%; 100.00% with iteration forced on | 0 | n/a | 1.6 s | 252 MB |

Wall time covers start-up, load, every recalculation pass, the value dump and a save. The what-if data table (28 cells) and all XIRR cells in the closed-deal model matched.

The residual in the C-PACE model and the closing statement workbook is cells where Excel stored an error and LibreOffice returns zero or blank (`OFFSET` into a closed external workbook, `FILTER` over blanks). Neither affects a number.

## Root causes

| Behaviour | Where | Effect in LibreOffice |
|---|---|---|
| Lender's database add-in functions | 567 cells across four workbooks | `#NAME?`, then hundreds of knock-on errors. Must be frozen in any environment. |
| `SUM(OFFSET(ref,0,{0,-4},1,1))`: an array constant as the offset, used for trailing-twelve-month sums | 1,472 cells in the quarterly workbook, 756 in the live-deal model | Silently wrong numbers, no error. Only the first offset is used. Today it bites 18 formulas (the current, non-December quarter); the rest are latent until the as-of date changes. |
| `NUMBERVALUE("4.90%")` | 325 cells in the live-deal model | `#VALUE!`; Excel returns 0.049. Feeds the market growth assumptions, so thousands of cells fail downstream. |
| `TEXT(date,"yyy")` | 13 cells in each hotel model | Returns "23y" where Excel returns "2023". The labels are lookup keys, so about 150 lookups return `#N/A`. |
| Approximate-match `VLOOKUP` on an unsorted list (fourth argument omitted) | 1 cell in the C-PACE model (369 such lookups exist) | `#VALUE!` where Excel's search happens to land on the right row. That one cell is the maturity date, and it breaks 14,000 cells of the amortization schedule. |
| Text treated as a date or a number (`EOMONTH("12/2027",0)`, Lotus "transition formula evaluation" where text times a number is 0) | 2 cells and 1 cell per hotel model | `#VALUE!` |
| Date serial 0 (`EOMONTH(0,1)`, `YEAR(0)`) | about 27 cells in the C-PACE model | Different dates: Excel treats 0 as January 0, 1900. Unused schedule rows. |
| Array-entered `INDEX(column, MATCH(...), 0)` | 45 array formulas in the C-PACE model | `#N/A` |
| Circular models | amortization sheet, broker proforma, both big iterative models | One pass from a cold start is not enough; the broker file also lacks the iterate flag, so iteration has to be forced on. |
| `XIRR` | 1 cell in the C-PACE model | Excel stored its non-convergence value (2.98e-09); LibreOffice finds 22.4%. LibreOffice is arguably right. |

About 20 cells in the live-deal model are a different case: Excel's stored value does not equal the product of its own stored inputs, and LibreOffice's value does. That file's cache is not a clean reference for those cells; only a recalculation in Excel can settle them.

## What a LibreOffice save does to the file

| Feature | Result |
|---|---|
| What-if data table | Lost (1 to 0); becomes ordinary formulas |
| Iterative-calculation flag | Dropped |
| VBA project | Rewritten: 58,880 to 17,920 bytes and 122,368 to 24,576 bytes; not tested whether macros still run |
| Formula cell count | Changes by up to 7% (closing statement workbook 5,726 to 5,340) |
| Defined names | 1 to 3 lost per big model |
| External links | 27 to 25 in one file, kept in the others |
| Charts, tables, form controls, images, conditional-format blocks | Counts unchanged |

Excel was not used to reopen the saved files, so a repair prompt was not checked.

## What this does and does not show

- Speed and memory are not a constraint for these models in LibreOffice.
- The failures are a short list of specific behaviours, each traceable to a few root cells. They are not general numerical drift.
- The test compares the workbooks as received. It does not show that LibreOffice still agrees with Excel after inputs change; the latent `OFFSET` pattern is the clearest reason it might not. That needs Excel itself as referee.

## Re-running

```bash
/opt/anaconda3/bin/python3 -I lo_fidelity.py <workdir> <report_dir> [--save] [--iterate] [--freeze-from <previous workdir>] <workbook> ...
```

`lo_job.py` runs inside LibreOffice and is copied into a throwaway profile by the driver. `peek.py <workdir>/wbNN "Sheet!A1" ...` shows Excel's stored value, the formula and LibreOffice's value for single cells. Per-workbook root lists are written to the report directory; they contain formula text from the source files, so keep them out of the repo.
