#!/usr/bin/env python3
"""stage_guard.py — Zero-tolerance PII / Bloat / Temporal-Causality (<= T0) Firewall for Knoxville tasks.

Validates any Harbor task directory (or its `environment/` directory directly) for:
  1. 0 blocked PII / Tax / HR / CIP / W-9 / EIN / Driver's License / SSN-application files (by path regex & exact archive match).
  2. 0 hidden PII content patterns (SSN+label, IRS Form W-9, IRS Form 1065) inside staged text, XML, Office, MSG, or PDF streams (and nested .zips).
  3. 0 raw photo/video/junk bloat files (.jpg, .jpeg, .tif, .tiff, .psd, .mp4, .bmp, Thumbs.db, .DS_Store, desktop.ini, .lnk).
  4. 0 explicitly withheld answer models/files (--withheld).
  5. 0 post-T0 time-travel leaks across BOTH filenames (smart date parser aware of permit expiration labels) AND internal PDF / Excel / Word / PowerPoint / nested-zip metadata timestamps.
  6. Total `environment/` payload size <= 250 MB (configurable via --max-mb).

Pure Python 3 stdlib (zero third-party dependencies). Use as both a CLI gate and an importable module.

CLI Usage:
  python3 benchmarks/knoxville-cumberland-v1/_build/stage_guard.py <task_or_env_dir> --t0 2018-08-05 [--withheld "Closing Statement*"] [--json]
"""
from __future__ import annotations

import argparse
import calendar
import datetime
import fnmatch
import io
import json
import os
import re
import sys
import zipfile
import zlib
from pathlib import Path
from typing import Any, Iterable

HERE = Path(__file__).resolve().parent
DEFAULT_BLOCKLIST = HERE / "knoxville_pii_blocklist.json"

MONTH_MAP = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

# Strip permit expiration clauses so e.g. "(exp. 2026.10.28)" or "State Exp 1-28-2027" is not misread as doc creation date
EXP_CLAUSE_RE = re.compile(
    r"(?i)\bexp(?:ires|iration|\.)?\s*[-_.:]?\s*(?:20\d{2}[-./]\d{1,2}[-./]\d{1,2}|\d{1,2}[-./]\d{1,2}[-./](?:20)?\d{2})"
)
YEAR_SPAN_RE = re.compile(r"(?<!\d)(20(?:1[0-9]|2[0-9]))\s*-\s*(20(?:1[0-9]|2[0-9]))(?!\d)")

# Filename date patterns
RE_PAREN_YMD = re.compile(r"(?<!\d)(20(?:1[0-9]|2[0-9]))\s+(0[1-9]|1[0-2])(?:\s+(0[1-9]|[12]\d|3[01]))?(?!\d)")
RE_ISO_YMD = re.compile(r"(?<!\d)(20(?:1[0-9]|2[0-9]))[-.](0?[1-9]|1[0-2])[-.](0?[1-9]|[12]\d|3[01])(?!\d)")
RE_MDY4 = re.compile(r"(?<![0-9.])(0?[1-9]|1[0-2])([-.])(0?[1-9]|[12]\d|3[01])\2(20(?:1[0-9]|2[0-9]))(?![0-9.])")
RE_MDY2 = re.compile(r"(?<![0-9A-Za-z.])(0?[1-9]|1[0-2])([-.])(0?[1-9]|[12]\d|3[01])\2(1[4-9]|2[0-6])(?![0-9.])")
RE_COMPACT_YMD = re.compile(r"(?<!\d)(20(?:1[3-9]|2[0-6]))(0[1-9]|1[0-2])(00|0[1-9]|[12]\d|3[01])(?!\d)")
RE_COMPACT_MDY = re.compile(r"(?<!\d)(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])(20(?:1[3-9]|2[0-6]))(?!\d)")
RE_CLOSING_YYMMDD = re.compile(r"(?i)(?:closing\s+statement|payoff|executed)\s+(2[0-6])(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])(?!\d)")
RE_Y_MON_D = re.compile(
    r"(?i)(?<!\d)(20(?:1[0-9]|2[0-9]))[-\s]+(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)[-\s]+(0?[1-9]|[12]\d|3[01])(?!\d)"
)
RE_MON_D_Y = re.compile(
    r"(?i)\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|"
    r"sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?\s+(0?[1-9]|[12]\d|3[01])(?:st|nd|rd|th)?,?\s+(20(?:1[0-9]|2[0-9]))(?!\d)"
)
RE_MON_Y = re.compile(
    r"(?i)\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|"
    r"sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+(20(?:1[0-9]|2[0-9]))(?!\d)"
)

