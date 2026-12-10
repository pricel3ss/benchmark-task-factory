#!/usr/bin/env python3
"""Reference solution. Reads only the files the agent can see and derives every number from them.

  WORKSPACE (default /workspace) holds deal/ and receives output/model_final.xlsm and report.json.
  XL_HOME   (default /opt/xl) holds the xl tool.
"""
import csv
import datetime
import json
import os
import re
import shutil
import sys
from pathlib import Path

import fitz  # PyMuPDF

WS = Path(os.environ.get("WORKSPACE", "/workspace"))
sys.path.insert(0, os.environ.get("XL_HOME", "/opt/xl"))
import xl  # noqa: E402

DEAL = WS / "deal"
START = next((DEAL / "model").glob("*.xlsm"))
NOV = next((DEAL / "financials").glob("*November 2023*.pdf"))
CLOSING = next((DEAL / "closing").glob("*FINAL Closing Statement*.pdf"))
CURVE = next((DEAL / "market").glob("forward_curves_*.csv"))
UNSECURED_NOTES = 9244368.29  # given in the request: paid outside closing

NUM = re.compile(r"^\(?-?[\d,]+(?:\.\d+)?\)?%?$")


def pdf_lines(path):
    out = []
    for page in fitz.open(path):
        rows = {}
        for x0, y0, _x1, _y1, word, *_ in page.get_text("words"):
            rows.setdefault(round(y0 / 2.5), []).append((x0, word))
        out.extend(" ".join(w for _, w in sorted(v)) for _, v in sorted(rows.items()))
    return out


def amount(tok):
    neg = tok.startswith("(") or tok.startswith("-")
    x = float(re.sub(r"[(),%-]", "", tok))
    return -x if neg else x


def statement_line(lines, label, width):
    """Numbers on the first line that starts with `label` and carries `width` numeric columns."""
    for ln in lines:
        if ln.startswith(label + " "):
            toks = [t for t in ln[len(label):].split() if NUM.match(t)]
            if len(toks) == width:
                return [amount(t) for t in toks]
    raise SystemExit(f"line not found in income statement: {label!r} with {width} columns")


def money(lines, pattern):
    for ln in lines:
        m = re.search(pattern + r".*?([\d,]+\.\d\d)\s*$", ln)
        if m:
            return float(m.group(1).replace(",", ""))
    raise SystemExit(f"not found in closing statement: {pattern}")


