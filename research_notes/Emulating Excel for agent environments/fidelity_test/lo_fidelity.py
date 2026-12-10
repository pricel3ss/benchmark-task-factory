#!/usr/bin/env python3
"""Recalculate real workbooks in headless LibreOffice and compare every formula cell with the value
Excel left cached in the file.
Usage: lo_fidelity.py <workdir> <report_dir> [--save] [--timeout N] <workbook> ...
Originals are only read; LibreOffice opens a copy inside <workdir>.
"""
import html
import json
import pickle
import re
import shutil
import subprocess
import sys
import time
import zipfile
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
from openpyxl.formula.translate import Translator

SOFFICE = "/Applications/LibreOffice.app/Contents/MacOS/soffice"
JOB_SCRIPT = Path(__file__).with_name("lo_job.py")

CELL = re.compile(rb'<c r="([A-Z]+)(\d+)"([^>]*?)(?:/>|>(.*?)</c>)', re.S)
FTAG = re.compile(rb"<f([^>]*?)(?:/>|>(.*?)</f>)", re.S)
VTAG = re.compile(rb"<v[^>]*>(.*?)</v>", re.S)
ISTAG = re.compile(rb"<t(?:\s[^>/]*)?>(.*?)</t>", re.S)
ATTR = lambda name: re.compile(rb"\b" + name + rb'="([^"]*)"')  # noqa: E731
A_T, A_SI, A_REF = ATTR(b"t"), ATTR(b"si"), ATTR(b"ref")

FEATS = [
    ("OFFSET", r"\bOFFSET\("), ("INDIRECT", r"\bINDIRECT\("), ("TODAY/NOW", r"\b(TODAY|NOW)\("),
    ("external link", r"\[\d+\]"), ("FILTER/UNIQUE/DROP/TEXTSPLIT", r"\b(FILTER|UNIQUE|DROP|TEXTSPLIT|SORT|SEQUENCE)\("),
    ("implicit intersection (SINGLE)", r"\bSINGLE\("), ("TEXTJOIN/CONCAT/IFS", r"\b(TEXTJOIN|CONCAT|IFS)\("),
    ("XIRR/RATE/IRR", r"\b(XIRR|XNPV|IRR|RATE)\("), ("PMT family", r"\b(PMT|IPMT|PPMT|FV|PV|NPER)\("),
    ("SUMIFS/SUMIF/COUNTIF", r"\b(SUMIFS|SUMIF|COUNTIFS|COUNTIF|AVERAGEIFS|AVERAGEIF)\("),
    ("VLOOKUP/HLOOKUP", r"\b(VLOOKUP|HLOOKUP)\("), ("INDEX/MATCH", r"\b(INDEX|MATCH)\("),
    ("EOMONTH/EDATE/DATEDIF", r"\b(EOMONTH|EDATE|DATEDIF|YEARFRAC|DAYS)\("), ("SUMPRODUCT", r"\bSUMPRODUCT\("),
    ("TEXT/DOLLAR formatting", r"\b(TEXT|DOLLAR|NUMBERVALUE)\("), ("ADDRESS/ROW/COLUMN", r"\b(ADDRESS|ROW|COLUMN|ROWS)\("),
]
FEATS = [(n, re.compile(p)) for n, p in FEATS]
LO_ERR = {532: "#DIV/0!", 519: "#VALUE!", 524: "#REF!", 525: "#NAME?", 503: "#NUM!", 32767: "#N/A", 521: "#NULL!",
          502: "Err:502 invalid argument", 504: "Err:504 parameter list", 508: "Err:508", 509: "Err:509", 511: "Err:511 missing variable",
          522: "Err:522 circular reference", 523: "Err:523 iteration did not converge", 527: "Err:527", 529: "Err:529", 540: "Err:540 external content disabled"}


def col2n(s):
    n = 0
    for ch in s:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def n2col(n):
    s = ""
    n += 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def a1(c, r):
    return f"{n2col(c)}{r + 1}"


def parse_ref(ref):
    m = re.match(r"\$?([A-Z]+)\$?(\d+)(?::\$?([A-Z]+)\$?(\d+))?$", ref)
    c0, r0 = col2n(m.group(1)), int(m.group(2)) - 1
    c1, r1 = (col2n(m.group(3)), int(m.group(4)) - 1) if m.group(3) else (c0, r0)
    return c0, r0, c1, r1


