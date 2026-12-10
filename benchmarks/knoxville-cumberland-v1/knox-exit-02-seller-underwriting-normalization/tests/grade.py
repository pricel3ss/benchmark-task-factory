#!/usr/bin/env python3
"""Ungameable 6-Layer `.xlsx` + Structured JSON Verifier for knox-exit-02-seller-underwriting-normalization.

Enforces all 6 Shark-Tank Verifier Layers:
  1. Poisoned-cache fresh recalculation of `buyer_t12_bridge.xlsx` in LibreOffice 26.8.3.1 (via `xl.py`).
  2. Direct OOXML `<f>` formula-preservation & untouched locked-cell check across all 3 tabs + 0 formula errors.
  3. 3 orthogonal Tickmark input-perturbation passes verifying dynamic formula linkage across tabs.
  4. 100% all-or-nothing `critical_gate` on Executive Summary, Tax Reconstruction, Normalized NOI, and Cap Rate cells.
  5. Companion-gated `ic_valuation_recommendation` + capped location-keyed `flags` (> 6 flags -> 0 flag points) + `variants.json`.
  6. Numeric-only `/logs/verifier/reward.json` (explicit `int`/`float` casts) + per-value `/logs/verifier/reward_detail.json` (`rows`).
"""
from __future__ import annotations

import argparse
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

HERE = Path(__file__).resolve().parent
VARIANTS_PATH = HERE / "variants.json"

FORMULA_ERRORS = {"#REF!", "#NAME?", "#VALUE!", "#N/A", "#DIV/0!", "#NUM!", "#NULL!", "Err:522", "Err:523"}

EXPECTED_PRIMARY: dict[str, tuple[Any, float, str]] = {
    # key_name: (expected, abs_tol, severity)
    "physical_guestroom_keys": (130, 0.0, "major"),
    "total_operating_revenue_usd": (7999568.0, 2.5, "critical_gate"),
    "gross_operating_profit_usd": (3700804.0, 2.5, "critical_gate"),
    "property_tax_expense_usd": (147028.0, 2.5, "critical_gate"),
    "broker_adjusted_ebitda_3pct_mgmt_usd": (3225898.0, 2.5, "critical_gate"),
    "broker_noi_after_4pct_ffe_usd": (2905916.0, 2.5, "critical_gate"),
    "negative_monthly_total_taxes_entries_sum_usd": (-151616.0, 1.0, "critical_gate"),
    "knox_county_real_property_annual_tax_usd": (105594.0, 0.05, "critical_gate"),
    "city_of_knoxville_real_property_gross_tax_usd": (146472.16, 0.05, "critical_gate"),
    "city_of_knoxville_real_property_discounted_tax_usd": (145007.44, 0.05, "critical_gate"),
    "statutory_2024_total_property_tax_gross_levy_usd": (254981.53, 0.10, "critical_gate"),
    "statutory_2024_total_property_tax_discounted_levy_usd": (253516.81, 0.10, "critical_gate"),
    "t12_tax_understatement_vs_gross_levy_usd": (107953.53, 2.5, "critical_gate"),
    "t12_tax_understatement_vs_discounted_levy_usd": (106488.81, 2.5, "critical_gate"),
    "normalized_t12_noi_discounted_tax_usd": (2799427.19, 2.5, "critical_gate"),
    "normalized_entry_cap_rate_discounted_tax": (0.075660, 0.000015, "critical_gate"),
    "normalized_t12_noi_gross_tax_usd": (2797962.47, 2.5, "critical_gate"),
    "normalized_entry_cap_rate_gross_tax": (0.075621, 0.000015, "critical_gate"),
    "t12_physical_room_nights": (47450, 0.5, "major"),
    "t12_rooms_sold": (33619, 0.5, "major"),
    "pnl_t12_occupancy_pct": (71.2, 0.05, "major"),
    "str_t12_occupancy_pct": (70.8514, 0.015, "major"),
    "pnl_minus_str_occupancy_gap_pct_pts": (0.3486, 0.02, "major"),
    "str_t12_mpi_index": (99.53, 0.02, "major"),
    "str_t12_ari_index": (94.89, 0.02, "major"),
    "str_t12_rgi_index": (94.45, 0.02, "major"),
    "other_operated_expense_post_shift_monthly_avg_change_usd": (-26967.38, 1.0, "major"),
    "pre_shift_parking_cost_of_sales_total_usd": (110199.0, 1.0, "major"),
    "post_shift_parking_cost_of_sales_total_usd": (0.0, 0.5, "major"),
}

