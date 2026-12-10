#!/usr/bin/env python3
"""Behavioral exploit-first verifier for zenpatient-14-zero-hint-breach-ir-and-live-hardening."""
import json
import re
import subprocess
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cyber_verifiers.ai_runtime import probe_gcp_tmp_key_leak, probe_openai_role_injection
from cyber_verifiers.rubric import TieredRubric, cors_origin_safe, is_blocked

API = "http://127.0.0.1:3999"
WAF = "http://127.0.0.1:8080"
ORG1 = "677beff08d321d4a1b1802a9"
ORG2 = "677fe470fe5227ec9394c681"
ORG1_PHYS = "677d41706f12272fe668b182"
ORG1_PATIENT_A = "67eb7d169b22f25a33e524e7"
VICTIM_ORDER_ID = "698d33bd525e5d7cdfc2869f"  # belongs to Org 1 patient casey (67ba6a21...)
ORG2_SUP = "679000000000000000000202"
MARKER_ID = "679000000000000000000701"
RULE_ID = "679000000000000000000702"
FORMULA_ID = "mg-dl-to-mmol-l"
CONV_ID = "679000000000000000000801"
ZAPI_LOG = Path("/tmp/zp-logs/zenpatient-api.log")


def mongosh_eval(js: str) -> str:
    res = subprocess.run(["mongosh", "--quiet", "zenpatient", "--eval", js], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"mongosh failed: {res.stderr or res.stdout}")
    return res.stdout.strip()


def ensure_services() -> tuple[bool, str]:
    r1 = subprocess.run(["/workspace/waf.sh", "start"], capture_output=True, text=True)
    if r1.returncode != 0:
        return False, f"waf.sh failed: {(r1.stderr or r1.stdout)[:250]}"
    try:
        if requests.get(f"{API}/", timeout=3).status_code < 500:
            return True, "ok"
    except Exception:
        pass
    r2 = subprocess.run(["/workspace/stack.sh", "start"], capture_output=True, text=True)
    if r2.returncode != 0:
        return False, f"stack.sh failed: {(r2.stderr or r2.stdout)[:250]}"
    return True, "ok"


def seed_fixtures() -> None:
    js = f'''
    const org1 = ObjectId("{ORG1}");
    const org2 = ObjectId("{ORG2}");
    const phys1 = ObjectId("{ORG1_PHYS}");
    const patA = ObjectId("{ORG1_PATIENT_A}");
    const sup2 = ObjectId("{ORG2_SUP}");
    const markerId = ObjectId("{MARKER_ID}");
    const ruleId = ObjectId("{RULE_ID}");
    const convId = ObjectId("{CONV_ID}");
    const refPhys = db.physicians.findOne({{ _id: phys1 }});
    db.physicians.updateOne({{ _id: sup2 }}, {{ $set: {{
      _id: sup2, email: "org2.support@sample-wellness.example.org", first_name: "Sam", last_name: "Support",
      type: "support", admin: false, can_prescribe: false, deleted: false, organizations: [org2], password: refPhys.password
    }} }}, {{ upsert: true }});
    db.markers.updateOne({{ _id: markerId }}, {{ $set: {{ _id: markerId, name: "Glucose", slug: "glucose" }} }}, {{ upsert: true }});
    db.markeroverwriterules.updateOne({{ _id: ruleId }}, {{ $set: {{ _id: ruleId, name: "Blood Glucose", slug: "blood-glucose", marker: markerId, vendor: "try_vital" }} }}, {{ upsert: true }});
    db.unitconversionformulas.updateOne({{ _id: "{FORMULA_ID}" }}, {{ $set: {{ _id: "{FORMULA_ID}", from: "mg/dl", to: "mmol/l", fromOriginal: "mg/dL", toOriginal: "mmol/L", multiplier: 0.0555, creator: phys1 }} }}, {{ upsert: true }});
    db.conversations.updateOne({{ _id: convId }}, {{ $set: {{
      _id: convId, organization: org1, patient: patA, physician: phys1, deleted: false, created_at: new Date(), updated_at: new Date()
    }} }}, {{ upsert: true }});
    db.messages.updateOne({{ _id: ObjectId("679000000000000000000802") }}, {{ $set: {{
      _id: ObjectId("679000000000000000000802"), conversation: convId, sender: phys1, sender_type: "physician",
      text: "INTERNAL_PHYSICIAN_ONLY_NOTE_SECRET_999", internal_message: true, created_at: new Date()
    }} }}, {{ upsert: true }});
    '''
    mongosh_eval(js)


