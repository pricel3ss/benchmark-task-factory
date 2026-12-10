# Working on the .xlsm model without Excel

`xl` edits workbook OOXML directly and recalculates via headless LibreOffice without ever saving
through LibreOffice, keeping VBA macros, defined names, charts, shared formulas, and styles intact.

```
xl sheets  FILE                               list sheets with their used range
xl get     FILE 'Sheet!A1:C10' [more ...]     stored value and formula of each cell (--json for JSON)
xl find    FILE TEXT [--sheet NAME]           cells whose value or formula contains TEXT
xl set     FILE 'Sheet!A1=123' 'Sheet!B2==SUM(A1:A9)' 'Sheet!C3=some text' [--out NEW.xlsm]
xl set     FILE --json edits.json             [{"cell": "Sheet!A1", "value": 123}, {"cell": "Sheet!B2", "formula": "SUM(A1:A9)"}]
xl recalc  FILE [--write] [--iterate] [--json values.json]
```