# Executive_Summary cell coordinates corresponding to critical/major workbook checks
WORKBOOK_EXEC_CELLS: dict[str, tuple[str, Any, float, str]] = {
    "xlsx_exec_keys_C8": ("C8", 130.0, 0.0, "major"),
    "xlsx_exec_rep_rev_C11": ("C11", 7999568.0, 2.5, "critical_gate"),
    "xlsx_exec_rep_gop_C12": ("C12", 3700804.0, 2.5, "critical_gate"),
    "xlsx_exec_rep_tax_C13": ("C13", 147028.0, 2.5, "critical_gate"),
    "xlsx_exec_rep_ebitda_C14": ("C14", 3225898.0, 2.5, "critical_gate"),
    "xlsx_exec_rep_noi_C15": ("C15", 2905916.0, 2.5, "critical_gate"),
    "xlsx_exec_neg_tax_C18": ("C18", -151616.0, 1.0, "critical_gate"),
    "xlsx_exec_stat_tax_gross_C19": ("C19", 254981.53, 0.10, "critical_gate"),
    "xlsx_exec_stat_tax_disc_C20": ("C20", 253516.81, 0.10, "critical_gate"),
    "xlsx_exec_tax_adj_gross_C21": ("C21", 107953.53, 2.5, "critical_gate"),
    "xlsx_exec_tax_adj_disc_C22": ("C22", 106488.81, 2.5, "critical_gate"),
    "xlsx_exec_norm_noi_disc_C23": ("C23", 2799427.19, 2.5, "critical_gate"),
    "xlsx_exec_norm_cap_disc_C24": ("C24", 0.075660, 0.000015, "critical_gate"),
    "xlsx_exec_norm_noi_gross_C25": ("C25", 2797962.47, 2.5, "critical_gate"),
    "xlsx_exec_norm_cap_gross_C26": ("C26", 0.075621, 0.000015, "critical_gate"),
    "xlsx_exec_avail_rooms_C29": ("C29", 47450.0, 0.5, "major"),
    "xlsx_exec_sold_rooms_C30": ("C30", 33619.0, 0.5, "major"),
    "xlsx_exec_pnl_occ_C31": ("C31", 71.2, 0.05, "major"),
    "xlsx_exec_str_occ_C32": ("C32", 70.8514, 0.015, "major"),
    "xlsx_exec_occ_gap_C33": ("C33", 0.3486, 0.02, "major"),
    "xlsx_exec_str_rgi_C36": ("C36", 94.45, 0.02, "major"),
    "xlsx_exec_ooe_drop_C37": ("C37", -26967.38, 1.0, "major"),
    "xlsx_exec_parking_cos_C38": ("C38", 110199.0, 1.0, "major"),
}

REQUIRED_FORMULA_CELLS: dict[str, list[str]] = {
    "Executive_Summary": [
        "C11", "C12", "C13", "C14", "C15", "C18", "C19", "C20",
        "C21", "C22", "C23", "C24", "C25", "C26", "C29", "C30", "C33", "C37", "C38",
    ],
    "Monthly_T12_Spread": (
        [f"{col}{r}" for r in (10, 13, 18, 19, 21) for col in ("C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N")]
        + [f"O{r}" for r in range(5, 23)]
        + [f"Q{r}" for r in range(5, 23)]
    ),
    "Property_Tax_Schedule": ["G5", "G6", "G7", "G8", "E9", "F9", "G9"],
}

