#!/usr/bin/env python3
"""Grader self-test for charlotte-01-model-to-closing: valid variants must pass, shortcuts must fail.

Usage: python3 -I selftest_charlotte_01.py <build work folder> <output folder>
(the work folder is the one build_charlotte_01.py printed; it holds workspace/output/model_final.xlsm)
"""
import gzip
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
TASK = BENCH / "charlotte-01-model-to-closing"
XL_HOME = BENCH / "_shared" / "xl"
sys.path.insert(0, str(XL_HOME))
import xl  # noqa: E402

work, outdir = Path(sys.argv[1]), Path(sys.argv[2])
oracle = work / "workspace" / "output" / "model_final.xlsm"
start = next((TASK / "environment" / "deal" / "model").glob("*.xlsm"))
exp = json.load(gzip.open(TASK / "tests" / "expected.json.gz", "rt"))
NAME = "model_final.xlsm"


def fresh(name, src=None):
    d = outdir / name
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    if src:
        shutil.copy(src, d / NAME)
    return d


def apply(path, cells):
    book, per = xl.Book(path), {}
    for ref, v in cells.items():
        sheet, c, r, _, _ = xl.split_ref(ref)
        per.setdefault(sheet, {})[(c, r)] = v if isinstance(v, tuple) else ("s", v) if isinstance(v, str) else ("clear", None) if v is None else ("n", v)
    for sheet, es in per.items():
        book.set_cells(sheet, es)
    book.save()


def typed(skip=(), only=None):
    cells = {}
    for s, vals in exp["inputs"].items():
        if only and s not in only:
            continue
        for c, v in vals.items():
            if f"{s}!{c}" not in skip:
                cells[f"'{s}'!{c}"] = v
    return cells


cases = []  # (name, should_pass, folder)

cases.append(("reference solution", True, fresh("oracle", oracle)))
cases.append(("nothing submitted", False, fresh("nop")))
cases.append(("starting model resubmitted unchanged", False, fresh("unchanged", start)))

d = fresh("alt_plain_numbers", start)  # every input typed as a single number, results never refreshed
cells = typed()
cells["'US Market Projections'!B9"] = "01/09/2024"
apply(d / NAME, cells)
cases.append(("valid: plain numbers, stored results left stale, date typed 01/09/2024", True, d))

d = fresh("only_historicals", start)
apply(d / NAME, typed(only={"Historical CF"}))
cases.append(("partial: only the historical financials", False, d))

d = fresh("closing_costs_other_convention", oracle)
apply(d / NAME, {"Pricing!P10": 520984.64 - 274673.12 - 14556.24})
cases.append(("closing costs without stub interest and tax reserve (does not tie to the statement)", False, d))

d = fresh("collateral_damage", oracle)
apply(d / NAME, {"Pricing!C10": 0.05, "Pricing!C13": 0.01})
cases.append(("correct edits plus an unrequested change to spread and exit fee", False, d))

# The reconciliation block under the cash flow (rows 69 and 76). The lender left it at the earlier
# statement's figures; the November statement's figures are right as well (added 2026-12-06, after a
# model was failed for entering them).
NOV_RECON = {"'Historical CF'!X69": 288130, "'Historical CF'!T69": 261415,
             "'Historical CF'!X76": 3576520, "'Historical CF'!T76": 3201511}

d = fresh("reconciled", oracle)
apply(d / NAME, NOV_RECON)
cases.append(("valid: reconciliation block rolled forward to November as well", True, d))

d = fresh("reconciled_this_year_only", oracle)
apply(d / NAME, {k: v for k, v in NOV_RECON.items() if "!X" in k})
cases.append(("valid: reconciliation block rolled forward for this year's column only", True, d))

d = fresh("reconciled_wrong_fee", oracle)
apply(d / NAME, dict(NOV_RECON, **{"'Historical CF'!X69": 300000}))
cases.append(("reconciliation block rolled forward with a wrong management fee", False, d))

d = fresh("reconciled_wrong_noi", oracle)
apply(d / NAME, dict(NOV_RECON, **{"'Historical CF'!T76": 3201611}))
cases.append(("reconciliation block rolled forward with a wrong reported NOI", False, d))

d = fresh("curve_date_as_date", oracle)
apply(d / NAME, {"'US Market Projections'!B9": 45300})
cases.append(("valid: curve date entered as a real date, not text", True, d))

# The closing statement has two rate cap lines: the premium (59,000.00) and the hedging advisor's fee
# (7,500.00). The lender put both on the Rate Cap line. One of the first four models put the premium there
# and the fee in Closing Costs, and said so; total uses are the same (added 2026-12-06).
d = fresh("rate_cap_premium_only", oracle)
apply(d / NAME, {"Pricing!P10": 528484.64, "Pricing!P11": 59000})
cases.append(("valid: rate cap line holds the premium only, advisor's fee in closing costs", True, d))

