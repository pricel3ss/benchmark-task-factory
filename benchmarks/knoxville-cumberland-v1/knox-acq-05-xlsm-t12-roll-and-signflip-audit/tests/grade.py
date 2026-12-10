#!/usr/bin/env python3
"""6-layer deterministic .xlsm + JSON verifier for knox-acq-05-xlsm-t12-roll-and-signflip-audit.

Layers:
1. Poisoned-cache fresh LibreOffice 26.8.3.1 iterative recalculation (never trusts stored <v>).
2. Full OOXML <f> formula-preservation (>= 99.9%), authorized-input untouched check (>= 99.9%),
   and zero formula error (#REF!/#DIV/0!/#VALUE!/#NAME?/#N/A/#NUM!/Err:) verification across 33 tabs.
3. 3 orthogonal Tickmark driver perturbations on throwaway workbook copies (Purchase Price +10%,
   June 2018 T-12 F&B Revenue +25% causal forecast bridge, and Senior Loan Rate +150 bps & Amort 20 yrs).
4. 100% Critical Gate on recalculated Summary, Assumptions, Renovation & AP, Amort, and CF Analysis - Input outputs.
5. Companion-gated JSON audit report (<= 200 KB anti-dump guard) + coherent variants.json whole-set evaluation
   + 1-to-1 distinct flag matching (used_indices, max_flags = 8).
6. Strictly finite numeric-only /logs/verifier/reward.json + diagnostic /logs/verifier/reward_detail.json.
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
MAX_JSON_BYTES = 200 * 1024
MIN_FORMULA_PRESERVATION_RATIO = 0.999
MIN_UNTOUCHED_INPUT_RATIO = 0.999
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


def _get_dot(data: dict[str, Any], dot_path: str) -> Any:
    cur: Any = data
    for part in dot_path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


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
    tmp_dir = Path(tempfile.mkdtemp(prefix="acq05_poison_"))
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


def _is_authorized_editable(sheet: str, ref: str, xl_mod: Any) -> bool:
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


def _audit_formula_and_untouched(
    xl_mod: Any,
    base_xlsm: Path,
    ans_xlsm: Path,
    recalc_state: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    base_book = xl_mod.Book(base_xlsm)
    ans_book = xl_mod.Book(ans_xlsm)

    missing_sheets = [s for s in base_book.sheets if s not in ans_book.sheets]
    if missing_sheets:
        return {
            "passed": False,
            "reason": f"missing_sheets: {missing_sheets}",
            "formula_preservation_ratio": 0.0,
            "untouched_input_ratio": 0.0,
            "error_cell_count": 0,
        }

    base_formula_total = 0
    preserved_formula_count = 0
    dropped_unauthorized_formulas: list[str] = []
    altered_unauthorized_formulas: list[str] = []

    untouched_inputs_total = 0
    untouched_inputs_same = 0
    unauthorized_input_changes: list[str] = []

    error_cells: list[str] = []

    # Check Amort!M9 specifically remains a live formula (not hardcoded 25)
    amort_m9 = ans_book.cells("Amort").get((xl_mod.col2n("M"), 8))
    amort_m9_is_formula = bool(amort_m9 and amort_m9.get("f") is not None)

    core_zero_error_sheets = {
        "Summary",
        "Assumptions",
        "Scenarios",
        "Renovation & AP",
        "Amort",
        "Projection",
        "CF Analysis - 10yr",
        "Fund Structure",
    }

    for sname in base_book.sheets:
        b_cells = base_book.cells(sname)
        a_cells = ans_book.cells(sname)
        s_state = recalc_state.get(sname, {})

        for pos, b_rec in b_cells.items():
            ref = xl_mod.a1(*pos)
            a_rec = a_cells.get(pos)
            is_editable = _is_authorized_editable(sname, ref, xl_mod)
            if b_rec["f"] is not None:
                base_formula_total += 1
                if a_rec is not None and a_rec["f"] is not None:
                    if is_editable or _norm_formula(a_rec["f"]) == _norm_formula(b_rec["f"]):
                        preserved_formula_count += 1
                    else:
                        altered_unauthorized_formulas.append(
                            f"{sname}!{ref}: {b_rec['f']!r} -> {a_rec['f']!r}"
                        )
                elif not is_editable:
                    dropped_unauthorized_formulas.append(f"{sname}!{ref}")
            else:
                if not is_editable:
                    untouched_inputs_total += 1
                    b_val = xl_mod.stored(b_rec)
                    a_val = xl_mod.stored(a_rec) if (a_rec and a_rec["f"] is None) else "__FORMULA__"
                    if b_val == a_val or (
                        isinstance(b_val, (int, float))
                        and isinstance(a_val, (int, float))
                        and abs(float(b_val) - float(a_val)) <= 1e-6
                    ):
                        untouched_inputs_same += 1
                    else:
                        unauthorized_input_changes.append(f"{sname}!{ref}")

        for pos, a_rec in a_cells.items():
            ref = xl_mod.a1(*pos)
            val = s_state.get(ref)
            if a_rec["f"] is not None:
                err_str = None
                if isinstance(val, dict) and "error" in val:
                    err_str = str(val["error"])
                elif isinstance(val, str) and val.startswith(ERROR_PREFIXES):
                    err_str = val
                if err_str is not None:
                    b_rec = b_cells.get(pos)
                    was_base_err = bool(
                        b_rec is not None
                        and (
                            b_rec.get("t") == "e"
                            or (
                                isinstance(b_rec.get("v"), str)
                                and b_rec["v"].startswith(ERROR_PREFIXES)
                            )
                        )
                    )
                    if sname in core_zero_error_sheets or not was_base_err:
                        error_cells.append(f"{sname}!{ref}={err_str}")

    f_ratio = preserved_formula_count / max(1, base_formula_total)
    u_ratio = untouched_inputs_same / max(1, untouched_inputs_total)
    with zipfile.ZipFile(base_xlsm, "r") as zb, zipfile.ZipFile(ans_xlsm, "r") as za:
        vba_preserved = (
            "xl/vbaProject.bin" in za.namelist()
            and zb.read("xl/vbaProject.bin") == za.read("xl/vbaProject.bin")
        )
    passed = (
        vba_preserved
        and f_ratio >= MIN_FORMULA_PRESERVATION_RATIO
        and u_ratio >= MIN_UNTOUCHED_INPUT_RATIO
        and len(dropped_unauthorized_formulas) == 0
        and len(altered_unauthorized_formulas) == 0
        and len(error_cells) == 0
        and amort_m9_is_formula
    )
    return {
        "passed": passed,
        "vba_preserved": vba_preserved,
        "base_formula_total": base_formula_total,
        "preserved_formula_count": preserved_formula_count,
        "formula_preservation_ratio": round(f_ratio, 6),
        "untouched_inputs_total": untouched_inputs_total,
        "untouched_inputs_same": untouched_inputs_same,
        "untouched_input_ratio": round(u_ratio, 6),
        "amort_m9_is_formula": amort_m9_is_formula,
        "dropped_unauthorized_formulas_sample": dropped_unauthorized_formulas[:10],
        "altered_unauthorized_formulas_sample": altered_unauthorized_formulas[:10],
        "unauthorized_input_changes_sample": unauthorized_input_changes[:10],
        "error_cell_count": len(error_cells),
        "error_cells_sample": error_cells[:10],
    }


def _run_tickmarks(
    xl_mod: Any, ans_xlsm: Path, base_state: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    def _perturb(edits_by_sheet: dict[str, dict[tuple[int, int], tuple[str, Any]]]) -> dict[str, dict[str, Any]]:
        td = Path(tempfile.mkdtemp(prefix="acq05_tm_"))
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

    def _chk(val: Any, exp: float, tol: float) -> bool:
        f = _as_finite_float(val)
        return f is not None and abs(f - exp) <= tol

    results: dict[str, Any] = {}

    # Tickmark 1: Purchase Price +10% (Assumptions!D8 -> 16,610,000)
    try:
        st1 = _perturb({"Assumptions": {(xl_mod.col2n("D"), 7): ("n", 16610000.0)}})
        tm1_checks = {
            "Summary!D14": _chk(st1["Summary"].get("D14"), 28572223.14, 2.0),
            "Assumptions!E42": _chk(st1["Assumptions"].get("E42"), 20000556.20, 2.0),
            "Assumptions!E39": _chk(st1["Assumptions"].get("E39"), 8571666.94, 2.0),
            "Amort!AI8": _chk(st1["Amort"].get("AI8"), 18736432.78, 2.0),
            "Summary!D28": _chk(st1["Summary"].get("D28"), 0.542114, 0.0002),
            "Summary!J11": _chk(st1["Summary"].get("J11"), 0.119055, 0.0002),
            "Summary!J12": _chk(st1["Summary"].get("J12"), 0.236975, 0.0002),
            "Summary!J13": _chk(st1["Summary"].get("J13"), 2.491529, 0.001),
        }
        results["tm1_purchase_price_plus_10pct"] = {
            "passed": all(tm1_checks.values()),
            "checks": tm1_checks,
        }
    except Exception as exc:
        results["tm1_purchase_price_plus_10pct"] = {"passed": False, "error": str(exc)[:200]}

    # Tickmark 2: June 2018 T-12 F&B Revenue +25% (CF Analysis - Input!S22 -> 551,971.25)
    try:
        st2 = _perturb({"CF Analysis - Input": {(xl_mod.col2n("S"), 21): ("n", 551971.25)}})
        base_i51 = _as_finite_float(base_state.get("Summary", {}).get("I51")) or 0.0
        new_i51 = _as_finite_float(st2.get("Summary", {}).get("I51"))
        i51_delta = (new_i51 - base_i51) if new_i51 is not None else None
        tm2_checks = {
            "Summary!I42": _chk(st2["Summary"].get("I42"), 4630685.25, 2.0),
            "Summary!I46": _chk(st2["Summary"].get("I46"), 1955048.25, 2.5),
            "Summary!I51_delta": _chk(i51_delta, 101562.71, 2.0),
            "Summary!J42": _chk(st2["Summary"].get("J42"), 4435860.26, 3.0),
            "Summary!J51": _chk(st2["Summary"].get("J51"), 1294862.77, 3.0),
            "Summary!J12": _chk(st2["Summary"].get("J12"), 0.273348, 0.0002),
        }
        results["tm2_t12_fb_to_forecast_bridge"] = {
            "passed": all(tm2_checks.values()),
            "checks": tm2_checks,
        }
    except Exception as exc:
        results["tm2_t12_fb_to_forecast_bridge"] = {"passed": False, "error": str(exc)[:200]}

    # Tickmark 3: Senior Loan Rate -> 6.5% & Amortization -> 20 yrs (Scenarios!E23 & E25)
    try:
        st3 = _perturb(
            {
                "Scenarios": {
                    (xl_mod.col2n("E"), 22): ("n", 0.065),
                    (xl_mod.col2n("E"), 24): ("n", 20.0),
                }
            }
        )
        tm3_checks = {
            "Amort!M9": _chk(st3["Amort"].get("M9"), 20.0, 0.01),
            "Amort!AI8": _chk(st3["Amort"].get("AI8"), 17426590.45, 2.0),
            "Summary!D28": _chk(st3["Summary"].get("D28"), 0.504215, 0.0002),
            "Summary!J11_invariant": _chk(st3["Summary"].get("J11"), 0.133846, 0.0002),
            "Summary!J12": _chk(st3["Summary"].get("J12"), 0.242470, 0.0002),
            "Summary!J13": _chk(st3["Summary"].get("J13"), 2.636318, 0.001),
        }
        results["tm3_senior_debt_rate_and_amort_link"] = {
            "passed": all(tm3_checks.values()),
            "checks": tm3_checks,
        }
    except Exception as exc:
        results["tm3_senior_debt_rate_and_amort_link"] = {
            "passed": False,
            "error": str(exc)[:200],
        }

    passed_count = sum(1 for v in results.values() if v.get("passed"))
    return {
        "passed": passed_count == 3,
        "passed_count": passed_count,
        "total_count": 3,
        "details": results,
    }


# XLSM cell checks: (cell_ref, expected, abs_tol, weight, is_critical)
# Total XLSM weight = 0.52
XLSM_SPECS: list[tuple[str, float, float, float, bool]] = [
    # Restated YE 2017 & June 2018 T-12 on CF Analysis - Input / Summary
    ("CF Analysis - Input!P23", 313229.0, 1.0, 0.01, False),
    ("CF Analysis - Input!P58", 110145.0, 1.0, 0.01, False),
    ("Summary!H42", 4622228.0, 2.0, 0.01, False),
    ("Summary!H46", 1962160.0, 2.5, 0.01, False),
    ("CF Analysis - Input!S9", 32664.0, 0.5, 0.015, False),
    ("Summary!I37", 0.693724, 0.0005, 0.01, False),
    ("Summary!I38", 116.219140, 0.02, 0.01, False),
    ("Summary!I41", 3796182.0, 1.0, 0.015, False),
    ("CF Analysis - Input!S22", 441577.0, 1.0, 0.015, False),
    ("CF Analysis - Input!S23", 282047.0, 1.0, 0.01, False),
    ("CF Analysis - Input!S24", 485.0, 1.0, 0.01, False),
    ("Summary!I42", 4520291.0, 1.5, 0.02, True),
    ("CF Analysis - Input!S52", 2675637.0, 2.0, 0.02, True),
    ("Summary!I46", 1844654.0, 2.0, 0.03, True),
    ("CF Analysis - Input!S56", 59152.0, 1.0, 0.01, False),
    ("CF Analysis - Input!S58", 72095.0, 1.0, 0.01, False),
    ("CF Analysis - Input!S64", 246332.0, 1.0, 0.015, False),
    ("Summary!I51", 1105451.72, 2.0, 0.025, True),
    ("Summary!D23", 0.073209, 0.00005, 0.02, True),
    # STR June 2018 Benchmarking on Summary / Market Performance - Input
    ("Summary!J18", 0.652820, 0.0015, 0.01, False),
    ("Summary!J19", 0.691850, 0.0015, 0.01, False),
    ("Summary!J20", 105.9786, 0.15, 0.01, False),
    ("Summary!J24", 124.7245, 0.05, 0.01, False),
    ("Summary!J25", 117.4313, 0.05, 0.01, False),
    ("Summary!J26", 94.1526, 0.15, 0.01, False),
    ("Summary!J30", 81.4227, 0.05, 0.01, False),
    ("Summary!J31", 81.2448, 0.05, 0.01, False),
    # Capitalization, Renovation, Debt Sizing, Forecast Bridge & Returns
    ("Renovation & AP!C13", 452000.0, 1.0, 0.01, False),
    ("Renovation & AP!C34", 992022.0, 1.0, 0.015, False),
    ("Summary!D12", 10665974.16, 2.0, 0.02, True),
    ("Summary!D14", 27014025.96, 2.0, 0.02, True),
    ("Assumptions!E42", 18909818.17, 2.0, 0.02, True),
    ("Assumptions!E39", 8104207.79, 2.0, 0.015, True),
    ("Summary!J42", 4333795.34, 2.0, 0.015, True),
    ("Summary!J51", 1293586.96, 2.0, 0.015, True),
    ("Amort!AI8", 17714634.21, 2.0, 0.015, True),
    ("Summary!D28", 0.512549, 0.0001, 0.01, True),
    ("Summary!J11", 0.133846, 0.0001, 0.01, True),
    ("Summary!J12", 0.273269, 0.0001, 0.01, True),
    ("Summary!J13", 2.802341, 0.0005, 0.01, True),
]

# JSON Audit Report checks: (dot_path, expected, abs_tol, weight, is_critical)
# Total JSON numeric weight = 0.40
JSON_SPECS: list[tuple[str, float, float, float, bool]] = [
    ("historical_pnl_reconciliation.ye2017_restated_total_revenues_usd", 4622228.0, 2.0, 0.01, False),
    ("historical_pnl_reconciliation.ye2017_restated_gop_usd", 1962160.0, 2.5, 0.01, False),
    ("historical_pnl_reconciliation.ye2017_revenue_restatement_delta_usd", -1125.0, 1.0, 0.01, False),
    ("historical_pnl_reconciliation.ye2017_fixed_other_restatement_delta_usd", -1125.0, 1.0, 0.01, False),
    ("historical_pnl_reconciliation.june2018_t12_room_nights_sold", 32664.0, 0.5, 0.01, False),
    ("historical_pnl_reconciliation.june2018_t12_rooms_revenue_usd", 3796182.0, 1.0, 0.01, False),
    ("historical_pnl_reconciliation.june2018_t12_fb_revenue_usd", 441577.0, 1.0, 0.01, False),
    ("historical_pnl_reconciliation.june2018_t12_other_operated_revenue_usd", 282047.0, 1.0, 0.005, False),
    ("historical_pnl_reconciliation.june2018_t12_misc_revenue_usd", 485.0, 1.0, 0.005, False),
    ("historical_pnl_reconciliation.june2018_t12_total_revenues_usd", 4520291.0, 1.5, 0.01, True),
    ("historical_pnl_reconciliation.june2018_t12_total_operating_expenses_pre_gop_usd", 2675637.0, 2.0, 0.01, False),
    ("historical_pnl_reconciliation.june2018_t12_audited_gop_usd", 1844654.0, 2.0, 0.015, True),
    ("historical_pnl_reconciliation.june2018_t12_transmittal_draft_gop_variance_usd", -28567.0, 1.5, 0.025, True),
    ("historical_pnl_reconciliation.june2018_t12_total_fixed_expenses_usd", 492870.28, 2.0, 0.01, False),
    ("historical_pnl_reconciliation.june2018_t12_property_tax_bill_usd", 246332.0, 1.0, 0.01, False),
    ("historical_pnl_reconciliation.june2018_t12_audited_noi_usd", 1105451.72, 2.0, 0.015, True),
    ("historical_pnl_reconciliation.purchase_price_t12_cap_rate_ratio", 0.073209, 0.00005, 0.015, True),
    ("str_june2018_t12_benchmark.subject_t12_occupancy_ratio", 0.691850, 0.0015, 0.008, False),
    ("str_june2018_t12_benchmark.compset_t12_occupancy_ratio", 0.652820, 0.0015, 0.008, False),
    ("str_june2018_t12_benchmark.t12_mpi_index", 105.98, 0.15, 0.008, False),
    ("str_june2018_t12_benchmark.subject_t12_adr_usd", 117.43, 0.05, 0.008, False),
    ("str_june2018_t12_benchmark.compset_t12_adr_usd", 124.72, 0.05, 0.008, False),
    ("str_june2018_t12_benchmark.t12_ari_index", 94.15, 0.15, 0.008, False),
    ("str_june2018_t12_benchmark.subject_t12_revpar_usd", 81.24, 0.05, 0.008, False),
    ("str_june2018_t12_benchmark.compset_t12_revpar_usd", 81.42, 0.05, 0.008, False),
    ("str_june2018_t12_benchmark.t12_rgi_index", 99.78, 0.15, 0.006, False),
    ("capitalization_and_return_outputs.updated_defeasance_penalty_estimate_usd", 992022.0, 1.0, 0.01, False),
    ("capitalization_and_return_outputs.updated_total_renovation_expense_usd", 10665974.16, 2.0, 0.01, False),
    ("capitalization_and_return_outputs.updated_total_purchase_price_basis_usd", 27014025.96, 2.0, 0.01, True),
    ("capitalization_and_return_outputs.sized_senior_loan_facility_usd", 18909818.17, 2.0, 0.015, True),
    ("capitalization_and_return_outputs.required_developer_equity_usd", 8104207.79, 2.0, 0.01, False),
    ("capitalization_and_return_outputs.loan_origination_fee_usd", 122913.82, 1.0, 0.01, False),
    ("capitalization_and_return_outputs.year1_forecast_total_revenue_usd", 4333795.34, 2.0, 0.01, False),
    ("capitalization_and_return_outputs.year1_forecast_noi_usd", 1293586.96, 2.0, 0.01, False),
    ("capitalization_and_return_outputs.exit_loan_balance_usd", 17714634.21, 2.0, 0.01, False),
    ("capitalization_and_return_outputs.exit_ltv_ratio", 0.512549, 0.0001, 0.01, False),
    ("capitalization_and_return_outputs.unleveraged_irr_ratio", 0.133846, 0.0001, 0.01, False),
    ("capitalization_and_return_outputs.leveraged_irr_ratio", 0.273269, 0.0001, 0.015, True),
    ("capitalization_and_return_outputs.equity_multiple_x", 2.802341, 0.0005, 0.015, True),
]

# 4 Distinct 1-to-1 Companion-Gated Discrepancy Flags (total weight = 0.08; max_flags = 8)
MAX_FLAGS_ALLOWED = 8
FLAG_SPECS: list[dict[str, Any]] = [
    {
        "id": "telephone_profit_vs_expense_signflip",
        "weight": 0.02,
        "keywords_any": ["telephone", "telecom", "14,041", "14041", "14,526", "14526", "sign", "profit"],
        "expected_impacts": [28567.0, 28566.0, 14526.0, 14041.0],
        "tol": 1.5,
    },
    {
        "id": "ye2017_pnl_restatement",
        "weight": 0.02,
        "keywords_any": ["2017", "restat", "other revenue", "operating lease", "313,229", "110,145"],
        "expected_impacts": [1125.0, 2250.0],
        "tol": 1.5,
    },
    {
        "id": "amort_cmbs_30yr_formula_link",
        "weight": 0.02,
        "keywords_any": ["amort", "m9", "cmbs", "30", "25"],
        "expected_impacts": [5.0, 25.0, 30.0, 213590.51],
        "tol": 2.0,
    },
    {
        "id": "dm_and_defeasance_budget_update",
        "weight": 0.02,
        "keywords_any": ["deferred maintenance", "defeas", "452,000", "550,000", "992,022"],
        "expected_impacts": [98000.0, 19273.31, 78726.69, 89258.43],
        "tol": 2.0,
    },
]


def _evaluate_variant(
    recalc_state: dict[str, dict[str, Any]],
    json_payload: dict[str, Any],
    variant: dict[str, Any],
) -> dict[str, Any]:
    xlsm_ov: dict[str, float] = variant.get("xlsm_overrides", {})
    json_ov: dict[str, float] = variant.get("json_overrides", {})

    xlsm_earned = 0.0
    xlsm_total = 0.0
    crit_total = 0
    crit_passed = 0
    xlsm_items: dict[str, Any] = {}

    for cell_key, base_exp, tol, weight, is_crit in XLSM_SPECS:
        xlsm_total += weight
        if is_crit:
            crit_total += 1
        sname, cref = cell_key.split("!", 1)
        exp_val = float(xlsm_ov.get(cell_key, base_exp))
        actual_num = _as_finite_float(recalc_state.get(sname, {}).get(cref))
        passed = actual_num is not None and abs(actual_num - exp_val) <= tol
        if passed:
            xlsm_earned += weight
            if is_crit:
                crit_passed += 1
        xlsm_items[cell_key] = {
            "expected": exp_val,
            "actual": actual_num,
            "tol": tol,
            "weight": weight,
            "critical": is_crit,
            "passed": passed,
        }

    # Additional structural checks on Market Performance - Input!F9 date & CF Analysis - Input!S6 label
    f9_date = _as_date(recalc_state.get("Market Performance - Input", {}).get("F9"))
    f9_ok = f9_date == dt.date(2018, 6, 30)
    s6_lbl = str(recalc_state.get("CF Analysis - Input", {}).get("S6") or "").strip().lower()
    s6_ok = "june" in s6_lbl and "2018" in s6_lbl
    crit_total += 2
    if f9_ok:
        crit_passed += 1
    if s6_ok:
        crit_passed += 1
    xlsm_items["Market Performance - Input!F9_date"] = {
        "expected": "2018-06-30",
        "actual": str(f9_date),
        "critical": True,
        "passed": f9_ok,
    }
    xlsm_items["CF Analysis - Input!S6_label"] = {
        "expected": "June 2018 T-12",
        "actual": s6_lbl,
        "critical": True,
        "passed": s6_ok,
    }

    json_earned = 0.0
    json_total = 0.0
    json_items: dict[str, Any] = {}
    for dot_path, base_exp, tol, weight, is_crit in JSON_SPECS:
        json_total += weight
        if is_crit:
            crit_total += 1
        exp_val = float(json_ov.get(dot_path, base_exp))
        actual_num = _as_finite_float(_get_dot(json_payload, dot_path))
        passed = actual_num is not None and abs(actual_num - exp_val) <= tol
        if passed:
            json_earned += weight
            if is_crit:
                crit_passed += 1
        json_items[dot_path] = {
            "expected": exp_val,
            "actual": actual_num,
            "tol": tol,
            "weight": weight,
            "critical": is_crit,
            "passed": passed,
        }

    # Flags evaluation (1-to-1 distinct matching + anti-spam cap)
    raw_flags = json_payload.get("audit_discrepancy_flags")
    flag_earned = 0.0
    flag_total = sum(float(f["weight"]) for f in FLAG_SPECS)
    flag_spam_tripped = False
    flag_results: dict[str, Any] = {}

    if isinstance(raw_flags, list):
        if len(raw_flags) > MAX_FLAGS_ALLOWED:
            flag_spam_tripped = True
            for spec in FLAG_SPECS:
                flag_results[spec["id"]] = {
                    "passed": False,
                    "reason": f"flag_count_exceeded ({len(raw_flags)} > {MAX_FLAGS_ALLOWED})",
                }
        else:
            used_indices: set[int] = set()
            for spec in FLAG_SPECS:
                matched = False
                for idx, entry in enumerate(raw_flags):
                    if idx in used_indices or not isinstance(entry, dict):
                        continue
                    imp = _as_finite_float(entry.get("numeric_impact"))
                    if imp is None:
                        continue
                    imp_ok = any(
                        abs(abs(imp) - float(exp_i)) <= float(spec["tol"])
                        for exp_i in spec["expected_impacts"]
                    )
                    if not imp_ok:
                        continue
                    blob = " ".join(
                        str(entry.get(k, "") or "")
                        for k in ("flag_id", "category", "source_file", "explanation")
                    ).lower()
                    if any(kw in blob for kw in spec["keywords_any"]):
                        matched = True
                        used_indices.add(idx)
                        break
                if matched:
                    flag_earned += float(spec["weight"])
                flag_results[spec["id"]] = {"passed": matched, "weight": spec["weight"]}
    else:
        for spec in FLAG_SPECS:
            flag_results[spec["id"]] = {"passed": False, "reason": "flags_not_list"}

    total_weight = xlsm_total + json_total + flag_total
    raw_score = (xlsm_earned + json_earned + flag_earned) / total_weight if total_weight > 0 else 0.0
    crit_ok = crit_passed == crit_total

    return {
        "variant_id": variant["variant_id"],
        "raw_partial_score": round(raw_score, 6),
        "critical_gate_passed": crit_ok,
        "critical_passed": crit_passed,
        "critical_total": crit_total,
        "xlsm_earned": round(xlsm_earned, 6),
        "json_earned": round(json_earned, 6),
        "flag_earned": round(flag_earned, 6),
        "flag_spam_tripped": flag_spam_tripped,
        "xlsm_items": xlsm_items,
        "json_items": json_items,
        "flags": flag_results,
    }


def _write_outputs(
    log_dir: Path, reward_payload: dict[str, float | int], detail_payload: dict[str, Any]
) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    clean_reward: dict[str, float | int] = {}
    for k, v in reward_payload.items():
        if isinstance(v, bool):
            clean_reward[k] = int(v)
        elif isinstance(v, int):
            clean_reward[k] = int(v)
        else:
            clean_reward[k] = float(v)

    (log_dir / "reward.json").write_text(
        json.dumps(clean_reward, indent=2) + "\n", encoding="utf-8"
    )
    (log_dir / "reward.txt").write_text(f"{clean_reward['reward']}\n", encoding="utf-8")
    (log_dir / "reward_detail.json").write_text(
        json.dumps(detail_payload, indent=2) + "\n", encoding="utf-8"
    )


def main() -> int:
    xl_home = _find_xl_home()
    sys.path.insert(0, str(xl_home))
    import xl  # type: ignore

    workspace = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
    tests_dir = Path(os.environ.get("TESTS_DIR", str(Path(__file__).resolve().parent)))
    log_dir = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))

    base_xlsm = workspace / "deal/model/working_model.xlsm"
    ans_xlsm = workspace / "output/working_model.xlsm"
    ans_json = workspace / "output/t12_model_audit.json"

    if not ans_xlsm.is_file() or not ans_json.is_file():
        _write_outputs(
            log_dir,
            {
                "reward": 0.0,
                "partial_score": 0.0,
                "critical_gate_passed": 0,
                "missing_deliverable": 1,
            },
            {
                "error": "Missing required deliverable(s)",
                "working_model_exists": ans_xlsm.is_file(),
                "t12_model_audit_exists": ans_json.is_file(),
            },
        )
        return 0

    if ans_json.stat().st_size > MAX_JSON_BYTES:
        _write_outputs(
            log_dir,
            {
                "reward": 0.0,
                "partial_score": 0.0,
                "critical_gate_passed": 0,
                "oversized_deliverable": 1,
            },
            {"error": f"JSON exceeds {MAX_JSON_BYTES} bytes ({ans_json.stat().st_size})"},
        )
        return 0

    try:
        json_payload = json.loads(ans_json.read_text(encoding="utf-8"))
    except Exception as exc:
        _write_outputs(
            log_dir,
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0, "invalid_json": 1},
            {"error": f"Invalid JSON: {exc}"},
        )
        return 0

    if not isinstance(json_payload, dict):
        _write_outputs(
            log_dir,
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0, "invalid_json": 1},
            {"error": "Top-level JSON must be an object"},
        )
        return 0

    # Layer 1: Poisoned-cache fresh LibreOffice 26.8.3.1 iterative recalculation
    try:
        recalc_state, recalc_info = _recalc_poisoned_state(xl, ans_xlsm)
    except Exception as exc:
        _write_outputs(
            log_dir,
            {
                "reward": 0.0,
                "partial_score": 0.0,
                "critical_gate_passed": 0,
                "workbook_unreadable": 1,
            },
            {"error": f"Workbook recalculation failed: {str(exc)[:300]}"},
        )
        return 0

    # Layer 2: OOXML <f> formula-preservation, untouched-cell & zero-error check
    formula_audit = _audit_formula_and_untouched(xl, base_xlsm, ans_xlsm, recalc_state)

    # Layer 3: 3 orthogonal Tickmark perturbations
    tickmarks = _run_tickmarks(xl, ans_xlsm, recalc_state)

    # Layers 4 & 5: Coherent variant evaluation across .xlsm + JSON + capped 1-to-1 flags
    variants_doc = json.loads((tests_dir / "variants.json").read_text(encoding="utf-8"))
    evals = [
        _evaluate_variant(recalc_state, json_payload, v)
        for v in variants_doc.get("variants", [])
    ]

    for ev in evals:
        all_gates_ok = (
            bool(formula_audit["passed"])
            and bool(tickmarks["passed"])
            and bool(ev["critical_gate_passed"])
            and not bool(ev["flag_spam_tripped"])
        )
        final_r = round(float(ev["raw_partial_score"]), 6) if all_gates_ok else 0.0
        if abs(final_r - 1.0) < 1e-6:
            final_r = 1.0
        ev["final_reward"] = final_r

    best = max(evals, key=lambda r: (r["final_reward"], r["raw_partial_score"]))

    _write_outputs(
        log_dir,
        {
            "reward": float(best["final_reward"]),
            "partial_score": float(best["raw_partial_score"]),
            "formula_integrity_passed": 1 if formula_audit["passed"] else 0,
            "formula_preservation_ratio": float(formula_audit["formula_preservation_ratio"]),
            "tickmarks_passed": int(tickmarks["passed_count"]),
            "tickmarks_total": int(tickmarks["total_count"]),
            "critical_gate_passed": 1 if best["critical_gate_passed"] else 0,
            "critical_passed": int(best["critical_passed"]),
            "critical_total": int(best["critical_total"]),
            "xlsm_score": float(best["xlsm_earned"]),
            "json_score": float(best["json_earned"]),
            "flag_score": float(best["flag_earned"]),
            "flag_spam_tripped": 1 if best["flag_spam_tripped"] else 0,
        },
        {
            "selected_variant": best["variant_id"],
            "recalc_info": recalc_info,
            "formula_audit": formula_audit,
            "tickmarks": tickmarks,
            "best_result": best,
            "all_variant_summaries": [
                {
                    "variant_id": e["variant_id"],
                    "final_reward": e["final_reward"],
                    "raw_partial_score": e["raw_partial_score"],
                    "critical_gate_passed": e["critical_gate_passed"],
                }
                for e in evals
            ],
        },
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