def main():
    edits, notes = [], []

    def put(cell, value=None, formula=None):
        edits.append({"cell": cell, "formula": formula} if formula is not None else {"cell": cell, "value": value})

    # ---- 1. historical financials: year to date and prior-year year to date through November 2023
    inc = pdf_lines(NOV)
    as_of = next(re.search(r"As of (\d+)/(\d+)/(\d{4})", ln) for ln in inc if "As of" in ln)
    period_end = datetime.date(int(as_of.group(3)), int(as_of.group(1)), int(as_of.group(2)))
    serial = (period_end - datetime.date(1899, 12, 30)).days

    def cols(label, stats=False):
        v = statement_line(inc, label, 12 if stats else 18)
        # statistics lines: MTD, MTD budget, MTD last year, YTD, YTD budget, YTD last year (value + one ratio each)
        # dollar lines:     the same six groups with amount, % and per-occupied-room
        return (v[6], v[10]) if stats else (v[9], v[15])  # (YTD this year, YTD last year)

    def ints(pair):
        return [int(round(x)) for x in pair]

    plain = {12: ("Rooms Available", True), 13: ("Rooms Occupied", True), 28: ("Other Operated Dept Rev", False),
             29: ("Miscellaneous Income", False), 34: ("Other Operated Dept Exp", False), 40: ("Admin & General Exp", False),
             41: ("Credit Card Commissions", False), 42: ("Info & Telecomm Systems", False), 45: ("Energy Cost", False),
             46: ("POM Exp", False), 53: ("Property & Other Taxes", False), 54: ("Insurance", False), 55: ("Other Non-Operating", False)}
    for row, (label, stats) in plain.items():
        this_year, last_year = ints(cols(label, stats))
        put(f"'Historical CF'!X{row}", this_year)
        put(f"'Historical CF'!T{row}", last_year)
        notes.append({"cells": [f"Historical CF!X{row}", f"Historical CF!T{row}"], "source": NOV.name, "line": label})
    sums = {26: ["Room Rev", "Food & Beverage Rev"], 32: ["Rooms Exp", "Food & Beverage Exp"],
            44: ["Franchise & Affiliation Advertising", "Franchise Fees", "Loyalty Programs & Affiliation Fees"]}
    for row, labels in sums.items():
        parts = []
        for label in labels:
            try:
                parts.append(ints(cols(label)))
            except SystemExit:
                # long labels are cut short in the statement; match on the leading words
                short = next(ln for ln in inc if ln.startswith(label[:24]))
                parts.append(ints(cols(re.match(r"[^\d(]*", short).group(0).strip())))
        put(f"'Historical CF'!X{row}", formula="+".join(str(p[0]) for p in parts))
        put(f"'Historical CF'!T{row}", formula="+".join(str(p[1]) for p in parts))
        notes.append({"cells": [f"Historical CF!X{row}", f"Historical CF!T{row}"], "source": NOV.name, "line": " + ".join(labels)})
    sm = ints(cols("Sales & Marketing Exp"))
    put("'Historical CF'!X43", formula=f"{sm[0]}-X44")  # the model carries franchise fees on their own row
    put("'Historical CF'!T43", formula=f"{sm[1]}-T44")
    for col in ("T", "X"):
        put(f"'Historical CF'!{col}35", 0)
        put(f"'Historical CF'!{col}10", formula=f"{col}12/180")  # days in the period = room nights available / 180 keys
    put("'Historical CF'!AB7", serial)

    # ---- 2. sources and uses from the title company's final closing statement
    cs = pdf_lines(CLOSING)
    payoffs = [float(m.group(1).replace(",", "")) for ln in cs if (m := re.match(r"Total Payoff ([\d,]+\.\d\d)$", ln))]
    senior, mezz = payoffs[0], payoffs[1]
    cap_premium = money(cs, r"Interest Rate Cap Premium")
    cap_fee = money(cs, r"Interest Rate Cap Fee")
    reserve = money(cs, r"^Interest Reserve")
    debits = next(float(m.group(1).replace(",", "")) for ln in cs if (m := re.match(r"Subtotals ([\d,]+\.\d\d) ", ln)))
    book = xl.Book(START)
    pricing = book.cells("Pricing")
    loan = pricing[xl.split_ref("x!C5")[1:3]]["v"]
    fees = round(loan * 0.02, 2)  # Pricing!P9 = C5*2%: the lender's and the broker's 1% each, both on the statement
    if abs(pricing[xl.split_ref("x!P12")[1:3]]["v"] - reserve) > 0.005:
        raise SystemExit("interest reserve in the model does not match the closing statement")
    closing_costs = round(debits - senior - mezz - fees - cap_premium - cap_fee - reserve, 2)
    put("Pricing!P6", senior)
    put("Pricing!P7", mezz)
    put("Pricing!P8", UNSECURED_NOTES)
    put("Pricing!P10", closing_costs)
    put("Pricing!P11", formula=f"{cap_premium:.0f}+{cap_fee:.0f}")

    # ---- 3. closing date and base case without the extension
    m = next(re.search(r"Settlement Date: (\w+) (\d+), (\d{4})", ln) for ln in cs if "Settlement Date" in ln)
    closed = datetime.datetime.strptime(" ".join(m.groups()), "%B %d %Y").date()
    put("Pricing!C18", (closed - datetime.date(1899, 12, 30)).days)
    put("Pricing!F6", "N")

    # ---- 4. forward curves
    with open(CURVE, newline="") as fh:
        rows = list(csv.reader(fh))
    for i, r in enumerate(rows[1:]):
        d = datetime.date.fromisoformat(r[0])
        put(f"'US Market Projections'!O{3 + i}", (d - datetime.date(1899, 12, 30)).days)
        for j, col in enumerate("PQRST"):
            put(f"'US Market Projections'!{col}{3 + i}", float(r[1 + j]))
    curve_date = datetime.date.fromisoformat(re.search(r"(\d{4}-\d\d-\d\d)", CURVE.name).group(1))
    put("'US Market Projections'!B9", f"{curve_date.month}/{curve_date.day}/{curve_date.year}")

    # ---- write, recalculate, report
    out = WS / "output" / "model_final.xlsm"
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(START, out)
    per_sheet = {}
    for e in edits:
        sheet, c, r, _, _ = xl.split_ref(e["cell"])
        if "formula" in e:
            spec = ("f", e["formula"])
        elif isinstance(e["value"], str):
            spec = ("s", e["value"])
        else:
            spec = ("n", e["value"])
        per_sheet.setdefault(sheet, {})[(c, r)] = spec
    book = xl.Book(out)
    for sheet, es in per_sheet.items():
        book.set_cells(sheet, es)
    book.save()
    results, _ = xl.recalculate(out, iterate=True)
    book = xl.Book(out)
    book.store_results(results)
    book.save()
    (WS / "report.json").write_text(json.dumps({
        "summary": "Rolled the historical financials to November 2023, trued up sources and uses to the final closing "
                   "statement, set the closing date and no-extension base case, and refreshed the forward curves.",
        "cells_changed": len(edits),
        "sources": notes + [
            {"cells": ["Pricing!P6", "Pricing!P7", "Pricing!P10", "Pricing!P11", "Pricing!C18"], "source": CLOSING.name},
            {"cells": ["Pricing!P8", "Pricing!F6"], "source": "request"},
            {"cells": ["US Market Projections!O3:T123", "US Market Projections!B9"], "source": CURVE.name}],
        "assumptions": ["Closing costs are every borrower charge on the closing statement not shown on another uses line."],
        "open_questions": ["The starting model labels its year-to-date columns October but they hold September figures."],
    }, indent=1))
    print(f"wrote {out} with {len(edits)} cells changed; closing costs {closing_costs:,.2f}")


if __name__ == "__main__":
    main()
