#!/usr/bin/env python3
"""Deterministic verifier for knox-legal-05-title-survey-easement-compliance-dd."""
from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path
from typing import Any


WORKSPACE = Path(os.environ.get("WORKSPACE_DIR", "/workspace"))
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
OUT_JSON = WORKSPACE / "deliverables/seller_legal_diligence_matrix.json"
OUT_MD = WORKSPACE / "deliverables/curative_disclosure_memo.md"

ALLOWED_FLAGS = {
    "ACTIVE_BUILDING_BOUNDARY_ENCROACHMENT",
    "DEED_SURVEY_AND_BUILDING_AREA_DISCREPANCY",
    "EXPIRED_EASEMENT_PERPETUAL_COVENANT_CONFLICT",
    "FEMA_SPECIAL_FLOOD_HAZARD_ZONE_EXPOSURE",
    "LEGAL_NONCONFORMING_ONSITE_PARKING_DEFICIT",
    "REPEAT_PRIORITY_RESTAURANT_HEALTH_WARNING",
    "RESIDENTIAL_SHORT_TERM_RENTAL_PERMIT_DEFICIENCY",
    "SUBPOENA_RESPONSE_ACQUISITION_DATE_ERROR",
    "UNAPPROVED_FRANCHISE_ROOM_COUNT_EXPANSION",
    "UNCLOSED_LEGACY_ELECTRICAL_SIGN_PERMIT",
}

EXPECTED_FLAGS = {
    "DEED_SURVEY_AND_BUILDING_AREA_DISCREPANCY",
    "EXPIRED_EASEMENT_PERPETUAL_COVENANT_CONFLICT",
    "LEGAL_NONCONFORMING_ONSITE_PARKING_DEFICIT",
    "REPEAT_PRIORITY_RESTAURANT_HEALTH_WARNING",
    "SUBPOENA_RESPONSE_ACQUISITION_DATE_ERROR",
    "UNAPPROVED_FRANCHISE_ROOM_COUNT_EXPANSION",
    "UNCLOSED_LEGACY_ELECTRICAL_SIGN_PERMIT",
}

ALLOWED_CLASSIFICATIONS = {
    "ACTIVE_PERPETUAL_ENCUMBRANCE_REQUIRING_TITLE_ENDORSEMENT",
    "COMPLIANT_NO_CURATIVE_ACTION_REQUIRED",
    "ESSENTIAL_OPERATING_APPURTENANCE",
    "EXPIRED_CLOUD_REQUIRING_RECORDED_RELEASE",
    "INAPPLICABLE_MUNICIPAL_DECOY",
    "MANDATORY_MUNICIPAL_HOTEL_PERMIT_DEFICIENCY",
    "POST_ACQUISITION_BORROWER_TORT_EXPOSURE",
    "PRE_ACQUISITION_SELLER_LIABILITY_WITH_GC_DATE_ERRATA",
    "UNAPPROVED_ROOM_ADDITION_REQUIRING_FA_AMENDMENT",
}

EXPECTED_CLASSIFICATIONS = {
    "APPURTENANT_PARKING_EASEMENT": "ESSENTIAL_OPERATING_APPURTENANCE",
    "RECORDED_2025_ACCESS_EASEMENT": "EXPIRED_CLOUD_REQUIRING_RECORDED_RELEASE",
    "FEDERAL_GUEST_LAWSUIT_AND_SUBPOENA": "PRE_ACQUISITION_SELLER_LIABILITY_WITH_GC_DATE_ERRATA",
    "FRANCHISE_GUEST_ROOM_INVENTORY": "UNAPPROVED_ROOM_ADDITION_REQUIRING_FA_AMENDMENT",
    "MUNICIPAL_SHORT_TERM_RENTAL_FORM": "INAPPLICABLE_MUNICIPAL_DECOY",
}