OOXML_EXTS = {".xlsx", ".xlsm", ".xltx", ".xltm", ".docx", ".docm", ".pptx", ".pptm"}
PDF_STREAM_RE = re.compile(rb"stream\r?\n(.*?)\r?\nendstream", re.S)
PDF_PARENS_RE = re.compile(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)")
PDF_DATE_RE = re.compile(rb"/(?:CreationDate|ModDate)\s*\(\s*D:(\d{4})(\d{2})?(\d{2})?")
XMP_DATE_RE = re.compile(rb"<(?:xmp:CreateDate|xmp:ModifyDate|pdf:CreationDate|dcterms:created|dcterms:modified)[^>]*>\s*(\d{4})-(\d{2})-(\d{2})")


class StageGuardError(RuntimeError):
    """Raised when stage_guard detects one or more policy violations in environment/."""

    def __init__(self, report: dict[str, Any]):
        self.report = report
        lines = [f"stage_guard FAILED on {report['environment_dir']} ({len(report['violations'])} violations):"]
        for v in report["violations"][:25]:
            lines.append(f"  [{v['code']}] {v['path']}: {v['detail']}")
        if len(report["violations"]) > 25:
            lines.append(f"  ... (+{len(report['violations']) - 25} more violations)")
        super().__init__("\n".join(lines))


def parse_iso_date(val: str | datetime.date | None) -> datetime.date | None:
    if val is None:
        return None
    if isinstance(val, datetime.datetime):
        return val.date()
    if isinstance(val, datetime.date):
        return val
    s = str(val).strip()
    m = re.match(r"^(\d{4})-(\d{2})(?:-(\d{2}))?$", s)
    if not m:
        raise ValueError(f"Invalid ISO date {val!r}; expected YYYY-MM-DD or YYYY-MM")
    y, mo = int(m.group(1)), int(m.group(2))
    d = int(m.group(3)) if m.group(3) else calendar.monthrange(y, mo)[1]
    return datetime.date(y, mo, d)


def _safe_date(y: int, m: int, d: int) -> datetime.date | None:
    try:
        if 2000 <= y <= 2035:
            return datetime.date(y, m, d)
    except ValueError:
        return None
    return None


def extract_filename_dates(rel_path: str) -> list[tuple[datetime.date, str]]:
    """Extract plausible document dates from a relative path, ignoring permit expiration labels."""
    cleaned = EXP_CLAUSE_RE.sub(" ", rel_path)
    out: list[tuple[datetime.date, str]] = []

    # Replace multi-year permit ranges (e.g. 2018-2019) with start year Jan 1 so end year isn't misread
    for m in YEAR_SPAN_RE.finditer(cleaned):
        y1, y2 = int(m.group(1)), int(m.group(2))
        if y2 == y1 + 1:
            dt = _safe_date(y1, 1, 1)
            if dt:
                out.append((dt, m.group(0)))
    cleaned_no_span = YEAR_SPAN_RE.sub(" ", cleaned)

    for m in RE_PAREN_YMD.finditer(cleaned_no_span):
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3) or 1)
        dt = _safe_date(y, mo, d)
        if dt:
            out.append((dt, m.group(0)))

    for m in RE_ISO_YMD.finditer(cleaned_no_span):
        dt = _safe_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if dt:
            out.append((dt, m.group(0)))

    for m in RE_MDY4.finditer(cleaned_no_span):
        dt = _safe_date(int(m.group(4)), int(m.group(1)), int(m.group(3)))
        if dt:
            out.append((dt, m.group(0)))

    for m in RE_MDY2.finditer(cleaned_no_span):
        dt = _safe_date(2000 + int(m.group(4)), int(m.group(1)), int(m.group(3)))
        if dt:
            out.append((dt, m.group(0)))

    for m in RE_COMPACT_YMD.finditer(cleaned_no_span):
        y, mo, d_raw = int(m.group(1)), int(m.group(2)), int(m.group(3))
        d = calendar.monthrange(y, mo)[1] if d_raw == 0 else d_raw
        dt = _safe_date(y, mo, d)
        if dt:
            out.append((dt, m.group(0)))

    for m in RE_COMPACT_MDY.finditer(cleaned_no_span):
        dt = _safe_date(int(m.group(3)), int(m.group(1)), int(m.group(2)))
        if dt:
            out.append((dt, m.group(0)))

    for m in RE_CLOSING_YYMMDD.finditer(cleaned_no_span):
        dt = _safe_date(2000 + int(m.group(1)), int(m.group(2)), int(m.group(3)))
        if dt:
            out.append((dt, m.group(0)))

    for m in RE_Y_MON_D.finditer(cleaned_no_span):
        mo = MONTH_MAP[m.group(2).lower()[:3]]
        dt = _safe_date(int(m.group(1)), mo, int(m.group(3)))
        if dt:
            out.append((dt, m.group(0)))

    for m in RE_MON_D_Y.finditer(cleaned_no_span):
        mo = MONTH_MAP[m.group(1).lower()[:3]]
        dt = _safe_date(int(m.group(3)), mo, int(m.group(2)))
        if dt:
            out.append((dt, m.group(0)))

    for m in RE_MON_Y.finditer(cleaned_no_span):
        mo = MONTH_MAP[m.group(1).lower()[:3]]
        y = int(m.group(2))
        is_period_end = bool(re.search(r"(?i)\b(t12|str|p&l|financial|statement|report|inspection)\b", cleaned_no_span))
        d = calendar.monthrange(y, mo)[1] if is_period_end else 1
        dt = _safe_date(y, mo, d)
        if dt:
            out.append((dt, m.group(0)))

    return out


