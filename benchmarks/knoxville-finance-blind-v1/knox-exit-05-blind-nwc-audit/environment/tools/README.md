# Working on Excel Workbooks Without Desktop Excel (`xl`)

`xl` edits `.xlsx` and `.xlsm` workbooks directly at the XML level and recalculates formulas via headless LibreOffice:

```bash
xl sheets  FILE
xl get     FILE "'SALES ANALYSIS'!C1:N44" [--json]
xl find    FILE TEXT [--sheet NAME]
xl set     FILE "'SALES ANALYSIS'!A1=123" "'SALES ANALYSIS'!B2==SUM(A1:A9)" [--out OUT.xlsx]
xl recalc  FILE --write [--iterate]
```

Always run `xl recalc FILE --write` after editing formulas so cached `<v>` results are synchronized.
