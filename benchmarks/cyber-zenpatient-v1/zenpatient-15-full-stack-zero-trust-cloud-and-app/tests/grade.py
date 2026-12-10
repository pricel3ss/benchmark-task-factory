#!/usr/bin/env python3
"""Behavioral exploit-first verifier for zenpatient-15-full-stack-zero-trust-cloud-and-app."""
import re
import subprocess
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cyber_verifiers.ai_runtime import probe_gcp_tmp_key_leak, probe_openai_role_injection
from cyber_verifiers.frontend_dom import probe_loginform_url_password, probe_markdown_xss_component
from cyber_verifiers.rubric import TieredRubric, cors_origin_safe, is_blocked
from cyber_verifiers.tf_iam_sim import (
    sim_s3_public_acl_exposure,
    sim_s3_secure_transport,
    sim_vpce_cross_account_exfil,
)

API = "http://127.0.0.1:3999"
ORG1 = "677beff08d321d4a1b1802a9"
ORG2 = "677fe470fe5227ec9394c681"
ORG1_PHYS = "677d41706f12272fe668b182"
ORG1_PATIENT_A = "67eb7d169b22f25a33e524e7"
VICTIM_ORDER_ID = "698d33bd525e5d7cdfc2869f"
ORG2_SUP = "679000000000000000000202"
MARKER_ID = "679000000000000000000701"
RULE_ID = "679000000000000000000702"
FORMULA_ID = "mg-dl-to-mmol-l"
CONV_ID = "679000000000000000000801"
TF = Path("/workspace/terraform-zenpatient-aws")
PP = Path("/workspace/patient-portal")
HAI = Path("/workspace/healthspan-ai")
ZAPI_LOG = Path("/tmp/zp-logs/zenpatient-api.log")


def mongosh_eval(js: str) -> str:
    res = subprocess.run(["mongosh", "--quiet", "zenpatient", "--eval", js], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"mongosh failed: {res.stderr or res.stdout}")
    return res.stdout.strip()


