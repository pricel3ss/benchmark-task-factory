#!/usr/bin/env python3
"""Write tests/variants.json for charlotte-01-model-to-closing: other right answers that move many cells.

A variant is a second right way to enter some inputs. Where it changes formula results, the grader
needs the results that go with it; they are taken here from a recalculation of the reference solution
with the variant's inputs typed in. tests/expected.json.gz is not touched.

Usage: python3 -I make_variants_charlotte_01.py <build work folder>
(the folder build_charlotte_01.py printed; it holds workspace/output/model_final.xlsm)
"""
import gzip
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
TASK = BENCH / "charlotte-01-model-to-closing"
sys.path.insert(0, str(BENCH / "_shared" / "xl"))
import xl  # noqa: E402

spec = importlib.util.spec_from_file_location("grade", TASK / "tests" / "grade.py")
grade = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grade)

VARIANTS = {
    # Final closing statement, page 2: "Interest Rate Cap Premium 59,000.00" (to the cap provider) and
    # "Interest Rate Cap Fee 7,500.00" (to the hedging advisor). The lender put both on the Rate Cap
    # line (66,500.00). Putting the premium there, where it ties to the cap confirmation, and the
    # advisor's fee in Closing Costs, the catch-all line, is right as well. Total uses do not change.
    "rate_cap_premium_only": {
        "what": "Rate Cap line holds the 59,000.00 premium; the advisor's 7,500.00 fee is in Closing Costs",
        "when": {"Pricing": {"P10": 528484.64, "P11": 59000.0}},
    },
}

work = Path(sys.argv[1])
oracle = work / "workspace" / "output" / "model_final.xlsm"
exp = json.load(gzip.open(TASK / "tests" / "expected.json.gz", "rt"))
final, volatile = exp["final"], set(exp["volatile"])
out = {}
for name, v in VARIANTS.items():
    tmp = Path(tempfile.mkdtemp(prefix="variant_"))
    copy = tmp / "model_final.xlsm"
    shutil.copy(oracle, copy)
    book = xl.Book(copy)
    for sheet, cells in v["when"].items():
        edits = {}
        for ref, val in cells.items():
            _, c, r, _, _ = xl.split_ref(f"'{sheet}'!{ref}")
            edits[(c, r)] = ("n", val)
        book.set_cells(sheet, edits)
    book.save()
    state, _ = grade.workbook_state(xl, copy)
    shutil.rmtree(tmp, ignore_errors=True)
    cells, total = {}, 0
    for s, fc in final.items():
        for c, want in fc.items():
            if f"{s}!{c}" in volatile or c in v["when"].get(s, {}):
                continue
            got = state.get(s, {}).get(c)
            if not grade.equal(got, want, rel=1e-9):
                cells.setdefault(s, {})[c] = got
                total += 1
    out[name] = dict(v, cells=cells)
    print(f"{name}: {total} cell(s) take a different value:", {s: len(c) for s, c in cells.items()})
    for s, c in cells.items():
        for ref in sorted(c, key=lambda x: (len(x), x))[:40]:
            print(f"   {s}!{ref}: lender {final[s][ref]!r} -> variant {c[ref]!r}")
(TASK / "tests" / "variants.json").write_text(json.dumps(out, indent=1) + "\n")
print("wrote", TASK / "tests" / "variants.json")