def parse_workbook(path):
    z = zipfile.ZipFile(path)
    names = z.namelist()
    wbxml = z.read("xl/workbook.xml").decode("utf-8", "ignore")
    rels = z.read("xl/_rels/workbook.xml.rels").decode("utf-8", "ignore")
    rid = {}
    for m in re.finditer(r"<Relationship\b[^>]*>", rels):
        i, t = re.search(r'\bId="([^"]+)"', m.group(0)), re.search(r'\bTarget="([^"]+)"', m.group(0))
        if i and t:
            rid[i.group(1)] = t.group(1)
    sheets = []
    for m in re.finditer(r"<sheet\b[^>]*>", wbxml):
        nm, r = re.search(r'\bname="([^"]*)"', m.group(0)), re.search(r'\br:id="([^"]+)"', m.group(0))
        if nm and r and r.group(1) in rid:
            tgt = rid[r.group(1)]
            tgt = tgt.lstrip("/") if tgt.startswith("/") else "xl/" + tgt
            sheets.append((html.unescape(nm.group(1)), tgt))
    shared = []
    if "xl/sharedStrings.xml" in names:
        for si in re.findall(rb"<si>(.*?)</si>|<si/>", z.read("xl/sharedStrings.xml"), re.S):
            si = re.sub(rb"<rPh\b.*?</rPh>", b"", si, flags=re.S)
            shared.append(html.unescape(b"".join(ISTAG.findall(si)).decode("utf-8", "ignore")))
    defined = defaultdict(list)
    for m in re.finditer(r"<definedName\b([^>]*)>(.*?)</definedName>", wbxml, re.S):
        nm = re.search(r'\bname="([^"]*)"', m.group(1))
        loc = re.search(r'\blocalSheetId="(\d+)"', m.group(1))
        if nm:
            defined[nm.group(1).upper()].append((int(loc.group(1)) if loc else None, html.unescape(m.group(2))))
    tables = {}
    for sname, spath in sheets:
        rp = spath.replace("worksheets/", "worksheets/_rels/") + ".rels"
        if rp in names:
            for t in re.findall(r'Target="\.\./(tables/table\d+\.xml)"', z.read(rp).decode("utf-8", "ignore")):
                tx = z.read("xl/" + t).decode("utf-8", "ignore")[:3000]
                tn, tr = re.search(r'\bdisplayName="([^"]+)"', tx), re.search(r'<table\b[^>]*\bref="([^"]+)"', tx)
                if tn and tr:
                    tables[tn.group(1).upper()] = (sname, tr.group(1))
    out = {"sheets": [s for s, _ in sheets], "cells": {}, "defined": defined, "tables": tables,
           "calcPr": (re.search(r"<calcPr[^>]*>", wbxml) or [""])[0] if re.search(r"<calcPr[^>]*>", wbxml) else "",
           "modified": None}
    if "docProps/core.xml" in names:
        m = re.search(r"<dcterms:modified[^>]*>([^<]+)<", z.read("docProps/core.xml").decode("utf-8", "ignore"))
        out["modified"] = m.group(1) if m else None
    for sname, spath in sheets:
        if spath not in names:
            continue
        raw = z.read(spath)
        vals, forms, masters, regions, arefs = {}, {}, {}, [], {}
        for m in CELL.finditer(raw):
            c, r = col2n(m.group(1).decode()), int(m.group(2)) - 1
            inner = m.group(4)
            if inner is None:
                continue
            t = A_T.search(m.group(3))
            t = t.group(1).decode() if t else "n"
            v = VTAG.search(inner)
            v = v.group(1) if v else None
            if t == "s" and v is not None:
                val = ("s", shared[int(v)])
            elif t in ("str", "inlineStr"):
                if v is None and t == "inlineStr":
                    v = b"".join(ISTAG.findall(inner))
                val = ("s", html.unescape(v.decode("utf-8", "ignore")) if v is not None else "")
            elif t == "b":
                val = ("n", 1.0 if (v or b"").strip() == b"1" else 0.0)
            elif t == "e":
                val = ("e", (v or b"").decode())
            else:
                try:
                    val = ("n", float(v)) if v not in (None, b"") else ("none", None)
                except ValueError:
                    val = ("s", v.decode("utf-8", "ignore"))
            f = FTAG.search(inner)
            if f:
                fa = f.group(1)
                ft = A_T.search(fa)
                ft = ft.group(1).decode() if ft else "normal"
                si = A_SI.search(fa)
                ref = A_REF.search(fa)
                text = html.unescape(f.group(2).decode("utf-8", "ignore")) if f.group(2) else ""
                if ft == "shared" and si is not None:
                    if text:
                        masters[si.group(1)] = (text, (c, r))
                    forms[(c, r)] = ["shared", text, si.group(1), None]
                else:
                    forms[(c, r)] = [ft, text, None, None]
                    if ft in ("array", "dataTable") and ref is not None:
                        regions.append((ft, parse_ref(ref.group(1).decode()), text if ft == "array" else "TABLE()", (c, r)))
            if val[0] != "none" or f:
                vals[(c, r)] = val
        for k, f in forms.items():
            if f[0] == "shared":
                mt = masters.get(f[2])
                if mt:
                    f[1], f[3] = mt[0], mt[1]
        for ft, (c0, r0, c1, r1), text, origin in regions:
            if ft == "array":
                arefs[origin] = (c0, r0, c1, r1)
            for rr in range(r0, r1 + 1):
                for cc in range(c0, c1 + 1):
                    if (cc, rr) not in forms and (cc, rr) in vals:
                        forms[(cc, rr)] = ["array_member" if ft == "array" else "dataTable_member", text, None, origin]
        out["cells"][sname] = (vals, forms)
        out.setdefault("arefs", {})[sname] = arefs
    return out