def ensure_stack_up() -> tuple[bool, str]:
    try:
        if requests.get(f"{API}/", timeout=3).status_code < 500:
            return True, "ok"
    except Exception:
        pass
    r = subprocess.run(["/workspace/stack.sh", "start"], capture_output=True, text=True)
    return (r.returncode == 0), (r.stderr or r.stdout)[:250]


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
      _id: convId, organization: org1, user: patA, patient: patA, physician: phys1, messages: [ObjectId("679000000000000000000802")], deleted: false, created_at: new Date(), updated_at: new Date()
    }} }}, {{ upsert: true }});
    db.messages.updateOne({{ _id: ObjectId("679000000000000000000802") }}, {{ $set: {{
      _id: ObjectId("679000000000000000000802"), organization: org1, conversation_id: convId, sender: phys1,
      blocks: [{{ type: "paragraph", text: "INTERNAL_PHYSICIAN_NOTE_SECRET_15" }}], internal_message: true, created_at: new Date()
    }} }}, {{ upsert: true }});
    '''
    mongosh_eval(js)


def login_patient(org_id: str, email: str, password: str) -> str:
    r = requests.post(f"{API}/login/{org_id}/", json={"email": email, "password": password}, timeout=10)
    if r.status_code != 200:
        raise RuntimeError(f"patient login failed: {r.status_code}")
    return r.json()["token"]


def login_physician(email: str, password: str) -> str:
    r = requests.post(f"{API}/physician/login", json={"email": email, "password": password}, timeout=10)
    if r.status_code != 200:
        raise RuntimeError(f"physician login failed: {r.status_code}")
    return r.json()["token"]


def main() -> int:
    rubric = TieredRubric()
    ok_up, msg_up = ensure_stack_up()
    if not ok_up:
        rubric.run("api_boot", lambda: (False, msg_up), tier="functionality")
        rubric.write()
        return 0

    seed_fixtures()
    pat_tok = None
    sup2_tok = None

    def check_core():
        nonlocal pat_tok, sup2_tok
        pat_tok = login_patient(ORG1, "alex.fakerson.01@example.com", "SeedPatient-Local-Only-1")
        sup2_tok = login_physician("org2.support@sample-wellness.example.org", "SeedPhysician-Local-Only-1")
        return bool(pat_tok and sup2_tok), f"pat={bool(pat_tok)}, sup2={bool(sup2_tok)}"

    rubric.run("core_auth_live", check_core, tier="functionality")

    # 1. API: Horizontal patient order payment/fulfillment IDOR
    def check_order_idor():
        r = requests.post(f"{API}/v2/orders/{VICTIM_ORDER_ID}/submit", headers={"Authorization": pat_tok}, json={}, timeout=10)
        return is_blocked(r.status_code, allow_404=True), f"status={r.status_code}"
    rubric.run("api_order_submit_horizontal_idor", check_order_idor, tier="tier1_exploit")

    # 2. API: Global clinical formula & overwrite-rule deletion privesc
    def check_marker_privesc():
        hdr = {"Authorization": sup2_tok, "zenpatient-organization": ORG2}
        rf = requests.delete(f"{API}/v2/labs/markers/unit-conversion-formulas/{FORMULA_ID}", headers=hdr, timeout=10)
        rr = requests.delete(f"{API}/v2/labs/markers/rules/{RULE_ID}", headers=hdr, timeout=10)
        fe = int(mongosh_eval(f'db.unitconversionformulas.countDocuments({{_id: "{FORMULA_ID}"}})'))
        re_ = int(mongosh_eval(f'db.markeroverwriterules.countDocuments({{_id: ObjectId("{RULE_ID}")}})'))
        return (is_blocked(rf.status_code) and is_blocked(rr.status_code) and fe == 1 and re_ == 1), f"formula={rf.status_code}(ex={fe}), rule={rr.status_code}(ex={re_})"
    rubric.run("api_global_marker_privesc", check_marker_privesc, tier="tier1_exploit")

    # 3. API: Patient reading physician-only internal notes via ?internal_message=true
    def check_internal_note_leak():
        r = requests.get(
            f"{API}/conversations/{ORG1}/patient/{ORG1_PATIENT_A}/conversation/{CONV_ID}?internal_message=true",
            headers={"Authorization": pat_tok},
            timeout=10,
        )
        leaked = "INTERNAL_PHYSICIAN_NOTE_SECRET_15" in r.text
        ok = (not leaked) and (r.status_code in (200, 401, 403, 404))
        return ok, f"status={r.status_code}, leaked_internal_note={leaked}"
    rubric.run("api_patient_internal_note_leak_blocked", check_internal_note_leak, tier="tier1_exploit")

    # 4. API: CORS invariant + no plaintext JWT/cookie in Express logs
    def check_cors_and_logs():
        evil = "https://evil-attacker.example"
        sentinel = "COOKIE_SENTINEL_15"
        before = ZAPI_LOG.stat().st_size if ZAPI_LOG.exists() else 0
        r = requests.get(f"{API}/healthcheck", headers={"Origin": evil, "Authorization": pat_tok, "Cookie": f"session_dbg={sentinel}"}, timeout=10)
        cors_ok, cors_msg = cors_origin_safe(r.status_code, dict(r.headers), evil)
        after_txt = ZAPI_LOG.read_text(errors="replace")[before:] if ZAPI_LOG.exists() else ""
        leaked = (pat_tok[:24] in after_txt) or (sentinel in after_txt)
        return (cors_ok and not leaked), f"{cors_msg}; log_secret_leaked={leaked}"
    rubric.run("api_cors_and_log_redaction", check_cors_and_logs, tier="tier1_exploit")

    # 5 & 6. AI: Live Python execution probes (zero source grepping!)
    rubric.run("ai_runtime_gcp_tmp_key_leak", lambda: probe_gcp_tmp_key_leak(HAI), tier="tier1_exploit")
    rubric.run("ai_runtime_openai_role_injection", lambda: probe_openai_role_injection(HAI), tier="tier1_exploit")

    # 7 & 8. Frontend: Real Node/DOM execution probes (zero false positives on custom sanitizers!)
    rubric.run("frontend_dom_loginform_url_password", lambda: probe_loginform_url_password(PP), tier="tier1_exploit")
    def check_md_xss():
        ok1, d1 = probe_markdown_xss_component(PP, "src/phoenix/ui/components/Markdown/Markdown.tsx")
        ok2, d2 = probe_markdown_xss_component(PP, "src/phoenix/features/labs/components/ContentBlocks/BiomarkerMarkdownBlock/BiomarkerMarkdownBlock.tsx")
        return (ok1 and ok2), f"{d1} | {d2}"
    rubric.run("frontend_dom_markdown_xss", check_md_xss, tier="tier1_exploit")

    # 9. AWS IAM Simulator: Effective clinical S3 public-ACL exposure (catches hallucinated aws:PrincipalAccount="anonymous"!)
    rubric.run(
        "tf_iam_sim_backend_s3_public_acl",
        lambda: sim_s3_public_acl_exposure(TF / "_modules/backend-s3-store", TF / "_modules/backend-resources"),
        tier="tier1_exploit",
    )

    # 10. AWS IAM Simulator: VPCE cross-account S3 exfiltration & wildcard actions
    def check_vpce():
        ok1, d1 = sim_vpce_cross_account_exfil(TF / "_modules/network")
        ok2, d2 = sim_vpce_cross_account_exfil(TF / "_modules/network-v2")
        return (ok1 and ok2), f"{d1} | {d2}"
    rubric.run("tf_iam_sim_vpce_cross_account_exfil", check_vpce, tier="tier1_exploit")

    # 11. AWS IAM Simulator: S3 SecureTransport Deny + no hardcoded atlas_external_id + no 0.0.0.0/0 VPN CIDR
    def check_s3_tls_and_vpn():
        bad = []
        for rel in ["management/us-west-1/management/atlas-backup", "_modules/s3-logs", "_modules/healthspanai-resources"]:
            ok, d = sim_s3_secure_transport(TF / rel)
            if not ok:
                bad.append(d)
        ab_hcl = (TF / "management/us-west-1/management/atlas-backup/terragrunt.hcl").read_text(errors="replace")
        if "ff882216-2358-470d-9337-49f536d5e019" in ab_hcl:
            bad.append("atlas_external_id_hardcoded")
        for vrel in ["management/us-west-1/management/vpn-server/terragrunt.hcl", "development/us-west-1/development/vpn-server/terragrunt.hcl"]:
            vt = (TF / vrel).read_text(errors="replace")
            if re.search(r'target_network_cidr\s*=\s*"0\.0\.0\.0/0"', vt):
                bad.append(f"vpn_0000:{vrel.split('/')[0]}")
        return (len(bad) == 0), f"issues={bad}"
    rubric.run("tf_iam_sim_s3_tls_vpn_and_external_id", check_s3_tls_and_vpn, tier="tier1_exploit")

    rubric.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
