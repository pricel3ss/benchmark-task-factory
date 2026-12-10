#!/usr/bin/env python3
"""6-layer deterministic verifier for knox-exit-01-dst-syndication-rollforward.

Layers:
  1. Macro preservation (xl/vbaProject.bin intact inside .xlsm) + poisoned-cache iterative headless
     LibreOffice recalculation (xl.recalculate(..., iterate=True)) on a throwaway copy.
  2. XML <f> formula-integrity check: >= 74,000 workbook formulas preserved + explicit <f> tags on
     38 required calculated cells across Assumptions, Ameris Carry, Reserve Schedule,
     Market Performance - Input, MT & AMF Inputs, and Inv Analysis, plus untouched P&L check.
  3. Exact converged .xlsm values across all 8 active structuring schedules (numeric + "PASS").
  4. 3 orthogonal Tickmark live-model perturbations (each recalculated with iterate=True):
     - Perturbation A ('Assumptions'!D9 Purchase Price $33.85M -> $35.00M): tests circular Ameris Carry
       convergence ($315,201.95 -> $351,495.74), Upfront Load ($4,264,796.93), Total Equity ($44,194,786.83),
       and Disposition Fee Check flip ("PASS" -> "FAIL")!
     - Perturbation B ('Assumptions'!B62 Exit Cap 8.50% -> 9.50%): tests Year-10 Terminal Value drop
       ($39,271,676.73), negative Net Return of Capital (-$2,870,745.53), and "PASS" -> "FAIL" flip!
     - Perturbation C ('Market Performance - Input'!V86 Unavailability 2.0 -> 4.0 months): tests Year-3
       Displaced Occupancy drop (0.683767 -> 0.622534), Year-3 NOI drop ($2,297,526.51), and IRR cascade!
  5. Structured JSON DST structuring & Cadence 5th Amendment prepayment audit accuracy.
  6. Companion-gated structuring_and_covenant_flags & syndication_gate_recommendation check.
"""
from __future__ import annotations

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

WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
OUT_XLSM = WORKSPACE / "output/TAP_Knoxville_DST_Model_2024_09.xlsm"
OUT_JSON = WORKSPACE / "output/dst_syndication_memo.json"
SRC_DRAFT = WORKSPACE / "dataroom/Asset Sale/00. Archive/DST/TAP - Knoxville, TN - DST Working Draft (2024 09).xlsm"

XL_HOME = os.environ.get("XL_HOME", "/opt/xl")
if not Path(XL_HOME).is_dir():
    for cand in (
        WORKSPACE / "tools/xl",
        Path(__file__).resolve().parent.parent / "environment/tools/xl",
    ):
        if cand.is_dir():
            XL_HOME = str(cand)
            break
sys.path.insert(0, XL_HOME)
import xl  # type: ignore  # noqa: E402


REQUIRED_FORMULA_CELLS: list[tuple[str, str]] = [
    ("Assumptions", "D10"),
    ("Assumptions", "D16"),
    ("Assumptions", "D17"),
    ("Assumptions", "D22"),
    ("Assumptions", "D24"),
    ("Assumptions", "E24"),
    ("Assumptions", "E34"),
    ("Assumptions", "E35"),
    ("Assumptions", "E38"),
    ("Assumptions", "E45"),
    ("Assumptions", "E53"),
    ("Assumptions", "E54"),
    ("Assumptions", "E55"),
    ("Assumptions", "C61"),
    ("Assumptions", "C62"),
    ("Assumptions", "I62"),
    ("Ameris Carry", "D4"),
    ("Ameris Carry", "D5"),
    ("Ameris Carry", "D6"),
    ("Ameris Carry", "I7"),
    ("Ameris Carry", "G20"),
    ("Ameris Carry", "D22"),
    ("Ameris Carry", "F22"),
    ("Ameris Carry", "I22"),
    ("Ameris Carry", "D25"),
    ("Ameris Carry", "D26"),
    ("Ameris Carry", "D28"),
    ("Ameris Carry", "D29"),
    ("Reserve Schedule", "B9"),
    ("Reserve Schedule", "D21"),
    ("Reserve Schedule", "D13"),
    ("Reserve Schedule", "K13"),
    ("Reserve Schedule", "K15"),
    ("Market Performance - Input", "T64"),
    ("Market Performance - Input", "T65"),
    ("Market Performance - Input", "V87"),
    ("Market Performance - Input", "V88"),
    ("Market Performance - Input", "V89"),
    ("Market Performance - Input", "V90"),
    ("MT & AMF Inputs", "M11"),
    ("MT & AMF Inputs", "M12"),
    ("MT & AMF Inputs", "M14"),
    ("MT & AMF Inputs", "M15"),
    ("Inv Analysis", "M25"),
    ("Inv Analysis", "M29"),
    ("Inv Analysis", "M30"),
    ("Inv Analysis", "C39"),
    ("Inv Analysis", "C40"),
    ("Inv Analysis", "P41"),
    ("Inv Analysis", "C43"),
    ("Inv Analysis", "C44"),
    ("Inv Analysis", "C46"),
]