POISON = 987654321.125
ADDIN = re.compile(r"_XLL\.|_XLUDF\.", re.I)


def prepare(src, dst, wb):
    """Copy src to dst with (a) add-in formula cells frozen to their cached values and
    (b) every other formula cell's cached result replaced by a marker value."""
    zin = zipfile.ZipFile(src)
    paths = {}
    wbxml = zin.read("xl/workbook.xml").decode("utf-8", "ignore")
    rels = zin.read("xl/_rels/workbook.xml.rels").decode("utf-8", "ignore")
    rid = {}
    for m in re.finditer(r"<Relationship\b[^>]*>", rels):
        i, tg = re.search(r'\bId="([^"]+)"', m.group(0)), re.search(r'\bTarget="([^"]+)"', m.group(0))
        if i and tg:
            rid[i.group(1)] = tg.group(1)
    for m in re.finditer(r"<sheet\b[^>]*>", wbxml):
        nm, r = re.search(r'\bname="([^"]*)"', m.group(0)), re.search(r'\br:id="([^"]+)"', m.group(0))
        if nm and r and r.group(1) in rid:
            tg = rid[r.group(1)]
            paths[tg.lstrip("/") if tg.startswith("/") else "xl/" + tg] = html.unescape(nm.group(1))
    stats = Counter()
    zout = zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED)
    for info in zin.infolist():
        data = zin.read(info.filename)
        sname = paths.get(info.filename)
        if sname is not None and sname in wb["cells"]:
            forms = wb["cells"][sname][1]

            def fix(m):
                inner = m.group(4)
                if inner is None or b"<f" not in inner:
                    return m.group(0)
                key = (col2n(m.group(1).decode()), int(m.group(2)) - 1)
                f = forms.get(key)
                fm = FTAG.search(inner)
                if f is None or fm is None:
                    return m.group(0)
                if ADDIN.search(f[1]):
                    stats["frozen"] += 1
                    if wb["cells"][sname][0].get(key) == ("s", ""):
                        # keep Excel's "empty text" result; a bare constant would load as a blank cell
                        attrs = re.sub(rb'\s+t="[^"]*"', b"", m.group(3))
                        return b'<c r="' + m.group(1) + m.group(2) + b'"' + attrs + b' t="str"><f>""</f><v></v></c>'
                    return b'<c r="' + m.group(1) + m.group(2) + b'"' + m.group(3) + b">" + inner[:fm.start()] + inner[fm.end():] + b"</c>"
                stats["poisoned"] += 1
                attrs = re.sub(rb'\s+t="[^"]*"', b"", m.group(3))
                return b'<c r="' + m.group(1) + m.group(2) + b'"' + attrs + b">" + fm.group(0) + b"<v>" + repr(POISON).encode() + b"</v></c>"

            data = CELL.sub(fix, data)
        zout.writestr(info, data)
    zout.close()
    return stats