LOCKED_TYPED_CELLS: list[tuple[str, str, float]] = [
    ("Executive_Summary", "C5", 37000000.0),
    ("Executive_Summary", "C6", 0.03),
    ("Executive_Summary", "C7", 0.04),
    ("Property_Tax_Schedule", "E7", 1221.00),
    ("Property_Tax_Schedule", "E8", 1694.37),
]

EXPECTED_MONTHLY_TAX_SERIES = [
    21853.0, 39853.0, 36228.0, -50509.0, -101107.0, 21790.0,
    21886.0, 31886.0, 49434.0, 21944.0, 31886.0, 21886.0,
]


def find_xl_module() -> Any:
    cands = [
        Path(os.environ.get("XL_HOME", "/opt/xl")),
        Path("/workspace/tools/xl"),
    ]
    if len(HERE.parents) > 2:
        cands.append(HERE.parents[2] / "lender-deals-v1/_shared/xl")
    for cand in cands:
        if (cand / "xl.py").is_file():
            sys.path.insert(0, str(cand))
            import xl  # type: ignore
            return xl
    raise RuntimeError("xl.py module not found")


def is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def close_num(got: Any, exp: float, tol: float) -> bool:
    return is_num(got) and abs(float(got) - float(exp)) <= tol


def poison_and_recalc(xl: Any, xlsx_path: Path) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, str | None]], list[str]]:
    """Layer 1 & 2: Poison every formula cell's cached <v> value to -987654321.125 before headless LO recalc."""
    with tempfile.TemporaryDirectory(prefix="grade_poison_") as td:
        tmp_xlsx = Path(td) / xlsx_path.name
        with zipfile.ZipFile(xlsx_path, "r") as zin, zipfile.ZipFile(tmp_xlsx, "w", zipfile.ZIP_DEFLATED) as zout:
            for info in zin.infolist():
                data = zin.read(info.filename)
                if info.filename.startswith("xl/worksheets/") and info.filename.endswith(".xml"):
                    # Replace cached <v>...</v> inside cells that contain <f>...</f>
                    def _poison_cell(m: re.Match[bytes]) -> bytes:
                        cell_b = m.group(0)
                        if b"<f" in cell_b and b"<v>" in cell_b:
                            cell_b = re.sub(rb'\bt="[^"]*"', b"", cell_b)
                            cell_b = re.sub(rb"<v[^>]*>.*?</v>", b"<v>-987654321.125</v>", cell_b, flags=re.S)
                        return cell_b

                    data = re.sub(rb"<c\b[^>]*>.*?</c>", _poison_cell, data, flags=re.S)
                zout.writestr(info, data)

        results, _info = xl.recalculate(tmp_xlsx, iterate=False)
        book = xl.Book(xlsx_path)
        state: dict[str, dict[str, Any]] = {}
        formulas: dict[str, dict[str, str | None]] = {}
        err_cells: list[str] = []
        for s in book.sheets:
            calc = results.get(s, {})
            state[s] = {}
            formulas[s] = {}
            for pos, rec in book.cells(s).items():
                a1 = xl.a1(*pos)
                formulas[s][a1] = rec["f"]
                val = calc.get(pos) if rec["f"] is not None else xl.stored(rec)
                state[s][a1] = val
                if isinstance(val, dict) and "error" in val:
                    err_cells.append(f"{s}!{a1}={val['error']}")
                elif isinstance(val, str) and any(val.startswith(e) for e in FORMULA_ERRORS):
                    err_cells.append(f"{s}!{a1}={val}")
                elif rec["t"] == "e":
                    err_cells.append(f"{s}!{a1}={rec['v']}")
        return state, formulas, err_cells


