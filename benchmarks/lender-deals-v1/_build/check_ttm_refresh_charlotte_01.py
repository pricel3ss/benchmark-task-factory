"""Are the trailing-twelve-month figures one attempt typed the right November figures? Reads only."""
import sys
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter as L
final_path, out_path = sys.argv[1], sys.argv[2]
ROWS = [13, 26, 28, 29, 32, 34, 40, 41, 42, 43, 44, 45, 46, 53, 55]
def grid(path, data_only):
    wb = load_workbook(path, read_only=True, data_only=data_only, keep_vba=False)
    ws = wb["Historical CF"]
    g = {}
    for row in ws.iter_rows(min_row=5, max_row=56, min_col=1, max_col=28):
        for c in row:
            if c.value is not None:
                g[c.coordinate] = c.value
    wb.close()
    return g
fv, ov, of = grid(final_path, True), grid(out_path, True), grid(out_path, False)
print("row 6 headings:", {L(i): str(fv.get(f"{L(i)}6"))[:22] for i in range(3, 29) if fv.get(f"{L(i)}6")})
ye = next((L(i) for i in range(3, 29) if str(fv.get(f"{L(i)}6", "")).strip() in ("2022", "YE 2022", "FY 2022", "2022.0")), None)
print("year-end 2022 column:", ye)
num = lambda v: v if isinstance(v, (int, float)) else None
for r in ROWS:
    label = next((str(fv.get(f"{c}{r}")) for c in ("A", "B", "C") if isinstance(fv.get(f"{c}{r}"), str)), "?")[:26]
    y, x, t = (num(fv.get(f"{ye}{r}")) if ye else None), num(fv.get(f"X{r}")), num(fv.get(f"T{r}"))
    want = y + x - t if None not in (y, x, t) else None
    got, typed = num(ov.get(f"AB{r}")), of.get(f"AB{r}")
    ok = want is not None and got is not None and abs(want - got) <= max(0.51, 1e-6 * abs(want))
    print(f"AB{r:<3} {label:<26} lender {str(fv.get(f'AB{r}'))[:12]:>12} | attempt {str(got)[:12]:>12} ({'formula' if str(typed).startswith('=') else 'typed'}) | YE22+YTD-YTD LY {str(round(want, 2) if want is not None else None):>12} | {'match' if ok else 'DIFFERS'}")