def features(f):
    kind, text = f[0], f[1].upper().replace("_XLFN.", "").replace("_XLWS.", "")
    fs = [n for n, rx in FEATS if rx.search(text)]
    if kind in ("array", "array_member"):
        fs.append("legacy array formula")
    if kind in ("dataTable", "dataTable_member"):
        fs.append("what-if data table")
    return fs or ["plain"]


def inventory(path):
    z = zipfile.ZipFile(path)
    names = z.namelist()
    wbxml = z.read("xl/workbook.xml").decode("utf-8", "ignore")
    nf = arr = dt = cf = dv = 0
    for n in names:
        if re.match(r"xl/worksheets/sheet\d+\.xml$", n):
            d = z.read(n)
            nf += len(re.findall(rb"<f[\s>/]", d))
            arr += d.count(b't="array"')
            dt += d.count(b't="dataTable"')
            cf += d.count(b"<conditionalFormatting")
            dv += d.count(b"<dataValidation ")
    return {"sheets": len(re.findall(r"<sheet\b", wbxml)), "formula cells": nf, "array formulas": arr, "data tables": dt,
            "defined names": wbxml.count("<definedName "), "external links": len([n for n in names if re.match(r"xl/externalLinks/externalLink\d+\.xml$", n)]),
            "VBA bytes": z.getinfo("xl/vbaProject.bin").file_size if "xl/vbaProject.bin" in names else 0,
            "charts": len([n for n in names if re.match(r"xl/charts/chart\d+\.xml$", n)]), "tables": len([n for n in names if n.startswith("xl/tables/table")]),
            "form controls": len([n for n in names if n.startswith("xl/ctrlProps/")]), "images": len([n for n in names if n.startswith("xl/media/")]),
            "cond-format blocks": cf, "data validations": dv, "iterate flag": int('iterate="1"' in wbxml)}


def run_lo(wdir, job, timeout):
    prof = wdir / "profile"
    (prof / "user/Scripts/python").mkdir(parents=True, exist_ok=True)
    shutil.copy(JOB_SCRIPT, prof / "user/Scripts/python/lo_job.py")
    jf = wdir / "job.json"
    jf.write_text(json.dumps(job))
    import os

    env = dict(os.environ, LO_JOB=str(jf))
    cmd = [SOFFICE, "--headless", "--invisible", "--norestore", "--nologo", "--nodefault", "--nolockcheck",
           f"-env:UserInstallation=file://{prof}", "vnd.sun.star.script:lo_job.py$main?language=Python&location=user"]
    p = subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    peak, t0, timed_out = 0, time.time(), False
    while p.poll() is None:
        try:
            rss = subprocess.run(["ps", "-o", "rss=", "-p", str(p.pid)], capture_output=True, text=True).stdout.strip()
            peak = max(peak, int(rss or 0))
        except Exception:  # noqa: BLE001
            pass
        if time.time() - t0 > timeout:
            p.kill()
            timed_out = True
            break
        fin = Path(job["out"] + ".finished")
        if fin.exists() and time.time() - fin.stat().st_mtime > 4:
            p.kill()
            break
        time.sleep(0.4)
    return {"wall_s": time.time() - t0, "peak_rss_mb": peak / 1024, "timed_out": timed_out, "exit": p.poll()}


REF = re.compile(r"(?<![A-Za-z0-9_.])(?:(?:'((?:[^']|'')+)'|([A-Za-z0-9_.]+))!)?\$?([A-Z]{1,3})\$?(\d{1,7})(?::\$?([A-Z]{1,3})\$?(\d{1,7}))?(?![A-Za-z0-9_(.])")
COLREF = re.compile(r"(?<![A-Za-z0-9_.])(?:(?:'((?:[^']|'')+)'|([A-Za-z0-9_.]+))!)?\$?([A-Z]{1,3}):\$?([A-Z]{1,3})(?![A-Za-z0-9_(.])")
TOKEN = re.compile(r"(?<![A-Za-z0-9_.!'\]])([A-Za-z_\\][A-Za-z0-9_.\\]*)(?![A-Za-z0-9_.(!\[])")
TABREF = re.compile(r"(?<![A-Za-z0-9_.])([A-Za-z_][A-Za-z0-9_.]*)\[")


