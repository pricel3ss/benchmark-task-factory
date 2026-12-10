#!/usr/bin/env python3
"""Cell-level comparison of two versions of a workbook. Read-only; nothing is recalculated.

Reports, per sheet: typed-in values that changed, formulas that changed, and how many formula
results moved (from the values Excel stored in each file).

Usage:
  python3 -I version_diff.py <old.xlsm> <new.xlsm> [--sheet NAME ...] [--max N] [--json out.json]
    --sheet   print every change on these sheets (default: a few examples per sheet)
    --skip    sheets to leave out (repeatable)
"""
import argparse
import json
import sys
from pathlib import Path

HARNESS = Path(__file__).resolve().parents[3] / "research_notes" / "Emulating Excel for agent environments" / "fidelity_test"
sys.path.insert(0, str(HARNESS))
from lo_fidelity import a1, parse_workbook  # noqa: E402


def label(vals, forms, c, r):
    """First text typed into the row (left of the cell) and the nearest text above in the column."""
    row = ""
    for cc in range(0, c):
        v = vals.get((cc, r))
        if v and v[0] == "s" and v[1].strip():
            row = v[1].strip()
            break
    head = ""
    for rr in range(r - 1, max(-1, r - 80), -1):
        v = vals.get((c, rr))
        if v and v[0] == "s" and v[1].strip():
            head = v[1].strip()
            break
    return row[:40], head[:24]


def show(v):
    if v is None:
        return "(empty)"
    if v[0] == "n":
        return repr(round(v[1], 10)) if v[1] is not None else "(empty)"
    return repr(v[1])[:40]


def norm(f, pos):
    if f is None:
        return None
    if f[0] == "shared" and f[3] is not None:
        return ("shared", f[1], pos[0] - f[3][0], pos[1] - f[3][1])
    return (f[0], f[1])


def moved(a, b):
    if a is None or b is None:
        return a != b
    if a[0] == "n" and b[0] == "n" and a[1] is not None and b[1] is not None:
        return abs(a[1] - b[1]) > 1e-9 * max(1.0, abs(a[1]), abs(b[1]))
    return a != b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("old", type=Path)
    ap.add_argument("new", type=Path)
    ap.add_argument("--sheet", action="append", default=[])
    ap.add_argument("--skip", action="append", default=[])
    ap.add_argument("--max", type=int, default=6)
    ap.add_argument("--json", type=Path)
    args = ap.parse_args()

    A, B = parse_workbook(args.old), parse_workbook(args.new)
    added = [s for s in B["sheets"] if s not in A["sheets"]]
    gone = [s for s in A["sheets"] if s not in B["sheets"]]
    print(f"old: {args.old.name}\nnew: {args.new.name}")
    if added or gone:
        print(f"sheets added: {added}; removed: {gone}")
    out = {"old": args.old.name, "new": args.new.name, "sheets_added": added, "sheets_removed": gone, "sheets": {}}
    for s in B["sheets"]:
        if s not in A["cells"] or s in args.skip:
            continue
        va, fa = A["cells"][s]
        vb, fb = B["cells"][s]
        consts, formulas, results = [], [], 0
        for pos in sorted(set(va) | set(vb), key=lambda p: (p[1], p[0])):
            x, y = fa.get(pos), fb.get(pos)
            if x is None and y is None:
                if moved(va.get(pos), vb.get(pos)):
                    consts.append((pos, va.get(pos), vb.get(pos)))
            elif norm(x, pos) != norm(y, pos):
                formulas.append((pos, x[1] if x else show(va.get(pos)), y[1] if y else show(vb.get(pos))))
            elif moved(va.get(pos), vb.get(pos)):
                results += 1
        if not consts and not formulas and not results:
            continue
        print(f"\n## {s}: typed-in values changed {len(consts)}, formulas changed {len(formulas)}, formula results moved {results}")
        full = s in args.sheet
        rec = {"constants": [], "formulas": [], "results_moved": results}
        for pos, x, y in consts:
            row, head = label(vb, fb, *pos)
            rec["constants"].append({"cell": a1(*pos), "row": row, "column": head, "old": x[1] if x else None, "new": y[1] if y else None})
        for pos, x, y in formulas:
            row, head = label(vb, fb, *pos)
            rec["formulas"].append({"cell": a1(*pos), "row": row, "column": head, "old": x, "new": y})
        out["sheets"][s] = rec
        for i, c in enumerate(rec["constants"]):
            if not full and i >= args.max:
                print(f"   ... {len(rec['constants']) - i} more typed-in values")
                break
            print(f"   {c['cell']:<7} [{c['row']} | {c['column']}] {c['old']!r} -> {c['new']!r}"[:230])
        for i, c in enumerate(rec["formulas"]):
            if not full and i >= args.max:
                print(f"   ... {len(rec['formulas']) - i} more formulas")
                break
            print(f"   {c['cell']:<7} [{c['row']} | {c['column']}] F: {str(c['old'])[:70]}  ->  {str(c['new'])[:70]}"[:260])
    if args.json:
        args.json.write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