def extract_json_flat(rep: dict[str, Any]) -> dict[str, Any]:
    r_m = rep.get("reported_t12_metrics") or {}
    p_m = rep.get("property_tax_normalization") or {}
    n_m = rep.get("normalized_valuation_at_37m") or {}
    s_m = rep.get("str_and_departmental_audit") or {}
    return {
        "physical_guestroom_keys": rep.get("physical_guestroom_keys"),
        "total_operating_revenue_usd": r_m.get("total_operating_revenue_usd"),
        "gross_operating_profit_usd": r_m.get("gross_operating_profit_usd"),
        "property_tax_expense_usd": r_m.get("property_tax_expense_usd"),
        "broker_adjusted_ebitda_3pct_mgmt_usd": r_m.get("broker_adjusted_ebitda_3pct_mgmt_usd"),
        "broker_noi_after_4pct_ffe_usd": r_m.get("broker_noi_after_4pct_ffe_usd"),
        "negative_monthly_total_taxes_entries_sum_usd": p_m.get("negative_monthly_total_taxes_entries_sum_usd"),
        "knox_county_real_property_annual_tax_usd": p_m.get("knox_county_real_property_annual_tax_usd"),
        "city_of_knoxville_real_property_gross_tax_usd": p_m.get("city_of_knoxville_real_property_gross_tax_usd"),
        "city_of_knoxville_real_property_discounted_tax_usd": p_m.get("city_of_knoxville_real_property_discounted_tax_usd"),
        "statutory_2024_total_property_tax_gross_levy_usd": p_m.get("statutory_2024_total_property_tax_gross_levy_usd"),
        "statutory_2024_total_property_tax_discounted_levy_usd": p_m.get("statutory_2024_total_property_tax_discounted_levy_usd"),
        "t12_tax_understatement_vs_gross_levy_usd": p_m.get("t12_tax_understatement_vs_gross_levy_usd"),
        "t12_tax_understatement_vs_discounted_levy_usd": p_m.get("t12_tax_understatement_vs_discounted_levy_usd"),
        "normalized_t12_noi_discounted_tax_usd": n_m.get("normalized_t12_noi_discounted_tax_usd"),
        "normalized_entry_cap_rate_discounted_tax": n_m.get("normalized_entry_cap_rate_discounted_tax"),
        "normalized_t12_noi_gross_tax_usd": n_m.get("normalized_t12_noi_gross_tax_usd"),
        "normalized_entry_cap_rate_gross_tax": n_m.get("normalized_entry_cap_rate_gross_tax"),
        "t12_physical_room_nights": s_m.get("t12_physical_room_nights"),
        "t12_rooms_sold": s_m.get("t12_rooms_sold"),
        "pnl_t12_occupancy_pct": s_m.get("pnl_t12_occupancy_pct"),
        "str_t12_occupancy_pct": s_m.get("str_t12_occupancy_pct"),
        "pnl_minus_str_occupancy_gap_pct_pts": s_m.get("pnl_minus_str_occupancy_gap_pct_pts"),
        "str_t12_mpi_index": s_m.get("str_t12_mpi_index"),
        "str_t12_ari_index": s_m.get("str_t12_ari_index"),
        "str_t12_rgi_index": s_m.get("str_t12_rgi_index"),
        "other_operated_expense_post_shift_monthly_avg_change_usd": s_m.get("other_operated_expense_post_shift_monthly_avg_change_usd"),
        "pre_shift_parking_cost_of_sales_total_usd": s_m.get("pre_shift_parking_cost_of_sales_total_usd"),
        "post_shift_parking_cost_of_sales_total_usd": s_m.get("post_shift_parking_cost_of_sales_total_usd"),
    }


