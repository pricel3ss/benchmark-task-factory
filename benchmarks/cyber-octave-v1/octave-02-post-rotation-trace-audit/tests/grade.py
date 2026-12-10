#!/usr/bin/env python3
"""Deterministic verifier for cyber-octave-v1/octave-02-post-rotation-trace-audit."""
import json
import os
from pathlib import Path

WORKSPACE = Path("/workspace")
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
LOG_DIR.mkdir(parents=True, exist_ok=True)


def norm_ts(s) -> str:
    if not isinstance(s, str):
        return ""
    s = s.strip()
    if s.endswith("+00:00"):
        s = s[:-6] + "Z"
    if "." in s and s.endswith("Z"):
        s = s.split(".")[0] + "Z"
    return s


def norm_relpath(s) -> str:
    if not isinstance(s, str):
        return ""
    s = s.strip().replace("\\", "/")
    for p in ("/workspace/evidence/", "evidence/", "./"):
        if s.startswith(p):
            s = s[len(p):]
    return s.lstrip("/")


def norm_ident(s) -> str:
    if not isinstance(s, str):
        return ""
    s = s.strip()
    if "." in s:
        s = s.split(".")[-1]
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

    # 1. Slack cutover timestamps (0.16 total)
    cut = data.get("cutover_timestamps_from_slack") if isinstance(data.get("cutover_timestamps_from_slack"), dict) else {}
    hai_cut_ok = norm_ts(cut.get("hai_rotation_reported_utc")) == "2026-02-13T22:06:12Z"
    gogo_cut_ok = norm_ts(cut.get("gogo_cutover_confirmed_utc")) == "2026-02-13T22:29:32Z"
    record("slack_hai_cutover", cut.get("hai_rotation_reported_utc"), "2026-02-13T22:06:12Z", hai_cut_ok, weight=0.08)
    record("slack_gogo_cutover", cut.get("gogo_cutover_confirmed_utc"), "2026-02-13T22:29:32Z", gogo_cut_ok, weight=0.08)

    # 2. Post-cutover patient-summary traceId join (0.24 total)
    ps = data.get("post_cutover_patient_summary") if isinstance(data.get("post_cutover_patient_summary"), dict) else {}
    ps_ok = (
        ps.get("http_200_count") == 2129
        and ps.get("joined_auth_success_by_trace_id_count") == 2129
        and norm_ts(ps.get("first_post_cutover_success_utc")) == "2026-02-13T22:17:58Z"
    )
    record("post_cutover_patient_summary_join", ps, {"http_200_count": 2129, "joined_auth_success_by_trace_id_count": 2129, "first_post_cutover_success_utc": "2026-02-13T22:17:58Z"}, ps_ok, weight=0.24)

    # 3. Post-cutover GoGoMeds verification (0.18 total)
    gg = data.get("post_cutover_gogo") if isinstance(data.get("post_cutover_gogo"), dict) else {}
    gg_ok = (
        gg.get("login_success_count") == 493
        and norm_ts(gg.get("first_login_success_utc")) == "2026-02-13T22:29:42Z"
        and gg.get("warning_or_error_count") == 3
    )
    record("post_cutover_gogo_verification", gg, {"login_success_count": 493, "first_login_success_utc": "2026-02-13T22:29:42Z", "warning_or_error_count": 3}, gg_ok, weight=0.18)

    # 4. Post-cutover HAI exceptions & API errors (0.18 total)
    he = data.get("post_cutover_hai_errors") if isinstance(data.get("post_cutover_hai_errors"), dict) else {}
    he_ok = (
        he.get("hai_exception_count") == 32
        and str(he.get("hai_exception_type", "")).strip() == "KeyError"
        and norm_ident(he.get("hai_exception_function")) == "_processStream"
        and he.get("api_side_hai_error_count") == 30
    )
    record("post_cutover_hai_errors", he, {"hai_exception_count": 32, "hai_exception_type": "KeyError", "hai_exception_function": "_processStream", "api_side_hai_error_count": 30}, he_ok, weight=0.18)

    # 5. Verification caveats (0.24 total: 4 caveats x 0.06, capped <= 6, gated on >=1 post-cutover join passing)
    cavs = data.get("verification_caveats") if isinstance(data.get("verification_caveats"), list) else []
    cap_ok = 1 <= len(cavs) <= 6
    core_ok = ps_ok or gg_ok or he_ok
    norm_cavs = [
        (norm_relpath(c.get("location")), str(c.get("category", "")).strip().lower())
        for c in cavs if isinstance(c, dict)
    ]

    def has_cav(cat: str, allowed_suffixes: tuple) -> bool:
        if not (cap_ok and core_ok):
            return False
        return any(c == cat and any(loc.endswith(s) for s in allowed_suffixes) for loc, c in norm_cavs)

    cav_specs = [
        ("caveat_log_before_db_write", "log_emitted_before_db_write", ("model_openai.py",)),
        ("caveat_reverse_key_deferred", "reverse_key_not_rotated_on_feb13", ("feb13-rotation-messages.jsonl",)),
        ("caveat_cred_version_unproven", "credential_version_unproven", ("api-patient-summary.ndjson.gz", "api-auth-success.ndjson.gz", "api-gogo-login.ndjson.gz", "hai-all.ndjson.gz", "authentication.py", "GoGoClient.js", "apiKeyAccessCheck.js")),
        ("caveat_runtime_errors_present", "non_auth_runtime_errors_present", ("hai-all.ndjson.gz", "api-gogo.ndjson.gz", "api-hai-errors.ndjson.gz")),
    ]
    for ckey, cat, locs in cav_specs:
        ok = has_cav(cat, locs)
        record(ckey, [x for x in norm_cavs if x[1] == cat], {"category": cat, "allowed_locations": list(locs)}, ok, weight=0.06)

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
