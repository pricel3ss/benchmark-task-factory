# Bring the Charlotte loan model to closing

We closed the Home2 Suites Charlotte Uptown bridge loan on January 9, 2024. The underwriting model in `/workspace/deal/model/` is still the December 19 version. Bring it to its final, as-closed state.

**What has changed since December 19**

- The borrower sent its November 2023 income statement (`deal/financials/`). Roll the model's year-to-date and prior-year year-to-date columns forward to November, spreading the statement into the model's lines the same way the model already does. Leave the figures in the trailing-twelve-month (TTM) column as they are.
- The title company issued the final closing statement (`deal/closing/`). True up the uses of funds to it. Total uses should equal the borrower's charges on that statement plus the unsecured notes payoff of $9,244,368.29, which was paid outside closing.
- Set the closing date, and show the base case to initial maturity, with no extension.
- Refresh the forward curves from `deal/market/forward_curves_2024-01-09.csv`.

Change nothing else. The model must stay a working model: formulas intact and recalculating.

**Deliverables**

1. `/workspace/output/model_final.xlsm`: the updated model.
2. `/workspace/report.json`: what you changed, the source of each figure (file and line), your assumptions, and anything in the inputs that looks wrong.

**Tools.** There is no Excel here. `/workspace/tools/README.md` describes `xl`, which reads and edits cells inside the workbook and recalculates it with LibreOffice. Python with `openpyxl`, `xlrd`, `pandas` and `PyMuPDF` is installed.