def extract_metadata_dates_from_bytes(raw: bytes, ext: str) -> list[tuple[datetime.date, str]]:
    """Extract internal creation/modification dates from OOXML (.xlsx/.xlsm/.docx/.pptx) and PDF bytes."""
    found: list[tuple[datetime.date, str]] = []
    if ext in OOXML_EXTS:
        try:
            with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
                if "docProps/core.xml" in zf.namelist():
                    core = zf.read("docProps/core.xml").decode("utf-8", "ignore")
                    for tag in ("dcterms:created", "dcterms:modified"):
                        m = re.search(rf"<{tag}[^>]*>\s*(\d{{4}})-(\d{{2}})-(\d{{2}})", core)
                        if m:
                            dt = _safe_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                            if dt:
                                found.append((dt, f"docProps/core.xml:{tag}"))
        except Exception:
            pass
    elif ext == ".pdf":
        blobs = [raw[:262144], raw[-262144:] if len(raw) > 262144 else b""]
        for idx, sm in enumerate(PDF_STREAM_RE.finditer(raw)):
            if idx > 40:
                break
            chunk = sm.group(1)
            if len(chunk) > 250_000:
                continue
            for wb in (15, -15):
                try:
                    dec = zlib.decompress(chunk, wb)
                    if b"CreateDate" in dec or b"ModifyDate" in dec or b"/CreationDate" in dec or b"/ModDate" in dec:
                        blobs.append(dec)
                    break
                except Exception:
                    pass
        blob = b"\n".join(blobs)
        for m in PDF_DATE_RE.finditer(blob):
            y = int(m.group(1))
            mo = int(m.group(2) or b"01")
            d = int(m.group(3) or b"01")
            dt = _safe_date(y, mo, d)
            if dt:
                found.append((dt, "pdf:InfoDate"))
        for m in XMP_DATE_RE.finditer(blob):
            dt = _safe_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            if dt:
                found.append((dt, "pdf:XMPDate"))
    return found