REQUIRED_MD_HEADINGS = [
    "## 1. Title Policy, Survey Area Conflicts & Nonconforming Parking",
    "## 2. Recorded 2025 Easement Audit & Curative Title Action",
    "## 3. Franchise Guest-Room Inventory & Federal Litigation Disclosure",
    "## 4. Health Department, Liquor/Sign Permits & Municipal Regulatory Review",
]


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
            f = float(v)
            clean_numeric[k] = f if math.isfinite(f) else 0.0
    (LOG_DIR / "reward.json").write_text(json.dumps(clean_numeric, indent=2) + "\n", encoding="utf-8")
    (LOG_DIR / "reward_detail.json").write_text(
        json.dumps({"numeric": clean_numeric, "detail": detail}, indent=2) + "\n",
        encoding="utf-8",
    )
    (LOG_DIR / "reward.txt").write_text(f"{clean_numeric['reward']}\n", encoding="utf-8")
    print(json.dumps(clean_numeric, indent=2))


def main() -> None:
    numeric: dict[str, float | int] = {
        "reward": 0.0,
        "partial_score": 0.0,
        "gate_title_survey_area_and_parking": 0,
        "gate_mcmurry_2025_easement_audit": 0,
        "gate_franchise_rooms_and_litigation": 0,
        "gate_health_permits_liquor_and_decoys": 0,
        "gate_curative_memo_integrity": 0,
    }
    detail: dict[str, Any] = {}

    if not OUT_JSON.is_file():
        detail["fatal"] = f"Missing JSON deliverable: {OUT_JSON}"
        write_results(numeric, detail)
        return
    if not OUT_MD.is_file():
        detail["fatal"] = f"Missing Markdown memo deliverable: {OUT_MD}"
        write_results(numeric, detail)
        return

    try:
        raw_json = OUT_JSON.read_text(encoding="utf-8")
        if len(raw_json) > 200_000:
            detail["fatal"] = "JSON deliverable exceeds 200 KB anti-dump limit"
            write_results(numeric, detail)
            return
        doc = json.loads(raw_json)
        raw_md = OUT_MD.read_text(encoding="utf-8")
    except Exception as exc:
        detail["fatal"] = f"Failed reading deliverables: {exc}"
        write_results(numeric, detail)
        return

    if not isinstance(doc, dict):
        detail["fatal"] = "Top-level JSON must be an object"
        write_results(numeric, detail)
        return

    # Gate 1: Title Policy #909593, ALTA Survey vs SSB Area/SF Conflicts, BZA Variances & 52-Space Parking Deficit
    s1 = doc.get("title_survey_and_zoning") if isinstance(doc.get("title_survey_and_zoning"), dict) else {}
    pol_digits = re.sub(r"[^0-9]", "", norm_str(s1.get("owners_title_policy_number")))
    park_inst = re.sub(r"[^0-9]", "", norm_str(s1.get("appurtenant_parking_easement_amended_instrument")))
    g1_checks = {
        "owners_title_policy_number_909593": pol_digits == "909593",
        "owners_title_policy_date": norm_str(s1.get("owners_title_policy_date")) == "2018-08-28",
        "title_schedule_a_deed_acres": close_num(s1.get("title_schedule_a_deed_acres"), 0.6600, 0.0006),
        "alta_survey_and_ssb_measured_acres": close_num(s1.get("alta_survey_and_ssb_measured_acres"), 0.637, 0.001),
        "alta_survey_measured_sqft": close_num(s1.get("alta_survey_measured_sqft"), 27739.0, 10.0),
        "partner_zoning_2018_reported_building_sf": close_num(
            s1.get("partner_zoning_2018_reported_building_sf"), 51100.0, 5.0
        ),
        "ssb_2023_reported_building_gross_sf": close_num(s1.get("ssb_2023_reported_building_gross_sf"), 80328.0, 1.0),
        "bza_variance_approval_date": norm_str(s1.get("bza_variance_approval_date")) == "2003-07-17",
        "final_alta_survey_deficient_parking_spaces": close_num(
            s1.get("final_alta_survey_deficient_parking_spaces"), 52.0, 1e-6
        ),
        "appurtenant_parking_easement_amended_instrument": park_inst == "200401300073723",
    }
    g1_ok = all(g1_checks.values())
    numeric["gate_title_survey_area_and_parking"] = int(g1_ok)
    detail["gate_title_survey_area_and_parking"] = {"ok": g1_ok, "checks": g1_checks}

    # Gate 2: 2025 Recorded Easement Defects
    s2 = doc.get("recorded_2025_easement_audit") if isinstance(doc.get("recorded_2025_easement_audit"), dict) else {}
    mcm_inst = re.sub(r"[^0-9]", "", norm_str(s2.get("recorded_instrument_number")))
    g2_checks = {
        "recorded_instrument_number": mcm_inst == "202504240055628",
        "recorded_date": norm_str(s2.get("recorded_date")) == "2025-04-24",
        "recording_fee_paid_usd": close_num(s2.get("recording_fee_paid_usd"), 27.00, 0.05),
        "easement_expiration_date": norm_str(s2.get("easement_expiration_date")) == "2025-06-01",
        "expired_as_of_t0_2025_06_15": s2.get("expired_as_of_t0_2025_06_15") is True,
        "covenants_declared_running_with_land": s2.get("covenants_declared_running_with_land") is True,
        "indemnity_clause_grantor_token": norm_str(s2.get("indemnity_clause_grantor_token")).upper() == "PHFIV",
    }
    g2_ok = all(g2_checks.values())
    numeric["gate_mcmurry_2025_easement_audit"] = int(g2_ok)
    detail["gate_mcmurry_2025_easement_audit"] = {"ok": g2_ok, "checks": g2_checks}

    # Gate 3: Hilton Tapestry Room-Count Drift & Federal Subpoena Factual Inversion
    # (hilton_facility_number "54762", operating_2023_available_room_nights 47450, and active rooms 130 are kept unscored here for strict cross-task value disjointness)
    s3 = doc.get("franchise_rooms_and_litigation") if isinstance(doc.get("franchise_rooms_and_litigation"), dict) else {}
    jcase = norm_str(s3.get("federal_lawsuit_case_number")).lower()
    g3_checks = {
        "hilton_approved_guest_rooms": close_num(s3.get("hilton_approved_guest_rooms"), 129.0, 1e-6),
        "operating_vs_approved_guest_rooms_delta": close_num(s3.get("operating_vs_approved_guest_rooms_delta"), 1.0, 1e-6),
        "federal_lawsuit_case_number": jcase.startswith("3:18-cv-00319"),
        "lawsuit_incident_date": norm_str(s3.get("lawsuit_incident_date")) == "2017-09-11",
        "draft_subpoena_stated_acquisition_date": norm_str(s3.get("draft_subpoena_stated_acquisition_date")) == "2018-08-10",
        "executed_subpoena_stated_acquisition_date": norm_str(
            s3.get("executed_subpoena_stated_acquisition_date")
        )
        == "2019-08-10",
    }
    g3_ok = all(g3_checks.values())
    numeric["gate_franchise_rooms_and_litigation"] = int(g3_ok)
    detail["gate_franchise_rooms_and_litigation"] = {"ok": g3_ok, "checks": g3_checks}

    # Gate 4: Health Department, Sign/Liquor Permits, Disposition Classifications & Anti-Scattergun Flags
    s4 = (
        doc.get("health_permits_and_classifications")
        if isinstance(doc.get("health_permits_and_classifications"), dict)
        else {}
    )
    liq_norm = re.sub(r"[^a-z0-9]+", " ", norm_str(s4.get("pre_closing_liquor_license_holder_entity")).lower()).strip()
    stat_norm = norm_str(s4.get("restaurant_revocation_statute")).replace(" ", "")
    cls_raw = s4.get("disposition_classifications") if isinstance(s4.get("disposition_classifications"), dict) else {}
    cls_ok = (
        len(cls_raw) == len(EXPECTED_CLASSIFICATIONS)
        and all(norm_str(cls_raw.get(k)).upper() in ALLOWED_CLASSIFICATIONS for k in EXPECTED_CLASSIFICATIONS)
        and all(norm_str(cls_raw.get(k)).upper() == v for k, v in EXPECTED_CLASSIFICATIONS.items())
    )

    raw_flags = s4.get("curative_flags")
    flags_valid = isinstance(raw_flags, list) and len(raw_flags) <= 7 and all(isinstance(x, str) for x in raw_flags)
    flag_set = {norm_str(x).upper() for x in raw_flags} if isinstance(raw_flags, list) and all(isinstance(x, str) for x in raw_flags) else set()
    flags_exact = flags_valid and len(flag_set) == len(raw_flags) and flag_set.issubset(ALLOWED_FLAGS) and flag_set == EXPECTED_FLAGS

    g4_checks = {
        "restaurant_health_notice_date": norm_str(s4.get("restaurant_health_notice_date")) == "2023-03-09",
        "restaurant_repeat_risk_factor_number": close_num(s4.get("restaurant_repeat_risk_factor_number"), 21.0, 1e-6),
        "restaurant_revocation_statute": "68-14-709" in stat_norm,
        "open_electric_sign_permit_number": norm_str(s4.get("open_electric_sign_permit_number")).upper() == "EL07-2572",
        "open_electric_sign_permit_issue_date": norm_str(s4.get("open_electric_sign_permit_issue_date")) == "2007-09-11",
        "pre_closing_liquor_license_holder_entity": liq_norm in {"c twelve partners llc", "c 12 partners llc"},
        "interim_beverage_agreement_days": close_num(s4.get("interim_beverage_agreement_days"), 90.0, 1e-6),
        "liquor_counsel_fee_request_usd": close_num(s4.get("liquor_counsel_fee_request_usd"), 2127.65, 0.05),
        "disposition_classifications_exact": cls_ok,
        "curative_flags_exact_and_no_scattergun": flags_exact,
    }
    g4_ok = all(g4_checks.values())
    numeric["gate_health_permits_liquor_and_decoys"] = int(g4_ok)
    detail["gate_health_permits_liquor_and_decoys"] = {
        "ok": g4_ok,
        "checks": g4_checks,
        "submitted_flags": sorted(flag_set),
    }

    # Gate 5: Deterministic Curative Disclosure Memo Checks (Zero LLM Judge)
    md_len_ok = 600 <= len(raw_md) <= 35_000
    headings_ok = all(h in raw_md for h in REQUIRED_MD_HEADINGS)
    md_up = raw_md.upper().replace(",", "")
    g5_checks = {
        "memo_length_bounds_600_to_35000": md_len_ok,
        "required_markdown_headings_present": headings_ok,
        "cites_policy_and_parking_easement": ("909593" in md_up) and ("200401300073723" in md_up),
        "cites_mcmurry_instrument_and_typo": ("202504240055628" in md_up) and ("PHFIV" in md_up),
        "cites_hilton_rooms_and_jackson_case": ("129" in md_up) and ("3:18-CV-00319" in md_up),
        "cites_health_statute_sign_and_stru_decoy": all(t in md_up for t in ("68-14-709", "EL07-2572", "STRU")),
    }
    g5_ok = all(g5_checks.values())
    numeric["gate_curative_memo_integrity"] = int(g5_ok)
    detail["gate_curative_memo_integrity"] = {"ok": g5_ok, "checks": g5_checks}

    gates = [g1_ok, g2_ok, g3_ok, g4_ok, g5_ok]
    passed_count = sum(int(x) for x in gates)
    # Critical-gate rule: partial_score is zeroed unless survey/title/parking (Gate 1) and classifications/anti-scattergun (Gate 4) pass
    if g1_ok and g4_ok:
        numeric["partial_score"] = round(passed_count / len(gates), 4)
    else:
        numeric["partial_score"] = 0.0

    numeric["reward"] = 1.0 if all(gates) else 0.0
    write_results(numeric, detail)


if __name__ == "__main__":
    main()
