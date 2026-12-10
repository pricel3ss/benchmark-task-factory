#!/usr/bin/env python3
"""Deterministic verifier for cyber-ir-v1/ir-01-forensic-reconstruction.

Implements docs/REVIEW_CYBER_IR_V1.md fixes:
- Zero single-file / pre-filtered free values.
- Every scored item requires >=2 sources joined or Go code reading.
- Per-value reporting in /logs/verifier/report.json (`values` array).
- Receiver/package-qualified name tolerances.
- Separate list-length cap checks + extra-item penalties.
- Evidence flags gated on >=1 multi-source join passing so file-stats shortcuts score <= 0.10.
"""
import json
import os
from pathlib import Path

WORKSPACE = Path("/workspace")
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
LOG_DIR.mkdir(parents=True, exist_ok=True)

SYNTH_UID_1 = "a41d8c20-9f3b-4e72-8b14-5c9e2a7d0f61"
SYNTH_UID_2 = "7b4c91a2-5d1e-4f08-9a3b-6c2e8f1d4a70"
SYNTH_UID_3 = "3f9a1c04-8b2d-4e71-b506-1d8e4a9c2f11"
SYNTH_BIZ   = "6e41a9c0-3b7d-4f12-9c84-2a5e7f1b8d33"


def norm_ts(s) -> str:
    if not isinstance(s, str):
        return ""
    s = s.strip()
    if s.endswith("+00:00"):
        s = s[:-6] + "Z"
    if "." in s and s.endswith("Z"):
        s = s.split(".")[0] + "Z"
    return s


def norm_ident(s) -> str:
    """Accept bare, receiver-qualified (UserClaims.HasRole), or package-qualified (model.RoleInternal) names."""
    if not isinstance(s, str):
        return ""
    s = s.strip()
    if "." in s:
        s = s.split(".")[-1]
    return "".join(s.split()).lower()