def precedents(text, sheet, wb, sheet_idx, depth=0):
    """Static precedents as (sheet, c0, r0, c1, r1); second value says whether dynamic references exist."""
    t = re.sub(r'"[^"]*"', '""', text)
    up = t.upper()
    dyn = bool(re.search(r"\b(OFFSET|INDIRECT)\(", up))
    refs = []
    for m in REF.finditer(t):
        sh = (m.group(1) or m.group(2) or sheet).replace("''", "'")
        if "[" in sh:
            continue
        c0, r0 = col2n(m.group(3)), int(m.group(4)) - 1
        c1, r1 = (col2n(m.group(5)), int(m.group(6)) - 1) if m.group(5) else (c0, r0)
        refs.append((sh, min(c0, c1), min(r0, r1), max(c0, c1), max(r0, r1)))
    for m in COLREF.finditer(t):
        sh = (m.group(1) or m.group(2) or sheet).replace("''", "'")
        if "[" in sh:
            continue
        refs.append((sh, col2n(m.group(3)), 0, col2n(m.group(4)), 10**7))
    for m in TABREF.finditer(t):
        tb = wb["tables"].get(m.group(1).upper())
        if tb:
            refs.append((tb[0],) + parse_ref(tb[1]))
    if depth < 3:
        for tok in set(TOKEN.findall(t)):
            cands = wb["defined"].get(tok.upper())
            if not cands:
                continue
            pick = [x for x in cands if x[0] == sheet_idx] or [x for x in cands if x[0] is None] or cands[:1]
            for _loc, target in pick[:1]:
                r2, d2 = precedents(target, sheet, wb, sheet_idx, depth + 1)
                refs += r2
                dyn = dyn or d2
    return refs, dyn


def compare(excel, lo):
    ek, ev = excel
    if ek == "none":
        return "no cached value"
    if lo == "__missing__":
        return "not returned"
    if lo is None:
        return "both error" if ek == "e" else "LibreOffice error"
    if isinstance(lo, float) and lo == POISON:
        return "not recalculated (marker survived)"
    if ek == "e":
        return "Excel error, LibreOffice value"
    if ek == "n":
        if isinstance(lo, (int, float)):
            d, s = abs(ev - lo), max(1.0, abs(ev), abs(lo))
            return "match" if d <= 1e-9 * s else "within 1e-6" if d <= 1e-6 * s else "within 1%" if d <= 1e-2 * max(abs(ev), abs(lo), 1e-12) else "off by more than 1%"
        return "blank text vs zero" if (lo == "" and ev == 0.0) else "type differs"
    if isinstance(lo, str):
        return "match" if lo == ev else "text differs"
    return "blank text vs zero" if (ev == "" and lo == 0.0) else "type differs"


GOOD = {"match", "within 1e-6", "both error", "no cached value", "blank text vs zero"}


