"""Runs INSIDE LibreOffice (script URL, in-process Python). Never run directly.
Reads the job file named by $LO_JOB, loads the workbook copy with macros off and links not
updated, pins TODAY()/NOW(), hard-recalculates, dumps values and error cells, optionally saves.
"""
import json
import os
import pickle
import re
import time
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
        rows.extend(sheet.getCellRangeByPosition(c0, a, c1, b).getDataArray())
    return rows


def main(*_args):
    job = json.load(open(os.environ["LO_JOB"]))
    out = {"stage": "start"}

    def flush():
        tmp = job["out"] + ".tmp"
        with open(tmp, "wb") as fh:
            pickle.dump(out, fh, protocol=4)
        os.replace(tmp, job["out"])

    desktop = XSCRIPTCONTEXT.getDesktop()  # noqa: F821 (provided by LibreOffice)
    doc = None
    try:
        flush()
        t0 = time.time()
        doc = desktop.loadComponentFromURL(
            uno.systemPathToFileUrl(job["workbook"]), "_blank", 0,
            (_pv("Hidden", True), _pv("MacroExecutionMode", 0), _pv("UpdateDocMode", 0)),
        )
        out["load_s"] = time.time() - t0
        if doc is None:
            out["stage"] = "load returned nothing"
            return
        out["stage"] = "loaded"
        for k in ("IsIterationEnabled", "IterationCount", "IterationEpsilon", "CalcAsShown", "DefaultTabStop"):
            try:
                out[k] = getattr(doc, k)
            except Exception:  # noqa: BLE001
                out[k] = None
        try:
            nd = doc.NullDate
            out["NullDate"] = (nd.Year, nd.Month, nd.Day)
        except Exception:  # noqa: BLE001
            out["NullDate"] = None
        sheets = doc.Sheets
        out["sheet_names"] = list(sheets.ElementNames)
        flush()

        # pin earlier root cells to the values Excel stored (used to peel layers of mismatches)
        froze = freeze_failed = 0
        for sname, c, r, v in job.get("freeze", []):
            try:
                cell = sheets.getByName(sname).getCellByPosition(c, r)
                if isinstance(v, (int, float)):
                    cell.setValue(float(v))
                elif v == "":
                    cell.setFormula('=""')
                else:
                    cell.setString(v)
                froze += 1
            except Exception:  # noqa: BLE001
                freeze_failed += 1
        for sname, c0, r0, c1, r1, grid in job.get("freeze_arrays", []):
            try:
                rng = sheets.getByName(sname).getCellRangeByPosition(c0, r0, c1, r1)
                rng.setArrayFormula("")
                rng.setDataArray(tuple(tuple(float(x) if isinstance(x, (int, float)) else x for x in row) for row in grid))
                froze += 1
            except Exception:  # noqa: BLE001
                freeze_failed += 1
        out["froze"], out["freeze_failed"] = froze, freeze_failed

        # pin the clock so volatile date functions do not create differences
        serial = job.get("pin_serial")
        pinned = pin_failed = 0
        if serial is not None:
            try:
                doc.enableAutomaticCalculation(False)
            except Exception:  # noqa: BLE001
                pass
            for sname, c, r in job.get("pins", []):
                try:
                    cell = sheets.getByName(sname).getCellByPosition(c, r)
                    f = cell.getFormula()
                    nf = re.sub(r"TODAY\(\)", str(int(serial)), f, flags=re.I)
                    nf = re.sub(r"NOW\(\)", repr(float(serial)), nf, flags=re.I)
                    if nf != f:
                        cell.setFormula(nf)
                        pinned += 1
                except Exception:  # noqa: BLE001
                    pin_failed += 1
        out["pinned"], out["pin_failed"] = pinned, pin_failed

        it = job.get("iteration")
        if it:
            try:
                doc.IsIterationEnabled = True
                doc.IterationCount = int(it["count"])
                doc.IterationEpsilon = float(it["eps"])
                out["iteration_forced"] = True
            except Exception:  # noqa: BLE001
                out["iteration_forced"] = traceback.format_exc()[-200:]
        t0 = time.time()
        doc.calculateAll()
        out["calc_s"] = time.time() - t0
        out["stage"] = "calculated"
        flush()

        def snapshot(with_forms):
            data, errs, errf = {}, {}, {}
            for sname, (c0, r0, c1, r1) in job["boxes"].items():
                if not sheets.hasByName(sname):
                    continue
                sh = sheets.getByName(sname)
                data[sname] = (c0, r0, _fetch(sh, c0, r0, c1, r1))
                codes, forms = {}, {}
                try:
                    q = sh.queryFormulaCells(4)  # FormulaResult.ERROR
                    n = 0
                    for addr in q.getRangeAddresses():
                        for rr in range(addr.StartRow, addr.EndRow + 1):
                            for cc in range(addr.StartColumn, addr.EndColumn + 1):
                                if n >= 200000:
                                    break
                                cell = sh.getCellByPosition(cc, rr)
                                codes[(cc, rr)] = cell.getError()
                                if with_forms and len(forms) < 400:
                                    forms[(cc, rr)] = cell.getFormula()[:300]
                                n += 1
                except Exception:  # noqa: BLE001
                    codes["query_failed"] = traceback.format_exc()[-300:]
                errs[sname], errf[sname] = codes, forms
            return data, errs, errf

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

        data, errs, errf = snapshot(True)
        out["data"], out["errors"], out["error_formulas"] = data, errs, errf
        out["stage"] = "dumped"
        flush()

        # further hard recalculations until values stop moving (circular models settle over passes)
        passes, prev = [], data
        t0 = time.time()
        doc.calculateAll()
        out["calc2_s"] = time.time() - t0
        cur, cerrs, _ = snapshot(False)
        passes.append(moved(prev, cur))
        while passes[-1] and len(passes) < int(job.get("max_passes", 40)):
            prev = cur
            doc.calculateAll()
            cur, cerrs, _ = snapshot(False)
            passes.append(moved(prev, cur))
        out["passes_moved"] = passes
        out["data_final"], out["errors_final"] = cur, cerrs
        out["stage"] = "settled" if not passes[-1] else "did not settle"
        flush()

        if job.get("save_to"):
            t0 = time.time()
            try:
                doc.storeToURL(uno.systemPathToFileUrl(job["save_to"]), (_pv("FilterName", job["save_filter"]),))
                out["save_s"] = time.time() - t0
            except Exception:  # noqa: BLE001
                out["save_error"] = traceback.format_exc()[-400:]
        out["stage"] = "done"
        flush()
    except Exception:  # noqa: BLE001
        out["exception"] = traceback.format_exc()[-1500:]
        try:
            flush()
        except Exception:  # noqa: BLE001
            pass
    finally:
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
