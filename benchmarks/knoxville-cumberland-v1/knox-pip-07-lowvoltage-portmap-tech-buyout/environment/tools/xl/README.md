# `xl` — Direct XML Workbook Inspection, Editing, and Headless LibreOffice Recalculation

`xl` (`/usr/local/bin/xl`, backed by `/opt/xl/xl.py`) inspects and edits `.xlsx` / `.xlsm` workbooks directly at the XML level without stripping macros, comments, drawings, or data-validation rules, and refreshes formula results in a temporary headless LibreOffice Calc session (`xl recalc FILE --write`).
