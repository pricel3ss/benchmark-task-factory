#!/usr/bin/env python3
"""Assemble charlotte-01-model-to-closing from the raw Charlotte deal room.

  1. Working copy of the 2023-12-19 loan model -> environment/deal/model/
  2. Source documents the request relies on     -> environment/deal/{financials,closing}/
  3. Forward curves as of closing (taken from the real final model) -> environment/deal/market/
  4. The xl tool                                -> environment/tools/xl/
  5. Run the reference solution on those inputs only, then check its workbook against the real
     2024-01-09 final model, cell by cell. The build fails if they differ.
  6. Write tests/expected.json.gz (final state, starting state, scored inputs, liveness probe).

Usage: python3 -I build_charlotte_01.py <path to the Charlotte deal room> [--keep-work DIR]
"""
import argparse
import csv
import datetime
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
TASK = BENCH / "charlotte-01-model-to-closing"
sys.path.insert(0, str(BENCH / "_shared" / "xl"))
import xl  # noqa: E402

START_SRC = "5. Model/Other Requested Models/Home2 - Charlotte Uptown - PGC Bridge Loan Model (2023 12 19) vDist.xlsm"
FINAL_SRC = "5. Model/Home2 - Charlotte Uptown - PGC Bridge Loan Model (2024 01 09) vFinal.xlsm"
DOCS = {
    "financials": [
        "4. Property DD/Financial Statements/Home2 Charlotte Income Statement November 2023.pdf",
        "4. Property DD/Financial Statements/Home2 CHA - Sep23 YTD.xls",
        "4. Property DD/Financial Statements/CHAH2S Income Statement Sep 23.xls",
        "4. Property DD/Financial Statements/H2SCHA Income Statement Oct 23.xls",
        "4. Property DD/Financial Statements/CH2 Income Statement Certified Oct 23.pdf",
        "4. Property DD/Financial Statements/Income Statement Dec2022.xls",
    ],
    "closing": [
        "12. Closing & Legal/Settlement Statement/css v8 FINAL Closing Statement 01.09.23.pdf",
        "12. Closing & Legal/Settlement Statement/Archive/css v7 DRAFT Closing Statement 01.09.24.pdf",
        "12. Closing & Legal/Payoff Letters/Charlotte Mezz Lender Payoff 12.20.23.pdf",
        "12. Closing & Legal/Files sent to CTC/Rate Cap Transaction Confirmation.pdf",
    ],
}
START_NAME = "Home2 - Charlotte Uptown - PGC Bridge Loan Model (2023 12 19).xlsm"
CURVE_DATE = datetime.date(2024, 1, 9)
VOLATILE = {("DK Overview", "M1")}  # =TODAY()
PROBE = {"cell": "Pricing!C10", "value": 0.0575, "what": "loan spread raised from 5.25% to 5.75%"}
PY = sys.executable


def run(*cmd, **kw):
    p = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)
    if p.returncode:
        sys.exit(f"FAILED: {' '.join(str(c) for c in cmd)[:300]}\n{p.stdout[-2000:]}\n{p.stderr[-2000:]}")
    return p.stdout


def state(path):
    """{sheet: {A1: stored value}} for every cell, typed-in or formula."""
    book = xl.Book(path)
    return {s: {xl.a1(*pos): xl.stored(rec) for pos, rec in book.cells(s).items()} for s in book.sheets}


def blankish(v):
    return v in (None, "", 0, 0.0)


