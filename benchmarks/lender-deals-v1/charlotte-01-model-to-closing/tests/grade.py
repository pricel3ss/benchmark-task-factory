#!/usr/bin/env python3
"""Deterministic grader for charlotte-01-model-to-closing.

The agent's workbook is recalculated here, in the verifier's own LibreOffice, so stored results in
the file are never trusted. Every cell is then compared with the expected final state, which the
build proved equal to the lender's real final model.

Checks (all must pass for reward 1.0):
  historicals      the 37 historical cash-flow inputs for November 2023 year to date
  sources_uses     payoffs, unsecured notes, closing costs and rate cap on the uses table
  closing_terms    closing date and the no-extension flag
  forward_curves   the refreshed curve table and its date
  outputs          at least 99.5% of the formula results that should move match the final model
  untouched        at least 99.9% of everything else is unchanged, and no other typed-in value is changed
  live_model       after a spread change made by the grader, the model's outputs move as they should

The lender's final file is not the only right answer in a few cells. `alternatives` below lists them:
a cell that equals the lender's value passes, and so does a cell that holds the other right value.
Where another right way to enter an input moves formula results as well, tests/variants.json holds
the inputs and the results that go with them (written by _build/make_variants_charlotte_01.py).
"""
import argparse
import datetime
import gzip
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.environ.get("XL_HOME", "/opt/xl"))
ANSWER_NAME = "model_final.xlsm"
OUTPUTS_MIN, UNTOUCHED_MIN, PROBE_MIN = 0.995, 0.999, 0.98


def blankish(v):
    return v in (None, "", 0, 0.0) or v is False


def equal(a, b, rel=1e-6, abs_tol=0.0):
    if blankish(a) and blankish(b):
        return True
    if isinstance(a, dict) or isinstance(b, dict):
        return isinstance(a, dict) and isinstance(b, dict)
    if isinstance(a, bool) or isinstance(b, bool):
        return bool(a) == bool(b)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= max(abs_tol, rel * max(1.0, abs(a), abs(b)))
    if isinstance(a, str) and isinstance(b, str):
        return " ".join(a.split()) == " ".join(b.split())  # line-break style and spacing differ between writers
    return a == b


def as_date(v):
    """Date from an Excel serial or a text date, else None."""
    if isinstance(v, (int, float)) and not isinstance(v, bool) and 20000 < v < 80000:
        return datetime.date(1899, 12, 30) + datetime.timedelta(days=int(v))
    if isinstance(v, str):
        for fmt in ("%m/%d/%Y", "%m/%d/%y", "%Y-%m-%d", "%B %d, %Y", "%b %d, %Y", "%d-%b-%Y", "%d-%b-%y"):
            try:
                return datetime.datetime.strptime(v.strip(), fmt).date()
            except ValueError:
                pass
    return None


RECON_SHEET = "Historical CF"
# The reconciliation block under the cash flow: typed-in figures from the borrower's statement, in the
# same year-to-date columns the request says to roll forward. The lender's final file left them at
# the earlier statement's values, so its own check cell reads "CHECK". The November statement's
# figures (page 1, columns YTD and YTD LY) are right as well.
RECON_TYPED = {
    "X69": 288130, "T69": 261415,     # line "Management Fees"
    "X76": 3576520, "T76": 3201511,   # line "Income Before Int, Depr & Amort"
}


# The year-to-date column takes its date from the trailing-twelve-month column's date (X7 is =AB7).
# The request is to roll the year-to-date columns forward and change nothing else, and the
# trailing-twelve-month figures in the lender's final file are still October's. The lender re-dated
# both columns. Leaving the trailing-twelve-month column dated October and dating the year-to-date
# column November on its own is right as well; the cells below then keep their starting values.
TTM_DATE = ("Historical CF", "AB7")
YTD_DATES = [("Historical CF", "X7"), ("Historical CF", "T7")]
TTM_DATE_SHOWN = [("Historical CF", "AB6"), ("SSC Sensivity CF", "AN7"), ("BOH", "H5")]