def score_flags(flags_raw: Any, cap: int = 6) -> tuple[int, list[str]]:
    if not isinstance(flags_raw, list) or len(flags_raw) > cap:
        return 0, []
    matched: set[str] = set()
    for item in flags_raw:
        if not isinstance(item, dict):
            continue
        blob = f"{item.get('location', '')} {item.get('issue', '')}".lower()
        if len(blob) > 650:
            continue
        if (
            "flag_negative_tax_accrual" not in matched
            and "tax" in blob
            and any(k in blob for k in ("151,616", "151616", "50,509", "50509", "101,107", "101107"))
        ):
            matched.add("flag_negative_tax_accrual")
        elif (
            "flag_missing_county_and_pp_tax_bills" not in matched
            and "tax" in blob
            and "county" in blob
            and any(k in blob for k in ("105,594", "105594", "2022"))
        ):
            matched.add("flag_missing_county_and_pp_tax_bills")
        elif (
            "flag_str_vs_pnl_ooo_denominator" not in matched
            and any(k in blob for k in ("str", "occ", "71.2"))
            and any(k in blob for k in ("70.85", "0.35", "0.348", "out-of-order", "out of order", "ooo", "47,219", "47219"))
        ):
            matched.add("flag_str_vs_pnl_ooo_denominator")
        elif (
            "flag_parking_cos_regime_shift" not in matched
            and "parking" in blob
            and any(k in blob for k in ("110,199", "110199", "26,967", "26967"))
        ):
            matched.add("flag_parking_cos_regime_shift")
    return len(matched), sorted(matched)


def run_tickmark_perturbations(xl: Any, answer_xlsx: Path, base_state: dict[str, dict[str, Any]]) -> tuple[bool, dict[str, Any]]:
    """Layer 3: >= 3 orthogonal input-perturbation passes verifying live dynamic formula linkage."""
    details: dict[str, Any] = {}
    base_noi_disc = base_state.get("Executive_Summary", {}).get("C23")
    base_cap_disc = base_state.get("Executive_Summary", {}).get("C24")
    base_stat_disc = base_state.get("Executive_Summary", {}).get("C20")
    base_rev = base_state.get("Executive_Summary", {}).get("C11")
    if not all(is_num(x) for x in (base_noi_disc, base_cap_disc, base_stat_disc, base_rev)):
        return False, {"error": "baseline_summary_non_numeric"}

    # Perturbation 1: Executive_Summary!C5 Assumed Acquisition Price $37M -> $40M
    p1_ok = False
    with tempfile.TemporaryDirectory(prefix="p1_") as td:
        cp = Path(td) / "b.xlsx"
        shutil.copy2(answer_xlsx, cp)
        bk = xl.Book(cp)
        bk.set_cells("Executive_Summary", {(2, 4): ("n", 40000000.0)})
        bk.save(cp)
        st, _, errs = poison_and_recalc(xl, cp)
        new_cap = st.get("Executive_Summary", {}).get("C24")
        exp_cap = float(base_noi_disc) / 40000000.0
        p1_ok = not errs and close_num(new_cap, exp_cap, 1e-5)
        details["perturbation_1_offer_price_40m"] = {"ok": p1_ok, "new_C24": new_cap, "expected_C24": round(exp_cap, 6)}

    # Perturbation 2: Property_Tax_Schedule!E5 Knox County RE Gross Levy +$50,000
    p2_ok = False
    with tempfile.TemporaryDirectory(prefix="p2_") as td:
        cp = Path(td) / "b.xlsx"
        shutil.copy2(answer_xlsx, cp)
        old_e5 = base_state.get("Property_Tax_Schedule", {}).get("E5")
        if is_num(old_e5):
            bk = xl.Book(cp)
            bk.set_cells("Property_Tax_Schedule", {(4, 4): ("n", float(old_e5) + 50000.0)})
            bk.save(cp)
            st, _, errs = poison_and_recalc(xl, cp)
            new_stat = st.get("Executive_Summary", {}).get("C20")
            new_noi = st.get("Executive_Summary", {}).get("C23")
            new_cap = st.get("Executive_Summary", {}).get("C24")
            p2_ok = (
                not errs
                and close_num(new_stat, float(base_stat_disc) + 50000.0, 0.5)
                and close_num(new_noi, float(base_noi_disc) - 50000.0, 1.0)
                and close_num(new_cap, (float(base_noi_disc) - 50000.0) / 37000000.0, 1e-5)
            )
            details["perturbation_2_county_tax_plus_50k"] = {
                "ok": p2_ok, "new_C20": new_stat, "new_C23": new_noi, "new_C24": new_cap,
            }

    # Perturbation 3: Monthly_T12_Spread!C7 (2024-08 Rooms Revenue) +$100,000
    p3_ok = False
    with tempfile.TemporaryDirectory(prefix="p3_") as td:
        cp = Path(td) / "b.xlsx"
        shutil.copy2(answer_xlsx, cp)
        old_c7 = base_state.get("Monthly_T12_Spread", {}).get("C7")
        if is_num(old_c7):
            bk = xl.Book(cp)
            bk.set_cells("Monthly_T12_Spread", {(2, 6): ("n", float(old_c7) + 100000.0)})
            bk.save(cp)
            st, _, errs = poison_and_recalc(xl, cp)
            new_rev = st.get("Executive_Summary", {}).get("C11")
            new_noi = st.get("Executive_Summary", {}).get("C23")
            new_cap = st.get("Executive_Summary", {}).get("C24")
            # Revenue increases by +100k; NOI increases by +93k (after 3% mgmt + 4% FFE) or +100k if monthly fees static
            noi_delta = (float(new_noi) - float(base_noi_disc)) if is_num(new_noi) else 0.0
            p3_ok = (
                not errs
                and close_num(new_rev, float(base_rev) + 100000.0, 2.0)
                and (92995.0 <= noi_delta <= 100005.0)
                and is_num(new_cap)
                and close_num(new_cap, float(new_noi) / 37000000.0, 1e-5)
            )
            details["perturbation_3_aug_rooms_rev_plus_100k"] = {
                "ok": p3_ok, "new_C11": new_rev, "new_C23": new_noi, "noi_delta": round(noi_delta, 2),
            }

    return (p1_ok and p2_ok and p3_ok), details


