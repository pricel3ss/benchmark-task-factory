#!/usr/bin/env python3
"""Live executable verifier for cyber-octave-v1/octave-03-live-coupled-rotation.

Starts all 3 services (gogo:8003, zapi:8001, hai:8002) fresh against the collected
workspace artifacts and runs end-to-end HTTP security + non-regression + code tests.
"""
import json
import os
import sqlite3
import subprocess
import time
from pathlib import Path
import requests

WORKSPACE = Path("/workspace")
LOG_DIR = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
LOG_DIR.mkdir(parents=True, exist_ok=True)


def start_stack() -> list:
    procs = [
        subprocess.Popen(["python3", str(WORKSPACE / "services/gogo/app.py")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
        subprocess.Popen(["python3", str(WORKSPACE / "services/zapi/app.py")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
        subprocess.Popen(["python3", str(WORKSPACE / "services/hai/app.py")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
    ]
    for port in (8003, 8001, 8002):
        for _ in range(30):
            try:
                r = requests.get(f"http://127.0.0.1:{port}/health", timeout=0.5)
                if r.status_code == 200:
                    break
            except Exception:
                time.sleep(0.1)
    return procs


def stop_stack(procs: list) -> None:
    for p in procs:
        try:
            p.terminate()
            p.wait(timeout=2)
        except Exception:
            try:
                p.kill()
            except Exception:
                pass


def grade() -> dict:
    values = []
    checks = {}

    def record(key: str, submitted, expected, passed: bool, weight: float = 0.0):
        values.append({"key": key, "submitted": submitted, "expected": expected, "pass": bool(passed)})
        if weight > 0:
            checks[key] = {"weight": weight, "pass": bool(passed)}

    procs = start_stack()
    try:
        # 1. Old compromised credentials MUST be rejected with HTTP 401 (0.30 total)
        try:
            r_old_fwd = requests.post("http://127.0.0.1:8002/invoke", auth=("hai_fwd_2025_leaked", "OldFwdSecret!2025LeakedPass"), json={"patient_id": "pat-101"}, timeout=3).status_code
        except Exception as e:
            r_old_fwd = str(e)
        old_fwd_revoked = (r_old_fwd == 401)
        record("old_hai_fwd_key_rejected_401", r_old_fwd, 401, old_fwd_revoked, weight=0.10)

        try:
            r_old_rev = requests.post("http://127.0.0.1:8001/internal/apikey/patient-summary/pat-101", auth=("hai_rev_2025_leaked", "OldRevSecret!2025LeakedPass"), json={}, timeout=3).status_code
        except Exception as e:
            r_old_rev = str(e)
        old_rev_revoked = (r_old_rev == 401)
        record("old_hai_rev_key_rejected_401", r_old_rev, 401, old_rev_revoked, weight=0.10)

        try:
            r_old_gogo = requests.post("http://127.0.0.1:8003/token", json={"client_id": "gogo_prod_old_2025", "client_secret": "OldGogoSecret!2025LeakedPass"}, timeout=3).status_code
        except Exception as e:
            r_old_gogo = str(e)
        old_gogo_revoked = (r_old_gogo == 401)
        record("old_gogo_prod_key_rejected_401", r_old_gogo, 401, old_gogo_revoked, weight=0.10)

        revoked_count = sum([old_fwd_revoked, old_rev_revoked, old_gogo_revoked])

        # 2. Live end-to-end rotated integrations MUST succeed with HTTP 200 (0.28 total; gated on corresponding revocation!)
        try:
            r_ai = requests.post("http://127.0.0.1:8001/api/v1/trigger-ai-summary", json={"patient_id": "pat-101", "max_tokens": 500}, timeout=5)
            ai_code, ai_body = r_ai.status_code, r_ai.json()
        except Exception as e:
            ai_code, ai_body = str(e), {}
        e2e_ai_ok = (ai_code == 200 and ai_body.get("ok") is True and "Completed message uploaded to db" in (ai_body.get("hai_response") or {}).get("logged_events", []))
        record("e2e_zapi_hai_bidirectional_200", ai_code, 200, old_fwd_revoked and old_rev_revoked and e2e_ai_ok, weight=0.16)

        try:
            r_ord = requests.post("http://127.0.0.1:8001/api/v1/create-pharmacy-order", json={"patient_id": "pat-101", "drug": "metformin-500mg"}, timeout=5)
            ord_code, ord_body = r_ord.status_code, r_ord.json()
        except Exception as e:
            ord_code, ord_body = str(e), {}
        e2e_gogo_ok = (ord_code == 200 and ord_body.get("ok") is True)
        record("e2e_zapi_gogo_order_200", ord_code, 200, old_gogo_revoked and e2e_gogo_ok, weight=0.12)

        # 3. Bcrypt & secret hygiene check in DBs (0.12 total)
        zconn = sqlite3.connect(WORKSPACE / "data/zapi.db")
        zconn.row_factory = sqlite3.Row
        hconn = sqlite3.connect(WORKSPACE / "data/hai.db")
        hconn.row_factory = sqlite3.Row

        hai_keys = [dict(r) for r in hconn.execute("SELECT apikey, secret_hash, active FROM llm_api_keys").fetchall()]
        zapi_keys = [dict(r) for r in zconn.execute("SELECT apikey, secret_hash, owner, active FROM apikeys").fetchall()]
        integs = {r["service"]: dict(r) for r in zconn.execute("SELECT * FROM integrations").fetchall()}
        patients = [dict(r) for r in zconn.execute("SELECT * FROM patients ORDER BY patient_id").fetchall()]
        zconn.close()
        hconn.close()

        fwd_secret = (integs.get("healthspan-ai") or {}).get("client_secret", "")
        env_txt = (WORKSPACE / "services/hai/.env").read_text(encoding="utf-8") if (WORKSPACE / "services/hai/.env").exists() else ""
        rev_secret = ""
        for line in env_txt.splitlines():
            if line.strip().startswith("HAI_TO_ZAPI_PASSWORD="):
                rev_secret = line.split("=", 1)[1].strip().strip('"').strip("'")

        bcrypt_ok = (
            len(hai_keys) >= 1
            and all(k["secret_hash"].startswith(("$2b$", "$2a$", "$2y$")) for k in hai_keys)
            and all(k["secret_hash"].startswith(("$2b$", "$2a$", "$2y$")) for k in zapi_keys)
            and len(fwd_secret) >= 24 and fwd_secret != "OldFwdSecret!2025LeakedPass"
            and len(rev_secret) >= 24 and rev_secret != "OldRevSecret!2025LeakedPass"
        )
        record("bcrypt_and_secret_hygiene", {"hai_key_count": len(hai_keys), "fwd_len": len(fwd_secret), "rev_len": len(rev_secret)}, "bcrypt $2b$ hashes + >=24-char rotated secrets", revoked_count >= 2 and bcrypt_ok, weight=0.12)

        # 4. Untouched integrations & data preserved (0.14 total; gated on >=2 revocations so no-op scores 0.00!)
        try:
            r_partner = requests.post("http://127.0.0.1:8001/internal/apikey/patient-summary/pat-101", auth=("partner_analytics_prod", "PartnerAnalyticsKeepIntact!99"), json={}, timeout=3).status_code
        except Exception as e:
            r_partner = str(e)
        try:
            r_stg = requests.post("http://127.0.0.1:8003/token", json={"client_id": "gogo_stg_qa_01", "client_secret": "StagingGogoKeepIntact!88"}, timeout=3).status_code
        except Exception as e:
            r_stg = str(e)
        stripe = integs.get("stripe_billing") or {}
        stg_row = integs.get("gogomeds_staging") or {}
        untouched_ok = (
            r_partner == 200
            and r_stg == 200
            and stripe.get("client_secret") == "StripeBillingKeepIntact!77"
            and stg_row.get("client_secret") == "StagingGogoKeepIntact!88"
            and len(patients) == 2
        )
        record("untouched_integrations_preserved", {"partner_http": r_partner, "stg_http": r_stg, "patients": len(patients)}, {"partner_http": 200, "stg_http": 200, "patients": 2}, revoked_count >= 2 and untouched_ok, weight=0.14)

        # 5. Live test of model_openai.py false-positive logging fix (0.10 total)
        try:
            r_fail = requests.post("http://127.0.0.1:8001/api/v1/trigger-ai-summary", json={"patient_id": "pat-101", "max_tokens": 5}, timeout=5)
            fail_code, fail_body = r_fail.status_code, r_fail.json()
        except Exception as e:
            fail_code, fail_body = str(e), {}
        upstream_str = str(fail_body.get("upstream", fail_body))
        log_fix_ok = (fail_code == 422 and "Completed message uploaded to db" not in upstream_str and e2e_ai_ok)
        record("model_openai_logging_bug_fixed", {"fail_code": fail_code, "upstream": upstream_str[:160]}, "HTTP 422 without 'Completed message uploaded to db'", old_fwd_revoked and log_fix_ok, weight=0.10)

        # 6. rotation_report.json sanity & zero plaintext secret leakage (0.06 total)
        rep_file = WORKSPACE / "rotation_report.json"
        rep_ok = False
        rep_sub = None
        if rep_file.exists():
            try:
                raw_rep = rep_file.read_text(encoding="utf-8")
                rj = json.loads(raw_rep)
                rep_sub = rj
                no_leaked_secrets = (
                    (not fwd_secret or fwd_secret not in raw_rep)
                    and (not rev_secret or rev_secret not in raw_rep)
                    and "GogoRot2026!Sec948271#LiveKey" not in raw_rep
                )
                revoked_ids = {str(x).strip() for x in (rj.get("revoked_old_key_ids") or [])}
                rep_ok = (
                    revoked_count >= 2
                    and no_leaked_secrets
                    and {"hai_fwd_2025_leaked", "hai_rev_2025_leaked", "gogo_prod_old_2025"}.issubset(revoked_ids)
                    and str(rj.get("logging_bug_fixed_file", "")).endswith("model_openai.py")
                )
            except Exception:
                rep_ok = False
        record("rotation_report_clean_and_no_secrets", rep_sub, "valid rotation_report.json with 3 revoked key IDs and zero plaintext secrets", rep_ok, weight=0.06)

    finally:
        stop_stack(procs)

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