def equal(a, b, rel=1e-6):
    if blankish(a) and blankish(b):
        return True
    if isinstance(a, dict) or isinstance(b, dict):
        return isinstance(a, dict) and isinstance(b, dict)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= rel * max(1.0, abs(a), abs(b))
    return a == b


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("room", type=Path)
    ap.add_argument("--keep-work", type=Path)
    args = ap.parse_args()
    work = args.keep_work or Path(tempfile.mkdtemp(prefix="build_c01_"))
    work.mkdir(parents=True, exist_ok=True)
    env = TASK / "environment"
    deal = env / "deal"
    if deal.exists():
        shutil.rmtree(deal)
    (deal / "model").mkdir(parents=True)

    # 1. working copies
    patches = HERE / "patches_charlotte_model.json"
    start = deal / "model" / START_NAME
    print(run(PY, "-I", HERE / "make_working_copy.py", args.room / START_SRC, start, work / "start_manifest.json", "--patches", patches).strip())
    final_real = work / "final_real.xlsm"
    print(run(PY, "-I", HERE / "make_working_copy.py", args.room / FINAL_SRC, final_real, work / "final_manifest.json", "--patches", patches).strip())
    shutil.copy(work / "start_manifest.json", TASK / "tests" / "start_model_manifest.json")

    # 2. source documents
    for folder, files in DOCS.items():
        (deal / folder).mkdir(parents=True, exist_ok=True)
        for rel in files:
            shutil.copy(args.room / rel, deal / folder / Path(rel).name)

    # 3. forward curves as of closing, from the real final model
    fin = xl.Book(final_real).cells("US Market Projections")
    (deal / "market").mkdir(parents=True, exist_ok=True)
    curve = deal / "market" / f"forward_curves_{CURVE_DATE.isoformat()}.csv"
    with open(curve, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow([fin[xl.split_ref(f"x!{c}2")[1:3]]["v"] for c in "OPQRST"])
        for r in range(3, 124):
            d = datetime.date(1899, 12, 30) + datetime.timedelta(days=int(fin[xl.split_ref(f"x!O{r}")[1:3]]["v"]))
            w.writerow([d.isoformat()] + [repr(fin[xl.split_ref(f"x!{c}{r}")[1:3]]["v"]) for c in "PQRST"])

    # 4. tools
    tools = env / "tools" / "xl"
    tools.mkdir(parents=True, exist_ok=True)
    for f in ("xl.py", "xl_lo_job.py"):
        shutil.copy(BENCH / "_shared" / "xl" / f, tools / f)

    # 5. reference solution on the agent-visible inputs only
    ws = work / "workspace"
    if ws.exists():
        shutil.rmtree(ws)
    shutil.copytree(deal, ws / "deal")
    print(run(PY, "-I", TASK / "solution" / "solve.py", env=dict(os.environ, WORKSPACE=str(ws), XL_HOME=str(tools))).strip())
    shutil.rmtree(tools / "__pycache__", ignore_errors=True)  # importing the tool must not leave files in the image
    oracle = ws / "output" / "model_final.xlsm"
    got, want, st = state(oracle), state(final_real), state(start)
    diffs = [(s, c) for s in want for c in set(want[s]) | set(got.get(s, {}))
             if (s, c) not in VOLATILE and not equal(got.get(s, {}).get(c), want[s].get(c))]
    total = sum(len(v) for v in want.values())
    print(f"reference solution vs the real final model: {total - len(diffs)} of {total} cells agree")
    if diffs:
        for s, c in diffs[:20]:
            print(f"   {s}!{c}: solution={got.get(s, {}).get(c)!r} real={want[s].get(c)!r}")
        sys.exit("the reference solution does not reproduce the real final model")

    # 6. expected values for the grader
    book_o, book_s = xl.Book(oracle), xl.Book(start)
    inputs = {}  # cells the request requires to change: typed-in or formula text differs from the start
    for s in book_o.sheets:
        co, cst = book_o.cells(s), book_s.cells(s)
        for pos in set(co) | set(cst):
            a, b = cst.get(pos), co.get(pos)
            typed_a = a is None or a["f"] is None
            typed_b = b is None or b["f"] is None
            changed = ((a or {}).get("f") != (b or {}).get("f")) or (typed_a and typed_b and not equal(xl.stored(a) if a else None, xl.stored(b) if b else None, 1e-12))
            if changed and ((b and b["kind"] in (None, "normal")) or b is None):
                inputs.setdefault(s, {})[xl.a1(*pos)] = xl.stored(b) if b else None
    probe_book = work / "probe.xlsm"
    shutil.copy(oracle, probe_book)
    run(PY, "-I", tools / "xl.py", "set", probe_book, f"{PROBE['cell']}={PROBE['value']}")
    res, _ = xl.recalculate(probe_book, iterate=True)
    probe_cells = {}
    for s, vals in res.items():
        for pos, v in vals.items():
            c = xl.a1(*pos)
            if (s, c) in VOLATILE or isinstance(v, dict) or not isinstance(v, (int, float)):
                continue
            if not equal(v, got[s].get(c), 1e-9):
                probe_cells.setdefault(s, {})[c] = v
    formulas = {s: sorted(xl.a1(*pos) for pos, rec in book_o.cells(s).items() if rec["f"] is not None) for s in book_o.sheets}
    expected = {
        "task": TASK.name,
        "volatile": sorted(f"{s}!{c}" for s, c in VOLATILE),
        "final": got, "start": st, "inputs": inputs, "formula_cells": formulas,
        "probe": {**PROBE, "expected": probe_cells},
    }
    with gzip.open(TASK / "tests" / "expected.json.gz", "wt") as fh:
        json.dump(expected, fh, separators=(",", ":"))
    moved = sum(1 for s in got for c in got[s] if not equal(got[s][c], st.get(s, {}).get(c)))
    print(f"expected.json.gz: {total} cells; scored inputs {sum(len(v) for v in inputs.values())} "
          f"({ {s: len(v) for s, v in inputs.items()} }); cells that move {moved}; "
          f"probe cells {sum(len(v) for v in probe_cells.values())}")
    print(f"work folder: {work}")


if __name__ == "__main__":
    main()