def number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def alternatives(got, final, start, variants):
    """{(sheet, cell): bool}: does the cell hold a right value other than the lender's own?"""
    ok = {}
    hist = final[RECON_SHEET]
    for c, november in RECON_TYPED.items():
        ok[(RECON_SHEET, c)] = number(got(RECON_SHEET, c)) and equal(got(RECON_SHEET, c), november, abs_tol=0.5)
    for col in ("T", "X"):  # row 77 is the model's NOI with the fee typed in row 69 taken off
        fee, r77 = got(RECON_SHEET, col + "69"), got(RECON_SHEET, col + "77")
        ok[(RECON_SHEET, col + "77")] = (number(fee) and number(r77)
                                         and equal(r77, hist[col + "77"] + hist[col + "69"] - fee, abs_tol=0.5))
    x77, x76, y77 = got(RECON_SHEET, "X77"), got(RECON_SHEET, "X76"), got(RECON_SHEET, "Y77")
    if number(x77) and number(x76) and isinstance(y77, str):  # Y77 is =IF(X77=X76,"Good","CHECK")
        gap = abs(x77 - x76)
        want = {"Good"} if gap == 0 else {"CHECK"} if gap > 1e-6 * max(1.0, abs(x77), abs(x76)) else {"Good", "CHECK"}
        ok[(RECON_SHEET, "Y77")] = y77.strip() in want
    # Pricing!F2 shows the curve date, which the lender's file holds as text. A real date is right too.
    f2 = as_date(got("Pricing", "F2"))
    ok[("Pricing", "F2")] = f2 is not None and f2 == as_date(final["Pricing"]["F2"])
    same_date = lambda cell, ref: as_date(got(*cell)) is not None and as_date(got(*cell)) == as_date(ref[cell[0]][cell[1]])  # noqa: E731
    ttm_kept = same_date(TTM_DATE, start) and all(same_date(cell, final) for cell in YTD_DATES)
    ok[TTM_DATE] = ttm_kept
    for s, c in TTM_DATE_SHOWN:
        ok[(s, c)] = ttm_kept and equal(got(s, c), start[s][c])
    for v in variants.values():  # another right way to enter some inputs, with the results that go with it
        when = [(s, c, val) for s, cells in v["when"].items() for c, val in cells.items()]
        if all(number(got(s, c)) and equal(got(s, c), val, abs_tol=0.005) for s, c, val in when):
            for s, c, _ in when:
                ok[(s, c)] = True
            for s, cells in v["cells"].items():
                for c, val in cells.items():
                    ok[(s, c)] = equal(got(s, c), val)
    return ok


def workbook_state(xl, path):
    """{sheet: {A1: value}} with formula cells taken from a fresh recalculation."""
    results, info = xl.recalculate(path, iterate=True)
    book = xl.Book(path)
    state = {}
    for s in book.sheets:
        calc = results.get(s, {})
        state[s] = {xl.a1(*pos): (calc.get(pos) if rec["f"] is not None else xl.stored(rec)) for pos, rec in book.cells(s).items()}
    return state, info