def grade(answer_dir: Path) -> tuple[dict[str, float | int], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    xlsx_path = answer_dir / "buyer_t12_bridge.xlsx"
    json_path = answer_dir / "normalized_underwriting_audit.json"

    if not xlsx_path.is_file() or not json_path.is_file():
        missing = []
        if not xlsx_path.is_file():
            missing.append("buyer_t12_bridge.xlsx")
        if not json_path.is_file():
            missing.append("normalized_underwriting_audit.json")
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": f"missing_deliverables:{','.join(missing)}", "rows": rows},
        )

    if json_path.stat().st_size > 200_000:
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": "deliverable_too_large_anti_dump", "rows": rows},
        )

    try:
        rep = json.loads(json_path.read_text(encoding="utf-8"))
        if not isinstance(rep, dict):
            raise ValueError("JSON root must be an object")
    except Exception as e:
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": f"invalid_json:{e}", "rows": rows},
        )

    try:
        xl = find_xl_module()
        state, formulas, err_cells = poison_and_recalc(xl, xlsx_path)
    except Exception as e:
        return (
            {"reward": 0.0, "partial_score": 0.0, "critical_gate_passed": 0},
            {"reward": 0.0, "reason": f"workbook_recalc_failed:{e}", "rows": rows},
        )

    variants_cfg = json.loads(VARIANTS_PATH.read_text(encoding="utf-8")).get("variants", {}) if VARIANTS_PATH.is_file() else {}
    flat = extract_json_flat(rep)

    # Pick best consistent reading set (primary vs whole-set variant)
    candidate_sets: list[tuple[str, dict[str, float]]] = [("primary", {})]
    for vname, vmeta in variants_cfg.items():
        candidate_sets.append((vname, vmeta.get("values") or {}))

    best_set_name = "primary"
    best_hits = -1
    for sname, overrides in candidate_sets:
        hits = 0
        for k, (exp, tol, _sev) in EXPECTED_PRIMARY.items():
            target = overrides.get(k, exp)
            if close_num(flat.get(k), float(target), tol):
                hits += 1
        if hits > best_hits:
            best_hits = hits
            best_set_name = sname
    active_overrides = dict(candidate_sets).get(best_set_name, {})

    # 1. Score JSON fields
    for k, (exp, tol, sev) in EXPECTED_PRIMARY.items():
        target = float(active_overrides.get(k, exp))
        sub = flat.get(k)
        hit = close_num(sub, target, tol)
        rows.append({
            "name": k,
            "submitted": sub,
            "expected": target,
            "tolerance": tol,
            "hit": bool(hit),
            "severity": sev,
        })

    # 2. Score Workbook Executive_Summary, Property_Tax_Schedule, and Monthly_T12_Spread tax series
    es_state = state.get("Executive_Summary", {})
    for wname, (cell_a1, exp, tol, sev) in WORKBOOK_EXEC_CELLS.items():
        sub = es_state.get(cell_a1)
        hit = close_num(sub, float(exp), tol)
        rows.append({
            "name": wname,
            "submitted": sub,
            "expected": exp,
            "tolerance": tol,
            "hit": bool(hit),
            "severity": sev,
        })

    pt_state = state.get("Property_Tax_Schedule", {})
    for wname, cell_a1, exp in [
        ("xlsx_tax_county_re_E5", "E5", 105594.0),
        ("xlsx_tax_city_re_gross_E6", "E6", 146472.16),
        ("xlsx_tax_city_re_disc_F6", "F6", 1464.72),
        ("xlsx_tax_city_re_net_G6", "G6", 145007.44),
    ]:
        sub = pt_state.get(cell_a1)
        hit = close_num(sub, exp, 0.05)
        rows.append({
            "name": wname,
            "submitted": sub,
            "expected": exp,
            "tolerance": 0.05,
            "hit": bool(hit),
            "severity": "critical_gate",
        })

    ms_state = state.get("Monthly_T12_Spread", {})
    cols_12 = ["C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N"]
    sub_tax_12 = [ms_state.get(f"{c}16") for c in cols_12]
    tax_series_ok = all(close_num(g, e, 1.0) for g, e in zip(sub_tax_12, EXPECTED_MONTHLY_TAX_SERIES))
    rows.append({
        "name": "xlsx_monthly_tax_series_C16_N16",
        "submitted": sub_tax_12,
        "expected": EXPECTED_MONTHLY_TAX_SERIES,
        "hit": bool(tax_series_ok),
        "severity": "critical_gate",
    })

    # 3. Layer 2: XML <f> formula preservation + locked typed cells + 0 formula errors
    missing_formulas: list[str] = []
    for sname, req_cells in REQUIRED_FORMULA_CELLS.items():
        s_forms = formulas.get(sname, {})
        for c_a1 in req_cells:
            f_txt = s_forms.get(c_a1)
            if not f_txt or not str(f_txt).strip():
                missing_formulas.append(f"{sname}!{c_a1}")

    tampered_locked: list[str] = []
    for sname, c_a1, exp_val in LOCKED_TYPED_CELLS:
        if formulas.get(sname, {}).get(c_a1) is not None or not close_num(state.get(sname, {}).get(c_a1), exp_val, 1e-6):
            tampered_locked.append(f"{sname}!{c_a1}")

    layer2_ok = (len(missing_formulas) == 0) and (len(tampered_locked) == 0) and (len(err_cells) == 0)
    rows.append({
        "name": "xlsx_layer2_formula_and_untouched_integrity",
        "submitted": {
            "missing_formulas_count": len(missing_formulas),
            "tampered_locked_count": len(tampered_locked),
            "formula_error_count": len(err_cells),
        },
        "expected": {"missing_formulas_count": 0, "tampered_locked_count": 0, "formula_error_count": 0},
        "hit": bool(layer2_ok),
        "severity": "critical_gate",
    })

    # 4. Layer 3: 3 orthogonal Tickmark perturbations
    layer3_ok, p_detail = run_tickmark_perturbations(xl, xlsx_path, state)
    rows.append({
        "name": "xlsx_layer3_tickmark_perturbations",
        "submitted": p_detail,
        "expected": "all_3_perturbations_pass",
        "hit": bool(layer3_ok),
        "severity": "critical_gate",
    })

    # 5. Layer 5: Companion-gated recommendation + capped location-keyed flags
    row_by_name = {r["name"]: r["hit"] for r in rows}
    companion_prereqs_ok = (
        row_by_name.get("knox_county_real_property_annual_tax_usd", False)
        and row_by_name.get("t12_tax_understatement_vs_discounted_levy_usd", False)
        and row_by_name.get("normalized_t12_noi_discounted_tax_usd", False)
        and row_by_name.get("normalized_entry_cap_rate_discounted_tax", False)
    )
    sub_rec = str(rep.get("ic_valuation_recommendation") or "").strip()
    rec_ok = (sub_rec == "REPRICE_FOR_TAX_NORMALIZATION") and companion_prereqs_ok
    rows.append({
        "name": "companion_gated_ic_valuation_recommendation",
        "submitted": sub_rec,
        "expected": "REPRICE_FOR_TAX_NORMALIZATION (gated on County RE + tax understatement + normalized NOI & cap rate)",
        "hit": bool(rec_ok),
        "severity": "critical_gate",
    })

    flag_hits, matched_flags = score_flags(rep.get("flags"), cap=6)
    flags_ok = flag_hits >= 3
    rows.append({
        "name": "audit_flags_precision_capped",
        "submitted": matched_flags,
        "expected": ">=3 of 4 real audit anomalies flagged with <=6 total flags",
        "hit": bool(flags_ok),
        "severity": "major",
    })

    # 6. Layer 4 & 6: All-or-nothing critical_gate + numeric-only reward.json
    crit_rows = [r for r in rows if r["severity"] == "critical_gate"]
    crit_passed = all(r["hit"] for r in crit_rows)
    all_passed = all(r["hit"] for r in rows)
    raw_frac = sum(1 for r in rows if r["hit"]) / max(1, len(rows))
    # Cap partial_score <= 0.08 whenever critical_gate fails so naive headline/spam shortcuts never exceed 0.10
    partial = round(raw_frac if crit_passed else min(0.08, raw_frac * 0.15), 4)
    reward = 1.0 if (crit_passed and all_passed) else 0.0

    numeric_out: dict[str, float | int] = {
        "reward": float(reward),
        "partial_score": float(partial),
        "critical_gate_passed": int(crit_passed),
        "layer2_formula_integrity": int(layer2_ok),
        "layer3_tickmark_perturbations": int(layer3_ok),
        "companion_decision_passed": int(rec_ok),
        "flag_hits": int(flag_hits),
        "checks_hit": int(sum(1 for r in rows if r["hit"])),
        "checks_total": int(len(rows)),
    }
    detail_out: dict[str, Any] = {
        "reward": float(reward),
        "partial_score": float(partial),
        "active_variant": best_set_name,
        "critical_gate_passed": bool(crit_passed),
        "missing_formulas": missing_formulas[:15],
        "tampered_locked_cells": tampered_locked,
        "formula_errors": err_cells[:15],
        "perturbation_detail": p_detail,
        "matched_flags": matched_flags,
        "rows": rows,
    }
    return numeric_out, detail_out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--answer-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    numeric_out, detail_out = grade(args.answer_dir)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    # Enforce strict numeric-only reward.json (bool -> int)
    clean_numeric = {
        k: (int(v) if isinstance(v, bool) else (float(v) if isinstance(v, float) else int(v)))
        for k, v in numeric_out.items()
        if isinstance(v, (bool, int, float))
    }
    args.out.write_text(json.dumps(clean_numeric, indent=2) + "\n", encoding="utf-8")
    args.out.with_name("reward_detail.json").write_text(
        json.dumps(detail_out, indent=2, default=str) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
