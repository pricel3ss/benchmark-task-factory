# Working on the model without Excel

`xl` edits the workbook file directly and recalculates it with headless LibreOffice. LibreOffice
never saves the file, so formulas, names, charts, macros and what-if tables you do not touch stay
exactly as they were.

```
xl sheets  FILE                               list sheets with their used range
xl get     FILE 'Sheet!A1:C10' [more ...]     stored value and formula of each cell (--json for JSON)
xl find    FILE TEXT [--sheet NAME]           cells whose value or formula contains TEXT
xl set     FILE 'Sheet!A1=123' 'Sheet!B2==SUM(A1:A9)' 'Sheet!C3=some text' [--out NEW.xlsm]
xl set     FILE --json edits.json             [{"cell": "Sheet!A1", "value": 123}, {"cell": "Sheet!B2", "formula": "SUM(A1:A9)"}]
xl recalc  FILE [--write] [--json values.json]
```

- Quote sheet names that contain spaces: `"'Historical CF'!T26"`.
- `get` and `find` show the results stored in the file. After `set` they are stale until you run
  `xl recalc FILE --write`, which recalculates and stores every formula result.
- In `set`, a second `=` starts a formula (`Sheet!B2==A1*2`), a number is stored as a number,
  other text as text, and `Sheet!A1=` clears the cell.
- `xl set` will not overwrite an array formula, a what-if table, or the anchor cell of a formula
  shared by other cells.
- From Python: `import sys; sys.path.insert(0, "/opt/xl"); import xl` gives `xl.Book(path)`,
  `book.cells(sheet)`, `book.set_cells(sheet, {...})`, `book.save()` and `xl.recalculate(path)`.

The model was built in Excel. This copy differs from the lender's file in three ways, none of which
changes a number: 41 cells that pulled from the lender's internal database now hold the pulled
values, `TEXT(x,"yyy")` is written `TEXT(x,"yyyy")`, and one cell uses `N()` to read a text cell as zero.
