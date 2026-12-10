#!/usr/bin/env python3
"""6-Layer .xlsm + JSON verifier for knox-pip-07-lowvoltage-portmap-tech-buyout."""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

TESTS_DIR = Path(__file__).resolve().parent
TASK_DIR = TESTS_DIR.parent
WORKSPACE_DIR = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
DEAL_DIR = Path(os.environ.get("DEAL_DIR", str(WORKSPACE_DIR / "deal")))
DELIV_DIR = Path(os.environ.get("DELIVERABLES_DIR", str(WORKSPACE_DIR / "deliverables")))
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))


def _find_xl_dir() -> Path:
    for c in [
        Path(os.environ.get("XL_DIR", "/opt/xl")),
        WORKSPACE_DIR / "tools/xl",
        TASK_DIR / "environment/tools/xl",
    ]:
        if (c / "xl.py").is_file():
            return c
    raise FileNotFoundError("Could not locate xl.py directory")


XL_DIR = _find_xl_dir()
sys.path.insert(0, str(XL_DIR))
import xl  # type: ignore  # noqa: E402

VALID_TAXONOMY_CODES = {
    "CONNECTED_ROOM_COMMINGLED_IN_SATELLITE_LINE",
    "DRAW_HEADER_GUESTROOM_KEY_COUNT_MISMATCH",
    "LOCKSET_DEPOSIT_UNCREDITED_ON_FINAL_STATEMENT",
    "LOCKSET_SPLIT_INVOICE_AND_RETURN_RESTOCKING",
    "PMS_CREDIT_NETTED_AGAINST_WORKING_CAPITAL_WIRE",
    "PORT_MAP_FORMULA_AND_FLUKE_RECONCILIATION_GAPS",
    "POS_DEPOSIT_EXCEEDED_SUBSEQUENT_INVOICES",
    "SUPERSEDED_WIFI_SCHEDULE_AP_AND_SUPPORT_VARIANCE",
    "TELEPHONE_SALES_TAX_DOUBLE_BILLED_ACROSS_DRAWS",
    "UNEXECUTED_STARBURST_MOUNT_SUBSTITUTION_FUNDED",
}

DECOY_CODES = {
    "LOCKSET_DEPOSIT_UNCREDITED_ON_FINAL_STATEMENT",
    "POS_DEPOSIT_EXCEEDED_SUBSEQUENT_INVOICES",
    "TELEPHONE_SALES_TAX_DOUBLE_BILLED_ACROSS_DRAWS",
    "UNEXECUTED_STARBURST_MOUNT_SUBSTITUTION_FUNDED",
}

ERR_STRINGS = {"#REF!", "#NAME?", "#VALUE!", "#N/A", "#DIV/0!", "#NUM!", "#NULL!"}


