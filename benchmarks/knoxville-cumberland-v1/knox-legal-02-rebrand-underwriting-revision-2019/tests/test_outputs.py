#!/usr/bin/env python3
"""Deterministic .xlsm + .json verifier for knox-legal-02-rebrand-underwriting-revision-2019.

Enforces:
1. 200 KB anti-dump limit & strict JSON schema/type checks.
2. vbaProject.bin SHA-256 preservation & full XML <f> formula preservation across untouched model formulas
   (proving the deliverable .xlsm was NEVER saved via LibreOffice or openpyxl).
3. Poisoned-cache headless LibreOffice recalculation on a throwaway copy (proving live formula evaluation).
4. Three orthogonal Tickmark driver perturbations propagating cleanly across sheets.
5. Coherent whole-set fee-ramp variant support & anti-scattergun audit_flags gating.
"""
from __future__ import annotations

import hashlib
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
OUT_XLSM = WORKSPACE / "output/knoxville_rebrand_model_2019_12.xlsm"
OUT_JSON = WORKSPACE / "output/rebrand_ic_summary.json"
ORIG_XLSM = WORKSPACE / "dataroom/Model/Four Points - Knoxville, TN Model (2018 09 24)Closingv2.xlsm"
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
    "CLOSING_MODEL_EXPIRATION_DATE_FORMULA_OFF_BY_ONE_MONTH",
    "CONTINGENT_TERMINATION_NOTE_SECURED_BY_SENIOR_DEED_OF_TRUST",
    "DEFERRED_TERMINATION_NOTE_ACCRUES_CURRENT_COUPON_PRE_MATURITY",
    "MISLABELED_LEGAL_FOLDER_TERMINATION_DRAFT_WRONG_PROPERTY_REF",
    "NEW_FRANCHISE_EXCLUSIVITY_COVERS_ALL_FRANCHISOR_BRANDS",
    "REVISED_BUDGET_UPSIZES_SENIOR_LOAN_COMMITMENT_IN_SOURCES",
    "TERMINATION_AGREEMENT_WAIVES_SYSTEM_REMOVAL_FEE",
}

EXPECTED_FLAGS = {
    "CLOSING_MODEL_EXPIRATION_DATE_FORMULA_OFF_BY_ONE_MONTH",
    "MISLABELED_LEGAL_FOLDER_TERMINATION_DRAFT_WRONG_PROPERTY_REF",
}

# Exact allowlist of cells legitimately modified from Closingv2.xlsm
EDITABLE_INPUT_CELLS = {
    ("Cover Page", "B6"),
    ("Renovation & AP", "C10"),
    ("Renovation & AP", "C11"),
    ("Renovation & AP", "C12"),
    ("Renovation & AP", "C13"),
    ("Renovation & AP", "C15"),
    ("Renovation & AP", "C16"),
    ("Renovation & AP", "C17"),
    ("Renovation & AP", "C18"),
    ("Renovation & AP", "C19"),
    ("Renovation & AP", "C20"),
    ("Renovation & AP", "C21"),
    ("Renovation & AP", "C22"),
    ("Renovation & AP", "C23"),
    ("Renovation & AP", "C24"),
    ("Renovation & AP", "C25"),
    ("Renovation & AP", "C26"),
    ("Renovation & AP", "C27"),
    ("Renovation & AP", "C28"),
    ("Renovation & AP", "C32"),
    ("Renovation & AP", "C33"),
    ("Renovation & AP", "C35"),
    ("Renovation & AP", "B37"),
    ("CF Analysis - Input", "X45"),
    ("CF Analysis - Input", "AB45"),
    ("CF Analysis - Input", "AF45"),
}


def norm_formula(f: Any) -> str:
    return re.sub(r"\s+", "", str(f or "").lstrip("=")).upper()


