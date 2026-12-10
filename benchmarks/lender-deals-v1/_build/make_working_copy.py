#!/usr/bin/env python3
"""Make a working copy of a lender Excel model that recalculates outside the lender's systems.

The file's XML is edited directly (no spreadsheet engine opens it), so charts, defined names,
macros, the what-if table and the values Excel last stored all survive.

Edits:
  1. Cells that call the lender's database add-in (_xll. functions) become plain values, using
     the value Excel last stored. No engine can recalculate them without the add-in.
  2. TEXT(x,"yyy") becomes TEXT(x,"yyyy"). Excel returns a four-digit year for both; LibreOffice
     returns "23y" for the first.
  3. Cell-specific patches from a JSON list (--patches), each with the old and new formula text.
  4. The calculation chain part is dropped (Excel rebuilds it) and the workbook is flagged to
     recalculate fully when Excel opens it.

Usage:
  python3 -I make_working_copy.py <source.xlsm> <output.xlsm> <manifest.json> [--patches patches.json]
"""
import argparse
import hashlib
import html
import json
import re
import sys
import zipfile
from pathlib import Path

CELL = re.compile(rb'<c r="([A-Z]+)(\d+)"([^>]*?)(?:/>|>(.*?)</c>)', re.S)
FTAG = re.compile(rb"<f([^>]*?)(?:/>|>(.*?)</f>)", re.S)
ADDIN = re.compile(rb"_xll\.|_xludf\.", re.I)
YYY = re.compile(rb'(TEXT\s*\((?:[^()]|\([^()]*\))*?,\s*(?:"|&quot;))yyy((?:"|&quot;)\s*\))', re.I)
SI = re.compile(rb'\bsi="(\d+)"')