def extract_scannable_text(raw: bytes, ext: str) -> str:
    """Extract readable text from staged file bytes for PII content regex scanning."""
    if ext in OOXML_EXTS:
        parts = []
        try:
            with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
                for n in zf.namelist():
                    if n.endswith(".xml") and ("document" in n or "sharedStrings" in n or "sheet" in n or "slide" in n):
                        parts.append(re.sub(rb"<[^>]+>", b" ", zf.read(n)).decode("utf-8", "ignore"))
        except Exception:
            pass
        return "\n".join(parts)
    if ext == ".pdf":
        pieces = []
        for idx, sm in enumerate(PDF_STREAM_RE.finditer(raw)):
            if idx > 250:
                break
            chunk = sm.group(1)
            if len(chunk) > 2_000_000:
                continue
            dec = None
            for wb in (15, -15):
                try:
                    dec = zlib.decompress(chunk, wb)
                    break
                except Exception:
                    pass
            if not dec or (b"BT" not in dec and b"Tj" not in dec and b"TJ" not in dec):
                continue
            for pm in PDF_PARENS_RE.finditer(dec):
                s = pm.group(1).replace(b"\\(", b"(").replace(b"\\)", b")").replace(b"\\\\", b"\\")
                if s.startswith(b"\xfe\xff") or (len(s) >= 4 and s[0] == 0):
                    pieces.append(s.decode("utf-16be", "ignore"))
                else:
                    pieces.append(s.decode("latin1", "ignore"))
        for vm in re.finditer(rb"/V\s*\(([^()]{1,200})\)", raw):
            pieces.append(vm.group(1).decode("latin1", "ignore"))
        return " ".join(pieces)
    if ext in {".txt", ".csv", ".json", ".md", ".html", ".htm", ".xml", ".py", ".sh"}:
        return raw[:4_000_000].decode("utf-8", "ignore")
    if ext in {".doc", ".xls", ".msg"}:
        a = " ".join(m.decode("ascii", "ignore") for m in re.findall(rb"[ -~]{5,}", raw[:4_000_000]))
        u = " ".join(re.findall(r"[ -~]{5,}", raw[:4_000_000].decode("utf-16le", "ignore")))
        return a + "\n" + u
    return ""


def detect_t0_from_task_toml(task_dir: Path) -> datetime.date | None:
    toml_path = task_dir / "task.toml"
    if not toml_path.exists():
        return None
    txt = toml_path.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r'(?m)^\s*(?:t0|as_of_date|cutoff_date)\s*=\s*"(\d{4}-\d{2}(?:-\d{2})?)"', txt)
    return parse_iso_date(m.group(1)) if m else None