def same_const(vo: Any, vn: Any) -> bool:
    if (
        isinstance(vo, (int, float))
        and not isinstance(vo, bool)
        and isinstance(vn, (int, float))
        and not isinstance(vn, bool)
    ):
        return abs(float(vo) - float(vn)) <= 1e-9 * max(1.0, abs(float(vo)))
    return vo == vn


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


def poison_xlsm_caches(src: Path, dst: Path) -> None:
    """Poison cached numeric <v> inside formula cells on scored sheets so stale caches fail without live formulas."""
    import xl  # type: ignore

    b = xl.Book(src)
    target_parts = {
        b.part(s)
        for s in ["Summary", "Assumptions", "Renovation & AP", "CF Analysis - Input"]
        if s in b.sheets
    }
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
            if item.filename in target_parts:
                data = cell_re.sub(poison_cell, data)
            zout.writestr(item, data)
    dst.write_bytes(buf.getvalue())


def main() -> None:
    numeric: dict[str, float | int] = {
        "reward": 0.0,
        "partial_score": 0.0,
        "gate_franchise_exit_and_supply": 0,
        "gate_new_franchise_and_budget_comparison": 0,
        "gate_xlsm_structure_vba_and_formulas": 0,
        "gate_xlsm_poisoned_recalc_and_perturbations": 0,
        "gate_json_model_sync_and_flags": 0,
    }
    detail: dict[str, Any] = {}

    if not OUT_JSON.is_file() or not OUT_XLSM.is_file():
        detail["fatal"] = f"Missing deliverable(s): json={OUT_JSON.is_file()}, xlsm={OUT_XLSM.is_file()}"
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

    vspec_all = json.loads((HERE / "variants.json").read_text(encoding="utf-8"))
    fee_variants = vspec_all["fee_ramp_variants"]
    accepted_exp_dates = set(vspec_all["accepted_prior_brand_expiration_dates"])

    pfe = payload.get("prior_franchise_exit") if isinstance(payload.get("prior_franchise_exit"), dict) else {}
    nft = payload.get("new_franchise_terms") if isinstance(payload.get("new_franchise_terms"), dict) else {}
    dbc = (
        payload.get("december_2019_budget_comparison")
        if isinstance(payload.get("december_2019_budget_comparison"), dict)
        else {}
    )
    rmo = (
        payload.get("revised_xlsm_model_outputs")
        if isinstance(payload.get("revised_xlsm_model_outputs"), dict)
        else {}
    )

    # Gate 1: Prior Franchise Exit & Supply Memo Reconciliation
    c1 = {
        "prior_exp_date": pfe.get("prior_brand_contractual_expiration_date") in accepted_exp_dates,
        "departure_date": pfe.get("system_departure_date") == "2019-12-02",
        "consequential_ld_claim": close_num(pfe.get("prior_consequential_ld_claim_usd"), 1700859.00, 2.0),
        "closing_budgeted_ld": close_num(pfe.get("closing_budgeted_ld_usd"), 965000.00, 1.0),
        "executed_upfront_cash_ld": close_num(pfe.get("executed_upfront_cash_ld_usd"), 450000.00, 1.0),
        "upfront_cash_ld_variance": close_num(pfe.get("upfront_cash_ld_variance_vs_closing_budget_usd"), -515000.00, 1.0),
        "contingent_note_principal": close_num(pfe.get("executed_contingent_note_principal_usd"), 950000.00, 1.0),
        "system_removal_fee": close_num(pfe.get("system_removal_fee_usd"), 10000.00, 1.0),
        "preliminary_supply_rooms": is_strict_int(pfe.get("preliminary_memo_downtown_new_supply_rooms"))
        and pfe.get("preliminary_memo_downtown_new_supply_rooms") == 976,
        "final_supply_rooms": is_strict_int(pfe.get("final_memo_downtown_new_supply_rooms"))
        and pfe.get("final_memo_downtown_new_supply_rooms") == 718,
    }
    numeric["gate_franchise_exit_and_supply"] = int(all(c1.values()))
    detail["gate_franchise_exit_and_supply"] = c1

    # Gate 2: New Franchise Terms (#54762) & Dec 3, 2019 Budget Comparison
    c2 = {
        "facility_number": is_strict_int(nft.get("approved_facility_number"))
        and nft.get("approved_facility_number") == 54762,
        "royalty_y1": close_num(nft.get("royalty_rate_year1_decimal"), 0.03, 1e-5),
        "royalty_y2": close_num(nft.get("royalty_rate_year2_decimal"), 0.04, 1e-5),
        "royalty_y3_plus": close_num(nft.get("royalty_rate_year3_plus_decimal"), 0.05, 1e-5),
        "program_fee": close_num(nft.get("program_fee_rate_decimal"), 0.04, 1e-5),
        "revised_construction": close_num(dbc.get("revised_construction_total_usd"), 7965000.00, 2.0),
        "revised_ffe_with_ose": close_num(dbc.get("revised_ffe_total_with_ose_usd"), 4485000.00, 2.0),
        "revised_contingency_sched": close_num(dbc.get("revised_contingency_schedule_usd"), 454200.64, 2.0),
        "companion_renovation_total": close_num(dbc.get("companion_renovation_tab_total_usd"), 13431361.64, 2.0),
        "bc_total_project_cost": close_num(dbc.get("total_project_cost_usd"), 31556885.23, 2.0),
        "bc_funding_gap": close_num(dbc.get("uses_minus_sources_funding_gap_usd"), 3784838.23, 2.0),
    }
    numeric["gate_new_franchise_and_budget_comparison"] = int(all(c2.values()))
    detail["gate_new_franchise_and_budget_comparison"] = c2

    # Gate 3 & Gate 4: .xlsm VBA Integrity + Full Formula Preservation + Poisoned Recalc + 3 Perturbations
    c3 = {
        "vba_macro_binary_preserved": False,
        "cover_page_brand_updated": False,
        "untouched_formulas_preserved": False,
        "key_rollup_formulas_intact": False,
    }
    c4 = {
        "fee_variant_matched": False,
        "poisoned_recalc_renovation_and_cost": False,
        "poisoned_recalc_noi_and_valuation": False,
        "perturbation_1_contingency_shock": False,
        "perturbation_2_yr3_fee_shock": False,
        "perturbation_3_exit_cap_shock": False,
    }
    matched_var_name = None
    matched_var: dict[str, Any] = fee_variants["contractual_royalty_plus_program_primary"]

    try:
        import xl  # type: ignore

        with zipfile.ZipFile(ORIG_XLSM, "r") as z_orig, zipfile.ZipFile(OUT_XLSM, "r") as z_out:
            if "xl/vbaProject.bin" in z_out.namelist():
                h_orig = hashlib.sha256(z_orig.read("xl/vbaProject.bin")).hexdigest()
                h_out = hashlib.sha256(z_out.read("xl/vbaProject.bin")).hexdigest()
                c3["vba_macro_binary_preserved"] = h_orig == h_out

        b_orig = xl.Book(ORIG_XLSM)
        b_out = xl.Book(OUT_XLSM)

        # Cover Page brand check
        cp_b6 = b_out.cells("Cover Page").get(xl.split_ref("Cover Page!B6")[1:3])
        c3["cover_page_brand_updated"] = (
            cp_b6 is not None
            and isinstance(xl.stored(cp_b6), str)
            and "TAPESTRY" in str(xl.stored(cp_b6)).upper()
        )

        # Check EVERY sheet (all 33 tabs): exact formula-text preservation AND untouched constant-cell preservation
        tampered_formulas: list[str] = []
        tampered_constants: list[str] = []
        sheets_match = set(b_out.sheets) == set(b_orig.sheets)
        if not sheets_match:
            detail["sheet_set_mismatch"] = sorted(set(b_orig.sheets) ^ set(b_out.sheets))
        else:
            for sname in b_orig.sheets:
                orig_c = b_orig.cells(sname)
                out_c = b_out.cells(sname)
                for pos in set(orig_c) | set(out_c):
                    a1_ref = xl.a1(*pos)
                    if (sname, a1_ref) in EDITABLE_INPUT_CELLS:
                        continue
                    ro = orig_c.get(pos, {})
                    rn = out_c.get(pos, {})
                    fo = ro.get("f")
                    fn = rn.get("f")
                    if fo is not None:
                        if fn is None or norm_formula(fn) != norm_formula(fo):
                            tampered_formulas.append(f"{sname}!{a1_ref}")
                    else:
                        if fn is not None:
                            tampered_constants.append(f"{sname}!{a1_ref}")
                        else:
                            vo = xl.stored(ro) if pos in orig_c else None
                            vn = xl.stored(rn) if pos in out_c else None
                            if not same_const(vo, vn):
                                tampered_constants.append(f"{sname}!{a1_ref}")
        c3["untouched_formulas_preserved"] = sheets_match and len(tampered_formulas) == 0 and len(tampered_constants) == 0
        if tampered_formulas:
            detail["tampered_formulas_sample"] = tampered_formulas[:15]
        if tampered_constants:
            detail["tampered_constants_sample"] = tampered_constants[:15]

        reno_out = b_out.cells("Renovation & AP")
        cf_out = b_out.cells("CF Analysis - Input")
        c3["key_rollup_formulas_intact"] = all(
            reno_out.get(xl.split_ref(f"Renovation & AP!{r}")[1:3], {}).get("f")
            for r in ["C6", "C14", "C29", "C31", "C34", "C36", "C37", "C39", "C41"]
        ) and all(
            cf_out.get(xl.split_ref(f"CF Analysis - Input!{r}")[1:3], {}).get("f")
            for r in ["AJ45", "AN45", "W45", "AA45", "AE45", "W67", "AE67"]
        )

        # Poison caches and recalculate on throwaway copy
        with tempfile.TemporaryDirectory(prefix="grade_l02_") as td:
            td_p = Path(td)
            poisoned = td_p / "poisoned.xlsm"
            poison_xlsm_caches(OUT_XLSM, poisoned)
            res0, _ = xl.recalculate(poisoned, iterate=True)

            def rv(res_map: dict[str, Any], sname: str, a1_r: str) -> Any:
                _, ci, ri, _, _ = xl.split_ref(f"{sname}!{a1_r}")
                if (ci, ri) in res_map.get(sname, {}):
                    return res_map[sname][(ci, ri)]
                rec = xl.Book(poisoned).cells(sname).get((ci, ri))
                return xl.stored(rec) if rec else None

            got_fees = [
                rv(res0, "CF Analysis - Input", "X45"),
                rv(res0, "CF Analysis - Input", "AB45"),
                rv(res0, "CF Analysis - Input", "AF45"),
                rv(res0, "CF Analysis - Input", "AJ45"),
                rv(res0, "CF Analysis - Input", "AN45"),
            ]
            for vname, vdata in fee_variants.items():
                exp_f = vdata["cf_fee_rates_yr1_to_yr5"]
                if all(close_num(g, e, 1e-5) for g, e in zip(got_fees, exp_f)):
                    matched_var_name = vname
                    matched_var = vdata
                    break

            c4["fee_variant_matched"] = matched_var_name is not None
            c4["poisoned_recalc_renovation_and_cost"] = (
                close_num(rv(res0, "Renovation & AP", "C14"), 7965000.00, 2.0)
                and close_num(rv(res0, "Renovation & AP", "C29"), 4485000.00, 2.0)
                and close_num(rv(res0, "Renovation & AP", "C31"), 498000.00, 2.0)
                and close_num(rv(res0, "Renovation & AP", "C35"), 450000.00, 2.0)
                and close_num(rv(res0, "Renovation & AP", "C36"), 2286463.69, 3.0)
                and close_num(rv(res0, "Renovation & AP", "C37"), 515776.23, 3.0)
                and close_num(rv(res0, "Renovation & AP", "C39"), 15252239.92, 5.0)
                and close_num(rv(res0, "Assumptions", "D18"), 31630860.83, 5.0)
                and close_num(rv(res0, "Assumptions", "E40"), 12190860.83, 5.0)
            )
            c4["poisoned_recalc_noi_and_valuation"] = (
                close_num(rv(res0, "CF Analysis - Input", "W45"), matched_var["model_year1_franchise_fee_usd"], 3.0)
                and close_num(rv(res0, "CF Analysis - Input", "AA45"), matched_var["model_year2_franchise_fee_usd"], 3.0)
                and close_num(rv(res0, "CF Analysis - Input", "AE45"), matched_var["model_year3_franchise_fee_usd"], 3.0)
                and close_num(rv(res0, "CF Analysis - Input", "W67"), matched_var["model_year1_noi_usd"], 5.0)
                and close_num(rv(res0, "CF Analysis - Input", "AE67"), matched_var["model_year3_noi_usd"], 5.0)
                and close_num(rv(res0, "Assumptions", "C29"), matched_var["model_terminal_gross_valuation_usd"], 10.0)
            )

            # Perturbation 1: Contingency rate B37 0.035 -> 0.055 (+2.0% * $14,736,463.69 = +$294,729.27)
            p1 = td_p / "p1.xlsm"
            shutil.copy2(poisoned, p1)
            bp1 = xl.Book(p1)
            bp1.set_cells("Renovation & AP", {xl.split_ref("Renovation & AP!B37")[1:3]: ("n", 0.055)})
            bp1.save()
            r1, _ = xl.recalculate(p1, iterate=True)
            c4["perturbation_1_contingency_shock"] = (
                close_num(rv(r1, "Renovation & AP", "C37"), 810505.50, 5.0)
                and close_num(rv(r1, "Assumptions", "D18"), 31925590.10, 8.0)
                and close_num(rv(r1, "Assumptions", "E40"), 12485590.10, 8.0)
            )

            # Perturbation 2: Year 3 Franchise Fee AF45 +0.02 -> flows into AJ45, AN45, AE45 (+0.02*AE21), AE67 (-0.02*AE21), Assump!C29
            p2 = td_p / "p2.xlsm"
            shutil.copy2(poisoned, p2)
            bp2 = xl.Book(p2)
            base_af45 = float(matched_var["cf_fee_rates_yr1_to_yr5"][2])
            shock_af45 = round(base_af45 + 0.02, 4)
            bp2.set_cells("CF Analysis - Input", {xl.split_ref("CF Analysis - Input!AF45")[1:3]: ("n", shock_af45)})
            bp2.save()
            r2, _ = xl.recalculate(p2, iterate=True)
            ae21_room_rev = float(rv(res0, "CF Analysis - Input", "AE21") or 5772621.0)
            exp_ae67_p2 = matched_var["model_year3_noi_usd"] - 0.02 * ae21_room_rev
            c4["perturbation_2_yr3_fee_shock"] = (
                close_num(rv(r2, "CF Analysis - Input", "AJ45"), shock_af45, 1e-5)
                and close_num(rv(r2, "CF Analysis - Input", "AN45"), shock_af45, 1e-5)
                and close_num(rv(r2, "CF Analysis - Input", "AE67"), exp_ae67_p2, 10.0)
                and float(rv(r2, "Assumptions", "C29") or 0.0) < matched_var["model_terminal_gross_valuation_usd"] - 500000.0
            )

            # Perturbation 3: Scenarios!E31 Exit Cap Rate 0.085 -> 0.095 -> Assump!C29 scales by (0.085 / 0.095)
            p3 = td_p / "p3.xlsm"
            shutil.copy2(poisoned, p3)
            bp3 = xl.Book(p3)
            bp3.set_cells("Scenarios", {xl.split_ref("Scenarios!E31")[1:3]: ("n", 0.095)})
            bp3.save()
            r3, _ = xl.recalculate(p3, iterate=True)
            exp_c29_p3 = matched_var["model_terminal_gross_valuation_usd"] * (0.085 / 0.095)
            c4["perturbation_3_exit_cap_shock"] = close_num(rv(r3, "Assumptions", "C29"), exp_c29_p3, 25.0)
    except Exception as exc:
        detail["xlsm_error"] = str(exc)[:500]

    numeric["gate_xlsm_structure_vba_and_formulas"] = int(all(c3.values()))
    detail["gate_xlsm_structure_vba_and_formulas"] = c3
    numeric["gate_xlsm_poisoned_recalc_and_perturbations"] = int(all(c4.values()))
    detail["gate_xlsm_poisoned_recalc_and_perturbations"] = {**c4, "matched_variant": matched_var_name}

    # Gate 5: JSON Revised Model Sync + Anti-Scattergun Audit Flags
    raw_flags = payload.get("audit_flags")
    flags_ok = False
    if (
        isinstance(raw_flags, list)
        and len(raw_flags) == len(set(raw_flags))
        and len(raw_flags) <= 3
        and all(isinstance(x, str) for x in raw_flags)
    ):
        flag_set = {x.strip() for x in raw_flags}
        if flag_set.issubset(ALLOWED_FLAGS) and flag_set == EXPECTED_FLAGS:
            flags_ok = True

    c5 = {
        "json_matches_fee_variant": matched_var_name is not None,
        "model_reno_total": close_num(rmo.get("model_renovation_ap_total_usd"), 15252239.92, 5.0),
        "model_total_project_cost": close_num(rmo.get("model_total_project_cost_usd"), 31630860.83, 5.0),
        "model_dev_equity": close_num(rmo.get("model_developer_equity_required_usd"), 12190860.83, 5.0),
        "model_yr1_fee": close_num(rmo.get("model_year1_franchise_fee_usd"), matched_var["model_year1_franchise_fee_usd"], 3.0),
        "model_yr2_fee": close_num(rmo.get("model_year2_franchise_fee_usd"), matched_var["model_year2_franchise_fee_usd"], 3.0),
        "model_yr3_fee": close_num(rmo.get("model_year3_franchise_fee_usd"), matched_var["model_year3_franchise_fee_usd"], 3.0),
        "model_yr1_noi": close_num(rmo.get("model_year1_noi_usd"), matched_var["model_year1_noi_usd"], 5.0),
        "model_yr3_noi": close_num(rmo.get("model_year3_noi_usd"), matched_var["model_year3_noi_usd"], 5.0),
        "model_terminal_gross_val": close_num(
            rmo.get("model_terminal_gross_valuation_usd"), matched_var["model_terminal_gross_valuation_usd"], 10.0
        ),
        "audit_flags_exact": flags_ok,
    }
    numeric["gate_json_model_sync_and_flags"] = int(all(c5.values()))
    detail["gate_json_model_sync_and_flags"] = c5

    gates = [
        numeric["gate_franchise_exit_and_supply"],
        numeric["gate_new_franchise_and_budget_comparison"],
        numeric["gate_xlsm_structure_vba_and_formulas"],
        numeric["gate_xlsm_poisoned_recalc_and_perturbations"],
        numeric["gate_json_model_sync_and_flags"],
    ]
    numeric["partial_score"] = round(sum(gates) / len(gates), 4)
    if isinstance(raw_flags, list) and (len(raw_flags) > 3 or len(raw_flags) != len(set(raw_flags))):
        numeric["partial_score"] = min(float(numeric["partial_score"]), 0.05)
        numeric["reward"] = 0.0
    elif not (c3["vba_macro_binary_preserved"] and c3["untouched_formulas_preserved"] and c3["key_rollup_formulas_intact"]):
        numeric["partial_score"] = min(float(numeric["partial_score"]), 0.10)
        numeric["reward"] = 0.0
    else:
        numeric["reward"] = 1.0 if all(g == 1 for g in gates) else 0.0

    write_results(numeric, detail)


if __name__ == "__main__":
    main()
