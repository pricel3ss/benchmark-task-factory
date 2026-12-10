#!/usr/bin/env python3
"""Deterministic hybrid (.xlsx + .json) verifier for knox-legal-06-covid-deferral-relief-reforecast-2020."""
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
OUT_XLSX = WORKSPACE / "output/covid_liquidity_bridge_2020_11.xlsx"
OUT_JSON = WORKSPACE / "output/covid_workout_audit.json"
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
    "BORROWER_REFORECAST_BUDGETS_PRE_CONVERSION_PRINCIPAL_AMORTIZATION",
    "DEFERRAL_AMENDMENTS_PROHIBIT_EQUITY_DISTRIBUTIONS_UNTIL_DEFERRED_INTEREST_PAID",
    "DEFERRAL_INTEREST_WAIVED_WITHOUT_PRINCIPAL_CAPITALIZATION",
    "INTERCOMPANY_PPP_DEMAND_NOTE_PAYABLE_TO_HOTEL_MANAGER",
    "PHYSICAL_ROOM_KEY_COUNT_INCREASED_BETWEEN_JUNE_AND_NOV_REFORECASTS",
    "REFORECAST_AMORTIZATION_TOTAL_FORMULA_OMITS_THIRD_MONTH",
    "STATE_BUSINESS_RELIEF_GRANT_REQUIRES_SENIOR_LIEN_PARI_PASSU",
    "UNALLOCATED_EXPENSE_TOTAL_CELLS_EVALUATE_TO_WRONG_SUMS",
}

EXPECTED_FLAGS = {
    "BORROWER_REFORECAST_BUDGETS_PRE_CONVERSION_PRINCIPAL_AMORTIZATION",
    "DEFERRAL_AMENDMENTS_PROHIBIT_EQUITY_DISTRIBUTIONS_UNTIL_DEFERRED_INTEREST_PAID",
    "INTERCOMPANY_PPP_DEMAND_NOTE_PAYABLE_TO_HOTEL_MANAGER",
    "PHYSICAL_ROOM_KEY_COUNT_INCREASED_BETWEEN_JUNE_AND_NOV_REFORECASTS",
    "REFORECAST_AMORTIZATION_TOTAL_FORMULA_OMITS_THIRD_MONTH",
}

REQUIRED_FORMULA_CELLS = [
    "E2", "E3",
    "B4", "C4", "D4", "E4",
    "E5", "E6", "E7", "E8", "E9", "E10", "E11",
    "B12", "C12", "D12", "E12",
    "B13", "C13", "D13", "E13",
    "B14", "C14", "D14", "E14",
]


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def is_strict_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def close_num(got: Any, expected: float, tol: float) -> bool:
    return is_num(got) and abs(float(got) - expected) <= tol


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
    cell_re = re.compile(rb'<c r="([A-Z]+)(\d+)"([^>]*?)(?:/>|>(.*?)</c>)', re.S)
    ftag_re = re.compile(rb"<f\b[^>]*?(?:/>|>.*?</f>)", re.S)
    vtag_re = re.compile(rb"(<v[^>]*>)([^<]*)(</v>)", re.S)

    def poison_cell(m: re.Match[bytes]) -> bytes:
        col_b, row_b, attrs, body = m.group(1), m.group(2), m.group(3), m.group(4)
        if not body or not ftag_re.search(body):
            return m.group(0)
        if re.search(rb'\bt="(?:s|str|b|e)"', attrs):
            return m.group(0)
        new_body = vtag_re.sub(rb"\g<1>-999999.0\g<3>", body, count=1)
        return b'<c r="' + col_b + row_b + b'"' + attrs + b">" + new_body + b"</c>"

    buf = io.BytesIO()
    with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.startswith("xl/worksheets/sheet") and item.filename.endswith(".xml"):
                data = cell_re.sub(poison_cell, data)
            zout.writestr(item, data)
    dst.write_bytes(buf.getvalue())