def sheet_paths(z):
    wbxml = z.read("xl/workbook.xml").decode("utf-8", "ignore")
    rels = z.read("xl/_rels/workbook.xml.rels").decode("utf-8", "ignore")
    rid = {}
    for m in re.finditer(r"<Relationship\b[^>]*>", rels):
        i, tg = re.search(r'\bId="([^"]+)"', m.group(0)), re.search(r'\bTarget="([^"]+)"', m.group(0))
        if i and tg:
            rid[i.group(1)] = tg.group(1)
    out = {}
    for m in re.finditer(r"<sheet\b[^>]*>", wbxml):
        nm, r = re.search(r'\bname="([^"]*)"', m.group(0)), re.search(r'\br:id="([^"]+)"', m.group(0))
        if nm and r and r.group(1) in rid:
            tg = rid[r.group(1)]
            out[tg.lstrip("/") if tg.startswith("/") else "xl/" + tg] = html.unescape(nm.group(1))
    return out


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("manifest", type=Path)
    ap.add_argument("--patches", type=Path, help="JSON list of {sheet, cell, find, replace, reason}")
    args = ap.parse_args()

    patches = json.loads(args.patches.read_text()) if args.patches else []
    wanted = {(p["sheet"], p["cell"]): p for p in patches}
    applied = set()
    log = {"addin_cells": [], "year_format": [], "patched": []}

    zin = zipfile.ZipFile(args.source)
    paths = sheet_paths(zin)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    zout = zipfile.ZipFile(args.output, "w", zipfile.ZIP_DEFLATED)
    had_chain = False
    for info in zin.infolist():
        name = info.filename
        data = zin.read(name)
        if name == "xl/calcChain.xml":
            had_chain = True
            continue
        if name == "[Content_Types].xml":
            data = re.sub(rb'<Override\b[^>]*PartName="/xl/calcChain\.xml"[^>]*/>', b"", data)
        elif name == "xl/_rels/workbook.xml.rels":
            data = re.sub(rb'<Relationship\b[^>]*Target="calcChain\.xml"[^>]*/>', b"", data)
        elif name == "xl/workbook.xml":
            def calc(m):
                tag = re.sub(rb'\s+fullCalcOnLoad="[^"]*"', b"", m.group(0))
                return tag[:-2].rstrip() + b' fullCalcOnLoad="1"/>'
            data, n = re.subn(rb"<calcPr\b[^>]*/>", calc, data)
            if n != 1:
                sys.exit(f"expected one calcPr element, found {n}")
        sname = paths.get(name)
        if sname is not None:
            # shared formulas: a child cell carries only an index; the text lives on the master
            addin_si, masters = set(), {}
            for m in CELL.finditer(data):
                inner = m.group(4)
                fm = FTAG.search(inner) if inner else None
                if fm and b't="shared"' in fm.group(1) and fm.group(2):
                    si = SI.search(fm.group(1)).group(1)
                    masters[si] = fm.group(2)
                    if ADDIN.search(fm.group(2)):
                        addin_si.add(si)

            def fix(m, sname=sname, addin_si=addin_si):
                inner = m.group(4)
                fm = FTAG.search(inner) if inner else None
                if fm is None:
                    return m.group(0)
                ref = (m.group(1) + m.group(2)).decode()
                fattrs, ftext = fm.group(1), fm.group(2) or b""
                si = SI.search(fattrs)
                is_addin = bool(ADDIN.search(ftext)) or (b't="shared"' in fattrs and si and si.group(1) in addin_si)
                head = b'<c r="' + m.group(1) + m.group(2) + b'"'
                if is_addin:
                    if b't="array"' in fattrs:
                        sys.exit(f"{sname}!{ref}: add-in call inside an array formula; handle by hand")
                    shown = html.unescape((ftext or masters.get(si.group(1) if si else b"", b"")).decode("utf-8", "ignore"))
                    log["addin_cells"].append({"sheet": sname, "cell": ref, "formula": shown[:200]})
                    rest = inner[:fm.start()] + inner[fm.end():]
                    is_text = bool(re.search(rb'\bt="str"', m.group(3)))
                    if is_text and (b"<v" not in rest or re.search(rb"<v>\s*</v>|<v/>", rest)):
                        # keep Excel's empty-text result; a bare empty value would load as a blank cell
                        return head + m.group(3) + b'><f>""</f><v></v></c>'
                    return head + m.group(3) + b">" + rest + b"</c>"
                key = (sname, ref)
                if key in wanted:
                    p = wanted[key]
                    current = html.unescape(ftext.decode("utf-8", "ignore"))
                    if current != p["find"]:
                        sys.exit(f"{sname}!{ref}: expected formula {p['find']!r}, found {current!r}")
                    new = html.escape(p["replace"], quote=False).encode()
                    applied.add(key)
                    log["patched"].append({"sheet": sname, "cell": ref, "old": p["find"], "new": p["replace"], "reason": p.get("reason", "")})
                    return head + m.group(3) + b">" + inner[:fm.start()] + b"<f" + fattrs + b">" + new + b"</f>" + inner[fm.end():] + b"</c>"
                if ftext and YYY.search(ftext):
                    new = YYY.sub(rb"\1yyyy\2", ftext)
                    log["year_format"].append({"sheet": sname, "cell": ref, "old": html.unescape(ftext.decode("utf-8", "ignore"))[:200]})
                    return head + m.group(3) + b">" + inner[:fm.start()] + b"<f" + fattrs + b">" + new + b"</f>" + inner[fm.end():] + b"</c>"
                return m.group(0)

            data = CELL.sub(fix, data)
        zout.writestr(info, data)
    zout.close()

    missing = sorted(set(wanted) - applied)
    if missing:
        sys.exit(f"patches not applied (cell not found or has no formula text of its own): {missing}")

    manifest = {
        "source_file": args.source.name,
        "source_sha256": sha(args.source),
        "output_file": args.output.name,
        "output_sha256": sha(args.output),
        "calc_chain_removed": had_chain,
        "full_calc_on_load": True,
        "counts": {k: len(v) for k, v in log.items()},
        "edits": log,
    }
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(manifest, indent=2))
    print(json.dumps({"output": str(args.output), **manifest["counts"], "calc_chain_removed": had_chain}))


if __name__ == "__main__":
    main()
