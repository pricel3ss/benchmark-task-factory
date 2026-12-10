#!/usr/bin/env python3
"""xl: inspect, edit and recalculate Excel workbooks without Excel.

Edits go straight into the file's XML, so everything you do not touch (formulas, names, charts,
macros, what-if tables) stays exactly as it was. Recalculation runs in headless LibreOffice on a
temporary copy; `recalc --write` then stores the fresh results back into the file. LibreOffice
never saves the workbook.

  xl sheets  FILE
  xl get     FILE 'Sheet!A1:C10' ['Other Sheet!B2' ...] [--json]
  xl find    FILE TEXT [--sheet NAME] [--max N]
  xl set     FILE 'Sheet!A1=123' 'Sheet!B2==SUM(A1:A9)' 'Sheet!C3=some text' [--json edits.json] [--out NEW]
  xl recalc  FILE [--write] [--json values.json] [--iterate]

`get` and `find` show the values stored in the file. After `set`, run `recalc --write` to refresh
them. In `set`, text after the first '=' is the new content: a second '=' starts a formula, a
number is stored as a number, anything else as text, and nothing at all clears the cell.
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

CELL = re.compile(rb'<c r="([A-Z]+)(\d+)"([^>]*?)(?:/>|>(.*?)</c>)', re.S)
ROW = re.compile(rb"<row\b([^>]*?)(?:/>|>(.*?)</row>)", re.S)
SHEETDATA = re.compile(rb"<sheetData>(.*?)</sheetData>|<sheetData/>", re.S)
FTAG = re.compile(rb"<f([^>]*?)(?:/>|>(.*?)</f>)", re.S)
VTAG = re.compile(rb"<v[^>]*>(.*?)</v>", re.S)
TTAG = re.compile(rb"<t(?:\s[^>/]*)?>(.*?)</t>", re.S)
LO_ERR = {532: "#DIV/0!", 519: "#VALUE!", 524: "#REF!", 525: "#NAME?", 503: "#NUM!", 32767: "#N/A", 521: "#NULL!",
          502: "#VALUE!", 504: "#VALUE!", 522: "Err:522 circular reference", 523: "Err:523 iteration did not converge"}
JOB_SCRIPT = Path(__file__).resolve().with_name("xl_lo_job.py")


class XlError(Exception):
    pass


def col2n(s):
    n = 0
    for ch in s:
        n = n * 26 + ord(ch) - 64
    return n - 1


def n2col(n):
    s, n = "", n + 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def a1(c, r):
    return f"{n2col(c)}{r + 1}"


def split_ref(ref):
    """'Sheet!A1' or "'My Sheet'!A1:B3" -> (sheet, c0, r0, c1, r1), zero-based."""
    m = re.fullmatch(r"\s*(?:'((?:[^']|'')+)'|([^!]+))!\$?([A-Za-z]{1,3})\$?(\d+)(?::\$?([A-Za-z]{1,3})\$?(\d+))?\s*", ref)
    if not m:
        raise XlError(f"cannot read cell reference {ref!r}; expected Sheet!A1 or 'Sheet name'!A1:B3")
    sheet = (m.group(1) or m.group(2)).replace("''", "'")
    c0, r0 = col2n(m.group(3).upper()), int(m.group(4)) - 1
    c1, r1 = (col2n(m.group(5).upper()), int(m.group(6)) - 1) if m.group(5) else (c0, r0)
    return sheet, min(c0, c1), min(r0, r1), max(c0, c1), max(r0, r1)


def attr(name, blob):
    m = re.search(rb"\b" + name + rb'="([^"]*)"', blob)
    return m.group(1) if m else None


class Book:
    def __init__(self, path):
        self.path = Path(path)
        z = zipfile.ZipFile(self.path)
        self.infos = z.infolist()
        self.parts = {i.filename: z.read(i.filename) for i in self.infos}
        z.close()
        wbxml = self.parts["xl/workbook.xml"].decode("utf-8", "ignore")
        rels = self.parts["xl/_rels/workbook.xml.rels"].decode("utf-8", "ignore")
        rid = {}
        for m in re.finditer(r"<Relationship\b[^>]*>", rels):
            i, tg = re.search(r'\bId="([^"]+)"', m.group(0)), re.search(r'\bTarget="([^"]+)"', m.group(0))
            if i and tg:
                rid[i.group(1)] = tg.group(1)
        self.sheets = {}
        for m in re.finditer(r"<sheet\b[^>]*>", wbxml):
            nm, r = re.search(r'\bname="([^"]*)"', m.group(0)), re.search(r'\br:id="([^"]+)"', m.group(0))
            if nm and r and r.group(1) in rid:
                tg = rid[r.group(1)]
                self.sheets[html.unescape(nm.group(1))] = tg.lstrip("/") if tg.startswith("/") else "xl/" + tg
        self._shared = None
        self._cells = {}

    def part(self, sheet):
        if sheet not in self.sheets:
            raise XlError(f"no sheet named {sheet!r}; sheets are: {', '.join(self.sheets)}")
        return self.sheets[sheet]

    def shared(self):
        if self._shared is None:
            self._shared = []
            raw = self.parts.get("xl/sharedStrings.xml", b"")
            for si in re.findall(rb"<si>(.*?)</si>|<si/>", raw, re.S):
                si = re.sub(rb"<rPh\b.*?</rPh>", b"", si, flags=re.S)
                self._shared.append(html.unescape(b"".join(TTAG.findall(si)).decode("utf-8", "ignore")))
        return self._shared

    def cells(self, sheet):
        """{(c, r): {"v": value, "t": n|s|b|e|none, "f": formula text or None, "kind": ..., "anchor": (c, r) or None}}"""
        if sheet in self._cells:
            return self._cells[sheet]
        raw = self.parts[self.part(sheet)]
        out, masters, regions = {}, {}, []
        for m in CELL.finditer(raw):
            c, r = col2n(m.group(1).decode()), int(m.group(2)) - 1
            inner = m.group(4)
            if inner is None:
                continue
            t = (attr(rb"t", m.group(3)) or b"n").decode()
            v = VTAG.search(inner)
            v = v.group(1) if v else None
            if t == "s" and v is not None:
                val, vt = self.shared()[int(v)], "s"
            elif t in ("str", "inlineStr"):
                if v is None:
                    v = b"".join(TTAG.findall(inner)) if t == "inlineStr" else b""
                val, vt = html.unescape(v.decode("utf-8", "ignore")), "s"
            elif t == "b":
                val, vt = (v or b"").strip() == b"1", "b"
            elif t == "e":
                val, vt = (v or b"").decode(), "e"
            elif v in (None, b""):
                val, vt = None, "none"
            else:
                try:
                    val, vt = float(v), "n"
                except ValueError:
                    val, vt = v.decode("utf-8", "ignore"), "s"
            rec = {"v": val, "t": vt, "f": None, "kind": None, "anchor": None}
            f = FTAG.search(inner)
            if f:
                kind = (attr(rb"t", f.group(1)) or b"normal").decode()
                text = html.unescape(f.group(2).decode("utf-8", "ignore")) if f.group(2) else ""
                rec["f"], rec["kind"] = text, kind
                si, ref = attr(rb"si", f.group(1)), attr(rb"ref", f.group(1))
                if kind == "shared":
                    rec["si"] = si
                    if text:
                        masters[si] = (text, (c, r))
                        rec["anchor"] = (c, r)
                if kind in ("array", "dataTable") and ref:
                    _, c0, r0, c1, r1 = split_ref("x!" + ref.decode())
                    regions.append((kind, c0, r0, c1, r1, text, (c, r)))
            if vt != "none" or f:
                out[(c, r)] = rec
        for rec in out.values():
            if rec["kind"] == "shared" and not rec["f"] and rec.get("si") in masters:
                rec["f"], rec["anchor"] = masters[rec["si"]]
        for kind, c0, r0, c1, r1, text, origin in regions:
            for rr in range(r0, r1 + 1):
                for cc in range(c0, c1 + 1):
                    rec = out.get((cc, rr))
                    if rec is not None and rec["f"] is None:
                        rec["f"] = text if kind == "array" else "(what-if data table)"
                        rec["kind"], rec["anchor"] = kind + " member", origin
        self._cells[sheet] = out
        return out

    def box(self, sheet):
        cs = self.cells(sheet)
        if not cs:
            return None
        return [min(c for c, _ in cs), min(r for _, r in cs), max(c for c, _ in cs), max(r for _, r in cs)]

    def mark_dirty(self):
        """Drop the calculation chain and ask Excel to recalculate fully on open."""
        if "xl/calcChain.xml" in self.parts:
            del self.parts["xl/calcChain.xml"]
            self.infos = [i for i in self.infos if i.filename != "xl/calcChain.xml"]
            self.parts["[Content_Types].xml"] = re.sub(
                rb'<Override\b[^>]*PartName="/xl/calcChain\.xml"[^>]*/>', b"", self.parts["[Content_Types].xml"])
            self.parts["xl/_rels/workbook.xml.rels"] = re.sub(
                rb'<Relationship\b[^>]*Target="calcChain\.xml"[^>]*/>', b"", self.parts["xl/_rels/workbook.xml.rels"])

        def calc(m):
            tag = re.sub(rb'\s+fullCalcOnLoad="[^"]*"', b"", m.group(0))
            return tag[:-2].rstrip() + b' fullCalcOnLoad="1"/>'
        self.parts["xl/workbook.xml"] = re.sub(rb"<calcPr\b[^>]*/>", calc, self.parts["xl/workbook.xml"])

    def save(self, path=None):
        path = Path(path or self.path)
        tmp = path.with_name(path.name + ".xltmp")
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            for info in self.infos:
                z.writestr(info, self.parts[info.filename])
        os.replace(tmp, path)

    # ---------------------------------------------------------------- editing
    def set_cells(self, sheet, edits):
        """edits: {(c, r): ("n", number) | ("s", text) | ("f", formula) | ("clear", None)}"""
        name = self.part(sheet)
        raw = self.parts[name]
        current = self.cells(sheet)
        for pos in edits:
            rec = current.get(pos)
            if rec is None:
                continue
            where = f"{sheet}!{a1(*pos)}"
            if rec["kind"] in ("array", "array member", "dataTable", "dataTable member"):
                raise XlError(f"{where} is part of an array formula or what-if table; xl set cannot edit it")
            if rec["kind"] == "shared" and rec["anchor"] == pos:
                users = sum(1 for p, o in current.items() if o.get("si") == rec.get("si") and p != pos)
                if users:
                    raise XlError(f"{where} anchors a formula shared by {users} other cells; xl set cannot replace it")
        m = SHEETDATA.search(raw)
        if not m:
            raise XlError(f"{sheet}: no cell data found")
        rows = {}
        for rm in ROW.finditer(m.group(1) or b""):
            rows[int(attr(rb"r", rm.group(1)))] = [rm.group(1), rm.group(2) or b""]
        for (c, r), (kind, val) in sorted(edits.items(), key=lambda kv: (kv[0][1], kv[0][0])):
            row = rows.setdefault(r + 1, [b' r="%d"' % (r + 1), b""])
            row[0] = re.sub(rb'\s+spans="[^"]*"', b"", row[0])
            ref = a1(c, r).encode()
            pieces, done, style = [], False, b""
            for cm in CELL.finditer(row[1]):
                cc = col2n(cm.group(1).decode())
                if cc == c:
                    s = attr(rb"s", cm.group(3))
                    style = b' s="' + s + b'"' if s else b""
                    pieces.append(self._cell_xml(ref, style, kind, val))
                    done = True
                elif cc > c and not done:
                    pieces.append(self._cell_xml(ref, b"", kind, val))
                    pieces.append(cm.group(0))
                    done = True
                else:
                    pieces.append(cm.group(0))
            if not done:
                pieces.append(self._cell_xml(ref, b"", kind, val))
            row[1] = b"".join(pieces)
        body = b"".join(
            (b"<row" + a + b">" + inner + b"</row>") if inner else (b"<row" + a + b"/>")
            for _, (a, inner) in sorted(rows.items()))
        self.parts[name] = raw[:m.start()] + b"<sheetData>" + body + b"</sheetData>" + raw[m.end():]
        self._cells.pop(sheet, None)
        self.mark_dirty()

    @staticmethod
    def _cell_xml(ref, style, kind, val):
        head = b'<c r="' + ref + b'"' + style
        if kind == "clear":
            return head + b"/>"
        if kind == "n":
            x = float(val)
            text = str(int(x)) if x == int(x) and abs(x) < 1e15 else repr(x)
            return head + b"><v>" + text.encode() + b"</v></c>"
        if kind == "f":
            return head + b"><f>" + html.escape(val.lstrip("="), quote=False).encode() + b"</f></c>"
        return head + b' t="inlineStr"><is><t xml:space="preserve">' + html.escape(str(val), quote=False).encode() + b"</t></is></c>"

    # ---------------------------------------------------------- recalculation
    def store_results(self, results):
        """Write recalculated results into the stored values of formula cells. results: {sheet: {(c, r): value}}"""
        n = 0
        for sheet, vals in results.items():
            name = self.part(sheet)
            keys = set(vals)

            def fix(m, vals=vals, keys=keys):
                nonlocal n
                pos = (col2n(m.group(1).decode()), int(m.group(2)) - 1)
                if pos not in keys:
                    return m.group(0)
                inner = m.group(4) or b""
                f = FTAG.search(inner)
                ftag = f.group(0) if f else b""
                attrs = re.sub(rb'\s+t="[^"]*"', b"", m.group(3))
                head = b'<c r="' + m.group(1) + m.group(2) + b'"' + attrs
                v = vals[pos]
                n += 1
                if isinstance(v, dict):
                    return head + b' t="e">' + ftag + b"<v>" + html.escape(v["error"], quote=False).encode() + b"</v></c>"
                if isinstance(v, bool):
                    return head + b' t="b">' + ftag + (b"<v>1</v></c>" if v else b"<v>0</v></c>")
                if isinstance(v, (int, float)):
                    return head + b">" + ftag + b"<v>" + repr(float(v)).encode() + b"</v></c>"
                return head + b' t="str">' + ftag + b"<v>" + html.escape(str(v), quote=False).encode() + b"</v></c>"

            self.parts[name] = CELL.sub(fix, self.parts[name])
            self._cells.pop(sheet, None)
        return n


def soffice_path():
    for p in (os.environ.get("XL_SOFFICE"), "/usr/bin/soffice", "/usr/lib/libreoffice/program/soffice",
              "/opt/libreoffice/program/soffice", "/Applications/LibreOffice.app/Contents/MacOS/soffice", shutil.which("soffice")):
        if p and Path(p).exists():
            return p
    raise XlError("LibreOffice (soffice) not found; set XL_SOFFICE to its path")


def recalculate(path, iterate=False, timeout=300):
    """Recalculate a copy of the workbook in LibreOffice.

    Returns (results, info). results: {sheet: {(c, r): number | text | {"error": "#DIV/0!"}}} for every
    cell that holds a formula (including array and what-if table members).
    """
    book = Book(path)
    work = Path(tempfile.mkdtemp(prefix="xl_"))
    try:
        prof = work / "profile"
        (prof / "user/Scripts/python").mkdir(parents=True)
        shutil.copy(JOB_SCRIPT, prof / "user/Scripts/python/xl_lo_job.py")
        copy = work / ("book" + Path(path).suffix)
        shutil.copy(path, copy)
        boxes = {s: book.box(s) for s in book.sheets if book.box(s)}
        job = {"workbook": str(copy), "out": str(work / "out.json"), "boxes": boxes, "iterate": iterate}
        (work / "job.json").write_text(json.dumps(job))
        cmd = [soffice_path(), "--headless", "--invisible", "--norestore", "--nologo", "--nodefault", "--nolockcheck",
               f"-env:UserInstallation=file://{prof}", "vnd.sun.star.script:xl_lo_job.py$main?language=Python&location=user"]
        env = dict(os.environ, XL_JOB=str(work / "job.json"))
        if sys.platform != "darwin":
            env["HOME"] = str(work)  # containers often run with an unwritable or missing home
        p = subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        t0, fin = time.time(), Path(job["out"] + ".finished")
        while p.poll() is None:
            if time.time() - t0 > timeout:
                p.kill()
                raise XlError(f"LibreOffice did not finish within {timeout}s")
            if fin.exists() and time.time() - fin.stat().st_mtime > 2:
                p.kill()
                break
            time.sleep(0.2)
        if not Path(job["out"]).exists():
            raise XlError("LibreOffice produced no result (it may have failed to start)")
        out = json.loads(Path(job["out"]).read_text())
        if out.get("stage") != "done":
            raise XlError("recalculation failed: " + str(out.get("exception") or out.get("stage"))[-600:])
        results = {}
        for sheet, (c0, r0, rows) in out["data"].items():
            errs = {(c, r): code for c, r, code in out["errors"].get(sheet, [])}
            res = {}
            for pos, rec in book.cells(sheet).items():
                if rec["f"] is None:
                    continue
                if pos in errs:
                    res[pos] = {"error": LO_ERR.get(errs[pos], f"Err:{errs[pos]}")}
                    continue
                v = rows[pos[1] - r0][pos[0] - c0]
                res[pos] = (bool(v) if rec["t"] == "b" and v in (0, 1, 0.0, 1.0) else v)
            results[sheet] = res
        info = {"seconds": round(time.time() - t0, 1), "iteration": out.get("iteration"), "passes_moved": out.get("passes_moved")}
        return results, info
    finally:
        shutil.rmtree(work, ignore_errors=True)


def same(a, b):
    if isinstance(a, dict) or isinstance(b, dict):
        return isinstance(a, dict) and isinstance(b, dict)
    if isinstance(a, bool) or isinstance(b, bool):
        return bool(a) == bool(b)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))
    return (a if a is not None else "") == (b if b is not None else "")


def stored(rec):
    return {"error": rec["v"]} if rec["t"] == "e" else rec["v"]


def parse_edit(text):
    if "=" not in text:
        raise XlError(f"cannot read edit {text!r}; expected Sheet!A1=value")
    ref, val = text.split("=", 1)
    sheet, c0, r0, c1, r1 = split_ref(ref)
    if (c0, r0) != (c1, r1):
        raise XlError(f"{ref}: set one cell at a time")
    if val == "":
        return sheet, (c0, r0), ("clear", None)
    if val.startswith("="):
        return sheet, (c0, r0), ("f", val[1:])
    try:
        return sheet, (c0, r0), ("n", float(val.replace(",", "")))
    except ValueError:
        return sheet, (c0, r0), ("s", val)


def show(v):
    if isinstance(v, dict):
        return v["error"]
    if v is None:
        return ""
    if isinstance(v, float):
        return repr(round(v, 10))
    return str(v)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="xl", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("sheets"); p.add_argument("file")
    p = sub.add_parser("get"); p.add_argument("file"); p.add_argument("refs", nargs="+"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("find"); p.add_argument("file"); p.add_argument("text"); p.add_argument("--sheet"); p.add_argument("--max", type=int, default=50)
    p = sub.add_parser("set"); p.add_argument("file"); p.add_argument("edits", nargs="*"); p.add_argument("--json"); p.add_argument("--out")
    p = sub.add_parser("recalc"); p.add_argument("file"); p.add_argument("--write", action="store_true"); p.add_argument("--json")
    p.add_argument("--iterate", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "sheets":
            book = Book(args.file)
            for s in book.sheets:
                cs, box = book.cells(s), book.box(s)
                rng = f"{a1(box[0], box[1])}:{a1(box[2], box[3])}" if box else "(empty)"
                print(f"{s!r}: used {rng}, formulas {sum(1 for c in cs.values() if c['f'] is not None)}, "
                      f"typed-in values {sum(1 for c in cs.values() if c['f'] is None)}")
        elif args.cmd == "get":
            book, out, count = Book(args.file), [], 0
            for ref in args.refs:
                sheet, c0, r0, c1, r1 = split_ref(ref)
                cs = book.cells(sheet)
                for r in range(r0, r1 + 1):
                    for c in range(c0, c1 + 1):
                        rec = cs.get((c, r))
                        if rec is None:
                            continue
                        count += 1
                        if count > 5000:
                            raise XlError("more than 5000 cells requested; narrow the range")
                        out.append({"cell": f"{sheet}!{a1(c, r)}", "value": stored(rec), "formula": rec["f"], "kind": rec["kind"]})
            if args.json:
                print(json.dumps(out, indent=1))
            else:
                for o in out:
                    f = f"   {{={o['formula']}}}" if o["formula"] is not None else ""
                    print(f"{o['cell']}\t{show(o['value'])}{f}")
        elif args.cmd == "find":
            book, n, needle = Book(args.file), 0, args.text.lower()
            for s in ([args.sheet] if args.sheet else book.sheets):
                for (c, r), rec in sorted(book.cells(s).items(), key=lambda kv: (kv[0][1], kv[0][0])):
                    if needle in show(stored(rec)).lower() or (rec["f"] and needle in rec["f"].lower()):
                        f = f"   {{={rec['f']}}}" if rec["f"] is not None else ""
                        print(f"{s}!{a1(c, r)}\t{show(stored(rec))}{f}")
                        n += 1
                        if n >= args.max:
                            print(f"(stopped at {n} matches; use --max)")
                            return 0
        elif args.cmd == "set":
            book, per_sheet = Book(args.file), {}
            items = [parse_edit(e) for e in args.edits]
            if args.json:
                for e in json.loads(Path(args.json).read_text()):
                    sheet, c0, r0, _, _ = split_ref(e["cell"])
                    if e.get("clear"):
                        spec = ("clear", None)
                    elif "formula" in e:
                        spec = ("f", e["formula"])
                    elif isinstance(e.get("value"), (int, float)) and not isinstance(e.get("value"), bool):
                        spec = ("n", e["value"])
                    else:
                        spec = ("s", e.get("value", ""))
                    items.append((sheet, (c0, r0), spec))
            if not items:
                raise XlError("nothing to set")
            for sheet, pos, spec in items:
                per_sheet.setdefault(sheet, {})[pos] = spec
            for sheet, edits in per_sheet.items():
                book.set_cells(sheet, edits)
            book.save(args.out or args.file)
            print(f"set {len(items)} cells in {args.out or args.file}; stored results are stale until `xl recalc --write`")
        elif args.cmd == "recalc":
            results, info = recalculate(args.file, iterate=args.iterate)
            book = Book(args.file)
            total = changed = errors = 0
            for sheet, vals in results.items():
                cs = book.cells(sheet)
                for pos, v in vals.items():
                    total += 1
                    errors += isinstance(v, dict)
                    changed += not same(stored(cs[pos]), v)
            print(f"recalculated {total} formula cells in {info['seconds']}s; {changed} differ from the stored results; "
                  f"{errors} are errors; iteration {'on' if info['iteration'] else 'off'}")
            if args.json:
                Path(args.json).write_text(json.dumps(
                    {s: {a1(*pos): v for pos, v in vals.items()} for s, vals in results.items()}, separators=(",", ":")))
            if args.write:
                n = book.store_results(results)
                book.save()
                print(f"stored {n} results in {args.file}")
    except XlError as e:
        print(f"xl: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
