#!/usr/bin/env python3
"""peek.py <workdir/wbNN> <Sheet!A1> ... : Excel cached value + formula vs LibreOffice value for given cells."""
import pickle, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import lo_fidelity as L
w = Path(sys.argv[1])
src = next((w / "in").glob("wb.*"))
wb = L.parse_workbook(src)
lo = pickle.load(open(w / "lo.pkl", "rb"))
data = lo.get("data_final", lo["data"])
for ref in sys.argv[2:]:
    sh, cell = ref.rsplit("!", 1)
    m = re.match(r"([A-Z]+)(\d+)", cell)
    k = (L.col2n(m.group(1)), int(m.group(2)) - 1)
    vals, forms = wb["cells"][sh]
    f = forms.get(k)
    lv = "(outside box)"
    if sh in data:
        c0, r0, arr = data[sh]
        try:
            lv = arr[k[1] - r0][k[0] - c0] if k[1] >= r0 and k[0] >= c0 else "(outside box)"
        except IndexError:
            pass
    ev = vals.get(k)
    ev = (ev[0], ev[1][:60] if isinstance(ev[1], str) else ev[1]) if ev else None
    print(f"{ref}: excel={ev!r} lo={lv[:60] if isinstance(lv, str) else lv!r} kind={f[0] if f else 'constant'} f={re.sub(chr(10), ' ', f[1])[:230] if f else ''}")