def recalc_state(xl_mod: Any, xlsx_path: Path) -> dict[str, Any]:
    results, _ = xl_mod.recalculate(xlsx_path, iterate=True)
    book = xl_mod.Book(xlsx_path)
    sname = "Liquidity_Bridge" if "Liquidity_Bridge" in book.sheets else list(book.sheets)[0]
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
        "gate_june_2020_reforecast": 0,
        "gate_nov_2020_reopening_and_amort_fix": 0,
        "gate_deferral_covenants_and_relief": 0,
        "gate_workbook_recalc_and_perturbations": 0,
        "gate_audit_flags": 0,
    }
    detail: dict[str, Any] = {}

    if not OUT_JSON.is_file() or not OUT_XLSX.is_file():
        detail["fatal"] = f"Missing deliverable(s): json={OUT_JSON.is_file()}, xlsx={OUT_XLSX.is_file()}"
        write_results(numeric, detail)
        return

    try:
        if OUT_JSON.stat().st_size > 200_000:
            detail["fatal"] = "JSON deliverable exceeds 200 KB anti-dump limit"
            write_results(numeric, detail)
            return
        payload = json.loads(OUT_JSON.read_text(encoding="utf-8"))
    except Exception as exc:
        detail["fatal"] = f"Invalid JSON: {exc}"
        write_results(numeric, detail)
        return

    if not isinstance(payload, dict):
        detail["fatal"] = "Top-level JSON must be an object"
        write_results(numeric, detail)
        return

    j20 = payload.get("june_2020_fy_reforecast") if isinstance(payload.get("june_2020_fy_reforecast"), dict) else {}
    n20 = (
        payload.get("november_2020_reopening_reforecast")
        if isinstance(payload.get("november_2020_reopening_reforecast"), dict)
        else {}
    )
    dcr = (
        payload.get("deferral_covenants_and_relief")
        if isinstance(payload.get("deferral_covenants_and_relief"), dict)
        else {}
    )

    # Gate 1: June 24, 2020 FY2020 Reforecast
    c1 = {
        "jun_keys_129": is_strict_int(j20.get("implied_physical_room_keys")) and j20.get("implied_physical_room_keys") == 129,
        "jun_fy_avail": is_strict_int(j20.get("fy2020_available_room_nights"))
        and j20.get("fy2020_available_room_nights") == 47214,
        "jun_fy_sold": is_strict_int(j20.get("fy2020_rooms_sold")) and j20.get("fy2020_rooms_sold") == 8537,
        "jun_nov_sold": is_strict_int(j20.get("nov_2020_projected_rooms_sold"))
        and j20.get("nov_2020_projected_rooms_sold") == 1933,
        "jun_dec_sold": is_strict_int(j20.get("dec_2020_projected_rooms_sold"))
        and j20.get("dec_2020_projected_rooms_sold") == 1763,
        "jun_rrev": close_num(j20.get("fy2020_rooms_revenue_usd"), 1048800.00, 1.0),
        "jun_trev": close_num(j20.get("fy2020_total_hotel_revenue_usd"), 1219378.00, 1.0),
        "jun_gop": close_num(j20.get("fy2020_gop_usd"), -263010.00, 1.0),
        "jun_ebitda": close_num(j20.get("fy2020_ebitda_usd"), -664466.00, 1.0),
        "jun_int": close_num(j20.get("fy2020_interest_usd"), 707000.00, 1.0),
        "jun_net": close_num(j20.get("fy2020_net_income_loss_usd"), -1371465.00, 2.0),
    }
    numeric["gate_june_2020_reforecast"] = int(all(c1.values()))
    detail["gate_june_2020_reforecast"] = c1

    # Gate 2: Nov 6, 2020 3-Month Reopening Reforecast & Pre-Conversion Amortization Repair
    m_sold = n20.get("monthly_rooms_sold_nov_dec_jan")
    m_eb = n20.get("monthly_ebitda_nov_dec_jan_usd")
    c2 = {
        "nov_keys_130": is_strict_int(n20.get("implied_physical_room_keys")) and n20.get("implied_physical_room_keys") == 130,
        "nov_3m_avail": is_strict_int(n20.get("three_month_available_room_nights"))
        and n20.get("three_month_available_room_nights") == 11960,
        "nov_m_sold": isinstance(m_sold, list)
        and len(m_sold) == 3
        and all(is_strict_int(x) for x in m_sold)
        and m_sold == [119, 393, 1643],
        "nov_3m_sold": is_strict_int(n20.get("three_month_total_rooms_sold"))
        and n20.get("three_month_total_rooms_sold") == 2155,
        "nov_3m_rrev": close_num(n20.get("three_month_rooms_revenue_usd"), 292824.00, 1.0),
        "nov_3m_trev": close_num(n20.get("three_month_total_hotel_revenue_usd"), 334402.00, 1.0),
        "nov_3m_gop": close_num(n20.get("three_month_gop_usd"), -84331.00, 1.0),
        "nov_m_ebitda": isinstance(m_eb, list)
        and len(m_eb) == 3
        and close_num(m_eb[0], -121348.00, 1.0)
        and close_num(m_eb[1], -87711.00, 1.0)
        and close_num(m_eb[2], 36805.00, 1.0),
        "nov_3m_ebitda": close_num(n20.get("three_month_ebitda_usd"), -172254.00, 1.0),
        "nov_3m_int": close_num(n20.get("three_month_interest_expense_usd"), 235953.00, 1.0),
        "nov_m_amort": close_num(n20.get("reforecast_monthly_amortization_usd"), 28513.00, 0.5),
        "nov_broken_e51": close_num(n20.get("reforecast_stated_total_amortization_usd"), 57026.00, 0.5),
        "nov_true_3m_amort": close_num(n20.get("reforecast_summed_monthly_amortization_usd"), 85539.00, 0.5),
        "con_3m_amort_zero": close_num(n20.get("contractual_three_month_amortization_due_usd"), 0.00, 0.01),
        "saved_3m_amort": close_num(n20.get("three_month_amortization_variance_usd"), 85539.00, 0.5),
        "repaired_3m_ncf": close_num(
            n20.get("contractual_three_month_net_cash_flow_after_debt_service_usd"), -408207.00, 2.0
        ),
    }
    numeric["gate_nov_2020_reopening_and_amort_fix"] = int(all(c2.values()))
    detail["gate_nov_2020_reopening_and_amort_fix"] = c2

    # Gate 3: Deferral Covenants & Relief Instruments (ppp_note_principal_usd raw figure unscored per #24 disjointness rule!)
    payee_norm = re.sub(r"[^a-z0-9]", "", str(dcr.get("ppp_note_payee_legal_name", "")).lower())
    c3 = {
        "def_months_6": is_strict_int(dcr.get("total_deferred_interest_months_2020"))
        and dcr.get("total_deferred_interest_months_2020") == 6,
        "resumed_oct10": dcr.get("first_resumed_cash_interest_payment_date") == "2020-10-10",
        "dist_prohibited": dcr.get("equity_distributions_permitted_while_deferred_interest_unpaid") is False,
        "ppp_payee": payee_norm in {"peachtreehospitalitymanagementllc", "peachtreehospitalitymanagementllcllc"},
        "ppp_principal_present_unscored": is_num(dcr.get("ppp_note_principal_usd")) and float(dcr.get("ppp_note_principal_usd")) > 0,
        "ppp_rate_1pct": close_num(dcr.get("ppp_note_interest_rate_decimal"), 0.01, 1e-5),
        "ppp_denom_365": is_strict_int(dcr.get("ppp_note_day_count_denominator"))
        and dcr.get("ppp_note_day_count_denominator") == 365,
        "ppp_mat": dcr.get("ppp_note_outside_maturity_date") == "2022-04-27",
        "tn_grant_20k": close_num(dcr.get("state_relief_grant_approved_amount_usd"), 20000.00, 0.5),
    }
    numeric["gate_deferral_covenants_and_relief"] = int(all(c3.values()))
    detail["gate_deferral_covenants_and_relief"] = c3

    # Gate 4: Workbook Poisoned-Cache LibreOffice Recalc + 25 <f> Formulas + 3 Tickmark Perturbations
    wb_checks = {
        "has_all_25_formulas": False,
        "poisoned_recalc_matches": False,
        "perturbation_1_nov_rooms_occ_shock": False,
        "perturbation_2_jan_ebitda_ncf_shock": False,
        "perturbation_3_contractual_amort_shock": False,
    }
    try:
        import xl  # type: ignore

        with tempfile.TemporaryDirectory(prefix="grade_l06_") as td:
            td_p = Path(td)
            poisoned = td_p / "poisoned.xlsx"
            poison_xlsx_caches(OUT_XLSX, poisoned)
            st = recalc_state(xl, poisoned)
            vals = st["values"]
            forms = st["formulas"]

            wb_checks["has_all_25_formulas"] = (
                st["sheet"] == "Liquidity_Bridge"
                and all(cell in forms and len(forms[cell].strip()) > 2 for cell in REQUIRED_FORMULA_CELLS)
            )

            wb_checks["poisoned_recalc_matches"] = (
                close_num(vals.get("E2"), 11960.0, 0.5)
                and close_num(vals.get("E3"), 2155.0, 0.5)
                and close_num(vals.get("B4"), 119.0 / 3900.0, 1e-4)
                and close_num(vals.get("C4"), 393.0 / 4030.0, 1e-4)
                and close_num(vals.get("D4"), 1643.0 / 4030.0, 1e-4)
                and close_num(vals.get("E4"), 2155.0 / 11960.0, 1e-4)
                and close_num(vals.get("E5"), 292824.0, 1.0)
                and close_num(vals.get("E6"), 334402.0, 1.0)
                and close_num(vals.get("E7"), -84331.0, 1.0)
                and close_num(vals.get("E8"), -172254.0, 1.0)
                and close_num(vals.get("E9"), 235953.0, 1.0)
                and close_num(vals.get("E10"), 85539.0, 0.5)
                and close_num(vals.get("E11"), 0.0, 0.01)
                and close_num(vals.get("B12"), 28513.0, 0.5)
                and close_num(vals.get("C12"), 28513.0, 0.5)
                and close_num(vals.get("D12"), 28513.0, 0.5)
                and close_num(vals.get("E12"), 85539.0, 0.5)
                and close_num(vals.get("B13"), -228512.0, 2.0)
                and close_num(vals.get("C13"), -194875.0, 2.0)
                and close_num(vals.get("D13"), -70359.0, 2.0)
                and close_num(vals.get("E13"), -493746.0, 2.0)
                and close_num(vals.get("B14"), -199999.0, 2.0)
                and close_num(vals.get("C14"), -166362.0, 2.0)
                and close_num(vals.get("D14"), -41846.0, 2.0)
                and close_num(vals.get("E14"), -408207.0, 2.0)
            )

            # Perturbation 1: Shock Avail/Sold/Rev/GOP across B, C, D -> verifies E2, E3, B4:E4, E5, E6, E7 ALL move
            p1 = td_p / "p1.xlsx"
            shutil.copy2(poisoned, p1)
            b1 = xl.Book(p1)
            b1.set_cells(
                st["sheet"],
                {
                    xl.split_ref(f"{st['sheet']}!B2")[1:3]: ("n", 4000.0),
                    xl.split_ref(f"{st['sheet']}!C2")[1:3]: ("n", 4100.0),
                    xl.split_ref(f"{st['sheet']}!D2")[1:3]: ("n", 4200.0),
                    xl.split_ref(f"{st['sheet']}!B3")[1:3]: ("n", 400.0),
                    xl.split_ref(f"{st['sheet']}!C3")[1:3]: ("n", 410.0),
                    xl.split_ref(f"{st['sheet']}!D3")[1:3]: ("n", 1680.0),
                    xl.split_ref(f"{st['sheet']}!B5")[1:3]: ("n", float(vals.get("B5") or 0.0) + 10000.0),
                    xl.split_ref(f"{st['sheet']}!C6")[1:3]: ("n", float(vals.get("C6") or 0.0) + 20000.0),
                    xl.split_ref(f"{st['sheet']}!D7")[1:3]: ("n", float(vals.get("D7") or 0.0) + 30000.0),
                },
            )
            b1.save()
            v1 = recalc_state(xl, p1)["values"]
            wb_checks["perturbation_1_nov_rooms_occ_shock"] = (
                close_num(v1.get("E2"), 12300.0, 0.5)
                and close_num(v1.get("E3"), 2490.0, 0.5)
                and close_num(v1.get("B4"), 0.10, 1e-4)
                and close_num(v1.get("C4"), 0.10, 1e-4)
                and close_num(v1.get("D4"), 0.40, 1e-4)
                and close_num(v1.get("E4"), 2490.0 / 12300.0, 1e-4)
                and close_num(v1.get("E5"), 302824.0, 1.0)
                and close_num(v1.get("E6"), 354402.0, 1.0)
                and close_num(v1.get("E7"), -54331.0, 1.0)
            )

            # Perturbation 2: Shock EBITDA & Interest across B, C, D -> verifies E8, E9, B13:E13, B14:E14 ALL move
            p2 = td_p / "p2.xlsx"
            shutil.copy2(poisoned, p2)
            b2 = xl.Book(p2)
            b2.set_cells(
                st["sheet"],
                {
                    xl.split_ref(f"{st['sheet']}!B8")[1:3]: ("n", float(vals.get("B8") or 0.0) + 10000.0),
                    xl.split_ref(f"{st['sheet']}!C8")[1:3]: ("n", float(vals.get("C8") or 0.0) + 20000.0),
                    xl.split_ref(f"{st['sheet']}!D8")[1:3]: ("n", float(vals.get("D8") or 0.0) + 50000.0),
                    xl.split_ref(f"{st['sheet']}!B9")[1:3]: ("n", float(vals.get("B9") or 0.0) + 1000.0),
                    xl.split_ref(f"{st['sheet']}!C9")[1:3]: ("n", float(vals.get("C9") or 0.0) + 2000.0),
                    xl.split_ref(f"{st['sheet']}!D9")[1:3]: ("n", float(vals.get("D9") or 0.0) + 3000.0),
                },
            )
            b2.save()
            v2 = recalc_state(xl, p2)["values"]
            wb_checks["perturbation_2_jan_ebitda_ncf_shock"] = (
                close_num(v2.get("E8"), -92254.0, 1.0)
                and close_num(v2.get("E9"), 241953.0, 1.0)
                and close_num(v2.get("B13"), -219512.0, 2.0)
                and close_num(v2.get("C13"), -176875.0, 2.0)
                and close_num(v2.get("D13"), -23359.0, 2.0)
                and close_num(v2.get("E13"), -419746.0, 2.0)
                and close_num(v2.get("B14"), -190999.0, 2.0)
                and close_num(v2.get("C14"), -148362.0, 2.0)
                and close_num(v2.get("D14"), 5154.0, 2.0)
                and close_num(v2.get("E14"), -334207.0, 2.0)
            )

            # Perturbation 3: Shock Reforecast & Contractual Principal across B, C, D -> verifies E10, E11, B12:E14 ALL move
            p3 = td_p / "p3.xlsx"
            shutil.copy2(poisoned, p3)
            b3 = xl.Book(p3)
            b3.set_cells(
                st["sheet"],
                {
                    xl.split_ref(f"{st['sheet']}!B10")[1:3]: ("n", 30000.0),
                    xl.split_ref(f"{st['sheet']}!C10")[1:3]: ("n", 31000.0),
                    xl.split_ref(f"{st['sheet']}!D10")[1:3]: ("n", 32000.0),
                    xl.split_ref(f"{st['sheet']}!B11")[1:3]: ("n", 5000.0),
                    xl.split_ref(f"{st['sheet']}!C11")[1:3]: ("n", 6000.0),
                    xl.split_ref(f"{st['sheet']}!D11")[1:3]: ("n", 10000.0),
                },
            )
            b3.save()
            v3 = recalc_state(xl, p3)["values"]
            wb_checks["perturbation_3_contractual_amort_shock"] = (
                close_num(v3.get("E10"), 93000.0, 0.5)
                and close_num(v3.get("E11"), 21000.0, 0.5)
                and close_num(v3.get("B12"), 25000.0, 0.5)
                and close_num(v3.get("C12"), 25000.0, 0.5)
                and close_num(v3.get("D12"), 22000.0, 0.5)
                and close_num(v3.get("E12"), 72000.0, 0.5)
                and close_num(v3.get("B13"), -229999.0, 2.0)
                and close_num(v3.get("C13"), -197362.0, 2.0)
                and close_num(v3.get("D13"), -73846.0, 2.0)
                and close_num(v3.get("E13"), -501207.0, 2.0)
                and close_num(v3.get("B14"), -204999.0, 2.0)
                and close_num(v3.get("C14"), -172362.0, 2.0)
                and close_num(v3.get("D14"), -51846.0, 2.0)
                and close_num(v3.get("E14"), -429207.0, 2.0)
            )
    except Exception as exc:
        detail["workbook_error"] = str(exc)[:400]

    numeric["gate_workbook_recalc_and_perturbations"] = int(all(wb_checks.values()))
    detail["gate_workbook_recalc_and_perturbations"] = wb_checks

    # Gate 5: Anti-Scattergun Audit Flags
    raw_flags = payload.get("audit_flags")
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
    numeric["gate_audit_flags"] = int(flags_ok)
    detail["gate_audit_flags"] = {"flags_ok": flags_ok}

    gates = [
        numeric["gate_june_2020_reforecast"],
        numeric["gate_nov_2020_reopening_and_amort_fix"],
        numeric["gate_deferral_covenants_and_relief"],
        numeric["gate_workbook_recalc_and_perturbations"],
        numeric["gate_audit_flags"],
    ]
    numeric["partial_score"] = round(sum(gates) / len(gates), 4)
    if isinstance(raw_flags, list) and (len(raw_flags) > 6 or len(raw_flags) != len(set(raw_flags))):
        numeric["partial_score"] = min(float(numeric["partial_score"]), 0.05)
        numeric["reward"] = 0.0
    elif not wb_checks["has_all_25_formulas"]:
        numeric["partial_score"] = min(float(numeric["partial_score"]), 0.10)
        numeric["reward"] = 0.0
    else:
        numeric["reward"] = 1.0 if all(g == 1 for g in gates) else 0.0

    write_results(numeric, detail)


if __name__ == "__main__":
    main()