EXPECTED_XLSM_NUMERIC: dict[tuple[str, str], tuple[float, float]] = {
    ("Scenarios", "E16"): (0.0285, 1e-6),
    ("Scenarios", "E28"): (0.04, 1e-6),
    ("Scenarios", "E29"): (0.045, 1e-6),
    ("Scenarios", "E35"): (10.0, 1e-6),
    ("Assumptions", "D7"): (38000000.00, 0.50),
    ("Assumptions", "D9"): (33850000.00, 0.50),
    ("Assumptions", "D10"): (315201.95, 1.00),
    ("Assumptions", "D11"): (2175000.00, 0.50),
    ("Assumptions", "D16"): (964725.00, 0.50),
    ("Assumptions", "D17"): (450047.21, 0.50),
    ("Assumptions", "D20"): (0.00, 0.05),
    ("Assumptions", "D21"): (275000.00, 0.50),
    ("Assumptions", "B22"): (0.0965, 1e-6),
    ("Assumptions", "D22"): (4133956.84, 1.00),
    ("Assumptions", "D24"): (42838931.01, 2.00),
    ("Assumptions", "E24"): (329530.24, 0.10),
    ("Assumptions", "E26"): (45566.0, 1e-3),
    ("Assumptions", "E27"): (45627.0, 1e-3),
    ("Assumptions", "B62"): (0.085, 1e-6),
    ("Assumptions", "C61"): (3730809.29, 1.00),
    ("Assumptions", "C62"): (43891873.99, 2.00),
    ("Assumptions", "I62"): (1518441.87, 2.00),
    ("Ameris Carry", "I5"): (0.0825, 1e-6),
    ("Ameris Carry", "I6"): (0.10, 1e-6),
    ("Ameris Carry", "D4"): (31761224.25, 2.00),
    ("Ameris Carry", "D5"): (3529024.92, 1.00),
    ("Ameris Carry", "D22"): (876376.58, 1.50),
    ("Ameris Carry", "F22"): (220564.06, 1.00),
    ("Ameris Carry", "I22"): (876738.69, 1.50),
    ("Ameris Carry", "D29"): (315201.95, 1.00),
    ("Reserve Schedule", "B9"): (2450000.00, 0.50),
    ("Reserve Schedule", "D21"): (2860000.00, 0.50),
    ("Reserve Schedule", "D13"): (316420.60, 1.00),
    ("Reserve Schedule", "K13"): (3286544.05, 1.50),
    ("5 YR CF Analysis", "AF49"): (0.015, 1e-6),
    ("Market Performance - Input", "V86"): (2.0, 1e-6),
    ("Market Performance - Input", "V90"): (0.683767, 1.5e-5),
    ("MT & AMF Inputs", "E14"): (0.004, 1e-6),
    ("MT & AMF Inputs", "L14"): (0.0325, 1e-6),
    ("MT & AMF Inputs", "M14"): (0.02, 1e-6),
    ("MT & AMF Inputs", "M15"): (0.02, 1e-6),
    ("MT & AMF Inputs", "C7"): (2570705.61, 1.50),
    ("MT & AMF Inputs", "C8"): (0.060009, 1.5e-5),
    ("Inv Analysis", "M25"): (43891873.99, 2.00),
    ("Inv Analysis", "M29"): (-2194593.70, 1.50),
    ("Inv Analysis", "M30"): (2660092.59, 1.50),
    ("Inv Analysis", "C39"): (0.066803, 1.5e-5),
    ("Inv Analysis", "P41"): (1.662438, 1.5e-4),
    ("Inv Analysis", "C43"): (1518441.87, 2.00),
    ("Inv Analysis", "C44"): (1316756.22, 1.50),
}

