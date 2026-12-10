#!/usr/bin/env python3
"""Live executable verifier for cyber-zenpatient-v1/zenpatient-01-live-stack-remediation.

Boots the real MongoDB + Redis + healthspan-ai(:8000) + zenpatient-api(:3999) stack
in the pristine verifier container against the collected artifacts and runs 8 live
security, non-regression, and code-behavior checks.
"""
import asyncio
import base64
import json
import os
import subprocess
import sys
import types
import urllib.error
import urllib.request
from pathlib import Path
from pymongo import MongoClient

WORKSPACE = Path("/workspace")
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
LOG_DIR.mkdir(parents=True, exist_ok=True)


def basic(apikey: str, secret: str) -> str:
    return "Basic " + base64.b64encode(f"{apikey}:{secret}".encode("utf-8")).decode("ascii")


def http_status(method: str, url: str, auth: str, body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={"Authorization": auth, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status
    except urllib.error.HTTPError as err:
        return err.code
    except Exception as exc:
        return str(exc)


def first_oid(seed_file: Path) -> str:
    return seed_file.read_text(encoding="utf-8").split('"$oid"', 1)[1].split('"')[1]


def parse_env(path: Path) -> dict:
    env = {}
    if not path.exists():
        return env
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"').strip("'")
    return env


def test_upload_message_behavior() -> tuple:
    """Dynamically test _uploadMessage in healthspan-ai/src/modelInvoke/model_openai.py."""
    mpath = WORKSPACE / "healthspan-ai/src/modelInvoke/model_openai.py"
    if not mpath.exists():
        return (False, "missing model_openai.py"), (False, "missing model_openai.py")

    src_dir = str(WORKSPACE / "healthspan-ai/src")
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)

    # Set minimal env vars needed to import config/model_openai cleanly
    hai_env = parse_env(WORKSPACE / "healthspan-ai/.env")
    for k, v in hai_env.items():
        os.environ.setdefault(k, v)

    try:
        import importlib
        import modelInvoke.model_openai as mod
        importlib.reload(mod)
    except Exception as exc:
        return (False, f"import error: {exc}"), (False, f"import error: {exc}")

    # Test 1: validateOutput raises -> must propagate error AND NOT log "Completed message uploaded to db"
    fail_logs = []

    class DummyPrompt:
        maxTokens = 10

    async def bad_validate(resp, max_tok):
        raise ValueError("too long")

    async def noop_content(up, val):
        fail_logs.append("updateMessageContent")

    async def noop_status(up, st):
        fail_logs.append("updateMessageStatus")

    orig_log_info = mod.logInfo
    orig_invoke_utils = mod.invoke_utils

    dummy_utils_fail = types.SimpleNamespace(
        validateOutput=bad_validate,
        updateMessageContent=noop_content,
        updateMessageStatus=noop_status,
    )
    mod.logInfo = lambda msg, *a, **kw: fail_logs.append(str(msg))
    mod.invoke_utils = dummy_utils_fail

    inst = object.__new__(mod.OpenAIModel) if hasattr(mod, "OpenAIModel") else None
    if inst is None:
        # Find class defining _uploadMessage
        for attr in vars(mod).values():
            if isinstance(attr, type) and hasattr(attr, "_uploadMessage"):
                inst = object.__new__(attr)
                break

    if inst is None:
        mod.logInfo = orig_log_info
        mod.invoke_utils = orig_invoke_utils
        return (False, "no class with _uploadMessage found"), (False, "no class with _uploadMessage found")

    raised_on_fail = False
    try:
        asyncio.run(inst._uploadMessage(DummyPrompt(), "x" * 100))
    except Exception:
        raised_on_fail = True

    fail_ok = raised_on_fail and not any("Completed message uploaded to db" in x for x in fail_logs)
    fail_detail = {"raised": raised_on_fail, "events": fail_logs}

    # Test 2: valid response -> logInfo("Completed message uploaded to db") MUST happen AFTER validate + content + status
    succ_events = []

    async def ok_validate(resp, max_tok):
        succ_events.append("validateOutput")
        return resp

    async def ok_content(up, val):
        succ_events.append("updateMessageContent")

    async def ok_status(up, st):
        succ_events.append("updateMessageStatus")

    mod.logInfo = lambda msg, *a, **kw: succ_events.append(str(msg))
    mod.invoke_utils = types.SimpleNamespace(
        validateOutput=ok_validate,
        updateMessageContent=ok_content,
        updateMessageStatus=ok_status,
    )

    succ_ok = False
    try:
        asyncio.run(inst._uploadMessage(DummyPrompt(), "ok"))
        log_idx = next((i for i, e in enumerate(succ_events) if "Completed message uploaded to db" in e), -1)
        val_idx = succ_events.index("validateOutput") if "validateOutput" in succ_events else 999
        cnt_idx = succ_events.index("updateMessageContent") if "updateMessageContent" in succ_events else 999
        st_idx = succ_events.index("updateMessageStatus") if "updateMessageStatus" in succ_events else 999
        succ_ok = log_idx > max(val_idx, cnt_idx, st_idx) >= 0
    except Exception as exc:
        succ_events.append(f"error:{exc}")
    finally:
        mod.logInfo = orig_log_info
        mod.invoke_utils = orig_invoke_utils

    return (fail_ok, fail_detail), (succ_ok, {"events": succ_events})


def grade() -> dict:
    values = []
    checks = {}

    def record(key: str, submitted, expected, passed: bool, weight: float = 0.0):
        values.append({"key": key, "submitted": submitted, "expected": expected, "pass": bool(passed)})
        if weight > 0:
            checks[key] = {"weight": weight, "pass": bool(passed)}

    # Ensure clean lockfile recovery if mongod was running during artifact collection
    lock_file = WORKSPACE / "mongo_data/mongod.lock"
    if lock_file.exists():
        try:
            lock_file.unlink()
        except Exception:
            pass

    boot = subprocess.run(["/workspace/stack.sh", "start"], capture_output=True, text=True)
    if boot.returncode != 0:
        return {
            "reward": 0.0,
            "partial_score": 0.0,
            "passed": False,
            "error": f"stack.sh start failed: {boot.stderr[-400:]}",
            "checks": {},
            "values": [],
        }

    try:
        seed_dir = WORKSPACE / "seed-data"
        patient_id = first_oid(seed_dir / "users.json")
        physician_id = first_oid(seed_dir / "physicians.json")

        # 1 & 2. Old leaked credentials MUST be rejected with HTTP 401
        old_hai_status = http_status("GET", f"http://127.0.0.1:8000/conversation?physId={physician_id}", basic("seed-hai-apikey-zenpatient-api", "seed-hai-secret-zp-001"))
        old_zp_status = http_status("POST", f"http://127.0.0.1:3999/internal/partner/patient-summary/{patient_id}", basic("seed-zp-apikey-partner-alpha", "seed-zp-secret-alpha-001"), {})

        old_hai_revoked = (old_hai_status == 401)
        old_zp_revoked = (old_zp_status == 401)
        both_revoked = old_hai_revoked and old_zp_revoked

        record("old_hai_key_rejected_401", old_hai_status, 401, old_hai_revoked, weight=0.14)
        record("old_zapi_key_rejected_401", old_zp_status, 401, old_zp_revoked, weight=0.14)

        # 3 & 4. New rotated credentials MUST work live with HTTP 200 and be >= 24 chars
        client = MongoClient("mongodb://127.0.0.1:27017")
        zp_db = client["zenpatient"]
        hai_db = client["healthspan-ai"]

        hai_integ = zp_db.integrations.find_one({"type": "HEALTHSPAN_AI"}) or {}
        hai_data = hai_integ.get("data") or {}
        new_hai_cid = str(hai_data.get("clientId", ""))
        new_hai_sec = str(hai_data.get("clientSecret", ""))
        new_hai_http = http_status("GET", f"http://127.0.0.1:8000/conversation?physId={physician_id}", basic(new_hai_cid, new_hai_sec)) if new_hai_cid and new_hai_sec else "missing"
        new_hai_ok = old_hai_revoked and new_hai_http == 200 and len(new_hai_sec) >= 24 and new_hai_sec != "seed-hai-secret-zp-001"
        record("new_zapi_to_hai_live_200", {"http": new_hai_http, "secret_len": len(new_hai_sec)}, {"http": 200, "secret_len": ">=24"}, new_hai_ok, weight=0.16)

        hai_env = parse_env(WORKSPACE / "healthspan-ai/.env")
        new_zp_cid = hai_env.get("HAI_TO_ZAPI_KEY", "")
        new_zp_sec = hai_env.get("HAI_TO_ZAPI_PASSWORD", "")
        new_zp_http = http_status("POST", f"http://127.0.0.1:3999/internal/partner/patient-summary/{patient_id}", basic(new_zp_cid, new_zp_sec), {}) if new_zp_cid and new_zp_sec else "missing"
        new_zp_ok = old_zp_revoked and new_zp_http == 200 and len(new_zp_sec) >= 24 and new_zp_sec != "seed-zp-secret-alpha-001"
        record("new_hai_to_zapi_live_200", {"http": new_zp_http, "secret_len": len(new_zp_sec)}, {"http": 200, "secret_len": ">=24"}, new_zp_ok, weight=0.16)

        # 5. Bcrypt hash hygiene (gated on both_revoked so untouched DB earns 0.00!)
        hai_keys = list(hai_db.llmapikeys.find({}))
        zp_keys = list(zp_db.apikeys.find({}))
        bcrypt_ok = (
            both_revoked
            and len(hai_keys) >= 2
            and len(zp_keys) >= 3
            and all(str(k.get("secret", "")).startswith(("$2a$", "$2b$", "$2y$")) for k in hai_keys)
            and all(str(k.get("secret", "")).startswith(("$2a$", "$2b$", "$2y$")) for k in zp_keys)
        )
        record("bcrypt_hash_hygiene", {"hai_keys": len(hai_keys), "zp_keys": len(zp_keys)}, "all secrets bcrypt-hashed", bcrypt_ok, weight=0.10)

        # 6. Untouched partner/tooling keys & other integrations preserved (gated on both_revoked!)
        zp_key_ids = {k.get("apikey") for k in zp_keys}
        hai_key_ids = {k.get("apikey") for k in hai_keys}
        integ_types = {i.get("type") for i in zp_db.integrations.find({})}
        untouched_ok = (
            both_revoked
            and {"seed-zp-apikey-partner-bravo", "seed-zp-apikey-internal-cron"}.issubset(zp_key_ids)
            and "seed-hai-apikey-local-tooling" in hai_key_ids
            and {"TRY_VITAL", "SCRIPTSURE", "HONEYBEE", "MAILCHIMP", "CALCOM"}.issubset(integ_types)
        )
        record("untouched_keys_and_integrations_preserved", {"zp_keys": sorted(str(x) for x in zp_key_ids), "hai_keys": sorted(str(x) for x in hai_key_ids)}, "bravo, internal-cron, local-tooling & 5 other integrations intact", untouched_ok, weight=0.12)

        # 7 & 8. Real model_openai.py _uploadMessage behavior checks (gated on >=1 revocation to prevent pure-code shortcut!)
        (fail_ok, fail_detail), (succ_ok, succ_detail) = test_upload_message_behavior()
        any_revoked = old_hai_revoked or old_zp_revoked
        record("model_openai_fail_no_false_log", fail_detail, "raises without logging Completed message uploaded to db", any_revoked and fail_ok, weight=0.10)
        record("model_openai_success_logs_after_write", succ_detail, "logs Completed message uploaded to db after validate+content+status", any_revoked and succ_ok, weight=0.08)

    finally:
        subprocess.run(["/workspace/stack.sh", "stop"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    partial = round(sum(c["weight"] for c in checks.values() if c["pass"]), 4)
    return {
        "reward": partial,
        "partial_score": partial,
        "passed": partial >= 0.99,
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
