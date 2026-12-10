"""Runs INSIDE LibreOffice (in-process Python, started by xl.py through a script URL).

Loads the workbook copy named in the job file ($XL_JOB) with macros off and links not updated,
recalculates until no value moves, and writes every requested cell range as JSON.
"""
import json
import os
import traceback

import uno
from com.sun.star.beans import PropertyValue


def _pv(name, value):
    p = PropertyValue()
    p.Name = name
    p.Value = value
    return p


def _fetch(sheet, c0, r0, c1, r1):
    rows = []
    for a in range(r0, r1 + 1, 1000):
        b = min(a + 999, r1)
        rows.extend(list(r) for r in sheet.getCellRangeByPosition(c0, a, c1, b).getDataArray())
    return rows


def main(*_args):
    job = json.load(open(os.environ["XL_JOB"]))
    out = {"stage": "start"}

    def flush():
        tmp = job["out"] + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(out, fh, separators=(",", ":"))
        os.replace(tmp, job["out"])

    desktop = XSCRIPTCONTEXT.getDesktop()  # noqa: F821 (provided by LibreOffice)
    doc = None
    try:
        doc = desktop.loadComponentFromURL(
            uno.systemPathToFileUrl(job["workbook"]), "_blank", 0,
            (_pv("Hidden", True), _pv("MacroExecutionMode", 0), _pv("UpdateDocMode", 0)),
        )
        if doc is None:
            out["stage"] = "load returned nothing"
            return
        sheets = doc.Sheets
        if job.get("iterate"):
            doc.IsIterationEnabled = True
            doc.IterationCount = 100
            doc.IterationEpsilon = 0.0001
        out["iteration"] = bool(doc.IsIterationEnabled)

        def snapshot():
            data, errs = {}, {}
            for sname, (c0, r0, c1, r1) in job["boxes"].items():
                if not sheets.hasByName(sname):
                    continue
                sh = sheets.getByName(sname)
                data[sname] = [c0, r0, _fetch(sh, c0, r0, c1, r1)]
                codes = []
                q = sh.queryFormulaCells(4)  # cells whose formula result is an error
                for addr in q.getRangeAddresses():
                    for rr in range(addr.StartRow, addr.EndRow + 1):
                        for cc in range(addr.StartColumn, addr.EndColumn + 1):
                            codes.append([cc, rr, sh.getCellByPosition(cc, rr).getError()])
                errs[sname] = codes
            return data, errs

        def moved(old, new):
            n = 0
            for sname in old:
                for ra, rb in zip(old[sname][2], new[sname][2]):
                    if ra == rb:
                        continue
                    for a, b in zip(ra, rb):
                        if a == b:
                            continue
                        if isinstance(a, float) and isinstance(b, float) and abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b)):
                            continue
                        n += 1
            return n

        doc.calculateAll()
        cur, errs = snapshot()
        passes = []
        while len(passes) < int(job.get("max_passes", 40)):
            prev = cur
            doc.calculateAll()
            cur, errs = snapshot()
            passes.append(moved(prev, cur))
            if not passes[-1]:
                break
        out["passes_moved"] = passes
        out["data"], out["errors"] = cur, errs
        out["stage"] = "done"
    except Exception:  # noqa: BLE001
        out["exception"] = traceback.format_exc()[-1500:]
    finally:
        try:
            flush()
        except Exception:  # noqa: BLE001
            pass
        try:
            if doc is not None:
                doc.close(True)
        except Exception:  # noqa: BLE001
            pass
        try:
            open(job["out"] + ".finished", "w").write("x")
        except Exception:  # noqa: BLE001
            pass
        try:
            desktop.terminate()
        except Exception:  # noqa: BLE001
            pass


g_exportedScripts = (main,)