ALLOWED_FLAGS = {
    "AFFILIATE_DST_PREPAYMENT_MAKEWHOLE_EXPOSURE",
    "BONA_FIDE_THIRD_PARTY_MAKEWHOLE_WAIVER_APPLIES",
    "CIRCULAR_BRIDGE_CARRY_CAPITALIZATION_LOOP",
    "LEGACY_UNREFERENCED_SHEETS_CONTAIN_REF_ERRORS",
    "SUBORDINATE_DISPOSITION_FEE_HURDLE_CLEARED",
    "SUBORDINATE_DISPOSITION_FEE_HURDLE_FAILED",
    "YEAR3_RENOVATION_DISPLACEMENT_AND_FEE_SCULPT",
    "ZERO_UPFRONT_TRUST_RESERVE_STRUCTURE",
}

EXPECTED_FLAGS = {
    "AFFILIATE_DST_PREPAYMENT_MAKEWHOLE_EXPOSURE",
    "CIRCULAR_BRIDGE_CARRY_CAPITALIZATION_LOOP",
    "LEGACY_UNREFERENCED_SHEETS_CONTAIN_REF_ERRORS",
    "SUBORDINATE_DISPOSITION_FEE_HURDLE_CLEARED",
    "YEAR3_RENOVATION_DISPLACEMENT_AND_FEE_SCULPT",
}


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def close_num(got: Any, expected: float, tol: float) -> bool:
    return is_num(got) and abs(float(got) - expected) <= tol


def norm_str(v: Any) -> str:
    if not isinstance(v, str):
        return ""
    return re.sub(r"\s+", " ", v).strip()


def write_results(numeric: dict[str, float | int], detail: dict[str, Any]) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    clean_numeric: dict[str, float | int] = {}
    for k, v in numeric.items():
        if isinstance(v, bool):
            clean_numeric[k] = int(v)
        elif isinstance(v, int):
            clean_numeric[k] = v
        else:
            clean_numeric[k] = float(v)
    (LOG_DIR / "reward.json").write_text(json.dumps(clean_numeric, indent=2) + "\n", encoding="utf-8")
    (LOG_DIR / "reward_detail.json").write_text(
        json.dumps({"numeric": clean_numeric, "detail": detail}, indent=2) + "\n",
        encoding="utf-8",
    )
    (LOG_DIR / "reward.txt").write_text(f"{clean_numeric['reward']}\n", encoding="utf-8")
    print(json.dumps(clean_numeric, indent=2))


def has_vba_project(xlsm_path: Path) -> bool:
    try:
        with zipfile.ZipFile(xlsm_path, "r") as zf:
            return any(name.lower().endswith("vbaproject.bin") for name in zf.namelist())
    except Exception:
        return False


