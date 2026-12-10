#!/usr/bin/env python3
"""Deterministic hybrid (.xlsx + .json) verifier for knox-legal-03-syndicated-debt-state-machine-2023."""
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
OUT_XLSX = WORKSPACE / "output/syndicate_loan_state_ledger.xlsx"
OUT_JSON = WORKSPACE / "output/agency_legal_collateral_audit.json"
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
    "AMENDED_UPSIZE_NOTES_DEVIATE_FROM_ORIGINATING_PRORATA_PRINCIPAL",
    "BOTH_SYNDICATE_LENDERS_CHANGED_NAME_OR_ENTITY_BY_FIFTH_AMENDMENT",
    "FIFTH_AMENDMENT_ADVANCES_NEW_CAPEX_PROCEEDS_AT_CLOSING",
    "FIFTH_AMENDMENT_REPLACES_CO_LENDER_PRO_RATA_SHARE_TO_50_50",
    "FOURTH_AMENDMENT_RELEASES_NON_NFIP_PERSONAL_PROPERTY_COLLATERAL",
    "RECORDED_DOT_MOD_1_CITES_WRONG_STATE_AND_DUPLICATE_CENTS_TYPO",
    "RECORDED_DOT_MOD_2_EXEMPT_FROM_ALL_RECORDING_CHARGES",
    "STALE_INITIAL_LOAN_COMMITMENT_RECITED_POST_UPSIZE",
    "THIRD_AMENDMENT_WAIVED_ALL_FUTURE_DSCR_TESTS_PERMANENTLY",
    "UPSIZE_AMENDMENT_FOLDER_LABEL_MISMATCHES_LEGAL_ORDINAL",
}

EXPECTED_FLAGS = {
    "AMENDED_UPSIZE_NOTES_DEVIATE_FROM_ORIGINATING_PRORATA_PRINCIPAL",
    "BOTH_SYNDICATE_LENDERS_CHANGED_NAME_OR_ENTITY_BY_FIFTH_AMENDMENT",
    "FOURTH_AMENDMENT_RELEASES_NON_NFIP_PERSONAL_PROPERTY_COLLATERAL",
    "RECORDED_DOT_MOD_1_CITES_WRONG_STATE_AND_DUPLICATE_CENTS_TYPO",
    "STALE_INITIAL_LOAN_COMMITMENT_RECITED_POST_UPSIZE",
    "UPSIZE_AMENDMENT_FOLDER_LABEL_MISMATCHES_LEGAL_ORDINAL",
}