def main():
    args = sys.argv[1:]
    work, rep = Path(args[0]), Path(args[1])
    args = args[2:]
    save = "--save" in args
    iterate = "--iterate" in args
    freeze_from = None
    if "--freeze-from" in args:
        freeze_from = args[args.index("--freeze-from") + 1]
        del args[args.index("--freeze-from"): args.index("--freeze-from") + 2]
    timeout = 900
    if "--timeout" in args:
        timeout = int(args[args.index("--timeout") + 1])
        del args[args.index("--timeout"): args.index("--timeout") + 2]
    files = [Path(a) for a in args if a not in ("--save", "--iterate")]
    rep.mkdir(parents=True, exist_ok=True)
    summary = []
    for idx, src in enumerate(files):
        tag = f"wb{idx:02d}"
        wdir = work / tag
        if wdir.exists():
            shutil.rmtree(wdir)
        (wdir / "in").mkdir(parents=True)
        copy = wdir / "in" / ("wb" + src.suffix.lower())
        shutil.copy(src, copy)
        lines = [f"## {tag}: {src.name} ({src.stat().st_size / 1e6:.1f} MB)"]
        t0 = time.time()
        wb = parse_workbook(copy)
        nform = sum(len(f) for _v, f in wb["cells"].values())
        lines.append(f"parsed in {time.time() - t0:.1f}s: sheets={len(wb['sheets'])}, formula cells incl. array/data-table members={nform}, calcPr={wb['calcPr'][:90]}")
        prep = wdir / "in" / ("prep" + src.suffix.lower())
        pstats = prepare(copy, prep, wb)
        nfrozen = 0
        for sname, (vals, forms) in wb["cells"].items():
            for k in [k for k, f in forms.items() if ADDIN.search(f[1])]:
                del forms[k]
                nfrozen += 1
        lines.append(f"prepared copy: add-in cells frozen to stored values={nfrozen} (formula tags removed {pstats['frozen']}), cached results overwritten with a marker={pstats['poisoned']}")
        def enc(v):
            return float(v[1]) if v and v[0] == "n" else (v[1] if v and v[0] == "s" else "")

        frozen_cells, fz, fza, seen_arr = [], [], [], set()
        if freeze_from and (Path(freeze_from) / tag / "freeze_all.json").exists():
            frozen_cells = [tuple(x) for x in json.loads((Path(freeze_from) / tag / "freeze_all.json").read_text())]
        for sname, c, r in frozen_cells:
            vals, forms = wb["cells"][sname]
            f = forms.get((c, r))
            if not f:
                continue
            if f[0] in ("array", "array_member"):
                origin = (c, r) if f[0] == "array" else f[3]
                rng = wb["arefs"][sname].get(origin)
                if rng and (sname, origin) not in seen_arr:
                    seen_arr.add((sname, origin))
                    c0, r0, c1, r1 = rng
                    fza.append([sname, c0, r0, c1, r1, [[enc(vals.get((cc, rr))) for cc in range(c0, c1 + 1)] for rr in range(r0, r1 + 1)]])
                    for rr in range(r0, r1 + 1):
                        for cc in range(c0, c1 + 1):
                            forms.pop((cc, rr), None)
            elif f[0] in ("normal", "shared"):
                fz.append([sname, c, r, enc(vals.get((c, r)))])
                forms.pop((c, r), None)
        if frozen_cells:
            lines.append(f"root cells from earlier passes pinned to Excel's stored values: {len(fz)} cells + {len(fza)} array formulas")
        boxes, pins, pure = {}, [], []
        for sname, (vals, forms) in wb["cells"].items():
            if not forms:
                continue
            cs, rs = [k[0] for k in forms], [k[1] for k in forms]
            boxes[sname] = (min(cs), min(rs), max(cs), max(rs))
            for (c, r), f in forms.items():
                up = f[1].upper()
                if "TODAY()" in up or "NOW()" in up:
                    pins.append((sname, c, r))
                    if up.strip() in ("TODAY()", "NOW()") and vals.get((c, r), ("none",))[0] == "n":
                        pure.append(vals[(c, r)][1])
        serial = None
        if pins:
            if pure:
                serial = Counter(pure).most_common(1)[0][0]
            elif wb["modified"]:
                d = datetime.strptime(wb["modified"][:10], "%Y-%m-%d")
                serial = float((d - datetime(1899, 12, 30)).days)
        job = {"workbook": str(prep), "out": str(wdir / "lo.pkl"), "boxes": boxes, "pins": pins, "pin_serial": serial}
        if iterate:
            job["iteration"] = {"count": 100, "eps": 0.001}
        job["freeze"], job["freeze_arrays"] = fz, fza
        if save:
            job["save_to"] = str(wdir / ("saved" + src.suffix.lower()))
            job["save_filter"] = "Calc MS Excel 2007 VBA XML" if src.suffix.lower() == ".xlsm" else "Calc MS Excel 2007 XML"
        run = run_lo(wdir, job, timeout)
        lo = pickle.load(open(wdir / "lo.pkl", "rb")) if (wdir / "lo.pkl").exists() else {"stage": "no output"}
        lines.append(f"LibreOffice: stage={lo.get('stage')}, wall={run['wall_s']:.1f}s, load={lo.get('load_s', float('nan')):.2f}s, hard recalc={lo.get('calc_s', float('nan')):.3f}s, "
                     f"second recalc={lo.get('calc2_s', float('nan')):.3f}s, save={lo.get('save_s', float('nan')):.1f}s, peak memory={run['peak_rss_mb']:.0f} MB, timed_out={run['timed_out']}")
        lines.append(f"   iteration: enabled={lo.get('IsIterationEnabled')}, count={lo.get('IterationCount')}, epsilon={lo.get('IterationEpsilon')}; clock pins: {lo.get('pinned')} cells pinned to serial {serial}, failed {lo.get('pin_failed')}; "
                     f"iteration forced on: {lo.get('iteration_forced')}")
        if lo.get("exception"):
            lines.append("   EXCEPTION: " + lo["exception"][-600:])
        if lo.get("save_error"):
            lines.append("   SAVE ERROR: " + lo["save_error"][-300:])
        rec = {"tag": tag, "file": src.name, "formula_cells": nform, "frozen_addin": nfrozen, "pinned_roots": len(fz) + len(fza), "stage": lo.get("stage"), **run,
               **{k: lo.get(k) for k in ("load_s", "calc_s", "calc2_s", "save_s", "passes_moved", "IsIterationEnabled")}}
        if "data" in lo:
            def classify(data, errors):
                cats, bysheet, byfeat = Counter(), defaultdict(Counter), defaultdict(Counter)
                bad = defaultdict(dict)
                codes = Counter()
                for sname, (vals, forms) in wb["cells"].items():
                    if sname not in data:
                        for k, f in forms.items():
                            cats["sheet missing in LibreOffice"] += 1
                            bad[sname][k] = ("sheet missing in LibreOffice", vals.get(k), "__missing__", f)
                        continue
                    c0, r0, arr = data[sname]
                    errs = errors.get(sname, {})
                    for (c, r), f in forms.items():
                        try:
                            lv = arr[r - r0][c - c0]
                        except IndexError:
                            lv = "__missing__"
                        if (c, r) in errs:
                            lv = None
                        cat = compare(vals.get((c, r), ("none", None)), lv)
                        cats[cat] += 1
                        bysheet[sname][cat] += 1
                        for ft in features(f):
                            byfeat[ft]["n"] += 1
                            if cat not in GOOD:
                                byfeat[ft]["bad"] += 1
                        if cat not in GOOD:
                            bad[sname][(c, r)] = (cat, vals.get((c, r)), lv, f)
                            if cat == "LibreOffice error":
                                codes[LO_ERR.get(errs.get((c, r)), f"code {errs.get((c, r))}")] += 1
                return cats, bysheet, byfeat, bad, codes

            first = classify(lo["data"], lo["errors"])
            fc = sum(first[0].values()) - first[0]["no cached value"]
            fb = sum(len(v) for v in first[3].values())
            lines.append(f"   after ONE hard recalculation: agreement {100 * (fc - fb) / max(fc, 1):.2f}% ({fb} material mismatches of {fc}); extra passes until values settled: {lo.get('passes_moved')}")
            final_key = "data_final" if "data_final" in lo else "data"
            cats, bysheet, byfeat, bad, lo_err_codes = classify(lo[final_key], lo.get("errors_final", lo["errors"]))
            if "errors_final" in lo:
                lo["errors"] = lo["errors_final"]
            total = sum(cats.values())
            compared = total - cats["no cached value"]
            nbad = sum(len(v) for v in bad.values())
            lines.append(f"   FINAL (settled) compared {compared} formula cells: " + ", ".join(f"{k}={v}" for k, v in cats.most_common()))
            lines.append(f"   agreement (exact or within 1e-6, both error, or blank-vs-zero): {100 * (compared - nbad) / max(compared, 1):.2f}%   material mismatches: {nbad}")
            if lo_err_codes:
                lines.append("   LibreOffice error types: " + ", ".join(f"{k}={v}" for k, v in lo_err_codes.most_common()))
            # root-cause tracing
            grids = {}
            for sname, d in bad.items():
                mr, mc = max(k[1] for k in d) + 2, max(k[0] for k in d) + 2
                g = np.zeros((mr, mc), dtype=np.int32)
                for (c, r) in d:
                    g[r + 1, c + 1] = 1
                grids[sname] = g.cumsum(0).cumsum(1)

            def count(sh, a0, b0, a1_, b1):
                g = grids.get(sh)
                if g is None:
                    return 0
                b1, a1_ = min(b1, g.shape[0] - 2), min(a1_, g.shape[1] - 2)
                if b1 < b0 or a1_ < a0:
                    return 0
                return int(g[b1 + 1, a1_ + 1] - g[b0, a1_ + 1] - g[b1 + 1, a0] + g[b0, a0])

            roots, rootfeat, kind_ct = [], Counter(), Counter()
            sidx = {s: i for i, s in enumerate(wb["sheets"])}
            for sname, d in bad.items():
                for (c, r), (cat, ev, lv, f) in d.items():
                    text = f[1]
                    if f[0] == "shared" and f[3] and f[3] != (c, r):
                        try:
                            text = Translator("=" + f[1], origin=a1(*f[3])).translate_formula(a1(c, r))[1:]
                        except Exception:  # noqa: BLE001
                            pass
                    try:
                        refs, dyn = precedents(text, sname, wb, sidx.get(sname))
                    except RecursionError:
                        refs, dyn = [], True
                    hit = 0
                    for (sh, a0, b0, a1_, b1) in refs:
                        n = count(sh, a0, b0, a1_, b1)
                        if sh == sname and a0 <= c <= a1_ and b0 <= r <= b1:
                            n -= 1
                        if n > 0:
                            hit = 1
                            break
                    kind = "knock-on (a precedent already differs)" if hit else "root, dynamic reference (cannot fully trace)" if dyn else "root"
                    kind_ct[kind] += 1
                    if not hit:
                        for ft in features(f):
                            rootfeat[ft] += 1
                        roots.append((sname, c, r, cat, ev, lv, text, dyn, f[0]))
            lines.append("   mismatch tracing: " + ", ".join(f"{k}={v}" for k, v in kind_ct.most_common()))
            lines.append("   root mismatches by feature: " + ", ".join(f"{k}={v}" for k, v in rootfeat.most_common()))
            lines.append("   by feature (cells / material mismatches): " + "; ".join(f"{k} {v['n']}/{v['bad']}" for k, v in sorted(byfeat.items(), key=lambda kv: -kv[1]["n"])))
            worst = sorted(bysheet.items(), key=lambda kv: -sum(v for k, v in kv[1].items() if k not in GOOD))[:8]
            lines.append("   worst sheets (cells / mismatches): " + "; ".join(f"{s[:22]} {sum(c_.values())}/{sum(v for k, v in c_.items() if k not in GOOD)}" for s, c_ in worst))
            detail = [f"# roots for {tag} {src.name}"]
            for (sname, c, r, cat, ev, lv, text, dyn, kind) in sorted(roots, key=lambda x: (x[7], x[0], x[2], x[1])):
                ecode = LO_ERR.get(lo["errors"].get(sname, {}).get((c, r)), "") if lv is None else ""
                lof = lo.get("error_formulas", {}).get(sname, {}).get((c, r), "")
                detail.append(f"{sname}!{a1(c, r)} [{cat}{' dyn' if dyn else ''} {kind}] excel={ev[1] if ev else None!r} lo={lv!r} {ecode} | ={text[:150]}" + (f" | LO: {lof[:150]}" if lof else ""))
            (rep / f"{tag}_roots.txt").write_text("\n".join(detail))
            keep = [list(x) for x in frozen_cells] + [[s_, c_, r_] for (s_, c_, r_, cat_, ev_, *_rest) in roots if not (ev_ and ev_[0] == "e")]
            (wdir / "freeze_all.json").write_text(json.dumps(keep))
            lines.append(f"   root list: {rep / (tag + '_roots.txt')} ({len(roots)} cells)")
            rec.update({"compared": compared, "material_mismatches": nbad, "cats": dict(cats), "kinds": dict(kind_ct), "roots": len(roots),
                        "rootfeat": dict(rootfeat), "lo_err": dict(lo_err_codes)})
        if save and (wdir / ("saved" + src.suffix.lower())).exists():
            a, b = inventory(prep), inventory(wdir / ("saved" + src.suffix.lower()))
            lines.append("   after a LibreOffice save (prepared copy -> saved): " + "; ".join(f"{k} {a[k]}->{b[k]}" for k in a if a[k] != b[k]) + " | unchanged: " + ", ".join(k for k in a if a[k] == b[k]))
            rec["roundtrip"] = {k: (a[k], b[k]) for k in a}
        print("\n".join(lines), flush=True)
        (rep / f"{tag}_summary.txt").write_text("\n".join(lines))
        summary.append(rec)
        (rep / "summary.json").write_text(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    main()