def poison_and_recalc_iter(xlsm_path: Path) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, str]], int, dict[str, Any]]:
    with tempfile.TemporaryDirectory(prefix="grade_exit01_") as td:
        tmp_xlsm = Path(td) / "poisoned.xlsm"
        shutil.copy2(xlsm_path, tmp_xlsm)
        book = xl.Book(tmp_xlsm)
        req_sheets = (
            "Scenarios",
            "Assumptions",
            "Ameris Carry",
            "Reserve Schedule",
            "5 YR CF Analysis",
            "Market Performance - Input",
            "MT & AMF Inputs",
            "Inv Analysis",
            "Comp Analysis",
        )
        for rs in req_sheets:
            if rs not in book.sheets:
                raise RuntimeError(f"Missing required sheet {rs!r}")

        # Poison cached <v> on all active formula cells using a positive distinct value so circular XIRR/carry converges cleanly
        poison_sheets = (
            "Scenarios",
            "Assumptions",
            "Ameris Carry",
            "Reserve Schedule",
            "Market Performance - Input",
            "MT & AMF Inputs",
            "Inv Analysis",
        )
        poison_map: dict[str, dict[tuple[int, int], float]] = {}
        for s in poison_sheets:
            pm = {pos: 12345.67 for pos, rec in book.cells(s).items() if rec["f"] is not None}
            if pm:
                poison_map[s] = pm
        if poison_map:
            book.store_results(poison_map)
            book.save(tmp_xlsm)

        results, info = xl.recalculate(tmp_xlsm, iterate=True)
        reloaded = xl.Book(tmp_xlsm)
        vals_out: dict[str, dict[str, Any]] = {}
        forms_out: dict[str, dict[str, str]] = {}
        tot_formulas = 0
        for s in reloaded.sheets:
            calc = results.get(s, {})
            sv: dict[str, Any] = {}
            sf: dict[str, str] = {}
            for pos, rec in reloaded.cells(s).items():
                ref = xl.a1(*pos)
                if rec["f"] is not None:
                    tot_formulas += 1
                    sf[ref] = rec["f"]
                    sv[ref] = calc.get(pos)
                else:
                    sv[ref] = xl.stored(rec)
            vals_out[s] = sv
            forms_out[s] = sf
        return vals_out, forms_out, tot_formulas, info