REQUIRED_FORMULA_CELLS = [
    "B5", "C5", "D5",
    "B6", "C6", "D6",
    "B7", "C7", "D7",
    "B8", "C8", "D8",
    "B9", "C9",
    "B11", "C11", "D11",
    "B12", "C12", "D12",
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
    sname = "Syndicate_Ledger" if "Syndicate_Ledger" in book.sheets else list(book.sheets)[0]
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
        "gate_state0_and_state1": 0,
        "gate_state2_upsize_and_recorded_dot": 0,
        "gate_state3_state4_and_state5": 0,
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

    variants = json.loads((HERE / "variants.json").read_text(encoding="utf-8"))["state5_allocation_variants"]
    s0 = payload.get("state_0_origination") if isinstance(payload.get("state_0_origination"), dict) else {}
    s1 = payload.get("state_1_first_amendment") if isinstance(payload.get("state_1_first_amendment"), dict) else {}
    s2 = payload.get("state_2_second_amendment") if isinstance(payload.get("state_2_second_amendment"), dict) else {}
    s34 = (
        payload.get("state_3_and_4_interim_amendments")
        if isinstance(payload.get("state_3_and_4_interim_amendments"), dict)
        else {}
    )
    s5 = payload.get("state_5_fifth_amendment") if isinstance(payload.get("state_5_fifth_amendment"), dict) else {}

    # Gate 1: State 0 Origination & State 1 First Amendment
    # (Raw State-0 commitment/notes/disbursed/undrawn/total-fee owned by knox-acq-01 -> type-checked only, unscored!)
    c1 = {
        "s0_date": s0.get("closing_date") == "2018-08-10",
        "s0_comm_present_unscored": is_num(s0.get("initial_commitment_usd")) and float(s0.get("initial_commitment_usd")) > 0,
        "s0_lead_note_present_unscored": is_num(s0.get("lead_lender_note_usd")) and float(s0.get("lead_lender_note_usd")) > 0,
        "s0_co_note_present_unscored": is_num(s0.get("co_lender_note_usd")) and float(s0.get("co_lender_note_usd")) > 0,
        "s0_disbursed_present_unscored": is_num(s0.get("total_disbursed_at_closing_usd")) and float(s0.get("total_disbursed_at_closing_usd")) > 0,
        "s0_undrawn_present_unscored": is_num(s0.get("remaining_undrawn_proceeds_usd")) and float(s0.get("remaining_undrawn_proceeds_usd")) > 0,
        "s0_fee_tot_present_unscored": is_num(s0.get("shared_origination_fee_total_usd")) and float(s0.get("shared_origination_fee_total_usd")) > 0,
        "s0_fee_lead": close_num(s0.get("lead_lender_origination_fee_usd"), 93860.00, 0.5),
        "s0_fee_co": close_num(s0.get("co_lender_origination_fee_usd"), 32500.00, 0.5),
        "s0_conv": s0.get("initial_conversion_date") == "2020-09-10",
        "s0_mat": s0.get("initial_maturity_date") == "2023-08-10",
        "s1_date": s1.get("effective_date") == "2020-04-04",
        "s1_months": is_strict_int(s1.get("deferred_payment_months_count")) and s1.get("deferred_payment_months_count") == 3,
    }
    numeric["gate_state0_and_state1"] = int(all(c1.values()))
    detail["gate_state0_and_state1"] = c1

    # Gate 2: State 2 Second Amendment Upsize, $7.55 Note Shift & Recorded DOT Mod #1
    # (Raw modified_commitment_usd and gross_equity_overfunding_reimbursement_usd owned by knox-pip-02 -> unscored!)
    c2 = {
        "s2_date": s2.get("closing_date") == "2020-04-14",
        "s2_upsize": close_num(s2.get("loan_upsize_amount_usd"), 1892443.00, 1.0),
        "s2_comm_present_unscored": is_num(s2.get("modified_commitment_usd")) and float(s2.get("modified_commitment_usd")) > 0,
        "s2_lead_exact": close_num(s2.get("lead_lender_exact_prorata_note_usd"), 15845703.55, 0.05),
        "s2_co_exact": close_num(s2.get("co_lender_exact_prorata_note_usd"), 5486739.45, 0.05),
        "s2_lead_exec": close_num(s2.get("lead_lender_executed_note_face_usd"), 15845696.00, 0.5),
        "s2_co_exec": close_num(s2.get("co_lender_executed_note_face_usd"), 5486747.00, 0.5),
        "s2_shift": close_num(s2.get("executed_note_rounding_shift_abs_usd"), 7.55, 0.05),
        "s2_req_equity": close_num(s2.get("required_borrower_project_equity_usd"), 10224443.00, 1.0),
        "s2_gross_reimb_present_unscored": is_num(s2.get("gross_equity_overfunding_reimbursement_usd")) and float(s2.get("gross_equity_overfunding_reimbursement_usd")) > 0,
        "s2_fee_tot": close_num(s2.get("shared_modification_fee_total_usd"), 12300.00, 0.5),
        "s2_fee_lead": close_num(s2.get("lead_lender_modification_fee_usd"), 9136.42, 0.05),
        "s2_fee_co": close_num(s2.get("co_lender_modification_fee_usd"), 3163.58, 0.05),
        "s2_ext_conv": s2.get("extended_conversion_date") == "2021-03-10",
        "s2_dot_date": s2.get("recorded_dot_mod_date") == "2020-04-16",
        "s2_dot_inst": str(s2.get("recorded_dot_mod_instrument_number", "")).strip() == "202004160068611",
        "s2_dot_mtax": close_num(s2.get("recorded_dot_mod_tn_mortgage_tax_usd"), 2176.31, 0.05),
        "s2_dot_rec_fee": close_num(s2.get("recorded_dot_mod_recording_fee_usd"), 45.00, 0.05),
    }
    numeric["gate_state2_upsize_and_recorded_dot"] = int(all(c2.values()))
    detail["gate_state2_upsize_and_recorded_dot"] = c2

    # Gate 3: State 3, State 4 Stale Recitals & State 5 Fifth Amendment Extension
    matched_var_name = None
    for vname, vspec in variants.items():
        if (
            close_num(s5.get("lead_lender_allocated_upb_usd"), vspec["lead_lender_allocated_upb_usd"], 0.25)
            and close_num(s5.get("co_lender_allocated_upb_usd"), vspec["co_lender_allocated_upb_usd"], 0.25)
            and close_num(s5.get("lead_lender_extension_fee_usd"), vspec["lead_lender_extension_fee_usd"], 0.05)
            and close_num(s5.get("co_lender_extension_fee_usd"), vspec["co_lender_extension_fee_usd"], 0.05)
        ):
            matched_var_name = vname
            break

    co_raw = re.sub(r"[^a-z0-9]", "", str(s5.get("co_lender_successor_legal_name", "")).lower())
    stale_list = s34.get("amendment_numbers_with_stale_initial_commitment_recital")
    c3 = {
        "s3_date": s34.get("third_amendment_effective_date") == "2020-07-09",
        "s3_months": is_strict_int(s34.get("third_amendment_deferred_months_count"))
        and s34.get("third_amendment_deferred_months_count") == 3,
        "stale_recital_amends": isinstance(stale_list, list)
        and all(is_strict_int(x) for x in stale_list)
        and sorted(stale_list) == [3, 4],
        "s5_date": s5.get("closing_date") == "2023-07-27",
        "s5_co_name": co_raw in {"southstatebankna", "southstatebank"},
        "s5_upb": close_num(s5.get("frozen_upb_total_usd"), 20012787.03, 0.5),
        "s5_alloc_coherent": matched_var_name is not None,
        "s5_rate_present_unscored": is_num(s5.get("modified_interest_rate_decimal")) and float(s5.get("modified_interest_rate_decimal")) > 0,
        "s5_mat_present_unscored": bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(s5.get("extended_maturity_date", "")))),
        "s5_fee_tot": close_num(s5.get("shared_extension_fee_total_usd"), 100063.94, 0.05),
        "s5_eq_check": close_num(s5.get("total_closing_equity_disbursement_usd"), 106145.44, 0.05),
        "s5_prepay_rate_present_unscored": is_num(s5.get("reset_prepayment_penalty_rate_decimal")) and float(s5.get("reset_prepayment_penalty_rate_decimal")) >= 0,
        "s5_prepay_exp_present_unscored": bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(s5.get("reset_prepayment_penalty_expiration_date", "")))),
    }
    numeric["gate_state3_state4_and_state5"] = int(all(c3.values()))
    detail["gate_state3_state4_and_state5"] = {**c3, "matched_variant": matched_var_name}

    # Gate 4: Workbook Poisoned-Cache LibreOffice Recalc + 20 <f> Formulas + 3 Tickmark Perturbations
    wb_checks = {
        "has_all_20_formulas": False,
        "poisoned_recalc_matches": False,
        "perturbation_1_orig_note_share_shock": False,
        "perturbation_2_upsize_comm_shift_shock": False,
        "perturbation_3_ext_fee_shock": False,
    }
    try:
        import xl  # type: ignore

        with tempfile.TemporaryDirectory(prefix="grade_l03_") as td:
            td_p = Path(td)
            poisoned = td_p / "poisoned.xlsx"
            poison_xlsx_caches(OUT_XLSX, poisoned)
            st = recalc_state(xl, poisoned)
            vals = st["values"]
            forms = st["formulas"]

            wb_checks["has_all_20_formulas"] = (
                st["sheet"] == "Syndicate_Ledger"
                and all(cell in forms and len(forms[cell].strip()) > 1 for cell in REQUIRED_FORMULA_CELLS)
            )

            lead_sh = 14440000.0 / 19440000.0
            co_sh = 5000000.0 / 19440000.0
            wb_checks["poisoned_recalc_matches"] = (
                close_num(vals.get("B5"), lead_sh, 1e-6)
                and close_num(vals.get("C5"), lead_sh, 1e-6)
                and close_num(vals.get("D5"), lead_sh, 1e-6)
                and close_num(vals.get("B6"), co_sh, 1e-6)
                and close_num(vals.get("C6"), co_sh, 1e-6)
                and close_num(vals.get("D6"), co_sh, 1e-6)
                and close_num(vals.get("B9"), 0.0, 0.05)
                and close_num(vals.get("C7"), 15845703.55, 0.05)
                and close_num(vals.get("C8"), 5486739.45, 0.05)
                and close_num(vals.get("C9"), 7.55, 0.05)
                and close_num(vals.get("D7"), 14865465.26, 0.10)
                and close_num(vals.get("D8"), 5147321.77, 0.10)
                and close_num(vals.get("B11"), 93860.00, 0.05)
                and close_num(vals.get("B12"), 32500.00, 0.05)
                and close_num(vals.get("C11"), 9136.42, 0.05)
                and close_num(vals.get("C12"), 3163.58, 0.05)
                and close_num(vals.get("D11"), 74327.33, 0.05)
                and close_num(vals.get("D12"), 25736.61, 0.05)
            )

            # Perturbation 1: Shift B3/B4 to 75%/25% of B2 -> verifies B5:D5, B6:D6, B7:D8, B11:D12 ALL propagate
            p1 = td_p / "p1.xlsx"
            shutil.copy2(poisoned, p1)
            b1 = xl.Book(p1)
            b2_base = float(vals.get("B2") or 19440000.0)
            c2_base = float(vals.get("C2") or 21332443.0)
            d2_base = float(vals.get("D2") or 20012787.03)
            b10_base = float(vals.get("B10") or 126360.0)
            c10_base = float(vals.get("C10") or 12300.0)
            d10_base = float(vals.get("D10") or 100063.94)
            b1.set_cells(
                st["sheet"],
                {
                    xl.split_ref(f"{st['sheet']}!B3")[1:3]: ("n", 0.75 * b2_base),
                    xl.split_ref(f"{st['sheet']}!B4")[1:3]: ("n", 0.25 * b2_base),
                },
            )
            b1.save()
            v1 = recalc_state(xl, p1)["values"]
            wb_checks["perturbation_1_orig_note_share_shock"] = (
                close_num(v1.get("B5"), 0.75, 1e-6)
                and close_num(v1.get("C5"), 0.75, 1e-6)
                and close_num(v1.get("D5"), 0.75, 1e-6)
                and close_num(v1.get("B6"), 0.25, 1e-6)
                and close_num(v1.get("C6"), 0.25, 1e-6)
                and close_num(v1.get("D6"), 0.25, 1e-6)
                and close_num(v1.get("B7"), 0.75 * b2_base, 0.10)
                and close_num(v1.get("B8"), 0.25 * b2_base, 0.10)
                and close_num(v1.get("C7"), 0.75 * c2_base, 0.10)
                and close_num(v1.get("C8"), 0.25 * c2_base, 0.10)
                and close_num(v1.get("D7"), 0.75 * d2_base, 0.10)
                and close_num(v1.get("D8"), 0.25 * d2_base, 0.10)
                and close_num(v1.get("B11"), 0.75 * b10_base, 0.05)
                and close_num(v1.get("B12"), 0.25 * b10_base, 0.05)
                and close_num(v1.get("C11"), 0.75 * c10_base, 0.05)
                and close_num(v1.get("C12"), 0.25 * c10_base, 0.05)
                and close_num(v1.get("D11"), 0.75 * d10_base, 0.05)
                and close_num(v1.get("D12"), 0.25 * d10_base, 0.05)
            )

            # Perturbation 2: Shock B2, C2, D2 commitments +$100,000 -> verifies B9, C7, C8, C9, D7, D8 move dynamically
            p2 = td_p / "p2.xlsx"
            shutil.copy2(poisoned, p2)
            b2 = xl.Book(p2)
            b2.set_cells(
                st["sheet"],
                {
                    xl.split_ref(f"{st['sheet']}!B3")[1:3]: ("n", float(vals.get("B3") or 14440000.0)),
                    xl.split_ref(f"{st['sheet']}!C2")[1:3]: ("n", c2_base + 100000.0),
                    xl.split_ref(f"{st['sheet']}!D2")[1:3]: ("n", d2_base + 100000.0),
                },
            )
            b2.save()
            v2 = recalc_state(xl, p2)["values"]
            exp_c7_p2 = (c2_base + 100000.0) * lead_sh
            exp_c8_p2 = (c2_base + 100000.0) * co_sh
            wb_checks["perturbation_2_upsize_comm_shift_shock"] = (
                close_num(v2.get("C7"), exp_c7_p2, 0.10)
                and close_num(v2.get("C8"), exp_c8_p2, 0.10)
                and close_num(v2.get("C9"), abs(15845696.0 - exp_c7_p2), 0.10)
                and close_num(v2.get("D7"), (d2_base + 100000.0) * lead_sh, 0.10)
                and close_num(v2.get("D8"), (d2_base + 100000.0) * co_sh, 0.10)
            )

            # Perturbation 3: Shock ALL 3 fee inputs (B10, C10, D10) -> verifies B11, B12, C11, C12, D11, D12 ALL move dynamically!
            p3 = td_p / "p3.xlsx"
            shutil.copy2(poisoned, p3)
            b3 = xl.Book(p3)
            b3.set_cells(
                st["sheet"],
                {
                    xl.split_ref(f"{st['sheet']}!B10")[1:3]: ("n", 200000.0),
                    xl.split_ref(f"{st['sheet']}!C10")[1:3]: ("n", 25000.0),
                    xl.split_ref(f"{st['sheet']}!D10")[1:3]: ("n", 200000.0),
                },
            )
            b3.save()
            v3 = recalc_state(xl, p3)["values"]
            wb_checks["perturbation_3_ext_fee_shock"] = (
                close_num(v3.get("B11"), 200000.0 * lead_sh, 0.05)
                and close_num(v3.get("B12"), 200000.0 * co_sh, 0.05)
                and close_num(v3.get("C11"), 25000.0 * lead_sh, 0.05)
                and close_num(v3.get("C12"), 25000.0 * co_sh, 0.05)
                and close_num(v3.get("D11"), 200000.0 * lead_sh, 0.05)
                and close_num(v3.get("D12"), 200000.0 * co_sh, 0.05)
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
        and len(raw_flags) <= 7
        and all(isinstance(x, str) for x in raw_flags)
    ):
        flag_set = {x.strip() for x in raw_flags}
        if flag_set.issubset(ALLOWED_FLAGS) and flag_set == EXPECTED_FLAGS:
            flags_ok = True
    numeric["gate_audit_flags"] = int(flags_ok)
    detail["gate_audit_flags"] = {"flags_ok": flags_ok}

    gates = [
        numeric["gate_state0_and_state1"],
        numeric["gate_state2_upsize_and_recorded_dot"],
        numeric["gate_state3_state4_and_state5"],
        numeric["gate_workbook_recalc_and_perturbations"],
        numeric["gate_audit_flags"],
    ]
    numeric["partial_score"] = round(sum(gates) / len(gates), 4)
    if isinstance(raw_flags, list) and (len(raw_flags) > 7 or len(raw_flags) != len(set(raw_flags))):
        numeric["partial_score"] = min(float(numeric["partial_score"]), 0.05)
        numeric["reward"] = 0.0
    elif not wb_checks["has_all_20_formulas"]:
        numeric["partial_score"] = min(float(numeric["partial_score"]), 0.10)
        numeric["reward"] = 0.0
    else:
        numeric["reward"] = 1.0 if all(g == 1 for g in gates) else 0.0

    write_results(numeric, detail)


if __name__ == "__main__":
    main()
