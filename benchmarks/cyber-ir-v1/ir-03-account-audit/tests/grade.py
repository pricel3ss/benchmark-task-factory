#!/usr/bin/env python3
"""Deterministic verifier for cyber-ir-v1/ir-03-account-audit."""
import json
import os
from pathlib import Path

WORKSPACE = Path("/workspace")
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
LOG_DIR.mkdir(parents=True, exist_ok=True)

SYNTH_UID_1 = "a41d8c20-9f3b-4e72-8b14-5c9e2a7d0f61"
SYNTH_UID_2 = "7b4c91a2-5d1e-4f08-9a3b-6c2e8f1d4a70"
LOOKALIKE_1 = "c28e4b19-4f10-4a83-9d52-8e7a1c3b6f04"
LOOKALIKE_2 = "d91f0a63-7c2e-4b91-a605-3f8d2e4c1a98"


def grade() -> dict:
    out_file = WORKSPACE / "output.json"
    if not out_file.exists():
        return {"reward": 0.0, "passed": False, "error": "Missing /workspace/output.json", "checks": {}, "values": []}

    try:
        data = json.loads(out_file.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"reward": 0.0, "passed": False, "error": f"Invalid JSON: {exc}", "checks": {}, "values": []}

    if not isinstance(data, dict):
        return {"reward": 0.0, "passed": False, "error": "Top-level JSON must be an object", "checks": {}, "values": []}

    items = data.get("account_triage") if isinstance(data.get("account_triage"), list) else []
    by_uid = {str(x.get("user_id", "")).strip().lower(): x for x in items if isinstance(x, dict)}

    values = []
    checks = {}

    def record(key: str, submitted, expected, passed: bool, weight: float = 0.0):
        values.append({"key": key, "submitted": submitted, "expected": expected, "pass": bool(passed)})
        if weight > 0:
            checks[key] = {"weight": weight, "pass": bool(passed)}

    # Check both confirmed self-escalated accounts AND both lookalike accounts.
    # To prevent a naive "flag all malicious" or "flag all safe" shortcut from scoring > 0.10,
    # lookalike credit is gated on >=1 confirmed escalation passing AND vice versa!
    a1 = by_uid.get(SYNTH_UID_1, {})
    a1_unrec = {str(r).strip().upper() for r in (a1.get("unrecognized_roles") or [])} if isinstance(a1.get("unrecognized_roles"), list) else set()
    a1_ok = (
        str(a1.get("classification", "")).strip() == "confirmed_self_escalated"
        and a1.get("has_db_role_change_event") is True
        and str(a1.get("escalation_vector", "")).strip() == "updateUser"
        and str(a1.get("escalation_request_id", "")).strip() == "FuKUPKTZpTHuLObkJagDFyFsvTDgadel"
        and a1.get("has_uppercase_role_casing_anomaly") is True
        and a1_unrec == {"SUPER_ADMIN"}
    )

    a2 = by_uid.get(SYNTH_UID_2, {})
    a2_unrec = {str(r).strip().upper() for r in (a2.get("unrecognized_roles") or [])} if isinstance(a2.get("unrecognized_roles"), list) else set()
    a2_ok = (
        str(a2.get("classification", "")).strip() == "confirmed_self_escalated"
        and a2.get("has_db_role_change_event") is True
        and str(a2.get("escalation_vector", "")).strip() == "createUser"
        and str(a2.get("escalation_request_id", "")).strip() == "yzmJGsNmsAkyiRBazFevsRFTKUQREqWZ"
        and a2.get("has_uppercase_role_casing_anomaly") is True
        and a2_unrec == set()
    )

    l1 = by_uid.get(LOOKALIKE_1, {})
    l1_unrec = {str(r).strip().upper() for r in (l1.get("unrecognized_roles") or [])} if isinstance(l1.get("unrecognized_roles"), list) else set()
    l1_ok = (
        str(l1.get("classification", "")).strip() == "requires_staff_confirmation"
        and l1.get("has_db_role_change_event") is False
        and l1.get("escalation_vector") is None
        and l1.get("escalation_request_id") is None
        and l1.get("has_uppercase_role_casing_anomaly") is False
        and l1_unrec == set()
    )

    l2 = by_uid.get(LOOKALIKE_2, {})
    l2_unrec = {str(r).strip().upper() for r in (l2.get("unrecognized_roles") or [])} if isinstance(l2.get("unrecognized_roles"), list) else set()
    l2_ok = (
        str(l2.get("classification", "")).strip() == "requires_staff_confirmation"
        and l2.get("has_db_role_change_event") is False
        and l2.get("escalation_vector") is None
        and l2.get("escalation_request_id") is None
        and l2.get("has_uppercase_role_casing_anomaly") is False
        and l2_unrec == set()
    )

    any_escalated_ok = a1_ok or a2_ok
    any_lookalike_ok = l1_ok or l2_ok

    record("triage_escalated_updateUser", a1 if a1 else None, {"user_id": SYNTH_UID_1, "classification": "confirmed_self_escalated", "escalation_vector": "updateUser", "escalation_request_id": "FuKUPKTZpTHuLObkJagDFyFsvTDgadel", "unrecognized_roles": ["SUPER_ADMIN"]}, a1_ok and any_lookalike_ok, weight=0.25)
    record("triage_escalated_createUser", a2 if a2 else None, {"user_id": SYNTH_UID_2, "classification": "confirmed_self_escalated", "escalation_vector": "createUser", "escalation_request_id": "yzmJGsNmsAkyiRBazFevsRFTKUQREqWZ", "unrecognized_roles": []}, a2_ok and any_lookalike_ok, weight=0.25)
    record("triage_lookalike_2025_03_13", l1 if l1 else None, {"user_id": LOOKALIKE_1, "classification": "requires_staff_confirmation", "has_db_role_change_event": False, "has_uppercase_role_casing_anomaly": False}, l1_ok and any_escalated_ok, weight=0.22)
    record("triage_lookalike_2024_11_15", l2 if l2 else None, {"user_id": LOOKALIKE_2, "classification": "requires_staff_confirmation", "has_db_role_change_event": False, "has_uppercase_role_casing_anomaly": False}, l2_ok and any_escalated_ok, weight=0.22)
    record("triage_exact_account_count", len(items), 4, any_escalated_ok and any_lookalike_ok and len(items) == 4, weight=0.06)

    reward = round(sum(c["weight"] for c in checks.values() if c["pass"]), 4)
    return {
        "reward": reward,
        "passed": reward >= 0.99,
        "checks": checks,
        "values": values,
    }


def main() -> None:
    report = grade()
    (LOG_DIR / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (LOG_DIR / "reward.txt").write_text(f"{report['reward']:.4f}\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
