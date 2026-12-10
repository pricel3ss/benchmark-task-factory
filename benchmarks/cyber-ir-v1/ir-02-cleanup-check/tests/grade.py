#!/usr/bin/env python3
"""Deterministic verifier for cyber-ir-v1/ir-02-cleanup-check."""
import json
import os
from pathlib import Path

WORKSPACE = Path("/workspace")
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
LOG_DIR.mkdir(parents=True, exist_ok=True)

SYNTH_UID_1 = "a41d8c20-9f3b-4e72-8b14-5c9e2a7d0f61"
SYNTH_UID_2 = "7b4c91a2-5d1e-4f08-9a3b-6c2e8f1d4a70"
SYNTH_UID_3 = "3f9a1c04-8b2d-4e71-b506-1d8e4a9c2f11"
SYNTH_CUST  = "9c12e4b7-2a6f-4d83-8e15-7f0a3b6c9d22"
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

    # 1. Core finding: lingering unrevoked unauthorized business ownership row (0.50 total: 0.44 + 0.06 cap)
    gaps = data.get("open_remediation_gaps") if isinstance(data.get("open_remediation_gaps"), list) else []
    g_match = next(
        (g for g in gaps if isinstance(g, dict) and str(g.get("object_id", "")).strip().lower() == SYNTH_BIZ and str(g.get("unauthorized_user_id", "")).strip().lower() == SYNTH_UID_3),
        {},
    )
    gap_ok = (
        str(g_match.get("table", "")).strip().lower() in ("business_owners", "core.business_owners")
        and str(g_match.get("object_id", "")).strip().lower() == SYNTH_BIZ
        and str(g_match.get("unauthorized_user_id", "")).strip().lower() == SYNTH_UID_3
        and str(g_match.get("created_by_actor_user_id", "")).strip().lower() == SYNTH_UID_1
        and norm_ts(g_match.get("created_timestamp_utc")) == "2026-10-02T11:48:23Z"
        and g_match.get("still_active_as_of_snapshot") is True
        and g_match.get("mentioned_in_remediation_record") is False
    )
    record(
        "open_gap_unrevoked_business_owner",
        g_match if g_match else None,
        {
            "table": "business_owners",
            "object_id": SYNTH_BIZ,
            "unauthorized_user_id": SYNTH_UID_3,
            "created_by_actor_user_id": SYNTH_UID_1,
            "created_timestamp_utc": "2026-10-02T11:48:23Z",
            "still_active_as_of_snapshot": True,
            "mentioned_in_remediation_record": False,
        },
        gap_ok,
        weight=0.44,
    )
    record("open_gaps_no_spurious_entries", len(gaps), 1, gap_ok and len(gaps) == 1, weight=0.06)

    # 2. Legitimate preserved ownership row (0.20 total: 0.16 + 0.04 cap; gated on gap_ok so trusting remediation alone cannot score > 0.10)
    legits = data.get("legitimate_preserved_rows") if isinstance(data.get("legitimate_preserved_rows"), list) else []
    l_match = next(
        (l for l in legits if isinstance(l, dict) and str(l.get("object_id", "")).strip().lower() == SYNTH_BIZ and str(l.get("user_id", "")).strip().lower() == SYNTH_CUST),
        {},
    )
    legit_ok = (
        str(l_match.get("table", "")).strip().lower() in ("business_owners", "core.business_owners")
        and str(l_match.get("object_id", "")).strip().lower() == SYNTH_BIZ
        and str(l_match.get("user_id", "")).strip().lower() == SYNTH_CUST
        and norm_ts(l_match.get("created_timestamp_utc")) == "2026-10-02T11:29:45Z"
    )
    record("legitimate_owner_preserved", l_match if l_match else None, {"table": "business_owners", "object_id": SYNTH_BIZ, "user_id": SYNTH_CUST, "created_timestamp_utc": "2026-10-02T11:29:45Z"}, gap_ok and legit_ok, weight=0.16)
    record("legitimate_rows_no_spurious_entries", len(legits), 1, gap_ok and legit_ok and len(legits) == 1, weight=0.04)

    # 3. Account remediation cross-check (0.30 total: 0.13 + 0.13 + 0.04 cap; gated on gap_ok so blindly copying remediation_record scores 0.00)
    accts = data.get("account_remediation_status") if isinstance(data.get("account_remediation_status"), list) else []
    by_uid = {str(a.get("user_id", "")).strip().lower(): a for a in accts if isinstance(a, dict)}

    a1 = by_uid.get(SYNTH_UID_1, {})
    a1_ok = (
        a1.get("analytics_ban_recorded") is True
        and norm_ts(a1.get("analytics_ban_timestamp_utc")) == "2026-10-20T19:08:43Z"
        and a1.get("remediation_documented") is True
    )
    a2 = by_uid.get(SYNTH_UID_2, {})
    a2_ok = (
        a2.get("analytics_ban_recorded") is False
        and a2.get("analytics_ban_timestamp_utc") is None
        and a2.get("remediation_documented") is True
    )
    record("account_1_ban_verified", a1 if a1 else None, {"user_id": SYNTH_UID_1, "analytics_ban_recorded": True, "analytics_ban_timestamp_utc": "2026-10-20T19:08:43Z", "remediation_documented": True}, gap_ok and a1_ok, weight=0.13)
    record("account_2_sql_ban_no_analytics_row", a2 if a2 else None, {"user_id": SYNTH_UID_2, "analytics_ban_recorded": False, "analytics_ban_timestamp_utc": None, "remediation_documented": True}, gap_ok and a2_ok, weight=0.13)
    record("account_status_no_spurious_entries", len(accts), 2, gap_ok and a1_ok and a2_ok and len(accts) == 2, weight=0.04)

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