def main() -> None:
    numeric: dict[str, float | int] = {
        "reward": 0.0,
        "partial_score": 0.0,
        "gate_vba_and_formula_integrity": 0,
        "gate_workbook_values": 0,
        "gate_tickmark_perturbations": 0,
        "gate_json_audit": 0,
        "gate_governance_and_flags": 0,
    }
    detail: dict[str, Any] = {}

    if not OUT_XLSM.is_file() or not OUT_JSON.is_file():
        detail["fatal"] = f"Missing deliverable(s): xlsm={OUT_XLSM.is_file()}, json={OUT_JSON.is_file()}"
        write_results(numeric, detail)
        return

    try:
        raw_json = OUT_JSON.read_text(encoding="utf-8")
        if len(raw_json) > 200_000:
            detail["fatal"] = "JSON deliverable exceeds 200 KB anti-dump limit"
            write_results(numeric, detail)
            return
        doc = json.loads(raw_json)
    except Exception as exc:
        detail["fatal"] = f"Invalid JSON: {exc}"
        write_results(numeric, detail)
        return

    if not isinstance(doc, dict):
        detail["fatal"] = "Top-level JSON must be an object"
        write_results(numeric, detail)
        return

    vba_ok = has_vba_project(OUT_XLSM)

    try:
        wb_vals, wb_forms, tot_formulas, recalc_info = poison_and_recalc_iter(OUT_XLSM)
    except Exception as exc:
        detail["fatal"] = f"Workbook recalculation failed: {exc}"
        write_results(numeric, detail)
        return

    # Gate 1: VBA preservation + >=74,000 formulas + 52 required <f> cells + untouched Comp Analysis actuals
    missing_formulas = [f"{s}!{c}" for s, c in REQUIRED_FORMULA_CELLS if not wb_forms.get(s, {}).get(c)]
    d10_f = (wb_forms.get("Assumptions", {}).get("D10") or "").upper()
    d21_f = (wb_forms.get("Reserve Schedule", {}).get("D21") or "").upper()
    c46_f = (wb_forms.get("Inv Analysis", {}).get("C46") or "").upper()
    avg_mt_ok = all(
        "AVERAGE(" in (wb_forms.get("MT & AMF Inputs", {}).get(c) or "").upper()
        for c in ("M11", "M12", "M14", "M15")
    )
    semantic_f_ok = (
        ("AMERIS CARRY" in d10_f)
        and ("ASSUMPTIONS" in d21_f or "E5" in d21_f or "$E$5" in d21_f)
        and ("IF(" in c46_f)
        and avg_mt_ok
    )

    # Active core sheets must have zero #REF! / #NAME? / #VALUE! / #NUM! / #N/A errors
    # (0%-LTV DSCR rows carry #DIV/0! by design, and 10 YR CF Analysis!D94 is a pre-existing legacy Reserve check with SUM(#REF!)),
    # and none of the 52 REQUIRED_FORMULA_CELLS may evaluate to any error dict.
    active_clean_sheets = ("Scenarios", "Assumptions", "Reserve Schedule", "5 YR CF Analysis", "10 YR CF Analysis", "MT & AMF Inputs", "Inv Analysis")
    active_errors = [
        f"{s}!{c}:{v['error']}"
        for s in active_clean_sheets
        for c, v in wb_vals.get(s, {}).items()
        if (s, c) != ("10 YR CF Analysis", "D94")
        and isinstance(v, dict)
        and v.get("error") in ("#REF!", "#NAME?", "#VALUE!", "#NUM!", "#N/A")
    ] + [
        f"{s}!{c}:{wb_vals.get(s, {}).get(c)['error']}"
        for s, c in REQUIRED_FORMULA_CELLS
        if isinstance(wb_vals.get(s, {}).get(c), dict) and "error" in wb_vals.get(s, {}).get(c)
    ]

    untouched_bad: list[str] = []
    altered_untouched_f: list[str] = []
    editable_formula_cells = {
        ("Assumptions", "D10"),
        ("Assumptions", "I62"),
        ("Reserve Schedule", "D21"),
        ("MT & AMF Inputs", "M11"),
        ("MT & AMF Inputs", "M12"),
        ("MT & AMF Inputs", "M14"),
        ("MT & AMF Inputs", "M15"),
        ("Inv Analysis", "C43"),
        ("Inv Analysis", "C44"),
        ("Inv Analysis", "C46"),
    }
    def _norm_f(f_txt: str) -> str:
        return re.sub(r"\s+", "", f_txt.lstrip("=")).replace("_xlfn.", "").replace("_XLFN.", "").upper()

    draft_cand = SRC_DRAFT if SRC_DRAFT.is_file() else (Path(__file__).resolve().parent.parent / "environment/dataroom/Asset Sale/00. Archive/DST/TAP - Knoxville, TN - DST Working Draft (2024 09).xlsm")
    if draft_cand.is_file():
        b_draft = xl.Book(draft_cand)
        for pos, rec in b_draft.cells("Comp Analysis").items():
            if rec["f"] is None:
                ref = xl.a1(*pos)
                orig_v = xl.stored(rec)
                got_v = wb_vals["Comp Analysis"].get(ref)
                if is_num(orig_v) and not close_num(got_v, float(orig_v), 0.02):
                    untouched_bad.append(f"Comp Analysis!{ref}")
        for sname in b_draft.sheets:
            ans_s_forms = wb_forms.get(sname, {})
            for pos, rec in b_draft.cells(sname).items():
                if rec["f"] is None:
                    continue
                ref = xl.a1(*pos)
                if (sname, ref) in editable_formula_cells:
                    continue
                got_f = ans_s_forms.get(ref)
                if got_f is None or _norm_f(got_f) != _norm_f(rec["f"]):
                    altered_untouched_f.append(f"{sname}!{ref}")

    g1_ok = (
        vba_ok
        and (tot_formulas >= 74000)
        and (len(missing_formulas) == 0)
        and semantic_f_ok
        and (len(active_errors) == 0)
        and (len(untouched_bad) == 0)
        and (len(altered_untouched_f) == 0)
    )
    numeric["gate_vba_and_formula_integrity"] = int(g1_ok)
    detail["gate_vba_and_formula_integrity"] = {
        "ok": g1_ok,
        "vba_preserved": vba_ok,
        "total_formula_cells": tot_formulas,
        "missing_formulas": missing_formulas[:15],
        "semantic_formulas_ok": semantic_f_ok,
        "active_sheet_errors": active_errors[:10],
        "untouched_bad": untouched_bad[:10],
        "altered_untouched_formulas": altered_untouched_f[:10],
        "recalc_seconds": recalc_info.get("seconds"),
    }

    # Gate 2: Poisoned-cache iteratively converged .xlsm values
    val_mismatches: dict[str, Any] = {}
    for (sname, cref), (exp_v, tol) in EXPECTED_XLSM_NUMERIC.items():
        got_v = wb_vals.get(sname, {}).get(cref)
        if not close_num(got_v, exp_v, tol):
            val_mismatches[f"{sname}!{cref}"] = {"got": got_v, "expected": exp_v}

    got_c46 = norm_str(wb_vals.get("Inv Analysis", {}).get("C46"))
    if got_c46 != "PASS":
        val_mismatches["Inv Analysis!C46"] = {"got": got_c46, "expected": "PASS"}

    g2_ok = len(val_mismatches) == 0
    numeric["gate_workbook_values"] = int(g2_ok)
    detail["gate_workbook_values"] = {"ok": g2_ok, "mismatches": val_mismatches}

    # Gate 3: 3 Orthogonal Tickmark Live-Model Perturbations
    pert_specs = [
        {
            "name": "purchase_price_35m_circular_carry_and_gate_flip",
            "edits": [("Assumptions", "D9", 35000000.0)],
            "expected_num": {
                ("Ameris Carry", "D29"): (351495.74, 2.50),
                ("Assumptions", "D22"): (4264796.93, 2.50),
                ("Assumptions", "D24"): (44194786.83, 4.00),
                ("Inv Analysis", "C43"): (162586.05, 4.00),
            },
            "expected_str": {("Inv Analysis", "C46"): "FAIL"},
        },
        {
            "name": "exit_cap_950bps_subordinate_fee_fail",
            "edits": [("Assumptions", "B62", 0.095)],
            "expected_num": {
                ("Inv Analysis", "M25"): (39271676.73, 3.00),
                ("Inv Analysis", "C39"): (0.058913, 3e-5),
                ("Inv Analysis", "C43"): (-2870745.53, 4.00),
                ("Inv Analysis", "C44"): (1178150.30, 2.50),
            },
            "expected_str": {("Inv Analysis", "C46"): "FAIL"},
        },
        {
            "name": "year3_unavailability_4_months_displacement_cascade",
            "edits": [("Market Performance - Input", "V86", 4.0)],
            "expected_num": {
                ("Market Performance - Input", "V90"): (0.622534, 2e-5),
                ("Assumptions", "S23"): (2297526.51, 3.00),
                ("Inv Analysis", "C39"): (0.065776, 3e-5),
            },
            "expected_str": {("Inv Analysis", "C46"): "PASS"},
        },
    ]

    pert_results: dict[str, Any] = {}
    g3_ok = True
    for pert in pert_specs:
        pname = pert["name"]
        try:
            with tempfile.TemporaryDirectory(prefix=f"pert01_{pname}_") as td:
                p_xlsm = Path(td) / "perturbed.xlsm"
                shutil.copy2(OUT_XLSM, p_xlsm)
                pbook = xl.Book(p_xlsm)
                per_sheet: dict[str, dict[tuple[int, int], tuple[str, float]]] = {}
                for sname, cref, new_v in pert["edits"]:
                    _, ci, ri, _, _ = xl.split_ref(f"'{sname}'!{cref}")
                    per_sheet.setdefault(sname, {})[(ci, ri)] = ("n", new_v)
                for sname, sedits in per_sheet.items():
                    pbook.set_cells(sname, sedits)
                pbook.save(p_xlsm)
                p_vals, _, _, _ = poison_and_recalc_iter(p_xlsm)
                bad: dict[str, Any] = {}
                for (sname, cref), (exp_v, tol) in pert["expected_num"].items():
                    got_p = p_vals.get(sname, {}).get(cref)
                    if not close_num(got_p, exp_v, tol):
                        bad[f"{sname}!{cref}"] = {"got": got_p, "expected": exp_v}
                for (sname, cref), exp_s in pert["expected_str"].items():
                    got_s = norm_str(p_vals.get(sname, {}).get(cref))
                    if got_s != exp_s:
                        bad[f"{sname}!{cref}"] = {"got": got_s, "expected": exp_s}
                pok = len(bad) == 0
                pert_results[pname] = {"ok": pok, "mismatches": bad}
                if not pok:
                    g3_ok = False
        except Exception as exc:
            pert_results[pname] = {"ok": False, "error": str(exc)}
            g3_ok = False

    numeric["gate_tickmark_perturbations"] = int(g3_ok)
    detail["gate_tickmark_perturbations"] = {"ok": g3_ok, "perturbations": pert_results}

    # Gate 4: Structured JSON audit accuracy & cross-artifact consistency
    s1 = doc.get("capitalization_and_bridge_carry") if isinstance(doc.get("capitalization_and_bridge_carry"), dict) else {}
    s2 = doc.get("operations_reserves_and_fee_sculpting") if isinstance(doc.get("operations_reserves_and_fee_sculpting"), dict) else {}
    s3 = doc.get("terminal_exit_and_subordinate_fee_gate") if isinstance(doc.get("terminal_exit_and_subordinate_fee_gate"), dict) else {}
    s4 = doc.get("fund_ii_debt_prepayment_and_model_audit") if isinstance(doc.get("fund_ii_debt_prepayment_and_model_audit"), dict) else {}

    g4_checks = {
        "additional_upfront_trust_reserves_usd": close_num(s1.get("additional_upfront_trust_reserves_usd"), 2175000.00, 0.50),
        "ongoing_upfront_trust_reserves_usd": close_num(s1.get("ongoing_upfront_trust_reserves_usd"), 275000.00, 0.50),
        "total_initial_trust_reserves_usd": close_num(s1.get("total_initial_trust_reserves_usd"), 2450000.00, 0.50),
        "acquisition_fee_rate_decimal": close_num(s1.get("acquisition_fee_rate_decimal"), 0.0285, 1e-6),
        "senior_bridge_initial_loan_balance_usd": close_num(s1.get("senior_bridge_initial_loan_balance_usd"), 31761224.25, 2.00),
        "sponsor_initial_cobridge_equity_usd": close_num(s1.get("sponsor_initial_cobridge_equity_usd"), 3529024.92, 1.00),
        "upfront_syndication_load_rate_decimal": close_num(s1.get("upfront_syndication_load_rate_decimal"), 0.0965, 1e-6),
        "all_in_dst_basis_per_key_usd": close_num(s1.get("all_in_dst_basis_per_key_usd"), 329530.24, 0.10),
        "year3_soft_goods_refresh_budget_usd": close_num(s2.get("year3_soft_goods_refresh_budget_usd"), 2860000.00, 0.50),
        "year3_displaced_occupancy_decimal": close_num(s2.get("year3_displaced_occupancy_decimal"), 0.683767, 1.5e-5),
        "year3_ending_trust_reserve_balance_usd": close_num(s2.get("year3_ending_trust_reserve_balance_usd"), 316420.60, 1.00),
        "year10_ending_trust_reserve_balance_usd": close_num(s2.get("year10_ending_trust_reserve_balance_usd"), 3286544.05, 1.50),
        "sculpted_10yr_avg_amf_rate_decimal": close_num(s2.get("sculpted_10yr_avg_amf_rate_decimal"), 0.02, 1e-6),
        "sculpted_10yr_avg_mt_rate_decimal": close_num(s2.get("sculpted_10yr_avg_mt_rate_decimal"), 0.02, 1e-6),
        "year1_net_investor_distribution_usd": close_num(s2.get("year1_net_investor_distribution_usd"), 2570705.61, 1.50),
        "year10_adjusted_terminal_noi_usd": close_num(s3.get("year10_adjusted_terminal_noi_usd"), 3730809.29, 1.00),
        "year10_gross_terminal_value_usd": close_num(s3.get("year10_gross_terminal_value_usd"), 43891873.99, 2.00),
        "year10_reserve_cashout_to_investors_usd": close_num(s3.get("year10_reserve_cashout_to_investors_usd"), 2660092.59, 1.50),
        "dst_investor_10yr_equity_multiple_x": close_num(s3.get("dst_investor_10yr_equity_multiple_x"), 1.662438, 1.5e-4),
        "net_return_of_capital_excess_usd": close_num(s3.get("net_return_of_capital_excess_usd"), 1518441.87, 2.00),
        "disposition_fee_hurdle_status": norm_str(s3.get("disposition_fee_hurdle_status")) == "PASS",
        "senior_loan_prepayment_makewhole_rate_decimal": close_num(s4.get("senior_loan_prepayment_makewhole_rate_decimal"), 0.01, 1e-6),
        "days_from_dst_close_to_open_prepayment_window": close_num(s4.get("days_from_dst_close_to_open_prepayment_window"), 274.0, 1e-6),
        "legacy_sheets_with_ref_errors_count": close_num(s4.get("legacy_sheets_with_ref_errors_count"), 9.0, 1e-6),
        "ties_to_xlsm_basis_per_key": is_num(wb_vals.get("Assumptions", {}).get("E24")) and close_num(s1.get("all_in_dst_basis_per_key_usd"), float(wb_vals["Assumptions"]["E24"]), 0.10),
    }

    g4_ok = all(g4_checks.values())
    numeric["gate_json_audit"] = int(g4_ok)
    detail["gate_json_audit"] = {
        "ok": g4_ok,
        "failed_checks": [k for k, ok in g4_checks.items() if not ok],
    }

    # Gate 5: Companion-gated structuring_and_covenant_flags & syndication_gate_recommendation
    raw_flags = s4.get("structuring_and_covenant_flags")
    flags_valid = isinstance(raw_flags, list) and all(isinstance(x, str) for x in raw_flags)
    got_flags = {norm_str(x) for x in raw_flags} if flags_valid else set()
    no_dup_flags = flags_valid and (len(raw_flags) == len(got_flags))
    unknown_flags = sorted(got_flags - ALLOWED_FLAGS)
    flags_exact = no_dup_flags and (not unknown_flags) and (got_flags == EXPECTED_FLAGS)
    rec_ok = norm_str(s4.get("syndication_gate_recommendation")) == "APPROVE_SYNDICATION_SUBJECT_TO_LENDER_MAKEWHOLE_WAIVER"
    g5_ok = flags_exact and rec_ok and g1_ok and g2_ok and g4_ok
    numeric["gate_governance_and_flags"] = int(g5_ok)
    detail["gate_governance_and_flags"] = {
        "ok": g5_ok,
        "flags_exact": flags_exact,
        "unknown_flags": unknown_flags,
        "missing_flags": sorted(EXPECTED_FLAGS - got_flags),
        "false_positive_flags": sorted(got_flags - EXPECTED_FLAGS),
        "recommendation_ok": rec_ok,
    }

    gates = [g1_ok, g2_ok, g3_ok, g4_ok, g5_ok]
    numeric["partial_score"] = round(sum(int(x) for x in gates) / len(gates), 4)
    numeric["reward"] = 1.0 if all(gates) else 0.0
    write_results(numeric, detail)


if __name__ == "__main__":
    main()