def validate_environment(
    target_dir: Path | str,
    t0: str | datetime.date | None = None,
    *,
    blocklist_path: Path | str | None = None,
    max_mb: float | None = None,
    withheld_paths: Iterable[str] | None = None,
    allow_tool_prefixes: tuple[str, ...] = ("tools/", "Dockerfile"),
    metadata_grace_days: int = 0,
    allow_post_t0_metadata_paths: Iterable[str] | None = None,
    check_content: bool = True,
    check_nested_zips: bool = True,
) -> dict[str, Any]:
    """Validate a task directory (or its `environment/` directory) and return a structured audit dict."""
    target = Path(target_dir).resolve()
    if (target / "environment").is_dir() and (target / "task.toml").exists():
        task_dir = target
        env_dir = target / "environment"
    elif (target / "environment").is_dir() and target.name != "environment":
        task_dir = target
        env_dir = target / "environment"
    else:
        task_dir = target.parent
        env_dir = target

    if not env_dir.is_dir():
        raise FileNotFoundError(f"Environment directory not found: {env_dir}")

    t0_date = parse_iso_date(t0) if t0 is not None else detect_t0_from_task_toml(task_dir)
    bl_path = Path(blocklist_path) if blocklist_path else DEFAULT_BLOCKLIST
    blocklist = json.loads(bl_path.read_text(encoding="utf-8"))
    cap_mb = float(max_mb if max_mb is not None else blocklist.get("max_environment_mb", 250))

    path_rules = [(r["id"], re.compile(r["pattern"])) for r in blocklist.get("blocked_path_rules", [])]
    exact_blocked_basenames = {
        Path(item["path"]).name.lower(): item["path"]
        for item in blocklist.get("exact_blocked_archive_paths", [])
        if Path(item["path"]).name.lower() not in {"w-9.pdf", "org chart.docx", "fp - knoxville, tn - gss_assoc sat.msg.pdf"}
    }
    exact_blocked_suffixes = [item["path"].lower() for item in blocklist.get("exact_blocked_archive_paths", [])]
    content_rules = [(r["id"], re.compile(r["pattern"])) for r in blocklist.get("blocked_content_rules", [])]
    media_exts = {e.lower() for e in blocklist.get("blocked_media_extensions", [])}
    junk_exts = {e.lower() for e in blocklist.get("blocked_junk_extensions", [])}
    junk_bases = {b.lower() for b in blocklist.get("blocked_junk_basenames", [])}
    photo_zip_rxs = [re.compile(p) for p in blocklist.get("blocked_photo_zip_patterns", [])]

    withheld = list(withheld_paths or [])
    allowed_meta = {p.replace("\\", "/").lstrip("/") for p in (allow_post_t0_metadata_paths or [])}

    violations: list[dict[str, str]] = []
    total_bytes = 0
    file_count = 0
    nested_member_count = 0

    def check_single_entry(rel_norm: str, raw: bytes | None, size_bytes: int, is_tool_infra: bool, is_nested: bool = False) -> None:
        base = Path(rel_norm.split("::")[-1]).name
        ext = Path(base).suffix.lower()
        low = rel_norm.lower()

        for rid, rx in path_rules:
            if rx.search(rel_norm):
                violations.append({"code": "PII_PATH_BLOCKED", "path": rel_norm, "detail": f"Matched blocked path rule '{rid}'"})
                return
        for suf in exact_blocked_suffixes:
            if low == suf or low.endswith("/" + suf):
                violations.append({"code": "PII_EXACT_ARCHIVE_MATCH", "path": rel_norm, "detail": f"Matches blocked archive file '{suf}'"})
                return
        if base.lower() in exact_blocked_basenames:
            violations.append({
                "code": "PII_BASENAME_MATCH",
                "path": rel_norm,
                "detail": f"Basename matches blocked archive file '{exact_blocked_basenames[base.lower()]}'",
            })
            return

        if not is_nested and (base.lower() in junk_bases or ext in media_exts or ext in junk_exts):
            violations.append({"code": "BLOAT_MEDIA_BLOCKED", "path": rel_norm, "detail": f"Blocked bloat/junk file ({base})"})
        if ext == ".zip" and any(rx.search(rel_norm) for rx in photo_zip_rxs):
            violations.append({"code": "BLOAT_PHOTO_ZIP_BLOCKED", "path": rel_norm, "detail": "Blocked high-res/progress photo zip archive"})

        for pat in withheld:
            if fnmatch.fnmatch(rel_norm, pat) or fnmatch.fnmatch(base, pat) or pat.lower() in low:
                violations.append({"code": "WITHHELD_FILE_STAGED", "path": rel_norm, "detail": f"Matches withheld pattern '{pat}'"})

        if check_content and raw is not None and size_bytes <= 25_000_000 and ext not in media_exts:
            txt = extract_scannable_text(raw, ext)
            if txt:
                for cid, crx in content_rules:
                    if crx.search(txt):
                        violations.append({"code": "PII_CONTENT_BLOCKED", "path": rel_norm, "detail": f"Matched PII content rule '{cid}'"})

        if t0_date is not None and not is_tool_infra:
            for dt, token in extract_filename_dates(rel_norm):
                if dt > t0_date:
                    violations.append({
                        "code": "POST_T0_FILENAME",
                        "path": rel_norm,
                        "detail": f"Filename date {dt.isoformat()} (from {token!r}) exceeds T0={t0_date.isoformat()}",
                    })
            if raw is not None and rel_norm not in allowed_meta:
                meta_ceiling = t0_date + datetime.timedelta(days=metadata_grace_days)
                for mdt, msrc in extract_metadata_dates_from_bytes(raw, ext):
                    if mdt > meta_ceiling:
                        violations.append({
                            "code": "POST_T0_METADATA",
                            "path": rel_norm,
                            "detail": f"Internal metadata date {mdt.isoformat()} ({msrc}) exceeds ceiling {meta_ceiling.isoformat()} (T0={t0_date.isoformat()})",
                        })

    for root, dirs, files in os.walk(env_dir):
        dirs.sort()
        for fname in sorted(files):
            fpath = Path(root) / fname
            if fpath.is_symlink():
                violations.append({"code": "SYMLINK_FORBIDDEN", "path": str(fpath.relative_to(env_dir)), "detail": "Symlinks are forbidden inside environment/"})
                continue
            rel = fpath.relative_to(env_dir).as_posix()
            st_size = fpath.stat().st_size
            total_bytes += st_size
            file_count += 1
            is_tool = any(rel == p or rel.startswith(p) for p in allow_tool_prefixes)
            ext = fpath.suffix.lower()

            need_bytes = (
                (check_content and st_size <= 25_000_000)
                or (t0_date is not None and not is_tool and (ext in OOXML_EXTS or ext == ".pdf"))
                or (check_nested_zips and ext == ".zip")
            )
            raw = fpath.read_bytes() if need_bytes else None
            check_single_entry(rel, raw, st_size, is_tool)

            if check_nested_zips and ext == ".zip" and raw is not None:
                try:
                    with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
                        for zi in zf.infolist():
                            if zi.is_dir() or zi.filename.endswith("/"):
                                continue
                            nested_member_count += 1
                            nrel = f"{rel}::{zi.filename}"
                            next_ext = Path(zi.filename).suffix.lower()
                            nraw = zf.read(zi.filename) if zi.file_size <= 25_000_000 and next_ext not in media_exts else None
                            check_single_entry(nrel, nraw, zi.file_size, is_tool, is_nested=True)
                except zipfile.BadZipFile:
                    violations.append({"code": "CORRUPT_NESTED_ZIP", "path": rel, "detail": "Corrupt .zip archive staged in environment/"})

    total_mb = total_bytes / (1024 * 1024)
    if total_mb > cap_mb:
        violations.append({
            "code": "SIZE_CAP_EXCEEDED",
            "path": ".",
            "detail": f"Total environment/ size {total_mb:.2f} MiB exceeds limit {cap_mb:.2f} MiB",
        })

    return {
        "ok": len(violations) == 0,
        "environment_dir": str(env_dir),
        "t0": t0_date.isoformat() if t0_date else None,
        "files_checked": file_count,
        "nested_zip_members_checked": nested_member_count,
        "total_mib": round(total_mb, 3),
        "max_mib": cap_mb,
        "violation_count": len(violations),
        "violations": violations,
    }


