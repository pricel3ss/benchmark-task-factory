# Working on Excel Workbooks Without Desktop Excel (`xl`)

`xl` edits `.xlsx` and `.xlsm` workbooks directly at the XML level and recalculates formulas via headless LibreOffice:

```bash
xl sheets  FILE
xl get     FILE 'Settlement!A1:E41' [--json]
xl find    FILE TEXT [--sheet NAME]
xl set     FILE 'Settlement!A1=123' 'Settlement!B2==SUM(A1:A9)' [--out OUT.xlsx]
xl recalc  FILE --write [--iterate]
```

Always run `xl recalc FILE --write` after editing formulas so cached `<v>` results are synchronized.
