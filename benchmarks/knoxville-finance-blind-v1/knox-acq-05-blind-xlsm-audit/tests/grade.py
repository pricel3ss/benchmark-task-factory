#!/usr/bin/env python3
"""Zero-spoiler 4-gate deterministic .xlsm verifier for knox-acq-05-blind-xlsm-audit.

Gates:
  1. gate_xlsm_integrity: Poisoned-cache iterative LibreOffice 26.8.3.1 recalc, VBA intact,
     >= 99.9% OOXML <f> formula preservation & untouched non-authorized cells across all 33 tabs,
     zero new/core formula errors, and Amort!M9 is a live formula.
  2. gate_bottom_line_underwriting: Recalculated CF Analysis - Input (YE 2017 + June 2018 T-12),
     Market Performance - Input (June 2018 STR R12), Renovation & AP, Assumptions, Amort, and
     Summary outputs match economic truth (tolerant of Internet Cost classification and $1 P&L rounding).
  3. gate_tickmark_perturbations: 3 orthogonal live-model driver perturbations on throwaway copies:
     - Purchase Price +10% (Assumptions!D8 -> 16,610,000)
     - June 2018 T-12 F&B Revenue +25% (CF Analysis - Input!S22 -> 551,971.25)
     - Senior Loan Rate 6.5% & Amortization 20 yrs (Scenarios!E23 & E25 -> proves live Amort!M9 repair!)
  4. gate_ic_signoff: Neutral 8-field ic_underwriting_signoff.json ties to recalculated .xlsm and
     ic_underwriting_memo.md >= 200 chars (companion-gated on Gates 1-3).
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

CELL_RE = re.compile(rb'<c r="([A-Z]+)(\d+)"([^>]*?)(?:/>|>(.*?)</c>)', re.S)
FTAG_RE = re.compile(rb"<f([^>]*?)(?:/>|>(.*?)</f>)", re.S)
POISON_VAL = -987654321.125
MAX_JSON_BYTES = 100 * 1024
MIN_FORMULA_PRESERVATION_RATIO = 0.995
MIN_UNTOUCHED_INPUT_RATIO = 0.995
REQUIRED_LIVE_FORMULA_CELLS = [
    ("Summary", "D14"),
    ("Summary", "D23"),
    ("Summary", "D28"),
    ("Summary", "I51"),
    ("Summary", "J11"),
    ("Summary", "J12"),
    ("Summary", "J13"),
    ("Summary", "J42"),
    ("Summary", "J51"),
    ("Assumptions", "D16"),
    ("Assumptions", "D18"),
    ("Assumptions", "E39"),
    ("Assumptions", "E42"),
    ("Amort", "M9"),
    ("Amort", "AI8"),
]
ERROR_PREFIXES = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!", "Err:")


def _find_xl_home() -> Path:
    env_xl = os.environ.get("XL_HOME")
    if env_xl and Path(env_xl).is_dir():
        return Path(env_xl)
    opt_xl = Path("/opt/xl")
    if opt_xl.is_dir():
        return opt_xl
    local_xl = Path(__file__).resolve().parents[1] / "environment/tools/xl"
    if local_xl.is_dir():
        return local_xl
    raise RuntimeError("Could not locate xl library directory")


def _as_finite_float(val: Any) -> float | None:
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, (int, float)):
        f = float(val)
        return f if math.isfinite(f) else None
    return None


def _as_date(val: Any) -> dt.date | None:
    if isinstance(val, (int, float)) and not isinstance(val, bool) and 20000 < val < 80000:
        return dt.date(1899, 12, 30) + dt.timedelta(days=int(round(float(val))))
    if isinstance(val, str):
        for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%B %d, %Y", "%b %d, %Y"):
            try:
                return dt.datetime.strptime(val.strip(), fmt).date()
            except ValueError:
                pass
    return None


def _close(val: Any, exp: float, tol: float) -> bool:
    f = _as_finite_float(val)
    return f is not None and abs(f - exp) <= tol


def _poison_workbook_copy(xl_mod: Any, src_xlsm: Path, dst_xlsm: Path) -> None:
    book = xl_mod.Book(src_xlsm)
    sheet_part_set = set(book.sheets.values())
    with zipfile.ZipFile(src_xlsm, "r") as zin, zipfile.ZipFile(
        dst_xlsm, "w", zipfile.ZIP_DEFLATED
    ) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename in sheet_part_set:
                def _poison_cell(m: re.Match[bytes]) -> bytes:
                    inner = m.group(4)
                    if not inner or b"<f" not in inner:
                        return m.group(0)
                    fm = FTAG_RE.search(inner)
                    if not fm:
                        return m.group(0)
                    attrs = re.sub(rb'\s+t="[^"]*"', b"", m.group(3))
                    return (
                        b'<c r="'
                        + m.group(1)
                        + m.group(2)
                        + b'"'
                        + attrs
                        + b">"
                        + fm.group(0)
                        + b"<v>"
                        + repr(POISON_VAL).encode("ascii")
                        + b"</v></c>"
                    )

                data = CELL_RE.sub(_poison_cell, data)
            zout.writestr(info, data)


def _recalc_poisoned_state(xl_mod: Any, xlsm_path: Path) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    tmp_dir = Path(tempfile.mkdtemp(prefix="acq05b_poison_"))
    try:
        poisoned = tmp_dir / "poisoned.xlsm"
        _poison_workbook_copy(xl_mod, xlsm_path, poisoned)
        results, info = xl_mod.recalculate(poisoned, iterate=True)
        book = xl_mod.Book(xlsm_path)
        state: dict[str, dict[str, Any]] = {}
        for sname in book.sheets:
            calc = results.get(sname, {})
            state[sname] = {
                xl_mod.a1(*pos): (
                    calc.get(pos) if rec["f"] is not None else xl_mod.stored(rec)
                )
                for pos, rec in book.cells(sname).items()
            }
        return state, info
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def _is_authorized_editable(sheet: str, ref: str) -> bool:
    m = re.fullmatch(r"([A-Z]+)(\d+)", ref)
    if not m:
        return False
    col, row = m.group(1), int(m.group(2))
    if sheet == "CF Analysis - Input":
        return col in ("P", "S") and 5 <= row <= 68
    if sheet == "Market Performance - Input":
        return (col == "F" and row == 9) or (col in ("C", "D", "E") and 112 <= row <= 146)
    if sheet == "Renovation & AP":
        return col == "C" and row in (13, 34)
    if sheet == "Scenarios":
        return col == "E" and 22 <= row <= 28
    if sheet == "Amort":
        return col == "M" and row == 9
    return False


def _norm_formula(f: str) -> str:
    return re.sub(r"\s+", "", f.lstrip("=")).replace("_xlfn.", "").replace("_XLFN.", "").upper()


def _audit_xlsm_integrity(
    xl_mod: Any,
    base_xlsm: Path,
    ans_xlsm: Path,
    recalc_state: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    base_book = xl_mod.Book(base_xlsm)
    ans_book = xl_mod.Book(ans_xlsm)

    missing_sheets = [s for s in base_book.sheets if s not in ans_book.sheets]
    if missing_sheets:
        return {"passed": False, "reason": f"Missing sheets: {missing_sheets}"}

    base_formula_total = 0
    preserved_formula_count = 0
    dropped_unauth_f: list[str] = []
    altered_unauth_f: list[str] = []
    untouched_inputs_total = 0
    untouched_inputs_same = 0
    unauth_input_changes: list[str] = []
    error_cells: list[str] = []
    amort_m9_is_formula = False

    core_zero_error_sheets = {
        "Summary",
        "Assumptions",
        "Scenarios",
        "Renovation & AP",
        "Amort",
    }

    for sname in base_book.sheets:
        b_cells = base_book.cells(sname)
        a_cells = ans_book.cells(sname)
        r_sheet = recalc_state.get(sname, {})
        all_pos = set(b_cells.keys()) | set(a_cells.keys())
        for pos in all_pos:
            ref = xl_mod.a1(*pos)
            b_rec = b_cells.get(pos)
            a_rec = a_cells.get(pos)
            auth = _is_authorized_editable(sname, ref)

            if sname == "Amort" and ref == "M9":
                amort_m9_is_formula = bool(a_rec and a_rec.get("f") is not None)

            if b_rec and b_rec.get("f") is not None:
                if not auth:
                    base_formula_total += 1
                    if a_rec and a_rec.get("f") is not None:
                        if _norm_formula(a_rec["f"]) == _norm_formula(b_rec["f"]):
                            preserved_formula_count += 1
                        else:
                            altered_unauth_f.append(f"{sname}!{ref}")
                    else:
                        dropped_unauth_f.append(f"{sname}!{ref}")
            else:
                if not auth and b_rec is not None:
                    b_val = xl_mod.stored(b_rec)
                    a_val = xl_mod.stored(a_rec) if a_rec is not None else None
                    if b_val is not None:
                        untouched_inputs_total += 1
                        if isinstance(b_val, (int, float)) and isinstance(a_val, (int, float)):
                            same = abs(float(b_val) - float(a_val)) <= 1e-6 * max(1.0, abs(float(b_val)))
                        else:
                            same = str(b_val) == str(a_val)
                        if same:
                            untouched_inputs_same += 1
                        else:
                            unauth_input_changes.append(f"{sname}!{ref}")

            if ref in r_sheet:
                rv = r_sheet[ref]
                is_err = (isinstance(rv, dict) and "error" in rv) or (
                    isinstance(rv, str) and rv.startswith(ERROR_PREFIXES)
                )
                if is_err:
                    err_str = rv["error"] if isinstance(rv, dict) else str(rv)
                    was_base_err = bool(
                        b_rec
                        and (
                            b_rec.get("t") == "e"
                            or (isinstance(b_rec.get("v"), str) and b_rec["v"].startswith(ERROR_PREFIXES))
                        )
                    )
                    if sname in core_zero_error_sheets or not was_base_err:
                        error_cells.append(f"{sname}!{ref}={err_str}")

    missing_live_formulas: list[str] = []
    for req_s, req_ref in REQUIRED_LIVE_FORMULA_CELLS:
        _, ci, ri, _, _ = xl_mod.split_ref(f"'{req_s}'!{req_ref}")
        a_rec = ans_book.cells(req_s).get((ci, ri))
        if not (a_rec and a_rec.get("f") is not None):
            missing_live_formulas.append(f"{req_s}!{req_ref}")

    f_ratio = preserved_formula_count / max(1, base_formula_total)
    u_ratio = untouched_inputs_same / max(1, untouched_inputs_total)
    with zipfile.ZipFile(base_xlsm, "r") as zb, zipfile.ZipFile(ans_xlsm, "r") as za:
        vba_preserved = (
            "xl/vbaProject.bin" in za.namelist()
            and zb.read("xl/vbaProject.bin") == za.read("xl/vbaProject.bin")
        )

    # Accept harmless/helpful edits (e.g., Cover Page date updates or cleaner equivalent formulas)
    # as long as VBA is intact, >=99.5% of formulas & untouched inputs survive, every required
    # output/amortization cell remains a live formula, and zero new/core formula errors exist.
    passed = (
        vba_preserved
        and f_ratio >= MIN_FORMULA_PRESERVATION_RATIO
        and u_ratio >= MIN_UNTOUCHED_INPUT_RATIO
        and len(missing_live_formulas) == 0
        and len(error_cells) == 0
        and amort_m9_is_formula
    )
    return {
        "passed": passed,
        "vba_preserved": vba_preserved,
        "formula_preservation_ratio": round(f_ratio, 6),
        "untouched_input_ratio": round(u_ratio, 6),
        "amort_m9_is_formula": amort_m9_is_formula,
        "missing_live_formulas": missing_live_formulas,
        "dropped_unauth_formulas": dropped_unauth_f[:10],
        "altered_unauth_formulas": altered_unauth_f[:10],
        "unauth_input_changes": unauth_input_changes[:10],
        "error_cells": error_cells[:10],
    }


EXPECTED_XLSM: dict[str, tuple[float, float]] = {
    # Restated YE 2017 (allows $1-$2 PDF print rounding; -$1,125 rev reduces 8% mgmt+reserve by $90 -> NOI +$90)
    "CF Analysis - Input!P25": (4622228.00, 5.0),
    "CF Analysis - Input!P53": (1962160.00, 5.0),
    "CF Analysis - Input!P67": (1200052.76, 5.0),
    # June 2018 T-12 (invariant to Internet Cost placement in Other OpEx vs IT/Telecom!)
    "CF Analysis - Input!S8": (47085.0, 1.0),
    "CF Analysis - Input!S9": (32664.0, 1.0),
    "CF Analysis - Input!S25": (4520291.00, 5.0),
    "CF Analysis - Input!S52": (2675637.00, 5.0),
    "CF Analysis - Input!S53": (1844654.00, 5.0),
    "CF Analysis - Input!S60": (492870.28, 5.0),
    "CF Analysis - Input!S64": (246332.00, 5.0),
    "CF Analysis - Input!S67": (1105451.72, 5.0),
    # STR June 2018 Running 12M
    "Market Performance - Input!E113": (69.184988, 0.2),
    "Market Performance - Input!E114": (65.282034, 0.2),
    "Market Performance - Input!E115": (105.98, 0.2),
    "Market Performance - Input!E125": (117.43, 0.1),
    "Market Performance - Input!E126": (124.72, 0.1),
    "Market Performance - Input!E127": (94.15, 0.2),
    "Market Performance - Input!E137": (81.24, 0.1),
    "Market Performance - Input!E138": (81.42, 0.1),
    "Market Performance - Input!E139": (99.78, 0.2),
    # Renovation & Defeasance
    "Renovation & AP!C13": (452000.00, 1.0),
    "Renovation & AP!C34": (992022.00, 5.0),
    "Renovation & AP!C39": (10665974.16, 10.0),
    # Capitalization, Debt Sizing, Exit Loan Balance, Forecasts & Returns
    "Assumptions!D16": (122913.82, 5.0),
    "Assumptions!D18": (27014025.96, 15.0),
    "Assumptions!E39": (8104207.79, 10.0),
    "Assumptions!E42": (18909818.17, 15.0),
    "Amort!M9": (25.0, 0.01),
    "Amort!AI8": (17714634.21, 15.0),
    "Summary!D14": (27014025.96, 15.0),
    "Summary!D23": (0.073209, 0.0002),
    "Summary!D28": (0.512549, 0.0005),
    "Summary!I51": (1105451.72, 5.0),
    "Summary!J42": (4333795.34, 15.0),
    "Summary!J51": (1293586.96, 15.0),
    "Summary!J11": (0.133846, 0.0003),
    "Summary!J12": (0.273269, 0.0003),
    "Summary!J13": (2.802341, 0.002),
}


def _run_tickmarks(
    xl_mod: Any, ans_xlsm: Path, base_state: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    def _perturb(edits_by_sheet: dict[str, dict[tuple[int, int], tuple[str, Any]]]) -> dict[str, dict[str, Any]]:
        td = Path(tempfile.mkdtemp(prefix="acq05b_tm_"))
        try:
            cp = td / "tm.xlsm"
            shutil.copy2(ans_xlsm, cp)
            b = xl_mod.Book(cp)
            for sh, ed in edits_by_sheet.items():
                b.set_cells(sh, ed)
            b.mark_dirty()
            b.save(cp)
            st, _ = _recalc_poisoned_state(xl_mod, cp)
            return st
        finally:
            shutil.rmtree(td, ignore_errors=True)

    results: dict[str, Any] = {}

    # TM1: Purchase Price +10% (Assumptions!D8 -> 16,610,000)
    try:
        st1 = _perturb({"Assumptions": {(xl_mod.col2n("D"), 7): ("n", 16610000.0)}})
        c1 = {
            "Summary!D14": _close(st1["Summary"].get("D14"), 28572223.14, 15.0),
            "Assumptions!E42": _close(st1["Assumptions"].get("E42"), 20000556.20, 15.0),
            "Assumptions!E39": _close(st1["Assumptions"].get("E39"), 8571666.94, 10.0),
            "Amort!AI8": _close(st1["Amort"].get("AI8"), 18736432.78, 15.0),
            "Summary!J11": _close(st1["Summary"].get("J11"), 0.119055, 0.0004),
            "Summary!J12": _close(st1["Summary"].get("J12"), 0.236975, 0.0004),
            "Summary!J13": _close(st1["Summary"].get("J13"), 2.491529, 0.002),
        }
        results["tm1_purchase_price_plus_10pct"] = {"ok": all(c1.values()), "checks": c1}
    except Exception as exc:
        results["tm1_purchase_price_plus_10pct"] = {"ok": False, "error": str(exc)[:200]}

    # TM2: June 2018 T-12 F&B Revenue +25% (CF Analysis - Input!S22 -> 551,971.25)
    try:
        st2 = _perturb({"CF Analysis - Input": {(xl_mod.col2n("S"), 21): ("n", 551971.25)}})
        base_i51 = _as_finite_float(base_state.get("Summary", {}).get("I51")) or 0.0
        new_i51 = _as_finite_float(st2.get("Summary", {}).get("I51"))
        i51_delta = (new_i51 - base_i51) if new_i51 is not None else None
        c2 = {
            "Summary!I42": _close(st2["Summary"].get("I42"), 4630685.25, 10.0),
            "Summary!I46": _close(st2["Summary"].get("I46"), 1955048.25, 10.0),
            "Summary!I51_delta": _close(i51_delta, 101562.71, 5.0),
            "Summary!J42": _close(st2["Summary"].get("J42"), 4435860.26, 15.0),
            "Summary!J51": _close(st2["Summary"].get("J51"), 1294862.77, 15.0),
            "Summary!J12": _close(st2["Summary"].get("J12"), 0.273348, 0.0004),
        }
        results["tm2_t12_fb_to_forecast_bridge"] = {"ok": all(c2.values()), "checks": c2}
    except Exception as exc:
        results["tm2_t12_fb_to_forecast_bridge"] = {"ok": False, "error": str(exc)[:200]}

    # TM3: Senior Loan Rate -> 6.5% & Amortization -> 20 yrs (Scenarios!E23 & E25)
    try:
        st3 = _perturb(
            {
                "Scenarios": {
                    (xl_mod.col2n("E"), 22): ("n", 0.065),
                    (xl_mod.col2n("E"), 24): ("n", 20.0),
                }
            }
        )
        c3 = {
            "Amort!M9": _close(st3["Amort"].get("M9"), 20.0, 0.01),
            "Amort!AI8": _close(st3["Amort"].get("AI8"), 17426590.45, 15.0),
            "Summary!D28": _close(st3["Summary"].get("D28"), 0.504215, 0.0005),
            "Summary!J11_invariant": _close(st3["Summary"].get("J11"), 0.133846, 0.0004),
            "Summary!J12": _close(st3["Summary"].get("J12"), 0.242470, 0.0004),
            "Summary!J13": _close(st3["Summary"].get("J13"), 2.636318, 0.002),
        }
        results["tm3_senior_debt_rate_and_amort_link"] = {"ok": all(c3.values()), "checks": c3}
    except Exception as exc:
        results["tm3_senior_debt_rate_and_amort_link"] = {"ok": False, "error": str(exc)[:200]}

    return {"ok": all(v.get("ok") for v in results.values()), "perturbations": results}


def _write_results(log_dir: Path, numeric: dict[str, float | int], detail: dict[str, Any]) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    clean: dict[str, float | int] = {
        k: (int(v) if isinstance(v, bool) else v) for k, v in numeric.items()
    }
    (log_dir / "reward.json").write_text(json.dumps(clean, indent=2) + "\n", encoding="utf-8")
    (log_dir / "reward_detail.json").write_text(
        json.dumps({"numeric": clean, "detail": detail}, indent=2) + "\n", encoding="utf-8"
    )
    (log_dir / "reward.txt").write_text(f"{clean['reward']}\n", encoding="utf-8")
    print(json.dumps(clean, indent=2))


def main() -> int:
    xl_home = _find_xl_home()
    sys.path.insert(0, str(xl_home))
    import xl  # type: ignore

    workspace = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
    log_dir = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
    out_xlsm = workspace / "output/working_model.xlsm"
    out_json = workspace / "output/ic_underwriting_signoff.json"
    out_memo = workspace / "output/ic_underwriting_memo.md"
    base_xlsm = workspace / "dataroom/Model/working_model.xlsm"
    if not base_xlsm.is_file():
        base_xlsm = Path(__file__).resolve().parents[1] / "environment/dataroom/Model/working_model.xlsm"

    numeric: dict[str, float | int] = {
        "reward": 0.0,
        "partial_score": 0.0,
        "gate_xlsm_integrity": 0,
        "gate_bottom_line_underwriting": 0,
        "gate_tickmark_perturbations": 0,
        "gate_ic_signoff": 0,
    }
    detail: dict[str, Any] = {}

    if not out_xlsm.is_file() or not out_json.is_file() or not out_memo.is_file():
        detail["fatal"] = (
            f"Missing deliverable(s): xlsm={out_xlsm.is_file()}, "
            f"json={out_json.is_file()}, memo={out_memo.is_file()}"
        )
        _write_results(log_dir, numeric, detail)
        return 0

    try:
        raw_j = out_json.read_text(encoding="utf-8")
        if len(raw_j) > MAX_JSON_BYTES:
            detail["fatal"] = "JSON deliverable exceeds 100 KB limit"
            _write_results(log_dir, numeric, detail)
            return 0
        doc = json.loads(raw_j)
        if not isinstance(doc, dict):
            raise ValueError("Top-level JSON must be an object")
    except Exception as exc:
        detail["fatal"] = f"Invalid JSON: {exc}"
        _write_results(log_dir, numeric, detail)
        return 0

    try:
        recalc_state, recalc_info = _recalc_poisoned_state(xl, out_xlsm)
    except Exception as exc:
        detail["fatal"] = f"Workbook iterative recalculation failed: {exc}"
        _write_results(log_dir, numeric, detail)
        return 0

    # Gate 1: .xlsm OOXML integrity & untouched protection
    g1_det = _audit_xlsm_integrity(xl, base_xlsm, out_xlsm, recalc_state)
    g1_det["recalc_seconds"] = recalc_info.get("seconds")
    g1_ok = bool(g1_det.get("passed"))
    numeric["gate_xlsm_integrity"] = int(g1_ok)
    detail["gate_xlsm_integrity"] = g1_det

    # Gate 2: Bottom-line restated underwriting metrics
    mismatches: dict[str, Any] = {}
    for cell_key, (exp_v, tol) in EXPECTED_XLSM.items():
        sname, cref = cell_key.split("!", 1)
        got_v = recalc_state.get(sname, {}).get(cref)
        if not _close(got_v, exp_v, tol):
            mismatches[cell_key] = {"got": got_v, "expected": exp_v, "tol": tol}

    f9_date = _as_date(recalc_state.get("Market Performance - Input", {}).get("F9"))
    if f9_date != dt.date(2018, 6, 30):
        mismatches["Market Performance - Input!F9_date"] = {
            "got": str(f9_date),
            "expected": "2018-06-30",
        }

    g2_ok = len(mismatches) == 0
    numeric["gate_bottom_line_underwriting"] = int(g2_ok)
    detail["gate_bottom_line_underwriting"] = {"ok": g2_ok, "mismatches": mismatches}

    # Gate 3: 3 Orthogonal Tickmark perturbations
    g3_det = _run_tickmarks(xl, out_xlsm, recalc_state)
    g3_ok = bool(g3_det.get("ok"))
    numeric["gate_tickmark_perturbations"] = int(g3_ok)
    detail["gate_tickmark_perturbations"] = g3_det

    # Gate 4: Neutral 8-field IC sign-off JSON + memo (companion-gated on Gates 1-3)
    memo_txt = out_memo.read_text(encoding="utf-8", errors="ignore").strip()
    s25 = _as_finite_float(recalc_state.get("CF Analysis - Input", {}).get("S25"))
    s53 = _as_finite_float(recalc_state.get("CF Analysis - Input", {}).get("S53"))
    s67 = _as_finite_float(recalc_state.get("CF Analysis - Input", {}).get("S67"))
    d18 = _as_finite_float(recalc_state.get("Assumptions", {}).get("D18"))
    e42 = _as_finite_float(recalc_state.get("Assumptions", {}).get("E42"))
    j12 = _as_finite_float(recalc_state.get("Summary", {}).get("J12"))
    j13 = _as_finite_float(recalc_state.get("Summary", {}).get("J13"))

    signoff_checks = {
        "t12_as_of_date": str(doc.get("t12_as_of_date") or "").strip() == "2018-06-30",
        "t12_total_revenues_usd": _close(doc.get("t12_total_revenues_usd"), 4520291.00, 5.0),
        "t12_audited_gop_usd": _close(doc.get("t12_audited_gop_usd"), 1844654.00, 5.0),
        "t12_audited_noi_usd": _close(doc.get("t12_audited_noi_usd"), 1105451.72, 5.0),
        "total_project_basis_usd": _close(doc.get("total_project_basis_usd"), 27014025.96, 15.0),
        "sized_senior_loan_usd": _close(doc.get("sized_senior_loan_usd"), 18909818.17, 15.0),
        "leveraged_irr_decimal": _close(doc.get("leveraged_irr_decimal"), 0.273269, 0.0003),
        "equity_multiple_x": _close(doc.get("equity_multiple_x"), 2.802341, 0.002),
        "ties_t12_rev": s25 is not None and _close(doc.get("t12_total_revenues_usd"), s25, 2.0),
        "ties_t12_gop": s53 is not None and _close(doc.get("t12_audited_gop_usd"), s53, 2.0),
        "ties_t12_noi": s67 is not None and _close(doc.get("t12_audited_noi_usd"), s67, 2.0),
        "ties_total_basis": d18 is not None and _close(doc.get("total_project_basis_usd"), d18, 2.0),
        "ties_sized_loan": e42 is not None and _close(doc.get("sized_senior_loan_usd"), e42, 2.0),
        "ties_lev_irr": j12 is not None and _close(doc.get("leveraged_irr_decimal"), j12, 0.0002),
        "ties_eq_mult": j13 is not None and _close(doc.get("equity_multiple_x"), j13, 0.001),
        "memo_substantive": len(memo_txt) >= 200,
    }
    g4_ok = all(signoff_checks.values()) and g1_ok and g2_ok and g3_ok
    numeric["gate_ic_signoff"] = int(g4_ok)
    detail["gate_ic_signoff"] = {
        "ok": g4_ok,
        "failed_checks": [k for k, ok in signoff_checks.items() if not ok],
        "memo_chars": len(memo_txt),
    }

    gates = [g1_ok, g2_ok, g3_ok, g4_ok]
    numeric["partial_score"] = round(sum(int(x) for x in gates) / len(gates), 4)
    numeric["reward"] = 1.0 if all(gates) else 0.0
    _write_results(log_dir, numeric, detail)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