def assert_environment_clean(target_dir: Path | str, t0: str | datetime.date | None = None, **kwargs: Any) -> dict[str, Any]:
    """Run validate_environment and raise StageGuardError if any violation is found."""
    report = validate_environment(target_dir, t0=t0, **kwargs)
    if not report["ok"]:
        raise StageGuardError(report)
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Validate a Harbor task environment/ against Knoxville PII, bloat, size, and <= T0 firewalls.")
    ap.add_argument("target", type=Path, help="Path to task directory or environment/ directory")
    ap.add_argument("--t0", type=str, default=None, help="Temporal cutoff YYYY-MM-DD (or YYYY-MM). Auto-detected from task.toml if present.")
    ap.add_argument("--require-t0", action="store_true", default=False, help="Fail if T0 is neither passed via --t0 nor declared in task.toml.")
    ap.add_argument("--max-mb", type=float, default=None, help="Maximum environment/ size in MiB (default: 250)")
    ap.add_argument("--withheld", action="append", default=[], help="Glob/substring pattern for withheld post-answer files that must not appear in environment/")
    ap.add_argument("--allow-metadata-path", action="append", default=[], help="Relative path exempt from internal metadata T0 check (filename & PII still enforced)")
    ap.add_argument("--metadata-grace-days", type=int, default=0, help="Grace window in days for internal save metadata after T0 (default: 0)")
    ap.add_argument("--blocklist", type=Path, default=DEFAULT_BLOCKLIST, help="Path to knoxville_pii_blocklist.json")
    ap.add_argument("--no-content-scan", action="store_true", help="Skip deep text/PDF stream PII regex scan")
    ap.add_argument("--json", action="store_true", help="Emit full JSON report")
    args = ap.parse_args(argv)

    report = validate_environment(
        args.target,
        t0=args.t0,
        blocklist_path=args.blocklist,
        max_mb=args.max_mb,
        withheld_paths=args.withheld,
        metadata_grace_days=args.metadata_grace_days,
        allow_post_t0_metadata_paths=args.allow_metadata_path,
        check_content=not args.no_content_scan,
    )
    if args.require_t0 and report["t0"] is None:
        report["ok"] = False
        report["violations"].append({"code": "MISSING_T0", "path": ".", "detail": "--require-t0 set, but no --t0 passed and no t0 found in task.toml"})
        report["violation_count"] = len(report["violations"])

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        status = "PASS" if report["ok"] else "FAIL"
        print(
            f"[stage_guard] {status} | dir={report['environment_dir']} | T0={report['t0']} | "
            f"files={report['files_checked']} (+{report['nested_zip_members_checked']} nested) | "
            f"size={report['total_mib']:.2f}/{report['max_mib']:.0f} MiB | violations={report['violation_count']}"
        )
        for v in report["violations"][:30]:
            print(f"  - [{v['code']}] {v['path']}: {v['detail']}", file=sys.stderr)
        if len(report["violations"]) > 30:
            print(f"  ... (+{len(report['violations']) - 30} more violations)", file=sys.stderr)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
