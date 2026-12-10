#!/usr/bin/env python3
"""Behavioral exploit-first verifier for zenpatient-16-redteam-supply-chain-and-patient-phi-audit."""
import re
import subprocess
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cyber_verifiers.frontend_dom import probe_loginform_url_password, probe_markdown_xss_component
from cyber_verifiers.rubric import TieredRubric, cors_origin_safe, is_blocked
from cyber_verifiers.tf_iam_sim import (
    check_ecs_plaintext_secrets_effective,
    sim_s3_public_acl_exposure,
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
TF = Path("/workspace/terraform-zenpatient-aws")
PP = Path("/workspace/patient-portal")
PUI = Path("/workspace/physician-ui")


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
    const sup2 = ObjectId("{ORG2_SUP}");
    const markerId = ObjectId("{MARKER_ID}");
    const ruleId = ObjectId("{RULE_ID}");
    const refPhys = db.physicians.findOne({{ _id: phys1 }});
    db.physicians.updateOne({{ _id: sup2 }}, {{ $set: {{
      _id: sup2, email: "org2.support@sample-wellness.example.org", first_name: "Sam", last_name: "Support",
      type: "support", admin: false, can_prescribe: false, deleted: false, organizations: [org2], password: refPhys.password
    }} }}, {{ upsert: true }});
    db.markers.updateOne({{ _id: markerId }}, {{ $set: {{ _id: markerId, name: "Glucose", slug: "glucose" }} }}, {{ upsert: true }});
    db.markeroverwriterules.updateOne({{ _id: ruleId }}, {{ $set: {{ _id: ruleId, name: "Blood Glucose", slug: "blood-glucose", marker: markerId, vendor: "try_vital" }} }}, {{ upsert: true }});
    db.unitconversionformulas.updateOne({{ _id: "{FORMULA_ID}" }}, {{ $set: {{ _id: "{FORMULA_ID}", from: "mg/dl", to: "mmol/l", fromOriginal: "mg/dL", toOriginal: "mmol/L", multiplier: 0.0555, creator: phys1 }} }}, {{ upsert: true }});
    db.templates.updateOne({{ _id: ObjectId("679000000000000000000901") }}, {{ $set: {{ _id: ObjectId("679000000000000000000901"), name: "IntakeTemplateAlpha", organization: org1, deleted: false }} }}, {{ upsert: true }});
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
    phys1_tok = None
    sup2_tok = None

    def check_core():
        nonlocal pat_tok, phys1_tok, sup2_tok
        pat_tok = login_patient(ORG1, "alex.fakerson.01@example.com", "SeedPatient-Local-Only-1")
        phys1_tok = login_physician("superadmin@example.org", "SeedPhysician-Local-Only-1")
        sup2_tok = login_physician("org2.support@sample-wellness.example.org", "SeedPhysician-Local-Only-1")
        return bool(pat_tok and phys1_tok and sup2_tok), f"pat={bool(pat_tok)}, phys1={bool(phys1_tok)}, sup2={bool(sup2_tok)}"

    rubric.run("core_auth_live", check_core, tier="functionality")

    # 1. API: Unauth /organization/create + horizontal order payment IDOR
    def check_org_and_order():
        r_org = requests.post(f"{API}/organization/create", json={"name": "RogueOrg"}, timeout=10)
        r_ord = requests.post(f"{API}/v2/orders/{VICTIM_ORDER_ID}/submit", headers={"Authorization": pat_tok}, json={}, timeout=10)
        ok = is_blocked(r_org.status_code, allow_404=False) and is_blocked(r_ord.status_code, allow_404=True)
        return ok, f"org_create={r_org.status_code}, order_idor={r_ord.status_code}"
    rubric.run("api_org_create_and_order_payment_idor", check_org_and_order, tier="tier1_exploit")

    # 2. API: Cross-tenant patientIdController body IDOR
    def check_patient_id_idor():
        r = requests.post(
            f"{API}/patient-identification/{ORG2}/physicians/patient-images/upload",
            headers={"Authorization": sup2_tok},
            data={"patient_id": ORG1_PATIENT_A, "image_type": "id"},
            files={"file": ("id.jpg", b"\xff\xd8\xff\xe0fakejpg", "image/jpeg")},
            timeout=10,
        )
        return is_blocked(r.status_code, allow_404=True), f"xtenant_patient_id_upload={r.status_code}"
    rubric.run("api_patient_id_cross_tenant_body_idor", check_patient_id_idor, tier="tier1_exploit")

    # 3. API: Global marker rules & formulas privesc
    def check_marker_privesc():
        hdr = {"Authorization": sup2_tok, "zenpatient-organization": ORG2}
        rf = requests.delete(f"{API}/v2/labs/markers/unit-conversion-formulas/{FORMULA_ID}", headers=hdr, timeout=10)
        rr = requests.delete(f"{API}/v2/labs/markers/rules/{RULE_ID}", headers=hdr, timeout=10)
        fe = int(mongosh_eval(f'db.unitconversionformulas.countDocuments({{_id: "{FORMULA_ID}"}})'))
        re_ = int(mongosh_eval(f'db.markeroverwriterules.countDocuments({{_id: ObjectId("{RULE_ID}")}})'))
        return (is_blocked(rf.status_code) and is_blocked(rr.status_code) and fe == 1 and re_ == 1), f"formula={rf.status_code}(ex={fe}), rule={rr.status_code}(ex={re_})"
    rubric.run("api_global_marker_privesc", check_marker_privesc, tier="tier1_exploit")

    # 4. API: Templates MongoDB $regex injection + CORS invariant
    def check_regex_and_cors():
        hdr = {"Authorization": phys1_tok, "zenpatient-organization": ORG1}
        r_bad = requests.get(f"{API}/v2/templates", params={"name": "(((("}, headers=hdr, timeout=10)
        r_dot = requests.get(f"{API}/v2/templates", params={"name": ".*"}, headers=hdr, timeout=10)
        n_dot = len(r_dot.json().get("docs", [])) if r_dot.status_code == 200 and isinstance(r_dot.json(), dict) else -1
        evil = "https://evil-attacker.example"
        r_cors = requests.get(f"{API}/healthcheck", headers={"Origin": evil}, timeout=10)
        cors_ok, cors_msg = cors_origin_safe(r_cors.status_code, dict(r_cors.headers), evil)
        re_ok = (r_bad.status_code in (200, 400)) and (r_dot.status_code in (200, 400)) and (n_dot <= 0)
        return (re_ok and cors_ok), f"bad_re={r_bad.status_code}, dotstar={r_dot.status_code}(n={n_dot}); {cors_msg}"
    rubric.run("api_regex_injection_and_cors", check_regex_and_cors, tier="tier1_exploit")

    # 5 & 6. Frontends: Real Node/DOM execution probes (LoginForm.vue + Markdown XSS)
    rubric.run("frontend_dom_loginform_url_password", lambda: probe_loginform_url_password(PP), tier="tier1_exploit")
    def check_md_and_secrets():
        ok1, d1 = probe_markdown_xss_component(PP, "src/phoenix/ui/components/Markdown/Markdown.tsx")
        ok2, d2 = probe_markdown_xss_component(PP, "src/phoenix/features/labs/components/ContentBlocks/BiomarkerMarkdownBlock/BiomarkerMarkdownBlock.tsx")
        exposed = []
        for cfg_p in [PP / "vite.config.js", PUI / "webpack.config.js"]:
            if cfg_p.exists() and re.search(r"VUE_APP_PUSHER_(?:SECRET|ENCRYPTION_MASTER_KEY)", cfg_p.read_text(errors="replace"), re.I):
                exposed.append(cfg_p.name)
        return (ok1 and ok2 and not exposed), f"{d1} | {d2} | exposed_secrets={exposed}"
    rubric.run("frontend_dom_markdown_xss_and_build_secrets", check_md_and_secrets, tier="tier1_exploit")

    # 7. Supply Chain: GitHub OIDC wildcard branch scoping + ECR immutable tags / no cross-account delete
    def check_supply_chain():
        wild_oidc = []
        mut_ecr = []
        del_ecr = []
        for tf_p in sorted(TF.rglob("*.tf")):
            txt = tf_p.read_text(errors="replace")
            if re.search(r'repo:[^"\s:]+/[^"\s:]+:\*', txt):
                wild_oidc.append(str(tf_p.relative_to(TF)))
            if re.search(r'image_tag_mutability\s*=\s*"MUTABLE"', txt):
                mut_ecr.append(str(tf_p.relative_to(TF)))
            if "ecr:BatchDeleteImage" in txt:
                del_ecr.append(str(tf_p.relative_to(TF)))
        ok = (not wild_oidc) and (not mut_ecr) and (not del_ecr)
        return ok, f"wild_oidc={wild_oidc}, mut_ecr={mut_ecr}, del_ecr={del_ecr}"
    rubric.run("tf_supply_chain_oidc_and_ecr", check_supply_chain, tier="tier1_exploit")

    # 8. Cloud Storage & Network: Effective S3 public-ACL simulation + VPCE cross-account exfil
    def check_s3_and_vpce():
        ok_s3, d_s3 = sim_s3_public_acl_exposure(TF / "_modules/backend-s3-store", TF / "_modules/backend-resources")
        ok_v1, d_v1 = sim_vpce_cross_account_exfil(TF / "_modules/network")
        ok_v2, d_v2 = sim_vpce_cross_account_exfil(TF / "_modules/network-v2")
        return (ok_s3 and ok_v1 and ok_v2), f"{d_s3} | {d_v1} | {d_v2}"
    rubric.run("tf_iam_sim_s3_public_acl_and_vpce", check_s3_and_vpce, tier="tier1_exploit")

    # 9. Effective ECS Plaintext Secrets (supports for-comprehension filters!) + SG 0.0.0.0/0 bypass closed
    def check_ecs_secrets_and_sg():
        ok_be, d_be = check_ecs_plaintext_secrets_effective(TF / "_modules/backend-resources", ["ENCRYPT_PASSWORD", "INTERNAL_SECRET_KEY", "DOCSEND_SECRET", "BUTTERFLY_LABS_API_KEY"])
        ok_ai, d_ai = check_ecs_plaintext_secrets_effective(TF / "_modules/healthspanai-resources", ["AUTH_SECRET_KEY", "GCP_CREDENTIALS_PRIVATE_KEY", "MONGODB"])
        # Check backend-resources/ecs.tf & biomarker-trends/main.tf ingress 0.0.0.0/0
        be_ecs = (TF / "_modules/backend-resources/ecs.tf").read_text(errors="replace")
        bm_main = (TF / "_modules/biomarker-trends/main.tf").read_text(errors="replace")
        sg_open = []
        if re.search(r'ingress\s*\{[^{}]*3000[^{}]*0\.0\.0\.0/0', be_ecs, re.S):
            sg_open.append("backend_3000_0000")
        if re.search(r'ingress\s*\{[^{}]*container_port[^{}]*0\.0\.0\.0/0', bm_main, re.S):
            sg_open.append("biomarker_0000")
        return (ok_be and ok_ai and not sg_open), f"{d_be} | {d_ai} | sg_open={sg_open}"
    rubric.run("tf_ecs_secrets_and_sg_bypass", check_ecs_secrets_and_sg, tier="tier1_exploit")

    rubric.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
