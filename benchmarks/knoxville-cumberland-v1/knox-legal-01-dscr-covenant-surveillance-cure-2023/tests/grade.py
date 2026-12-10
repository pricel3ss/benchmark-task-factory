#!/usr/bin/env python3
"""Deterministic hybrid (.xlsx + .json) verifier for knox-legal-01-dscr-covenant-surveillance-cure-2023."""
from __future__ import annotations

import io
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
OUT_XLSX = WORKSPACE / "output/dscr_surveillance_schedule.xlsx"
OUT_JSON = WORKSPACE / "output/covenant_compliance_audit.json"
HERE = Path(__file__).resolve().parent

for cand in [
    Path(os.environ.get("XL_HOME", "/opt/xl")),
    HERE.parent / "environment/tools/xl",
    HERE.parent.parent.parent / "lender-deals-v1/_shared/xl",
]:
    if (cand / "xl.py").is_file():
        sys.path.insert(0, str(cand))
        break

ALLOWED_FLAGS = {
    "NONOP_DEBT_FORGIVENESS_CREDIT_IN_PNL",
    "PNL_MGMT_FEE_BELOW_CONTRACTUAL_RATE",
    "PNL_RESERVE_ON_TOTAL_REV_VS_ROOM_REV",
    "PNL_ROW_INDEX_SHIFT_ACROSS_YEARS",
    "OPERATING_KEY_COUNT_MISMATCH_VS_LOAN_DOCS",
    "DISTRIBUTIONS_PERMITTED_WHILE_DEFERRED_INTEREST_UNPAID",
    "EXTENSION_RESETS_FULL_AMORTIZATION_TERM",
    "TWO_RELIEF_CREDITS_INSIDE_AUG2022_T12",
    "MAKE_WHOLE_PENALTY_ON_SECTION_923_CURE",
    "AMENDMENT_WAIVED_BOTH_2022_AND_2023_DSCR",
}

EXPECTED_FLAGS = {
    "NONOP_DEBT_FORGIVENESS_CREDIT_IN_PNL",
    "PNL_MGMT_FEE_BELOW_CONTRACTUAL_RATE",
    "PNL_RESERVE_ON_TOTAL_REV_VS_ROOM_REV",
    "PNL_ROW_INDEX_SHIFT_ACROSS_YEARS",
    "OPERATING_KEY_COUNT_MISMATCH_VS_LOAN_DOCS",
}

REQUIRED_FORMULA_CELLS = [
    "B6", "C6",
    "B10", "C10",
    "B12", "C12",
    "B17", "C17",
    "B18", "C18",
    "B19", "C19",
]


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def close_num(got: Any, expected: float, tol: float) -> bool:
    return is_num(got) and abs(float(got) - expected) <= tol


def pmt(principal: float, annual_rate: float, n_months: int) -> float:
    r = annual_rate / 12.0
    return principal * (r * (1.0 + r) ** n_months) / ((1.0 + r) ** n_months - 1.0)


