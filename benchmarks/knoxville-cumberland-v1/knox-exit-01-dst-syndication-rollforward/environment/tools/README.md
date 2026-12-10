# Working on Macro-Enabled `.xlsm` & `.xlsx` Workbooks Without Desktop Excel (`xl`)

`xl` edits `.xlsm` and `.xlsx` workbooks directly at the OOXML level (preserving `xl/vbaProject.bin` macros and all formatting/formulas) and recalculates formulas via headless LibreOffice:

```bash
xl sheets  FILE
xl get     FILE 'Assumptions!A1:T65' [--json]
xl find    FILE TEXT [--sheet NAME]
xl set     FILE 'Assumptions!D9=33850000' "Assumptions!D10=='Ameris Carry'!D29" [--out OUT.xlsm]
xl recalc  FILE --write --iterate
```

**Important for `.xlsm` models:**
1. Always edit `.xlsm` workbooks via `xl` (`xl set` CLI or `import xl; book = xl.Book(...)`), **never** by resaving in `openpyxl` without `keep_vba=True` or resaving directly via LibreOffice Calc, which strips `vbaProject.bin` or corrupts shared formulas.
2. When a workbook contains circular references (such as bridge-carry capitalization), always pass `--iterate` to `xl recalc FILE --write --iterate` (or `xl.recalculate(path, iterate=True)`).