def is_num(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(float(x))


def is_int(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def close_usd(x: Any, target: float, tol: float = 0.05) -> bool:
    return is_num(x) and abs(float(x) - target) <= tol


def norm_room_str(val: Any) -> str:
    if val is None or isinstance(val, dict):
        return ""
    if isinstance(val, float):
        if val.is_integer():
            return str(int(val))
        return str(val).strip()
    s = str(val).strip()
    if s.endswith(".0") and s[:-2].isdigit():
        return s[:-2]
    return s


def norm_text_str(val: Any) -> str:
    if val is None or isinstance(val, dict):
        return ""
    if isinstance(val, float) and val.is_integer():
        return str(int(val))
    return str(val).strip()


def has_calc_error(val: Any) -> bool:
    if isinstance(val, dict) and "error" in val:
        return True
    if isinstance(val, str):
        s = val.strip()
        if s in ERR_STRINGS or s.startswith("Err:"):
            return True
    return False


def poison_formula_caches(xlsm_path: Path, sheet_name: str) -> None:
    """Replace all cached <v>...</v> inside formula cells with '__POISON__' so only fresh LO evaluation can pass."""
    book = xl.Book(xlsm_path)
    pname = book.part(sheet_name)

    def _poison(m: re.Match[bytes]) -> bytes:
        inner = m.group(4)
        if inner is None or not xl.FTAG.search(inner):
            return m.group(0)
        col_b, row_b, attrs_b = m.group(1), m.group(2), m.group(3)
        attrs_clean = re.sub(rb'\s+t="[^"]*"', b"", attrs_b)
        if xl.VTAG.search(inner):
            new_inner = xl.VTAG.sub(b"<v>__POISON__</v>", inner, count=1)
        else:
            new_inner = re.sub(rb"<v\s*/>", b"", inner) + b"<v>__POISON__</v>"
        return b'<c r="' + col_b + row_b + b'"' + attrs_clean + b' t="str">' + new_inner + b"</c>"

    book.parts[pname] = xl.CELL.sub(_poison, book.parts[pname])
    book.save(xlsm_path)


def verify_xlsm_deliverable(sub_xlsm: Path, src_xlsm: Path) -> dict[str, Any]:
    """Execute Layers 1, 2, and 3 on a temporary copy of connected_room_port_map_repaired.xlsm."""
    diag: dict[str, Any] = {
        "package_ok": False,
        "field_inputs_preserved": False,
        "live_formulas_216_ok": False,
        "zero_errors_ok": False,
        "fresh_recalc_216_ok": False,
        "stored_cache_matches_fresh_ok": False,
        "trailing_rows_clean_ok": False,
        "perturbation_a_ok": False,
        "perturbation_b_ok": False,
        "perturbation_c_ok": False,
        "notes": [],
    }

    if not sub_xlsm.is_file() or sub_xlsm.stat().st_size > 10_000_000:
        diag["notes"].append("missing_or_oversized_xlsm")
        return diag

    # Package structure check: macroEnabled content type, comments, and dataValidations preserved
    try:
        with zipfile.ZipFile(sub_xlsm, "r") as zf:
            names = set(zf.namelist())
            ct_xml = zf.read("[Content_Types].xml").decode("utf-8", "ignore")
            has_macro_ct = "sheet.macroEnabled.main+xml" in ct_xml
            has_comments = "xl/comments1.xml" in names
            s1_raw = zf.read("xl/worksheets/sheet1.xml") if "xl/worksheets/sheet1.xml" in names else b""
            has_dv = b"<dataValidations" in s1_raw
            if has_macro_ct and has_comments and has_dv:
                diag["package_ok"] = True
            else:
                diag["notes"].append(
                    f"xlsm_structure_stripped(macro_ct={has_macro_ct},comments={has_comments},dv={has_dv})"
                )
    except Exception as exc:
        diag["notes"].append(f"bad_zip:{exc}")
        return diag

    src_book = xl.Book(src_xlsm)
    sub_book = xl.Book(sub_xlsm)
    if "Sheet1" not in sub_book.sheets:
        diag["notes"].append("missing_Sheet1")
        return diag

    src_cells = src_book.cells("Sheet1")
    sub_cells = sub_book.cells("Sheet1")

    # Compute expected ground-truth from source port map rows 3..218 (0-based r = 2..217)
    expected_tv: dict[int, str] = {}
    occ_counter: Counter[str] = Counter()
    inputs_ok = True
    live_f_count = 0

    for r1 in range(3, 219):
        r0 = r1 - 1
        # Check cols A (0), B (1), C (2), D (3) preserved (trimmed)
        for c0 in (0, 1, 2, 3):
            sv = norm_room_str(src_cells.get((c0, r0), {}).get("v")) if c0 == 3 else norm_text_str(src_cells.get((c0, r0), {}).get("v"))
            uv = norm_room_str(sub_cells.get((c0, r0), {}).get("v")) if c0 == 3 else norm_text_str(sub_cells.get((c0, r0), {}).get("v"))
            if sv != uv:
                inputs_ok = False
                if len(diag["notes"]) < 10:
                    diag["notes"].append(f"input_altered_at_r{r1}_c{c0}:src={sv!r}!=sub={uv!r}")

        rm_s = norm_room_str(src_cells.get((3, r0), {}).get("v"))
        if not rm_s:
            expected_tv[r0] = ""
        else:
            occ_counter[rm_s] += 1
            expected_tv[r0] = chr(64 + occ_counter[rm_s])

        g_rec = sub_cells.get((6, r0))
        if g_rec is not None and g_rec.get("f"):
            f_txt = g_rec["f"].strip()
            if "#REF!" not in f_txt.upper():
                live_f_count += 1

    diag["field_inputs_preserved"] = inputs_ok
    diag["live_formulas_216_ok"] = (live_f_count == 216)
    if live_f_count != 216:
        diag["notes"].append(f"live_formulas_in_G3_G218={live_f_count}/216")

    # Check stored cells across entire sheet for errors
    stored_err = False
    for (c0, r0), rec in sub_cells.items():
        if rec.get("t") == "e" or has_calc_error(rec.get("v")) or (rec.get("f") and "#REF!" in rec["f"].upper()):
            stored_err = True
            if len(diag["notes"]) < 12:
                diag["notes"].append(f"stored_error_at_{xl.a1(c0, r0)}")

    # Layer 1: Poisoned-cache fresh LibreOffice 26.8.3.1 recalculation in temp dir
    work = Path(tempfile.mkdtemp(prefix="pip07_grade_"))
    try:
        poisoned = work / "poisoned.xlsm"
        shutil.copy2(sub_xlsm, poisoned)
        poison_formula_caches(poisoned, "Sheet1")
        fresh_all, _ = xl.recalculate(poisoned)
        fresh = fresh_all.get("Sheet1", {})

        fresh_err = any(has_calc_error(v) for v in fresh.values())
        diag["zero_errors_ok"] = (not stored_err) and (not fresh_err)

        # Verify all 216 rows freshly evaluate to expected_tv and match stored <v> caches
        recalc_216_ok = True
        stored_match_ok = True
        for r1 in range(3, 219):
            r0 = r1 - 1
            pos = (6, r0)
            fv = fresh.get(pos)
            fv_s = "" if fv is None else (str(fv) if not isinstance(fv, dict) else fv.get("error", "ERR"))
            if fv_s != expected_tv[r0]:
                recalc_216_ok = False
                if len(diag["notes"]) < 15:
                    diag["notes"].append(f"fresh_mismatch_G{r1}:got={fv_s!r},exp={expected_tv[r0]!r}")
            st_v = sub_cells.get(pos, {}).get("v")
            st_s = "" if st_v is None else str(st_v)
            if st_s != expected_tv[r0]:
                stored_match_ok = False
                if len(diag["notes"]) < 18:
                    diag["notes"].append(f"stale_cache_G{r1}:stored={st_s!r},exp={expected_tv[r0]!r}")

        diag["fresh_recalc_216_ok"] = recalc_216_ok
        diag["stored_cache_matches_fresh_ok"] = stored_match_ok

        # Check trailing template rows 219..4759 evaluate to "" (either empty cell or formula evaluating to "")
        trailing_ok = True
        for r1 in range(219, 4760):
            r0 = r1 - 1
            pos = (6, r0)
            rec = sub_cells.get(pos)
            if rec is None:
                continue
            if rec.get("f"):
                fv = fresh.get(pos)
                if fv not in (None, ""):
                    trailing_ok = False
                    break
            else:
                if rec.get("v") not in (None, ""):
                    trailing_ok = False
                    break
        diag["trailing_rows_clean_ok"] = trailing_ok

        if not (diag["live_formulas_216_ok"] and diag["fresh_recalc_216_ok"] and diag["zero_errors_ok"]):
            return diag

        # Layer 3: 3 Orthogonal Tickmark Input-Perturbation Passes in LibreOffice 26.8.3.1
        # Perturbation A: Assign spare port D5 (r0=4) to Room 513 (existing drops at r47 [r0=46] and r73 [r0=72])
        p_a = work / "pert_a.xlsm"
        shutil.copy2(sub_xlsm, p_a)
        ba = xl.Book(p_a)
        ba.set_cells("Sheet1", {(3, 4): ("n", 513)})
        ba.save(p_a)
        res_a = xl.recalculate(p_a)[0].get("Sheet1", {})
        diag["perturbation_a_ok"] = (
            res_a.get((6, 4)) == "A"
            and res_a.get((6, 46)) == "B"
            and res_a.get((6, 72)) == "C"
            and res_a.get((6, 71)) == "A"  # Room 313 on r72 unaffected
        )
        if not diag["perturbation_a_ok"]:
            diag["notes"].append(
                f"pert_a_failed:G5={res_a.get((6,4))!r},G47={res_a.get((6,46))!r},G73={res_a.get((6,72))!r}"
            )

        # Perturbation B: Clear first FITNESS drop D40 (r0=39); downstream FITNESS rows 41,66,75,84,85,90 shift A..F
        p_b = work / "pert_b.xlsm"
        shutil.copy2(sub_xlsm, p_b)
        bb = xl.Book(p_b)
        bb.set_cells("Sheet1", {(3, 39): ("clear", None)})
        bb.save(p_b)
        res_b = xl.recalculate(p_b)[0].get("Sheet1", {})
        diag["perturbation_b_ok"] = (
            (res_b.get((6, 39)) in (None, ""))
            and res_b.get((6, 40)) == "A"
            and res_b.get((6, 65)) == "B"
            and res_b.get((6, 74)) == "C"
            and res_b.get((6, 83)) == "D"
            and res_b.get((6, 84)) == "E"
            and res_b.get((6, 89)) == "F"
        )
        if not diag["perturbation_b_ok"]:
            diag["notes"].append("pert_b_failed")

        # Perturbation C: Assign new 3-drop room 999 across non-adjacent spare ports D6, D55, D103 and clear D11
        p_c = work / "pert_c.xlsm"
        shutil.copy2(sub_xlsm, p_c)
        bc = xl.Book(p_c)
        bc.set_cells(
            "Sheet1",
            {
                (3, 5): ("n", 999),
                (3, 54): ("n", 999),
                (3, 102): ("n", 999),
                (3, 10): ("clear", None),
            },
        )
        bc.save(p_c)
        res_c = xl.recalculate(p_c)[0].get("Sheet1", {})
        diag["perturbation_c_ok"] = (
            res_c.get((6, 5)) == "A"
            and res_c.get((6, 54)) == "B"
            and res_c.get((6, 102)) == "C"
            and (res_c.get((6, 10)) in (None, ""))
        )
        if not diag["perturbation_c_ok"]:
            diag["notes"].append("pert_c_failed")

    finally:
        shutil.rmtree(work, ignore_errors=True)

    return diag


def evaluate_submission_against_variant(
    data: dict[str, Any], xlsm_diag: dict[str, Any], variant: dict[str, Any]
) -> dict[str, Any]:
    pm = data.get("port_map_audit") if isinstance(data.get("port_map_audit"), dict) else {}
    lk = data.get("lockset_and_key_count_audit") if isinstance(data.get("lockset_and_key_count_audit"), dict) else {}
    wf = data.get("wifi_network_audit") if isinstance(data.get("wifi_network_audit"), dict) else {}
    tv = data.get("television_and_ftg_audit") if isinstance(data.get("television_and_ftg_audit"), dict) else {}
    pw = (
        data.get("pms_pos_and_working_capital_audit")
        if isinstance(data.get("pms_pos_and_working_capital_audit"), dict)
        else {}
    )
    flags_raw = data.get("audit_flags") if isinstance(data.get("audit_flags"), list) else None

    # Validate audit_flags structure, cap <= 6, unique valid codes, zero decoys
    flags_valid_struct = False
    flags_no_decoys = False
    flag_by_code: dict[str, dict[str, Any]] = {}
    if flags_raw is not None and 1 <= len(flags_raw) <= 6:
        seen_codes: set[str] = set()
        struct_ok = True
        decoy_hit = False
        for item in flags_raw:
            if not isinstance(item, dict):
                struct_ok = False
                break
            code = item.get("code")
            imp = item.get("quantified_impact")
            ev = item.get("evidence_files")
            exp = item.get("explanation")
            if (
                not isinstance(code, str)
                or code not in VALID_TAXONOMY_CODES
                or code in seen_codes
                or not is_num(imp)
                or not isinstance(ev, list)
                or len(ev) == 0
                or not all(isinstance(s, str) and len(s.strip()) > 0 for s in ev)
                or not isinstance(exp, str)
                or len(exp.strip()) < 10
            ):
                struct_ok = False
                break
            if code in DECOY_CODES:
                decoy_hit = True
            seen_codes.add(code)
            flag_by_code[code] = item
        flags_valid_struct = struct_ok
        flags_no_decoys = struct_ok and (not decoy_hit)

    accepted_missing = [list(x) for x in variant["accepted_missing_cables"]]
    sub_missing = pm.get("certified_cables_missing_from_port_map_sorted")
    missing_cables_ok = isinstance(sub_missing, list) and sub_missing in accepted_missing

    expected_flag_impacts = {
        "CONNECTED_ROOM_COMMINGLED_IN_SATELLITE_LINE": 33727.48,
        "DRAW_HEADER_GUESTROOM_KEY_COUNT_MISMATCH": 1.0,
        "LOCKSET_SPLIT_INVOICE_AND_RETURN_RESTOCKING": 474.15,
        "PMS_CREDIT_NETTED_AGAINST_WORKING_CAPITAL_WIRE": 31937.25,
        "PORT_MAP_FORMULA_AND_FLUKE_RECONCILIATION_GAPS": float(variant["port_map_flag_impact"]),
        "SUPERSEDED_WIFI_SCHEDULE_AP_AND_SUPPORT_VARIANCE": 3578.40,
    }

    checks: dict[str, bool] = {
        # Workbook checks (Layers 1-3)
        "pip07_xlsm_package_and_inputs_preserved": (
            xlsm_diag["package_ok"] and xlsm_diag["field_inputs_preserved"] and xlsm_diag["trailing_rows_clean_ok"]
        ),
        "pip07_xlsm_live_formulas_216_ports": xlsm_diag["live_formulas_216_ok"],
        "pip07_xlsm_fresh_recalc_and_zero_errors": (
            xlsm_diag["zero_errors_ok"]
            and xlsm_diag["fresh_recalc_216_ok"]
            and xlsm_diag["stored_cache_matches_fresh_ok"]
        ),
        "pip07_xlsm_tickmark_perturbation_a": xlsm_diag["perturbation_a_ok"],
        "pip07_xlsm_tickmark_perturbation_b": xlsm_diag["perturbation_b_ok"],
        "pip07_xlsm_tickmark_perturbation_c": xlsm_diag["perturbation_c_ok"],
        # Section 1: port_map_audit (companion-gated groups)
        "pip07_as_of_date": data.get("as_of_date") == "2021-04-15",
        "pip07_port_map_patch_panel_counts": (
            is_int(pm.get("total_patch_panel_ports"))
            and pm.get("total_patch_panel_ports") == 216
            and is_int(pm.get("assigned_port_count"))
            and pm.get("assigned_port_count") == 185
            and is_int(pm.get("unassigned_spare_port_count"))
            and pm.get("unassigned_spare_port_count") == 31
        ),
        "pip07_port_map_guestroom_vs_nonguestroom_drops": (
            is_int(pm.get("assigned_guestroom_drop_count"))
            and pm.get("assigned_guestroom_drop_count") == 160
            and is_int(pm.get("distinct_port_map_guestroom_count"))
            and pm.get("distinct_port_map_guestroom_count") == 128
            and is_int(pm.get("assigned_non_guestroom_drop_count"))
            and pm.get("assigned_non_guestroom_drop_count") == 25
        ),
        "pip07_port_map_repaired_label_distribution": (
            is_int(pm.get("repaired_label_a_count"))
            and pm.get("repaired_label_a_count") == 136
            and is_int(pm.get("repaired_label_b_count"))
            and pm.get("repaired_label_b_count") == 35
            and is_int(pm.get("repaired_label_c_or_higher_count"))
            and pm.get("repaired_label_c_or_higher_count") == 14
        ),
        "pip07_fluke_cert_and_mismatch_counts": (
            is_int(pm.get("certified_cable_count_latest_report"))
            and pm.get("certified_cable_count_latest_report") == 179
            and is_int(pm.get("fluke_to_room_mismatch_port_count"))
            and pm.get("fluke_to_room_mismatch_port_count") == 2
            and is_int(pm.get("duplicate_fluke_id_count"))
            and pm.get("duplicate_fluke_id_count") == 2
        ),
        "pip07_certified_cables_missing_list": missing_cables_ok,
        # Section 2: lockset_and_key_count_audit
        "pip07_guestroom_key_count_reconciliation": (
            is_int(lk.get("authoritative_guestroom_count"))
            and lk.get("authoritative_guestroom_count") == 130
            and is_int(lk.get("draw_schedule_header_key_count"))
            and lk.get("draw_schedule_header_key_count") == 129
            and is_int(lk.get("guestroom_key_count_variance"))
            and lk.get("guestroom_key_count_variance") == 1
        ),
        "pip07_saflok_boh_removed_count": (
            is_int(lk.get("boh_locks_removed_in_latest_design_count"))
            and lk.get("boh_locks_removed_in_latest_design_count") == 5
        ),
        "pip07_dormakaba_credits_and_restocking": (
            close_usd(lk.get("lockset_vendor_gross_credit_memos_total"), -677.36)
            and close_usd(lk.get("lockset_vendor_restocking_fee_billed"), 203.21)
            and close_usd(lk.get("lockset_vendor_net_return_adjustment"), -474.15)
        ),
        "pip07_dormakaba_net_funded": close_usd(lk.get("lockset_vendor_net_funded_to_date"), 53498.90),
        # Section 3: wifi_network_audit
        "pip07_wifi_ap_and_license_counts": (
            is_int(wf.get("contract_term_months"))
            and wf.get("contract_term_months") == 48
            and is_int(wf.get("guestroom_ap_count"))
            and wf.get("guestroom_ap_count") == 83
            and is_int(wf.get("non_guestroom_ap_count"))
            and wf.get("non_guestroom_ap_count") == 11
            and is_int(wf.get("total_meraki_ap_license_count"))
            and wf.get("total_meraki_ap_license_count") == 94
        ),
        "pip07_wifi_support_and_hsia_funded": (
            close_usd(wf.get("monthly_support_charge"), 427.20)
            and close_usd(wf.get("total_support_over_term"), 20505.60)
            and close_usd(wf.get("wifi_vendor_hsia_funded_to_date"), 72725.67)
        ),
        # Section 4: television_and_ftg_audit
        "pip07_commercial_tv_executed_order": (
            is_int(tv.get("executed_commercial_tv_order_qty"))
            and tv.get("executed_commercial_tv_order_qty") == 168
            and close_usd(tv.get("executed_commercial_tv_pretax_total"), 101677.00)
        ),
        "pip07_televisions_funded_breakdown": (
            close_usd(tv.get("commercial_tv_vendor_funded_total"), 111082.12)
            and close_usd(tv.get("non_primary_vendor_tv_funded_total"), 1638.72)
            and close_usd(tv.get("televisions_line_funded_to_date"), 112720.84)
        ),
        "pip07_ftg_vs_connected_room_funded_split": (
            close_usd(tv.get("satellite_ftg_ledger_line_funded_to_date"), 58281.69)
            and close_usd(tv.get("ftg_integrator_funded_subtotal"), 24554.21)
            and close_usd(tv.get("connected_room_vendor_funded_subtotal"), 33727.48)
        ),
        "pip07_connected_room_controller_quantities": (
            is_int(tv.get("connected_room_active_controller_qty"))
            and tv.get("connected_room_active_controller_qty") == 160
            and is_int(tv.get("connected_room_spare_controller_qty"))
            and tv.get("connected_room_spare_controller_qty") == 16
        ),
        # Section 5: pms_pos_and_working_capital_audit
        "pip07_pms_franchisor_and_category_totals": (
            close_usd(pw.get("hotel_pms_pos_line_funded_to_date"), 134152.61)
            and close_usd(pw.get("pms_franchisor_initial_invoice_amount"), 92142.22)
            and close_usd(pw.get("pms_franchisor_credit_memo_amount"), -31937.25)
            and close_usd(pw.get("pms_franchisor_net_funded_amount"), 60204.97)
        ),
        "pip07_working_capital_offset_and_pos_funded": (
            close_usd(pw.get("offset_draw_gross_working_capital_request"), 200000.00)
            and close_usd(pw.get("offset_draw_net_working_capital_remittance"), 168062.75)
            and close_usd(pw.get("pos_vendor_funded_to_date"), 38393.79)
        ),
        # Section 6: 6 verified audit_flags (1-to-1 code + impact checks)
        "pip07_flags_cap_and_zero_decoys": flags_no_decoys,
    }

    for fcode, exp_imp in expected_flag_impacts.items():
        chk_key = f"pip07_flag_{fcode.lower()}"
        f_obj = flag_by_code.get(fcode)
        checks[chk_key] = bool(flags_no_decoys and f_obj is not None and close_usd(f_obj.get("quantified_impact"), exp_imp))

    true_flags_passed = sum(1 for fcode in expected_flag_impacts if checks[f"pip07_flag_{fcode.lower()}"])

    # Layer 4: 100% All-or-Nothing Critical Gate
    critical_gate = {
        "crit_xlsm_package_and_inputs": checks["pip07_xlsm_package_and_inputs_preserved"],
        "crit_xlsm_live_formulas_216": checks["pip07_xlsm_live_formulas_216_ports"],
        "crit_xlsm_fresh_recalc_zero_errors": checks["pip07_xlsm_fresh_recalc_and_zero_errors"],
        "crit_xlsm_tickmark_3_perturbations": (
            checks["pip07_xlsm_tickmark_perturbation_a"]
            and checks["pip07_xlsm_tickmark_perturbation_b"]
            and checks["pip07_xlsm_tickmark_perturbation_c"]
        ),
        "crit_port_map_json_and_fluke_reconciliation": (
            checks["pip07_port_map_patch_panel_counts"]
            and checks["pip07_port_map_guestroom_vs_nonguestroom_drops"]
            and checks["pip07_port_map_repaired_label_distribution"]
            and checks["pip07_fluke_cert_and_mismatch_counts"]
            and checks["pip07_certified_cables_missing_list"]
        ),
        "crit_guestroom_count_130_vs_129": checks["pip07_guestroom_key_count_reconciliation"],
        "crit_dormakaba_credits_and_funded": (
            checks["pip07_dormakaba_credits_and_restocking"] and checks["pip07_dormakaba_net_funded"]
        ),
        "crit_wifi_approved_schedule": (
            checks["pip07_wifi_ap_and_license_counts"] and checks["pip07_wifi_support_and_hsia_funded"]
        ),
        "crit_tv_ftg_connected_room_split": (
            checks["pip07_commercial_tv_executed_order"]
            and checks["pip07_televisions_funded_breakdown"]
            and checks["pip07_ftg_vs_connected_room_funded_split"]
        ),
        "crit_pms_working_capital_offset": (
            checks["pip07_pms_franchisor_and_category_totals"]
            and checks["pip07_working_capital_offset_and_pos_funded"]
        ),
        "crit_flags_valid_no_decoys_and_coverage": (
            checks["pip07_flags_cap_and_zero_decoys"] and (true_flags_passed >= 5)
        ),
    }

    crit_passed = all(critical_gate.values())
    passed_count = sum(1 for v in checks.values() if v)
    total_count = len(checks)
    raw_frac = passed_count / total_count if total_count else 0.0
    reward = round(raw_frac, 6) if crit_passed else 0.0

    return {
        "variant_id": variant["id"],
        "reward": reward,
        "critical_gate_passed": crit_passed,
        "critical_gate": critical_gate,
        "passed_checks": passed_count,
        "total_checks": total_count,
        "checks": checks,
    }


def write_outputs(reward: float, detail: dict[str, Any]) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    clean_reward = 0.0 if (not math.isfinite(reward) or reward < 0.0) else min(1.0, float(reward))
    (LOG_DIR / "reward.json").write_text(json.dumps({"reward": clean_reward}) + "\n", encoding="utf-8")
    (LOG_DIR / "reward.txt").write_text(f"{clean_reward}\n", encoding="utf-8")
    detail_out = dict(detail)
    detail_out["reward"] = clean_reward
    (LOG_DIR / "reward_detail.json").write_text(json.dumps(detail_out, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    sub_xlsm = DELIV_DIR / "connected_room_port_map_repaired.xlsm"
    sub_json = DELIV_DIR / "hotel_tech_stack_audit.json"

    if not sub_xlsm.is_file() or not sub_json.is_file():
        write_outputs(0.0, {"critical_gate_passed": False, "reason": "missing_deliverable_files"})
        return

    # 200 KB anti-dump guard on JSON deliverable
    if sub_json.stat().st_size > 200_000:
        write_outputs(0.0, {"critical_gate_passed": False, "reason": "json_deliverable_too_large"})
        return

    try:
        data = json.loads(sub_json.read_text(encoding="utf-8"))
    except Exception as exc:
        write_outputs(0.0, {"critical_gate_passed": False, "reason": f"invalid_json:{exc}"})
        return

    if not isinstance(data, dict):
        write_outputs(0.0, {"critical_gate_passed": False, "reason": "json_root_not_object"})
        return

    src_candidates = sorted(DEAL_DIR.rglob("PORT MAP_TEMPLATE V1 TAPESTRY.xlsm"))
    if not src_candidates:
        src_candidates = sorted((TASK_DIR / "environment/deal").rglob("PORT MAP_TEMPLATE V1 TAPESTRY.xlsm"))
    if not src_candidates:
        write_outputs(0.0, {"critical_gate_passed": False, "reason": "source_port_map_not_found"})
        return

    xlsm_diag = verify_xlsm_deliverable(sub_xlsm, src_candidates[0])
    variants_cfg = json.loads((TESTS_DIR / "variants.json").read_text(encoding="utf-8"))

    evals = [evaluate_submission_against_variant(data, xlsm_diag, v) for v in variants_cfg["variants"]]
    best = max(evals, key=lambda e: (e["reward"], e["passed_checks"]))
    best["xlsm_diagnostics"] = xlsm_diag
    write_outputs(best["reward"], best)


if __name__ == "__main__":
    main()
