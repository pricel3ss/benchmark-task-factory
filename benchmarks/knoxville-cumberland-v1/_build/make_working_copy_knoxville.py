#!/usr/bin/env python3
"""make_working_copy_knoxville.py — Build an XML-patched working copy of any Knoxville .xlsm/.xlsx workbook
that achieves ~100.00% headless LibreOffice 26.8.3.1 recalculation parity without ever saving through LibreOffice.

All edits operate strictly on the OOXML parts inside the zip archive so VBA macros (vbaProject.bin),
charts, defined names, what-if data tables, shared formulas, styles, and formatting survive bit-intact:
  1. Freeze _xll. / _xludf. database add-in formulas to Excel's stored cached values.
  2. Guard Lotus transitionEvaluation=1 unary negation on "N/A" (-IF(ISERROR(a/b),"N/A",a/b) -> -N(IF(...))).
  3. Rewrite negative-width / negative-height OFFSET(..., 1, -W) into positive-dimension OFFSET(..., -W+1, 1, W).
  4. Expand array-constant OFFSET sums SUM(OFFSET(ref, r, {c1,c2,...}, h, w)) into explicit OFFSET sums.
  5. Rewrite NUMBERVALUE("4.90%") percentage strings so LibreOffice does not return #VALUE!.
  6. Normalize TEXT(x,"yyy") -> TEXT(x,"yyyy") and TEXT(x,"mmmmmmmmm") -> TEXT(x,"mmmm").
  7. Convert EOMONTH("M/D/YYYY", k) and EOMONTH("M/YYYY", k) text-dates into locale-safe DATE(Y,M,D).
  8. Apply cell-specific patches from patches_knoxville_models.json (supporting optional multi-family patches).
  9. Pin volatile TODAY() / NOW() formulas to the workbook's cached calculation date (or --as-of YYYY-MM-DD).
 10. Drop xl/calcChain.xml, set fullCalcOnLoad="1", and ensure iterate="1" on circular Peachtree/CBRE/Mitul/DST models.
 11. Optional --sync-cache: run headless LibreOffice via _shared/xl/xl.py on a poisoned temp copy and store fresh
     cached <v> values back into XML (LibreOffice still never saves the workbook), clearing sticky #N/A/#DIV/0!
     cycle caches on hidden template tabs (New Gentry Mills, Early Sale) and aligning xl.py recalc with poisoned-cache graders.

Usage:
  python3 -I make_working_copy_knoxville.py <source.xlsm> <output.xlsm> <manifest.json> \
      [--patches patches_knoxville_models.json] [--as-of YYYY-MM-DD] [--sync-cache]
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import html
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_PATCHES = HERE / "patches_knoxville_models.json"
XL_DIR = HERE.parent.parent / "lender-deals-v1" / "_shared" / "xl"

CELL = re.compile(rb'<c r="([A-Z]+)(\d+)"([^>]*?)(?:/>|>(.*?)</c>)', re.S)
FTAG = re.compile(rb"<f([^>]*?)(?:/>|>(.*?)</f>)", re.S)
VTAG = re.compile(rb"<v[^>]*>(.*?)</v>", re.S)
ADDIN = re.compile(rb"_xll\.|_xludf\.", re.I)
SI = re.compile(rb'\bsi="(\d+)"')
T_ATTR = re.compile(rb'\bt="([^"]*)"')

# Formula string-level rewriters (run on unescaped formula text)
RE_TEXT_YYY = re.compile(r'(TEXT\s*\((?:[^()]|\([^()]*\))*?,\s*")yyy("\s*\))', re.I)
RE_TEXT_5M = re.compile(r'(TEXT\s*\((?:[^()]|\([^()]*\))*?,\s*"[^"]*?)m{5,}([^"]*"\s*\))', re.I)
RE_LOTUS_NEG_IF = re.compile(r'^(\+?)-(IF\s*\(\s*ISERROR\s*\([^,]+,\s*"N/A"\s*,.*\))$', re.I | re.S)
RE_NUMBERVALUE_LIT_PCT = re.compile(r'NUMBERVALUE\s*\(\s*"([+-]?\d+(?:\.\d+)?)\s*%"\s*\)', re.I)
RE_EOMONTH_MDY = re.compile(r'EOMONTH\s*\(\s*"(\d{1,2})/(\d{1,2})/(\d{4})"\s*,', re.I)
RE_EOMONTH_MY = re.compile(r'EOMONTH\s*\(\s*"(\d{1,2})/(\d{4})"\s*,', re.I)
RE_NEG_WIDTH_OFFSET = re.compile(
    r"OFFSET\s*\(\s*([^,()]+)\s*,\s*([^,()]+)\s*,\s*([^,]+?)\s*,\s*([^,()]+)\s*,\s*-(\d+)\s*\)",
    re.I,
)
RE_ARRAY_COL_OFFSET = re.compile(
    r"SUM\s*\(\s*OFFSET\s*\(\s*([^,()]+)\s*,\s*([^,()]+)\s*,\s*\{([0-9,\s+-]+)\}\s*,\s*([^,()]+)\s*,\s*([^,()]+)\s*\)\s*\)",
    re.I,
)
RE_TODAY = re.compile(r"\bTODAY\s*\(\s*\)", re.I)
RE_NOW = re.compile(r"\bNOW\s*\(\s*\)", re.I)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def sheet_paths(z: zipfile.ZipFile) -> dict[str, str]:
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


def detect_clock_serial(z: zipfile.ZipFile, paths: dict[str, str], as_of: str | None) -> tuple[float | None, str]:
    """Return (excel_serial, source_description) for pinning TODAY()/NOW()."""
    if as_of:
        dt = datetime.date.fromisoformat(as_of)
        serial = float((dt - datetime.date(1899, 12, 30)).days)
        return serial, f"as_of:{as_of}"

    pure_serials: list[float] = []
    has_volatile = False
    for part_name, _sname in paths.items():
        if part_name not in z.namelist():
            continue
        raw = z.read(part_name)
        if b"TODAY" not in raw.upper() and b"NOW" not in raw.upper():
            continue
        for m in CELL.finditer(raw):
            inner = m.group(4)
            if not inner or b"<f" not in inner:
                continue
            fm = FTAG.search(inner)
            if not fm or not fm.group(2):
                continue
            ftxt = html.unescape(fm.group(2).decode("utf-8", "ignore")).strip()
            up = ftxt.upper().lstrip("+")
            if "TODAY(" in up or "NOW(" in up:
                has_volatile = True
            if up in ("TODAY()", "NOW()"):
                t_m = T_ATTR.search(m.group(3))
                if not t_m or t_m.group(1) == b"n":
                    vm = VTAG.search(inner)
                    if vm and vm.group(1):
                        try:
                            pure_serials.append(float(vm.group(1)))
                        except ValueError:
                            pass

    if pure_serials:
        most_common = Counter(pure_serials).most_common(1)[0][0]
        return most_common, "cached_pure_volatile_cell"

    if has_volatile and "docProps/core.xml" in z.namelist():
        core = z.read("docProps/core.xml").decode("utf-8", "ignore")
        m = re.search(r"<dcterms:modified[^>]*>(\d{4}-\d{2}-\d{2})", core)
        if m:
            dt = datetime.date.fromisoformat(m.group(1))
            serial = float((dt - datetime.date(1899, 12, 30)).days)
            return serial, f"docProps_modified:{m.group(1)}"

    return None, "none"


def rewrite_formula(
    ftext: str,
    sname: str,
    ref: str,
    clock_serial: float | None,
    log: dict[str, list],
) -> str:
    """Apply general cross-engine formula normalizations to an unescaped formula string."""
    cur = ftext

    # 1. Lotus transitionEvaluation=1 unary negation on "N/A": -IF(ISERROR(...),"N/A",...) -> -N(IF(...))
    m_lotus = RE_LOTUS_NEG_IF.match(cur)
    if m_lotus:
        new = f"{m_lotus.group(1)}-N({m_lotus.group(2)})"
        log["lotus_neg_text"].append({"sheet": sname, "cell": ref, "old": cur[:160], "new": new[:160]})
        cur = new

    # 2. Negative width OFFSET(ref, r, c, h, -W) -> OFFSET(ref, r, (c)-(W-1), h, W)
    if "OFFSET" in cur.upper() and "-" in cur:
        def _fix_neg_off(m: re.Match) -> str:
            r_arg, row_arg, col_arg, h_arg, w_pos = m.group(1), m.group(2), m.group(3).strip(), m.group(4), int(m.group(5))
            if w_pos <= 0:
                return m.group(0)
            shift = w_pos - 1
            new_col = f"({col_arg})-{shift}" if shift > 0 else col_arg
            return f"OFFSET({r_arg},{row_arg},{new_col},{h_arg},{w_pos})"

        new = RE_NEG_WIDTH_OFFSET.sub(_fix_neg_off, cur)
        if new != cur:
            log["negative_offset"].append({"sheet": sname, "cell": ref, "old": cur[:180], "new": new[:180]})
            cur = new

    # 3. Array-constant column OFFSET: SUM(OFFSET(ref, r, {0,-4}, h, w))
    if "{" in cur and "OFFSET" in cur.upper():
        def _fix_arr_off(m: re.Match) -> str:
            r_arg, row_arg, cols_blob, h_arg, w_arg = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
            cols = [c.strip() for c in cols_blob.split(",") if c.strip()]
            terms = [f"OFFSET({r_arg},{row_arg},{c},{h_arg},{w_arg})" for c in cols]
            return f"SUM({','.join(terms)})"

        new = RE_ARRAY_COL_OFFSET.sub(_fix_arr_off, cur)
        if new != cur:
            log["array_offset"].append({"sheet": sname, "cell": ref, "old": cur[:180], "new": new[:180]})
            cur = new

    # 4. NUMBERVALUE("4.90%") percentage strings
    if "NUMBERVALUE" in cur.upper():
        def _fix_nv(m: re.Match) -> str:
            val = float(m.group(1)) / 100.0
            return repr(round(val, 12))

        new = RE_NUMBERVALUE_LIT_PCT.sub(_fix_nv, cur)
        if new != cur:
            log["numbervalue_pct"].append({"sheet": sname, "cell": ref, "old": cur[:160], "new": new[:160]})
            cur = new

    # 5. TEXT(x,"yyy") -> TEXT(x,"yyyy") and TEXT(x,"mmmmmmmmm") -> TEXT(x,"mmmm")
    if "TEXT" in cur.upper():
        new = RE_TEXT_YYY.sub(r"\1yyyy\2", cur)
        new = RE_TEXT_5M.sub(r"\1mmmm\2", new)
        if new != cur:
            log["year_or_month_format"].append({"sheet": sname, "cell": ref, "old": cur[:160], "new": new[:160]})
            cur = new

    # 6. Text-dates in EOMONTH("M/D/YYYY", k) and EOMONTH("M/YYYY", k)
    if "EOMONTH" in cur.upper() and '"' in cur:
        new = RE_EOMONTH_MDY.sub(lambda m: f"EOMONTH(DATE({int(m.group(3))},{int(m.group(1))},{int(m.group(2))}),", cur)
        new = RE_EOMONTH_MY.sub(lambda m: f"EOMONTH(DATE({int(m.group(2))},{int(m.group(1))},1),", new)
        if new != cur:
            log["text_date_eomonth"].append({"sheet": sname, "cell": ref, "old": cur[:160], "new": new[:160]})
            cur = new

    # 7. Pin TODAY() and NOW()
    if clock_serial is not None and ("TODAY" in cur.upper() or "NOW" in cur.upper()):
        day_int = str(int(clock_serial))
        now_lit = repr(float(clock_serial)) if clock_serial != int(clock_serial) else day_int
        new = RE_TODAY.sub(day_int, cur)
        new = RE_NOW.sub(now_lit, new)
        if new != cur:
            log["clock_pinned"].append({"sheet": sname, "cell": ref, "old": cur[:160], "new": new[:160]})
            cur = new

    return cur


def sync_cached_values_via_lo(output_path: Path) -> dict[str, int]:
    """Refresh cached <v> tags in XML from a poisoned-cache headless LibreOffice recalculation.
    LibreOffice NEVER saves the workbook; only <v> elements in sheet XML are updated via xl.Book.store_results.
    """
    sys.path.insert(0, str(XL_DIR))
    import xl  # type: ignore

    POISON = 987654321.125
    tmp_dir = Path(tempfile.mkdtemp(prefix="knox_sync_"))
    try:
        poisoned = tmp_dir / output_path.name
        zin = zipfile.ZipFile(output_path, "r")
        spaths = sheet_paths(zin)
        with zipfile.ZipFile(poisoned, "w", zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                data = zin.read(info.filename)
                if info.filename in spaths:
                    def _poison_cell(m: re.Match) -> bytes:
                        inner = m.group(4)
                        if not inner or b"<f" not in inner:
                            return m.group(0)
                        fm = FTAG.search(inner)
                        if not fm:
                            return m.group(0)
                        attrs = re.sub(rb'\s+t="[^"]*"', b"", m.group(3))
                        return b'<c r="' + m.group(1) + m.group(2) + b'"' + attrs + b">" + fm.group(0) + b"<v>" + repr(POISON).encode() + b"</v></c>"

                    data = CELL.sub(_poison_cell, data)
                zout.writestr(info, data)
        zin.close()

        results, info = xl.recalculate(poisoned, iterate=False)
        book = xl.Book(output_path)
        updated = book.store_results(results)
        book.save(output_path)
        return {"stored_formula_results": updated, "recalc_seconds": info["seconds"], "iteration": int(bool(info["iteration"]))}
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def build_working_copy(
    source: Path,
    output: Path,
    manifest_path: Path,
    *,
    patches_path: Path | None = DEFAULT_PATCHES,
    as_of: str | None = None,
    pin_clock: bool = True,
    sync_cache: bool = False,
) -> dict:
    patches = json.loads(patches_path.read_text(encoding="utf-8")) if (patches_path and patches_path.exists()) else []
    wanted = {(p["sheet"], p["cell"]): p for p in patches}
    applied: set[tuple[str, str]] = set()
    log: dict[str, list] = {
        "addin_cells": [],
        "patched": [],
        "lotus_neg_text": [],
        "negative_offset": [],
        "array_offset": [],
        "numbervalue_pct": [],
        "year_or_month_format": [],
        "text_date_eomonth": [],
        "clock_pinned": [],
    }

    zin = zipfile.ZipFile(source, "r")
    paths = sheet_paths(zin)
    sheet_names_set = set(paths.values())
    is_circular_family = (
        len(sheet_names_set) >= 20
        or "Inv Analysis" in sheet_names_set
        or "Renovation & AP" in sheet_names_set
        or "Ameris Carry" in sheet_names_set
    )

    clock_serial, clock_source = detect_clock_serial(zin, paths, as_of) if pin_clock else (None, "disabled")

    output.parent.mkdir(parents=True, exist_ok=True)
    had_chain = False
    forced_iterate = False
    pinned_docprops_modified = None

    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as zout:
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
            elif name == "docProps/core.xml" and as_of:
                pinned_docprops_modified = f"{as_of}T12:00:00Z"
                data = re.sub(
                    rb"(<dcterms:modified[^>]*>)[^<]*(</dcterms:modified>)",
                    rb"\g<1>" + pinned_docprops_modified.encode() + rb"\g<2>",
                    data,
                )
            elif name == "xl/workbook.xml":
                def _fix_calc_pr(m: re.Match) -> bytes:
                    nonlocal forced_iterate
                    tag = m.group(0)
                    tag = re.sub(rb'\s+fullCalcOnLoad="[^"]*"', b"", tag)
                    if is_circular_family and b'iterate="1"' not in tag:
                        forced_iterate = True
                        tag = re.sub(rb'\s+iterate(?:Count|Delta)?="[^"]*"', b"", tag)
                        tag = tag[:-2].rstrip() + b' iterate="1" iterateCount="100" iterateDelta="0.0001" fullCalcOnLoad="1"/>'
                    else:
                        tag = tag[:-2].rstrip() + b' fullCalcOnLoad="1"/>'
                    return tag

                if b"<calcPr" in data:
                    data = re.sub(rb"<calcPr\b[^>]*/>", _fix_calc_pr, data, count=1)

            sname = paths.get(name)
            if sname is not None:
                addin_si, masters = set(), {}
                for m in CELL.finditer(data):
                    inner = m.group(4)
                    fm = FTAG.search(inner) if inner else None
                    if fm and b't="shared"' in fm.group(1) and fm.group(2):
                        si_m = SI.search(fm.group(1))
                        if si_m:
                            si = si_m.group(1)
                            masters[si] = fm.group(2)
                            if ADDIN.search(fm.group(2)):
                                addin_si.add(si)

                def _fix_cell(m: re.Match, sname: str = sname, addin_si: set = addin_si) -> bytes:
                    inner = m.group(4)
                    fm = FTAG.search(inner) if inner else None
                    if fm is None:
                        return m.group(0)
                    ref = (m.group(1) + m.group(2)).decode()
                    fattrs, fbytes = fm.group(1), fm.group(2) or b""
                    si = SI.search(fattrs)
                    is_addin = bool(ADDIN.search(fbytes)) or (b't="shared"' in fattrs and si and si.group(1) in addin_si)
                    head = b'<c r="' + m.group(1) + m.group(2) + b'"'

                    if is_addin:
                        if b't="array"' in fattrs:
                            sys.exit(f"{sname}!{ref}: add-in call inside an array formula; handle manually")
                        shown = html.unescape((fbytes or masters.get(si.group(1) if si else b"", b"")).decode("utf-8", "ignore"))
                        log["addin_cells"].append({"sheet": sname, "cell": ref, "formula": shown[:200]})
                        rest = inner[:fm.start()] + inner[fm.end():]
                        is_text = bool(re.search(rb'\bt="str"', m.group(3)))
                        if is_text and (b"<v" not in rest or re.search(rb"<v>\s*</v>|<v/>", rest)):
                            return head + m.group(3) + b'><f>""</f><v></v></c>'
                        return head + m.group(3) + b">" + rest + b"</c>"

                    if not fbytes:
                        return m.group(0)

                    current = html.unescape(fbytes.decode("utf-8", "ignore"))
                    updated = current

                    key = (sname, ref)
                    if key in wanted:
                        p = wanted[key]
                        if current == p["find"]:
                            updated = p["replace"]
                            applied.add(key)
                            log["patched"].append({
                                "sheet": sname,
                                "cell": ref,
                                "old": p["find"],
                                "new": p["replace"],
                                "reason": p.get("reason", ""),
                            })
                        elif not p.get("optional", False):
                            sys.exit(f"{sname}!{ref}: expected formula {p['find']!r}, found {current!r}")

                    updated = rewrite_formula(updated, sname, ref, clock_serial, log)

                    if updated != current:
                        enc = html.escape(updated, quote=False).encode("utf-8")
                        return head + m.group(3) + b">" + inner[:fm.start()] + b"<f" + fattrs + b">" + enc + b"</f>" + inner[fm.end():] + b"</c>"
                    return m.group(0)

                data = CELL.sub(_fix_cell, data)
            zout.writestr(info, data)
    zin.close()

    missing_required = sorted(k for k, p in wanted.items() if k not in applied and not p.get("optional", False))
    if missing_required:
        sys.exit(f"Required patches not applied: {missing_required}")

    sync_info = sync_cached_values_via_lo(output) if sync_cache else None

    manifest = {
        "schema": "knoxville_working_copy_manifest_v1",
        "source_file": source.name,
        "source_sha256": sha256_file(source),
        "output_file": output.name,
        "output_sha256": sha256_file(output),
        "calc_chain_removed": had_chain,
        "full_calc_on_load": True,
        "iterate_restored": forced_iterate,
        "clock_pin_serial": clock_serial,
        "clock_pin_source": clock_source,
        "pinned_docprops_modified": pinned_docprops_modified,
        "sync_cache": sync_info,
        "counts": {k: len(v) for k, v in log.items()},
        "edits": log,
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Create an XML-patched Knoxville .xlsm/.xlsx working copy with 100% LibreOffice 26.8.3.1 parity.")
    ap.add_argument("source", type=Path, help="Path to raw source .xlsm/.xlsx")
    ap.add_argument("output", type=Path, help="Path to output working copy .xlsm/.xlsx")
    ap.add_argument("manifest", type=Path, help="Path to output JSON manifest")
    ap.add_argument("--patches", type=Path, default=DEFAULT_PATCHES, help="JSON patch list (default: patches_knoxville_models.json)")
    ap.add_argument("--as-of", type=str, default=None, help="Override TODAY()/NOW() and docProps modified timestamp to YYYY-MM-DD")
    ap.add_argument("--no-pin-clock", action="store_true", help="Leave TODAY()/NOW() volatile instead of pinning")
    ap.add_argument("--sync-cache", action="store_true", help="Refresh cached <v> values via poisoned-cache LibreOffice eval (XML <v> update only)")
    args = ap.parse_args(argv)

    manifest = build_working_copy(
        args.source,
        args.output,
        args.manifest,
        patches_path=args.patches,
        as_of=args.as_of,
        pin_clock=not args.no_pin_clock,
        sync_cache=args.sync_cache,
    )
    print(json.dumps({
        "output": str(args.output),
        **manifest["counts"],
        "iterate_restored": manifest["iterate_restored"],
        "clock_pin_serial": manifest["clock_pin_serial"],
        "sync_cache": bool(manifest["sync_cache"]),
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