def grade(answer_dir, expected_path):
    exp = json.load(gzip.open(expected_path, "rt"))
    answer = answer_dir / ANSWER_NAME
    if not answer.exists():
        return {"reward": 0.0, "passed": False, "reason": "missing_workbook"}
    try:
        import xl
        state, info = workbook_state(xl, answer)
    except Exception as e:  # noqa: BLE001
        return {"reward": 0.0, "passed": False, "reason": f"workbook_unreadable: {str(e)[:300]}"}

    final, start, inputs = exp["final"], exp["start"], exp["inputs"]
    volatile = set(exp["volatile"])
    got = lambda s, c: state.get(s, {}).get(c)  # noqa: E731
    checks, detail = {}, {}
    variants_path = Path(expected_path).with_name("variants.json")
    variants = json.loads(variants_path.read_text()) if variants_path.exists() else {}
    alt = alternatives(got, final, start, variants)

    def group(name, cells, **tol):
        wrong = [f"{s}!{c}" for s, c in cells
                 if not (equal(got(s, c), final[s].get(c) if s in final else None, **tol) or alt.get((s, c), False))]
        checks[name] = not wrong
        detail[name] = {"cells": len(cells), "wrong": len(wrong), "examples": wrong[:8]}

    group("historicals", [("Historical CF", c) for c in inputs.get("Historical CF", {})], abs_tol=0.5)
    terms = {"C18", "F6"}
    group("sources_uses", [("Pricing", c) for c in inputs.get("Pricing", {}) if c not in terms], abs_tol=0.005)
    f6 = got("Pricing", "F6")
    checks["closing_terms"] = equal(got("Pricing", "C18"), final["Pricing"]["C18"]) and isinstance(f6, str) and f6.strip().upper() == "N"
    detail["closing_terms"] = {"C18": got("Pricing", "C18"), "F6": f6}
    curve = [("US Market Projections", c) for c in inputs.get("US Market Projections", {}) if c != "B9"]
    wrong = [f"{s}!{c}" for s, c in curve if not equal(got(s, c), final[s][c], rel=1e-9)]
    b9_ok = as_date(got("US Market Projections", "B9")) == as_date(final["US Market Projections"]["B9"])
    checks["forward_curves"] = not wrong and b9_ok
    detail["forward_curves"] = {"cells": len(curve) + 1, "wrong": len(wrong) + (not b9_ok), "examples": wrong[:8]}

    scored_inputs = {(s, c) for s, v in inputs.items() for c in v}
    moved, same = [], []
    for s, cells in final.items():
        for c, v in cells.items():
            if f"{s}!{c}" in volatile or (s, c) in scored_inputs:
                continue
            (same if equal(v, start.get(s, {}).get(c), rel=1e-9) else moved).append((s, c))
    right = lambda s, c: equal(got(s, c), final[s][c]) or alt.get((s, c), False)  # noqa: E731
    bad_moved = [f"{s}!{c}" for s, c in moved if not right(s, c)]
    bad_same = [f"{s}!{c}" for s, c in same if not right(s, c)]
    extra = [f"{s}!{c}" for s, cells in state.items() for c, v in cells.items()
             if not blankish(v) and c not in final.get(s, {}) and (s, c) not in scored_inputs]
    is_formula = {(s, c) for s, cs in exp["formula_cells"].items() for c in cs}
    typed_changed = [x for x in bad_same if tuple(x.split("!", 1)) not in is_formula]
    out_frac = 1 - len(bad_moved) / max(1, len(moved))
    same_frac = 1 - (len(bad_same) + len(extra)) / max(1, len(same))
    checks["outputs"] = out_frac >= OUTPUTS_MIN
    checks["untouched"] = same_frac >= UNTOUCHED_MIN and not typed_changed
    detail["outputs"] = {"cells": len(moved), "wrong": len(bad_moved), "fraction": round(out_frac, 5), "examples": bad_moved[:8]}
    detail["untouched"] = {"cells": len(same), "changed": len(bad_same), "typed_in_changed": len(typed_changed),
                           "added": len(extra), "fraction": round(same_frac, 5),
                           "examples": (bad_same + extra)[:8]}
    detail["alternatives_used"] = sorted(f"{s}!{c}" for (s, c), good in alt.items()
                                         if good and not equal(got(s, c), final[s][c]))

    # liveness: change an input here and see whether the agent's model responds like the reference
    probe = exp["probe"]
    probe_frac = 0.0
    try:
        tmp = Path(tempfile.mkdtemp(prefix="probe_"))
        copy = tmp / ANSWER_NAME
        shutil.copy(answer, copy)
        book = xl.Book(copy)
        sheet, c, r, _, _ = xl.split_ref(probe["cell"])
        book.set_cells(sheet, {(c, r): ("n", probe["value"])})
        book.save()
        pstate, _ = workbook_state(xl, copy)
        cells = [(s, c) for s, v in probe["expected"].items() for c in v]
        ok = sum(1 for s, c in cells if equal(pstate.get(s, {}).get(c), probe["expected"][s][c]))
        probe_frac = ok / max(1, len(cells))
        detail["live_model"] = {"change": probe["what"], "cells": len(cells), "responded": ok, "fraction": round(probe_frac, 5)}
        shutil.rmtree(tmp, ignore_errors=True)
    except Exception as e:  # noqa: BLE001
        detail["live_model"] = {"error": str(e)[:300]}
    checks["live_model"] = probe_frac >= PROBE_MIN

    passed = all(checks.values())
    parts = [float(checks["historicals"]), float(checks["sources_uses"]), float(checks["closing_terms"]),
             float(checks["forward_curves"]), out_frac, same_frac, probe_frac]
    return {"reward": 1.0 if passed else 0.0, "passed": passed, "partial_score": round(sum(parts) / len(parts), 4),
            **{f"check_{k}": v for k, v in checks.items()},
            "outputs_fraction": round(out_frac, 5), "untouched_fraction": round(same_frac, 5), "live_model_fraction": round(probe_frac, 5),
            "recalc_seconds": info.get("seconds"), "detail": detail}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--answer-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--expected", type=Path, default=Path(__file__).with_name("expected.json.gz"))
    args = ap.parse_args()
    result = grade(args.answer_dir, args.expected)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    numeric = {k: (int(v) if isinstance(v, bool) else v) for k, v in result.items() if isinstance(v, (bool, int, float))}
    args.out.write_text(json.dumps(numeric, indent=2))
    args.out.with_name(args.out.stem + "_detail.json").write_text(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    main()
