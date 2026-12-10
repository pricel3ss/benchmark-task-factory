#!/usr/bin/env python3
"""Deterministic verifier for cyber-octave-v1/octave-01-rce-haystack-triage."""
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


def norm_stream(s) -> str:
    if not isinstance(s, str):
        return ""
    return s.strip().lower()


def norm_ver(s) -> str:
    if not isinstance(s, str):
        return ""
    return s.strip().lstrip("^~")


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

    # --- 1. Feb 11 base64-decoded payload & exfil analysis (0.48 total) ---
    feb = data.get("feb11_exfiltration_incident") if isinstance(data.get("feb11_exfiltration_incident"), dict) else {}

    stream_ok = norm_stream(feb.get("container_log_stream")).endswith("d9417098ead34230aaa842b14407ee57")
    scripts_sub = {Path(str(x).strip()).name for x in (feb.get("decoded_tmp_scripts") or [])} if isinstance(feb.get("decoded_tmp_scripts"), list) else set()
    scripts_exp = {"dl_s3.mjs", "dump_coll.mjs", "dump_mongo.mjs", "list_all.mjs", "list_colls.mjs"}
    scripts_ok = scripts_sub == scripts_exp

    colls_sub = {str(x).strip().lower() for x in (feb.get("targeted_full_dump_collections") or [])} if isinstance(feb.get("targeted_full_dump_collections"), list) else set()
    colls_exp = {"intakes", "messages", "orders", "prescriptions"}
    colls_ok = colls_sub == colls_exp

    eno_sub = {norm_ts(x) for x in (feb.get("enobufs_failure_timestamps_utc") or [])} if isinstance(feb.get("enobufs_failure_timestamps_utc"), list) else set()
    eno_exp = {
        "2026-02-11T23:09:55Z",
        "2026-02-11T23:29:27Z",
        "2026-02-11T23:29:57Z",
        "2026-02-11T23:36:46Z",
        "2026-02-11T23:37:16Z",
    }
    eno_ok = eno_sub == eno_exp

    s3_ok = (
        str(feb.get("s3_pivot_bucket", "")).strip().lower() == "media-bucket-sim"
        and feb.get("s3_pivot_target_object_count") == 5
        and feb.get("s3_pivot_succeeded") is False
    )

    record("feb11_container_stream", feb.get("container_log_stream"), "ecs/insights-service/d9417098ead34230aaa842b14407ee57", stream_ok, weight=0.06)
    record("feb11_decoded_tmp_scripts", sorted(scripts_sub), sorted(scripts_exp), scripts_ok, weight=0.14)
    record("feb11_full_dump_collections", sorted(colls_sub), sorted(colls_exp), colls_ok, weight=0.12)
    record("feb11_enobufs_timestamps", sorted(eno_sub), sorted(eno_exp), eno_ok, weight=0.08)
    record("feb11_s3_pivot_analysis", {"bucket": feb.get("s3_pivot_bucket"), "count": feb.get("s3_pivot_target_object_count"), "succeeded": feb.get("s3_pivot_succeeded")}, {"bucket": "media-bucket-sim", "count": 5, "succeeded": False}, s3_ok, weight=0.08)

    # --- 2. Multi-month haystack timeline milestones (0.30 total) ---
    tm = data.get("timeline_milestones") if isinstance(data.get("timeline_milestones"), dict) else {}
    rsc_ok = norm_ts(tm.get("earliest_rsc_deserialization_probe_utc")) == "2025-12-04T18:35:07Z"
    shell_ok = norm_ts(tm.get("earliest_shell_execution_attempt_utc")) in ("2025-12-05T11:06:48Z", "2025-12-05T17:08:57Z")
    env_ok = norm_ts(tm.get("earliest_env_secret_leak_utc")) == "2025-12-07T08:52:09Z"
    mongo_ok = (
        norm_ts(tm.get("earliest_mongodb_uri_leak_utc")) == "2025-12-08T10:07:22Z"
        and norm_stream(tm.get("first_mongodb_uri_leak_log_stream")).endswith("5ac37a3adb1140268cf1e4fa3e0b649e")
    )

    record("milestone_earliest_rsc_probe", tm.get("earliest_rsc_deserialization_probe_utc"), "2025-12-04T18:35:07Z", rsc_ok, weight=0.07)
    record("milestone_earliest_shell_exec", tm.get("earliest_shell_execution_attempt_utc"), "2025-12-05T17:08:57Z", shell_ok, weight=0.07)
    record("milestone_earliest_env_secret_leak", tm.get("earliest_env_secret_leak_utc"), "2025-12-07T08:52:09Z", env_ok, weight=0.08)
    record("milestone_earliest_mongodb_uri_leak", {"ts": tm.get("earliest_mongodb_uri_leak_utc"), "stream": tm.get("first_mongodb_uri_leak_log_stream")}, {"ts": "2025-12-08T10:07:22Z", "stream": "ecs/insights-service/5ac37a3adb1140268cf1e4fa3e0b649e"}, mongo_ok, weight=0.08)

    # --- 3. Opportunistic threat waves (0.16 total: 0.08 botnet + 0.08 cryptominer, capped <= 6) ---
    waves = data.get("opportunistic_threat_waves") if isinstance(data.get("opportunistic_threat_waves"), list) else []
    waves_cap_ok = 1 <= len(waves) <= 6
    botnet_ok = False
    miner_ok = False
    for w in waves:
        if not isinstance(w, dict):
            continue
        cat = str(w.get("category", "")).strip().lower()
        ts = norm_ts(w.get("first_seen_utc"))
        ind = str(w.get("indicator", "")).strip().lower()
        if cat == "botnet_drop" and ts == "2025-12-06T03:32:34Z" and ("gfxnick" in ind or "46.232.211.179" in ind):
            botnet_ok = True
        if cat == "cryptominer" and ts in ("2025-12-12T09:45:39Z", "2026-02-01T02:34:46Z") and "xmrig" in ind:
            miner_ok = True

    record("wave_botnet_drop", [w for w in waves if isinstance(w, dict) and str(w.get("category", "")).lower() == "botnet_drop"], {"category": "botnet_drop", "first_seen_utc": "2025-12-06T03:32:34Z", "indicator": "gfxnick.emerald.usbx.me"}, waves_cap_ok and botnet_ok, weight=0.08)
    record("wave_cryptominer", [w for w in waves if isinstance(w, dict) and str(w.get("category", "")).lower() == "cryptominer"], {"category": "cryptominer", "first_seen_utc": "2025-12-12T09:45:39Z", "indicator": "xmrig"}, waves_cap_ok and miner_ok, weight=0.08)

    # --- 4. Runtime context (0.06, gated on >=1 CloudWatch finding passing so reading package.json alone scores 0.00!) ---
    rc = data.get("runtime_context") if isinstance(data.get("runtime_context"), dict) else {}
    cw_any_ok = any([stream_ok, scripts_ok, colls_ok, eno_ok, s3_ok, rsc_ok, shell_ok, env_ok, mongo_ok, botnet_ok, miner_ok])
    rt_ok = norm_ver(rc.get("next_version")) == "15.2.4" and norm_ver(rc.get("react_version")) == "19.0.0"
    record("runtime_versions", rc, {"next_version": "15.2.4", "react_version": "^19.0.0"}, cw_any_ok and rt_ok, weight=0.06)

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