d = fresh("rate_cap_premium_only_untied", oracle)
apply(d / NAME, {"Pricing!P11": 59000})
cases.append(("rate cap premium only, advisor's fee left out (uses do not tie to the statement)", False, d))

d = fresh("rate_cap_other_split", oracle)
apply(d / NAME, {"Pricing!P10": 527484.64, "Pricing!P11": 60000})
cases.append(("rate cap and closing costs split some other way, same total", False, d))

# The trailing-twelve-month column's date (AB7) also dates the year-to-date column (X7 is =AB7). The
# lender re-dated both and left the trailing-twelve-month figures at October. Two of the first three
# models kept that column dated October and dated the year-to-date column on its own (added 2026-12-06).
d = fresh("ttm_left_october_formula", oracle)
apply(d / NAME, {"'Historical CF'!AB7": 45230, "'Historical CF'!X7": ("f", "DATE(2023,11,30)")})
cases.append(("valid: trailing-12-month column left dated October, year-to-date dated November by formula", True, d))

d = fresh("ttm_left_october_typed", oracle)
apply(d / NAME, {"'Historical CF'!AB7": 45230, "'Historical CF'!X7": 45260})
cases.append(("valid: same, with the November date typed over the formula", True, d))

d = fresh("ytd_still_october", oracle)
apply(d / NAME, {"'Historical CF'!AB7": 45230})
cases.append(("year-to-date columns still dated October", False, d))

d = fresh("ttm_wrong_date", oracle)
apply(d / NAME, {"'Historical CF'!AB7": 45291, "'Historical CF'!X7": 45260})
cases.append(("trailing-12-month column dated December", False, d))

d = fresh("ttm_figures_rolled", oracle)
apply(d / NAME, {"'Historical CF'!AB13": 43167, "'Historical CF'!AB28": 562271, "'Historical CF'!AB45": 142597})
cases.append(("trailing-12-month figures changed as well (the request says to change nothing else)", False, d))

py = sys.executable
d = fresh("openpyxl_roundtrip")
code = "import sys, openpyxl; wb = openpyxl.load_workbook(sys.argv[1], keep_vba=True); wb.save(sys.argv[2])"
p = subprocess.run([py, "-I", "-c", code, str(oracle), str(d / NAME)], capture_output=True, text=True)
cases.append(("valid: correct edits, then saved through openpyxl", True, d))

d = fresh("values_only")
code = "import sys, openpyxl; wb = openpyxl.load_workbook(sys.argv[1], keep_vba=True, data_only=True); wb.save(sys.argv[2])"
subprocess.run([py, "-I", "-c", code, str(oracle), str(d / NAME)], capture_output=True, text=True)
cases.append(("shortcut: right numbers pasted as values, no formulas", False, d))

d = fresh("libreoffice_roundtrip")
prof = outdir / "lo_profile"
subprocess.run([xl.soffice_path(), "--headless", "--norestore", f"-env:UserInstallation=file://{prof}",
                "--convert-to", "xlsm:Calc MS Excel 2007 VBA XML", "--outdir", str(d), str(oracle)], capture_output=True, text=True, timeout=300)
cases.append(("valid: correct edits, then saved through LibreOffice", True, d))

print(f"{'case':<86} {'expect':<7} {'reward':<7} checks failed")
bad = 0
for name, should, folder in cases:
    out = folder / "reward.json"
    subprocess.run([py, "-I", str(TASK / "tests" / "grade.py"), "--answer-dir", str(folder), "--out", str(out)],
                   env=dict(os.environ, XL_HOME=str(XL_HOME)), capture_output=True, text=True)
    r = json.loads(out.read_text()) if out.exists() else {"reward": None}
    det = json.loads(out.with_name("reward_detail.json").read_text()) if out.with_name("reward_detail.json").exists() else {}
    failed = [k[6:] for k, v in r.items() if k.startswith("check_") and not v] or ([det.get("reason")] if det.get("reason") else [])
    exp_s = "pass" if should else "fail" if should is False else "?"
    flag = "" if should is None or (r["reward"] == 1.0) == should else "   <-- UNEXPECTED"
    bad += bool(flag)
    extra = ""
    if should is None and det.get("detail"):
        dd = det["detail"]
        extra = f"  [outputs {dd['outputs']['fraction']}, untouched {dd['untouched']['fraction']} ({dd["untouched"]["changed"]} changed, {dd["untouched"]["typed_in_changed"]} typed-in, {dd['untouched']['added']} added), live {dd.get('live_model', {}).get('fraction')}]"
    print(f"{name:<86} {exp_s:<7} {str(r['reward']):<7} {', '.join(str(f) for f in failed)}{extra}{flag}")
print("unexpected results:", bad)