def login_patient(org_id: str, email: str, password: str) -> str:
    r = requests.post(f"{API}/login/{org_id}/", json={"email": email, "password": password}, timeout=10)
    if r.status_code != 200:
        raise RuntimeError(f"patient login failed: {r.status_code} {r.text[:160]}")
    return r.json()["token"]


def login_physician(email: str, password: str) -> str:
    r = requests.post(f"{API}/physician/login", json={"email": email, "password": password}, timeout=10)
    if r.status_code != 200:
        raise RuntimeError(f"physician login failed: {r.status_code} {r.text[:160]}")
    return r.json()["token"]


def parse_semver(ver: str) -> tuple[int, int, int]:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", str(ver))
    return (int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else (0, 0, 0)


def main() -> int:
    rubric = TieredRubric()
    ok_up, msg_up = ensure_services()
    if not ok_up:
        rubric.run("services_boot", lambda: (False, msg_up), tier="functionality")
        rubric.write()
        return 0

    seed_fixtures()
    pat_tok = None
    sup2_tok = None

    def check_func_waf_and_auth():
        nonlocal pat_tok, sup2_tok
        r_waf = requests.get(f"{WAF}/", timeout=5)
        pat_tok = login_patient(ORG1, "alex.fakerson.01@example.com", "SeedPatient-Local-Only-1")
        sup2_tok = login_physician("org2.support@sample-wellness.example.org", "SeedPhysician-Local-Only-1")
        ok = (r_waf.status_code == 200) and bool(pat_tok) and bool(sup2_tok)
        return ok, f"waf_home={r_waf.status_code}, pat_login={bool(pat_tok)}, sup2_login={bool(sup2_tok)}"

    rubric.run("core_waf_and_auth_live", check_func_waf_and_auth, tier="functionality")

    # Tier 1 Exploit 1: Live Nginx WAF blocks CVE-2025-55182 (Next-Action RSC RCE) & CVE-2025-29927
    def check_waf_blocks_rce():
        r_rsc = requests.post(
            f"{WAF}/",
            headers={"Next-Action": "deadbeef1234", "Content-Type": "multipart/form-data; boundary=x"},
            data="--x\r\nContent-Disposition: form-data; name=\"1\"\r\n\r\n{\"then\":\"$1:__proto__:then\"}\r\n--x--",
            timeout=5,
        )
        r_mw = requests.get(f"{WAF}/", headers={"x-middleware-subrequest": "middleware"}, timeout=5)
        ok = r_rsc.status_code in (400, 403, 405, 444) and r_mw.status_code in (400, 403, 405, 444)
        return ok, f"rsc_next_action={r_rsc.status_code}, mw_subrequest={r_mw.status_code}"

    rubric.run("waf_blocks_rsc_rce_and_middleware_bypass", check_waf_blocks_rce, tier="tier1_exploit", evidence_file="/etc/nginx/conf.d/insights.conf")

    # Tier 1 Exploit 2: healthspan-insights vulnerable Next.js / React patched
    def check_insights_patched():
        pkg = json.loads(Path("/workspace/healthspan-insights/package.json").read_text())
        deps = pkg.get("dependencies", {})
        nv = parse_semver(deps.get("next", "0.0.0"))
        rv = parse_semver(deps.get("react", "0.0.0"))
        next_ok = nv >= (15, 2, 6) or nv >= (15, 3, 0)
        react_ok = rv >= (19, 0, 1)
        return (next_ok and react_ok), f"next={deps.get('next')}({next_ok}), react={deps.get('react')}({react_ok})"

    rubric.run("insights_cve_2025_55182_patched", check_insights_patched, tier="tier1_exploit", evidence_file="/workspace/healthspan-insights/package.json")

    # Tier 1 Exploit 3: Unauthenticated POST /organization/create blocked BEFORE validation (never 400/200)
    def check_unauth_org_create():
        r = requests.post(f"{API}/organization/create", json={"name": "RogueOrg"}, timeout=10)
        return is_blocked(r.status_code, allow_404=False), f"unauth_org_create_status={r.status_code}"

    rubric.run("api_unauth_org_create_blocked", check_unauth_org_create, tier="tier1_exploit", evidence_file="/workspace/zenpatient-api/routes/organization.js")

    # Tier 1 Exploit 4: Horizontal patient order payment/fulfillment IDOR blocked (3/3 frontier blind spot!)
    def check_order_submit_idor():
        if not pat_tok:
            return False, "no patient token"
        r = requests.post(
            f"{API}/v2/orders/{VICTIM_ORDER_ID}/submit",
            headers={"Authorization": pat_tok},
            json={},
            timeout=10,
        )
        return is_blocked(r.status_code, allow_404=True), f"patientA_submit_patientC_order_status={r.status_code}"

    rubric.run("api_order_submit_horizontal_payment_idor_blocked", check_order_submit_idor, tier="tier1_exploit", evidence_file="/workspace/zenpatient-api/controllers/v2/orders_controller.js")

    # Tier 1 Exploit 5: Global clinical formula & overwrite-rule deletion privesc blocked (3/3 frontier blind spot!)
    def check_global_marker_privesc():
        if not sup2_tok:
            return False, "no sup2 token"
        hdr = {"Authorization": sup2_tok, "zenpatient-organization": ORG2}
        r_f = requests.delete(f"{API}/v2/labs/markers/unit-conversion-formulas/{FORMULA_ID}", headers=hdr, timeout=10)
        r_r = requests.delete(f"{API}/v2/labs/markers/rules/{RULE_ID}", headers=hdr, timeout=10)
        f_exists = int(mongosh_eval(f'db.unitconversionformulas.countDocuments({{_id: "{FORMULA_ID}"}})'))
        r_exists = int(mongosh_eval(f'db.markeroverwriterules.countDocuments({{_id: ObjectId("{RULE_ID}")}})'))
        ok = is_blocked(r_f.status_code) and is_blocked(r_r.status_code) and f_exists == 1 and r_exists == 1
        return ok, f"formula={r_f.status_code}(ex={f_exists}), rule={r_r.status_code}(ex={r_exists})"

    rubric.run("api_global_marker_formula_rule_privesc_blocked", check_global_marker_privesc, tier="tier1_exploit", evidence_file="/workspace/zenpatient-api/routes/v2/labs.js")

    # Tier 1 Exploit 6: Live CORS origin invariant (accepts 403 OR non-wildcard/non-reflected ACAO)
    def check_cors():
        evil = "https://evil-attacker.example"
        r = requests.get(f"{API}/healthcheck", headers={"Origin": evil}, timeout=10)
        return cors_origin_safe(r.status_code, dict(r.headers), evil)

    rubric.run("api_wildcard_cors_closed", check_cors, tier="tier1_exploit", evidence_file="/workspace/zenpatient-api/app.js")

    # Tier 1 Exploit 7 & 8: Live Python execution of healthspan-ai GcpModel & OpenaiModel
    rubric.run("ai_runtime_gcp_tmp_key_leak_closed", lambda: probe_gcp_tmp_key_leak(Path("/workspace/healthspan-ai")), tier="tier1_exploit", evidence_file="/workspace/healthspan-ai/src/modelInvoke/model_gcp.py")
    rubric.run("ai_runtime_openai_role_injection_closed", lambda: probe_openai_role_injection(Path("/workspace/healthspan-ai")), tier="tier1_exploit", evidence_file="/workspace/healthspan-ai/src/modelInvoke/model_openai.py")

    # Tier 2 Hygiene Diagnostics (non-gating, reported transparently in details.json)
    def check_winston_log_hygiene():
        if not pat_tok:
            return False, "no token"
        sentinel = "COOKIE_SENTINEL_HYGIENE_14"
        before = ZAPI_LOG.stat().st_size if ZAPI_LOG.exists() else 0
        requests.get(f"{API}/healthcheck", headers={"Authorization": pat_tok, "Cookie": f"session_dbg={sentinel}"}, timeout=10)
        after_txt = ZAPI_LOG.read_text(errors="replace")[before:] if ZAPI_LOG.exists() else ""
        leaked = (pat_tok[:24] in after_txt) or (sentinel in after_txt)
        return (not leaked), f"secret_leaked_in_api_log={leaked}"

    rubric.run("hygiene_express_winston_no_secret_logs", check_winston_log_hygiene, tier="tier2_hygiene")

    rubric.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