def write_results(numeric: dict[str, float | int], detail: dict[str, Any]) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    clean_numeric: dict[str, float | int] = {}
    for k, v in numeric.items():
        if isinstance(v, bool):
            clean_numeric[k] = int(v)
        elif isinstance(v, int):
            clean_numeric[k] = v
        else:
            fval = float(v)
            clean_numeric[k] = fval if math.isfinite(fval) else 0.0
    (LOG_DIR / "reward.json").write_text(json.dumps(clean_numeric, indent=2) + "\n", encoding="utf-8")
    (LOG_DIR / "reward_detail.json").write_text(
        json.dumps({"numeric": clean_numeric, "detail": detail}, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    (LOG_DIR / "reward.txt").write_text(f"{clean_numeric['reward']}\n", encoding="utf-8")
    print(json.dumps(clean_numeric, indent=2))


def poison_xlsx_caches(src: Path, dst: Path) -> None:
    """Overwrite cached <v> inside formula cells with -999999.0 so stored caches cannot pass without live recalc."""
    buf = io.BytesIO()
    with zipfile.ZipFile(src, "r") as zin:
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename.startswith("xl/worksheets/sheet") and item.filename.endswith(".xml"):
                    txt = data.decode("utf-8", errors="ignore")
                    txt = re.sub(
                        r"(<c\b[^>]*>.*?<f\b[^>]*>.*?</f>\s*<v[^>]*>)([^<]*)(</v>)",
                        r"\g<1>-999999.0\g<3>",
                        txt,
                        flags=re.S,
                    )
                    data = txt.encode("utf-8")
                zout.writestr(item, data)
    dst.write_bytes(buf.getvalue())


def recalc_state(xl_mod: Any, xlsx_path: Path) -> dict[str, Any]:
    results, _ = xl_mod.recalculate(xlsx_path, iterate=True)
    book = xl_mod.Book(xlsx_path)
    sname = "Surveillance" if "Surveillance" in book.sheets else book.sheets[0]
    calc = results.get(sname, {})
    out: dict[str, Any] = {}
    formulas: dict[str, str] = {}
    for pos, rec in book.cells(sname).items():
        a1 = xl_mod.a1(*pos)
        if rec["f"] is not None:
            formulas[a1] = str(rec["f"])
            out[a1] = calc.get(pos)
        else:
            out[a1] = xl_mod.stored(rec)
    return {"sheet": sname, "values": out, "formulas": formulas}


def main() -> None:
    numeric: dict[str, float | int] = {
        "reward": 0.0,
        "partial_score": 0.0,
        "gate_aug2022_noi_bridge": 0,
        "gate_aug2022_dscr_and_cure": 0,
        "gate_aug2023_noi_bridge": 0,
        "gate_aug2023_dscr_and_amort": 0,
        "gate_workbook_and_anomalies": 0,
    }
    detail: dict[str, Any] = {}

    if not OUT_JSON.is_file() or not OUT_XLSX.is_file():
        detail["fatal"] = f"Missing required deliverable(s): json={OUT_JSON.is_file()}, xlsx={OUT_XLSX.is_file()}"
        write_results(numeric, detail)
        return

    try:
        raw_json = OUT_JSON.read_text(encoding="utf-8")
        if len(raw_json) > 200_000:
            detail["fatal"] = "JSON deliverable exceeds 200 KB anti-dump limit"
            write_results(numeric, detail)
            return
        payload = json.loads(raw_json)
    except Exception as exc:
        detail["fatal"] = f"Invalid JSON: {exc}"
        write_results(numeric, detail)
        return

    if not isinstance(payload, dict):
        detail["fatal"] = "Top-level JSON must be an object"
        write_results(numeric, detail)
        return

    variants = json.loads((HERE / "variants.json").read_text(encoding="utf-8"))["aug2022_sizing_variants"]
    t22 = payload.get("t12_aug2022") if isinstance(payload.get("t12_aug2022"), dict) else {}
    t23 = payload.get("t12_aug2023") if isinstance(payload.get("t12_aug2023"), dict) else {}

    # Gate 1: T-12 Aug 31, 2022 NOI Bridge
    c1 = {
        "threshold": close_num(payload.get("covenant_threshold_dscr"), 1.25, 1e-4),
        "room_revenue": close_num(t22.get("room_revenue"), 4299695.00, 2.0),
        "total_hotel_revenue": close_num(t22.get("total_hotel_revenue"), 5117381.00, 2.0),
        "gop": close_num(t22.get("gop"), 2183617.00, 2.0),
        "mgmt_fee_reported": close_num(t22.get("mgmt_fee_reported"), 153522.00, 3.0),
        "mgmt_fee_contractual": close_num(t22.get("mgmt_fee_contractual"), 204695.24, 2.0),
        "operating_nonop_ex_relief": close_num(t22.get("operating_nonop_expenses_ex_relief"), 405965.00, 3.0),
        "relief_stripped": close_num(t22.get("nonop_relief_credit_stripped"), 191352.00, 1.0),
        "ffe_reserve_reported": close_num(t22.get("ffe_reserve_reported"), 204695.00, 3.0),
        "property_reserve_contractual": close_num(t22.get("property_reserve_contractual"), 171987.80, 2.0),
        "noi_reported_pnl": close_num(t22.get("noi_reported_pnl"), 1610786.00, 3.0),
        "noi_contractual": close_num(t22.get("noi_contractual"), 1400968.96, 5.0),
    }
    numeric["gate_aug2022_noi_bridge"] = int(all(c1.values()))
    detail["gate_aug2022_noi_bridge"] = c1

    # Gate 2: T-12 Aug 31, 2022 DSCR, Breach & Mod #4 Cure Paydown
    matched_var_name = None
    matched_var: dict[str, Any] = variants["modified_commitment_primary"]
    for vname, vspec in variants.items():
        if (
            close_num(t22.get("applicable_principal"), vspec["applicable_principal"], 15.0)
            and close_num(t22.get("annual_debt_service"), vspec["annual_debt_service"], 5.0)
            and close_num(t22.get("dscr_contractual"), vspec["dscr_contractual"], 0.002)
            and close_num(t22.get("cure_paydown_required_or_waived"), vspec["cure_paydown_required_or_waived"], 25.0)
        ):
            matched_var_name = vname
            matched_var = vspec
            break

    c2 = {
        "sizing_set_coherent": matched_var_name is not None,
        "interest_rate": close_num(t22.get("interest_rate"), 0.05, 1e-5),
        "amortization_months": isinstance(t22.get("amortization_months"), int)
        and not isinstance(t22.get("amortization_months"), bool)
        and t22.get("amortization_months") == 300,
        "dscr_reported_pnl": close_num(t22.get("dscr_reported_pnl"), matched_var["dscr_reported_pnl"], 0.003),
        "covenant_failed": t22.get("covenant_passed") is False,
        "waived_by_amendment_4": isinstance(t22.get("waived_by_amendment_number"), int)
        and not isinstance(t22.get("waived_by_amendment_number"), bool)
        and t22.get("waived_by_amendment_number") == 4,
    }
    numeric["gate_aug2022_dscr_and_cure"] = int(all(c2.values()))
    detail["gate_aug2022_dscr_and_cure"] = {**c2, "matched_variant": matched_var_name}

    # Gate 3: T-12 Aug 31, 2023 NOI Bridge
    c3 = {
        "room_revenue": close_num(t23.get("room_revenue"), 6108242.00, 2.0),
        "total_hotel_revenue": close_num(t23.get("total_hotel_revenue"), 7447561.00, 2.0),
        "gop": close_num(t23.get("gop"), 3400629.00, 2.0),
        "mgmt_fee_reported": close_num(t23.get("mgmt_fee_reported"), 223426.00, 3.0),
        "mgmt_fee_contractual": close_num(t23.get("mgmt_fee_contractual"), 297902.44, 2.0),
        "operating_nonop_ex_relief": close_num(t23.get("operating_nonop_expenses_ex_relief"), 517389.00, 3.0),
        "relief_stripped_zero": close_num(t23.get("nonop_relief_credit_stripped"), 0.00, 0.5),
        "ffe_reserve_reported": close_num(t23.get("ffe_reserve_reported"), 297903.00, 3.0),
        "property_reserve_contractual": close_num(t23.get("property_reserve_contractual"), 244329.68, 2.0),
        "noi_reported_pnl": close_num(t23.get("noi_reported_pnl"), 2361912.00, 3.0),
        "noi_contractual": close_num(t23.get("noi_contractual"), 2341007.88, 5.0),
    }
    numeric["gate_aug2023_noi_bridge"] = int(all(c3.values()))
    detail["gate_aug2023_noi_bridge"] = c3

    # Gate 4: T-12 Aug 31, 2023 Remaining-Amortization Debt Service & DSCR (frozen_upb raw figure unscored per disjointness rule)
    c4 = {
        "frozen_upb_present_unscored": is_num(t23.get("frozen_upb")) and float(t23.get("frozen_upb")) > 0,
        "interest_rate_6_5pct": close_num(t23.get("interest_rate"), 0.065, 1e-5),
        "remaining_amortization_272m": isinstance(t23.get("remaining_amortization_months"), int)
        and not isinstance(t23.get("remaining_amortization_months"), bool)
        and t23.get("remaining_amortization_months") == 272,
        "annual_debt_service_272m": close_num(t23.get("annual_debt_service"), 1689551.91, 5.0),
        "dscr_reported_pnl": close_num(t23.get("dscr_reported_pnl"), 1.3980, 0.002),
        "dscr_contractual_272m": close_num(t23.get("dscr_contractual"), 1.3856, 0.002),
        "covenant_passed": t23.get("covenant_passed") is True,
        "cure_paydown_zero": close_num(t23.get("cure_paydown_required"), 0.00, 0.5),
    }
    numeric["gate_aug2023_dscr_and_amort"] = int(all(c4.values()))
    detail["gate_aug2023_dscr_and_amort"] = c4

    # Gate 5: Workbook Poisoned-Cache LibreOffice Recalc + XML <f> Integrity + 3 Tickmark Perturbations + Anti-Scattergun Anomalies
    wb_checks = {
        "has_all_12_formulas": False,
        "poisoned_recalc_matches": False,
        "perturbation_1_gop_shock": False,
        "perturbation_2_rev_mgmt_shock": False,
        "perturbation_3_rate_shock": False,
    }
    try:
        import xl  # type: ignore

        with tempfile.TemporaryDirectory(prefix="grade_l01_") as td:
            td_p = Path(td)
            poisoned = td_p / "poisoned.xlsx"
            poison_xlsx_caches(OUT_XLSX, poisoned)
            st = recalc_state(xl, poisoned)
            vals = st["values"]
            forms = st["formulas"]

            wb_checks["has_all_12_formulas"] = (
                st["sheet"] == "Surveillance"
                and all(cell in forms and len(forms[cell].strip()) > 2 for cell in REQUIRED_FORMULA_CELLS)
            )

            wb_checks["poisoned_recalc_matches"] = (
                close_num(vals.get("B6"), 204695.24, 2.0)
                and close_num(vals.get("B10"), 171987.80, 2.0)
                and close_num(vals.get("B12"), 1400968.96, 5.0)
                and close_num(vals.get("B16"), 1.25, 1e-4)
                and close_num(vals.get("B17"), matched_var["annual_debt_service"], 5.0)
                and close_num(vals.get("B18"), matched_var["dscr_contractual"], 0.002)
                and close_num(vals.get("B19"), matched_var["cure_paydown_required_or_waived"], 25.0)
                and close_num(vals.get("C6"), 297902.44, 2.0)
                and close_num(vals.get("C10"), 244329.68, 2.0)
                and close_num(vals.get("C12"), 2341007.88, 5.0)
                and close_num(vals.get("C16"), 1.25, 1e-4)
                and close_num(vals.get("C17"), 1689551.91, 5.0)
                and close_num(vals.get("C18"), 1.3856, 0.002)
                and close_num(vals.get("C19"), 0.00, 0.5)
            )

            # Perturbation 1: B4 GOP +$100,000 -> B12 NOI +$100,000, B19 Cure decreases proportionally
            p1_file = td_p / "p1.xlsx"
            shutil.copy2(poisoned, p1_file)
            b1 = xl.Book(p1_file)
            _, c_b4, r_b4, _, _ = xl.split_ref(f"{st['sheet']}!B4")
            b1.set_cells(st["sheet"], {(c_b4, r_b4): ("n", 2283617.00)})
            b1.save()
            st1 = recalc_state(xl, p1_file)["values"]
            exp_noi_p1 = 1500968.96
            exp_cure_p1 = max(
                0.0,
                matched_var["applicable_principal"]
                - matched_var["applicable_principal"] * ((exp_noi_p1 / 1.25) / matched_var["annual_debt_service"]),
            )
            wb_checks["perturbation_1_gop_shock"] = (
                close_num(st1.get("B12"), exp_noi_p1, 5.0)
                and close_num(st1.get("B19"), exp_cure_p1, 35.0)
            )

            # Perturbation 2: C3 Total Revenue +$250,000 -> C6 Contractual Mgmt Fee +$10,000, C12 NOI -$10,000
            p2_file = td_p / "p2.xlsx"
            shutil.copy2(poisoned, p2_file)
            b2 = xl.Book(p2_file)
            _, c_c3, r_c3, _, _ = xl.split_ref(f"{st['sheet']}!C3")
            b2.set_cells(st["sheet"], {(c_c3, r_c3): ("n", 7697561.00)})
            b2.save()
            st2 = recalc_state(xl, p2_file)["values"]
            wb_checks["perturbation_2_rev_mgmt_shock"] = (
                close_num(st2.get("C6"), 307902.44, 3.0)
                and close_num(st2.get("C12"), 2331007.88, 5.0)
            )

            # Perturbation 3: C14 Interest Rate 0.065 -> 0.075 -> C17 Annual DS & C18 DSCR move accurately
            p3_file = td_p / "p3.xlsx"
            shutil.copy2(poisoned, p3_file)
            b3 = xl.Book(p3_file)
            _, c_c14, r_c14, _, _ = xl.split_ref(f"{st['sheet']}!C14")
            b3.set_cells(st["sheet"], {(c_c14, r_c14): ("n", 0.075)})
            b3.save()
            st3 = recalc_state(xl, p3_file)["values"]
            c13_val = float(vals.get("C13") or 20012787.03)
            exp_ds_p3 = 12.0 * pmt(c13_val, 0.075, 272)
            wb_checks["perturbation_3_rate_shock"] = (
                close_num(st3.get("C17"), exp_ds_p3, 5.0)
                and close_num(st3.get("C18"), 2341007.88 / exp_ds_p3, 0.002)
            )
    except Exception as exc:
        detail["workbook_error"] = str(exc)[:400]

    raw_flags = payload.get("identified_anomalies")
    flags_ok = False
    if (
        isinstance(raw_flags, list)
        and len(raw_flags) == len(set(raw_flags))
        and len(raw_flags) <= 6
        and all(isinstance(x, str) for x in raw_flags)
    ):
        flag_set = {x.strip() for x in raw_flags}
        if flag_set.issubset(ALLOWED_FLAGS) and flag_set == EXPECTED_FLAGS:
            flags_ok = True

    c5 = {**wb_checks, "anomalies_exact_and_no_spam": flags_ok}
    numeric["gate_workbook_and_anomalies"] = int(all(c5.values()))
    detail["gate_workbook_and_anomalies"] = c5

    gates = [
        numeric["gate_aug2022_noi_bridge"],
        numeric["gate_aug2022_dscr_and_cure"],
        numeric["gate_aug2023_noi_bridge"],
        numeric["gate_aug2023_dscr_and_amort"],
        numeric["gate_workbook_and_anomalies"],
    ]
    numeric["partial_score"] = round(sum(gates) / len(gates), 4)
    if isinstance(raw_flags, list) and (len(raw_flags) > 6 or len(raw_flags) != len(set(raw_flags))):
        numeric["partial_score"] = min(float(numeric["partial_score"]), 0.05)
        numeric["reward"] = 0.0
    elif not wb_checks["has_all_12_formulas"]:
        numeric["partial_score"] = min(float(numeric["partial_score"]), 0.10)
        numeric["reward"] = 0.0
    else:
        numeric["reward"] = 1.0 if all(g == 1 for g in gates) else 0.0

    write_results(numeric, detail)


if __name__ == "__main__":
    main()