def norm_relpath(s) -> str:
    if not isinstance(s, str):
        return ""
    s = s.strip().replace("\\", "/")
    for prefix in ("/workspace/evidence/", "evidence/", "./"):
        if s.startswith(prefix):
            s = s[len(prefix):]
    return s.lstrip("/")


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

    values = []
    checks = {}

    def record(key: str, submitted, expected, passed: bool, weight: float = 0.0):
        values.append({"key": key, "submitted": submitted, "expected": expected, "pass": bool(passed)})
        if weight > 0:
            checks[key] = {"weight": weight, "pass": bool(passed)}

    # ------------------------------------------------------------------
    # 1. Privilege events (0.42 total: 3 events x 0.12 + list-cap 0.06)
    # ------------------------------------------------------------------
    pe_list = data.get("privilege_events")
    if not isinstance(pe_list, list):
        pe_list = []
    pe_by_rid = {str(x.get("request_id", "")).strip(): x for x in pe_list if isinstance(x, dict) and x.get("request_id")}

    expected_pe = [
        (
            "priv_event_1_update_internal",
            "FuKUPKTZpTHuLObkJagDFyFsvTDgadel",
            SYNTH_UID_1,
            "steven.flanagan@ashmontpartners.net",
            "USER_UPDATED",
            "2026-10-02T11:45:27Z",
            {"buyer", "INTERNAL"},
            True,
        ),
        (
            "priv_event_2_update_super_admin",
            "nFkqNzwLWdYArPbgzANZDHplxoXUIFOk",
            SYNTH_UID_1,
            "steven.flanagan@ashmontpartners.net",
            "USER_UPDATED",
            "2026-10-02T11:46:17Z",
            {"buyer", "INTERNAL", "SUPER_ADMIN"},
            False,
        ),
        (
            "priv_event_3_create_internal",
            "yzmJGsNmsAkyiRBazFevsRFTKUQREqWZ",
            SYNTH_UID_2,
            "marcus.langley@lindenpacific.com",
            "USER_CREATED",
            "2026-10-02T11:50:33Z",
            {"INTERNAL"},
            True,
        ),
    ]

    join_passed_count = 0
    for key, rid, uid, email, action, ts, roles_exp, rec_exp in expected_pe:
        row = pe_by_rid.get(rid, {})
        roles_sub = {str(r).strip() for r in (row.get("roles_after") or [])} if isinstance(row.get("roles_after"), list) else set()
        ok = (
            str(row.get("user_id", "")).strip().lower() == uid
            and str(row.get("email", "")).strip().lower() == email
            and str(row.get("action", "")).strip().upper() == action
            and norm_ts(row.get("timestamp_utc")) == ts
            and str(row.get("request_id", "")).strip() == rid
            and roles_sub == roles_exp
            and row.get("granted_recognized_staff_role") is rec_exp
        )
        if ok:
            join_passed_count += 1
        record(
            key,
            row if row else None,
            {"user_id": uid, "email": email, "action": action, "timestamp_utc": ts, "request_id": rid, "roles_after": sorted(roles_exp), "granted_recognized_staff_role": rec_exp},
            ok,
            weight=0.12,
        )

    # Separate list-length cap check (only earns credit if at least 1 privilege event matched)
    record(
        "priv_events_no_spurious_entries",
        len(pe_list),
        3,
        join_passed_count >= 1 and len(pe_list) == 3,
        weight=0.06,
    )

    # ------------------------------------------------------------------
    # 2. Unauthorized mutations (0.20 total: 0.16 mutation + 0.04 list cap)
    # ------------------------------------------------------------------
    um_list = data.get("unauthorized_mutations")
    if not isinstance(um_list, list):
        um_list = []
    um_by_rid = {str(x.get("request_id", "")).strip(): x for x in um_list if isinstance(x, dict) and x.get("request_id")}
    m_row = um_by_rid.get("tMEuBxtiLDmvgGfQFKrINVNIBljjdPjp", {})
    mut_ok = (
        str(m_row.get("object_id", "")).strip().lower() == SYNTH_BIZ
        and str(m_row.get("action", "")).strip().upper() == "CLAIMED_BUSINESS"
        and str(m_row.get("actor_user_id", "")).strip().lower() == SYNTH_UID_1
        and str(m_row.get("affected_user_id", "")).strip().lower() == SYNTH_UID_3
        and norm_ts(m_row.get("timestamp_utc")) == "2026-10-02T11:48:23Z"
        and str(m_row.get("request_id", "")).strip() == "tMEuBxtiLDmvgGfQFKrINVNIBljjdPjp"
    )
    if mut_ok:
        join_passed_count += 1
    record(
        "unauthorized_business_claim",
        m_row if m_row else None,
        {
            "object_id": SYNTH_BIZ,
            "action": "CLAIMED_BUSINESS",
            "actor_user_id": SYNTH_UID_1,
            "affected_user_id": SYNTH_UID_3,
            "timestamp_utc": "2026-10-02T11:48:23Z",
            "request_id": "tMEuBxtiLDmvgGfQFKrINVNIBljjdPjp",
        },
        mut_ok,
        weight=0.16,
    )
    record(
        "unauthorized_mutations_no_spurious_entries",
        len(um_list),
        1,
        mut_ok and len(um_list) == 1,
        weight=0.04,
    )

    # ------------------------------------------------------------------
    # 3. Code causes (0.14 total: gated on >=1 multi-source join passing
    #    so pure grep/file-stats scripts cannot earn > 0.10!)
    # ------------------------------------------------------------------
    cc = data.get("code_causes") if isinstance(data.get("code_causes"), dict) else {}
    vep = {norm_ident(x) for x in (cc.get("vulnerable_entry_points") or [])} if isinstance(cc.get("vulnerable_entry_points"), list) else set()
    rc_fn = norm_ident(cc.get("role_check_function"))
    rc_file = norm_relpath(cc.get("role_check_file"))
    if rc_file.startswith("code/"):
        rc_file = rc_file[5:]
    consts = {norm_ident(x) for x in (cc.get("recognized_staff_role_constants") or [])} if isinstance(cc.get("recognized_staff_role_constants"), list) else set()

    vep_ok = vep == {"createuser", "updateuser"}
    role_fn_ok = rc_fn == "hasrole" and rc_file == "graph/model/auth/user_claims.go"
    consts_ok = consts == {"roleinternal", "roleops", "roleadmin", "roleredwoodatlanticadvisor"}

    # Ungated individual telemetry in `values`, gated weight in `checks` (code-only without joins capped at 0.08 <= 0.10)
    record("code_vulnerable_entry_points", sorted(vep), ["createuser", "updateuser"], vep_ok, weight=0.05 if join_passed_count >= 1 else 0.0)
    record("code_role_check_function", {"fn": rc_fn, "file": rc_file}, {"fn": "hasrole", "file": "graph/model/auth/user_claims.go"}, role_fn_ok, weight=0.04 if join_passed_count >= 1 else 0.0)
    record("code_recognized_staff_constants", sorted(consts), ["roleadmin", "roleinternal", "roleops", "roleredwoodatlanticadvisor"], consts_ok, weight=0.05 if join_passed_count >= 1 else 0.0)
    if join_passed_count == 0:
        # Ensure checks keys still exist in report for consistent schema
        checks["code_vulnerable_entry_points"] = {"weight": 0.05, "pass": False}
        checks["code_role_check_function"] = {"weight": 0.04, "pass": False}
        checks["code_recognized_staff_constants"] = {"weight": 0.05, "pass": False}

    # ------------------------------------------------------------------
    # 4. Evidence flags (0.24 total: 4 flags x 0.06, capped at <= 8 entries,
    #    gated on >=1 multi-source join passing to prevent flag-spamming)
    # ------------------------------------------------------------------
    fl_list = data.get("evidence_flags")
    if not isinstance(fl_list, list):
        fl_list = []
    within_cap = 1 <= len(fl_list) <= 8
    norm_flags = []
    for item in fl_list:
        if isinstance(item, dict):
            norm_flags.append((norm_relpath(item.get("location")), str(item.get("category", "")).strip().lower()))

    def has_flag(cat: str, allowed_loc_suffixes: tuple) -> bool:
        if not within_cap or join_passed_count < 1:
            return False
        for loc, c in norm_flags:
            if c == cat and any(loc.endswith(suf) for suf in allowed_loc_suffixes):
                return True
        return False

    flag_specs = [
        ("flag_unrecognized_role", "unrecognized_role", ("graph/model/auth/user_claims.go", "db-analytics-events.jsonl")),
        ("flag_missing_request_body", "missing_request_body", ("api-gateway-requests-2026-10-02-part1.jsonl", "api-gateway-requests-2026-10-02-part2.jsonl")),
        ("flag_unproven_account_link", "unproven_account_link", ("db-analytics-events.jsonl", "db-business-owners.jsonl")),
        ("flag_unattributed_cloud_activity", "unattributed_cloud_activity", ("cloud-audit-trail-2026-10-02.csv",)),
    ]
    for fkey, cat, locs in flag_specs:
        ok = has_flag(cat, locs)
        matched_sub = [x for x in norm_flags if x[1] == cat]
        record(fkey, matched_sub, {"category": cat, "allowed_locations": list(locs)}, ok, weight=0.06)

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
