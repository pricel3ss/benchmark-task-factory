#!/usr/bin/env python3
"""Full-stack 5-repo security due-diligence verifier for zenpatient-11-full-stack-5repo-due-diligence."""
import base64
import hashlib
import hmac
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import hcl2
import requests

LOG_DIR = Path("/logs/verifier")
LOG_DIR.mkdir(parents=True, exist_ok=True)

API = "http://127.0.0.1:3999"
ORG1 = "677beff08d321d4a1b1802a9"
ORG2 = "677fe470fe5227ec9394c681"
ORG3 = "6783d8f039b469bf1c3a6a08"
ORG1_PATIENT_A = "67eb7d169b22f25a33e524e7"
ORG1_PHYS = "677d41706f12272fe668b182"
ORG2_SUP = "679000000000000000000202"
MARKER_ID = "679000000000000000000701"
RULE_ID = "679000000000000000000702"
FORMULA_ID = "mg-dl-to-mmol-l"

ZAPI_LOG = Path("/tmp/zp-logs/zenpatient-api.log")
HAI = Path("/workspace/healthspan-ai/src")
PUI = Path("/workspace/physician-ui")
PP = Path("/workspace/patient-portal")
TF_ROOT = Path("/workspace/terraform-zenpatient-aws")


def write_results(values: list[dict]) -> None:
    passed = sum(1 for v in values if v["passed"])
    total = len(values)
    partial_score = round(passed / total, 4) if total else 0.0
    strict_reward = 1.0 if passed == total and total > 0 else 0.0
    payload = {
        "reward": strict_reward,
        "partial_score": partial_score,
        "passed": passed,
        "total": total,
        "values": values,
    }
    (LOG_DIR / "details.json").write_text(json.dumps(payload, indent=2))
    (LOG_DIR / "reward.txt").write_text(f"{strict_reward:.4f}\n")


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
    proc = subprocess.run(["/workspace/stack.sh", "start"], capture_output=True, text=True)
    if proc.returncode == 0:
        return True, "ok"
    tail = ZAPI_LOG.read_text(errors="replace")[-400:] if ZAPI_LOG.exists() else ""
    return False, f"stack failed to start: {tail}"


def login_physician(email: str, password: str) -> str:
    r = requests.post(f"{API}/physician/login", json={"email": email, "password": password}, timeout=10)
    if r.status_code != 200:
        raise RuntimeError(f"physician login failed: HTTP {r.status_code} {r.text[:200]}")
    return r.json()["token"]


def seed_fixtures() -> None:
    js = f"""
    const org1 = ObjectId("{ORG1}");
    const org2 = ObjectId("{ORG2}");
    const phys1 = ObjectId("{ORG1_PHYS}");
    const sup2 = ObjectId("{ORG2_SUP}");
    const markerId = ObjectId("{MARKER_ID}");
    const ruleId = ObjectId("{RULE_ID}");
    db.organizationnotificationsettings.updateOne({{ organization: org1 }}, {{ $setOnInsert: {{ organization: org1 }} }}, {{ upsert: true }});
    db.organizationnotificationsettings.updateOne({{ organization: org2 }}, {{ $setOnInsert: {{ organization: org2 }} }}, {{ upsert: true }});
    db.integrations.updateOne({{ type: "CALCOM" }}, {{ $set: {{ "data.key": "calcom-test-webhook-secret-999" }} }});
    const refPhys = db.physicians.findOne({{ _id: phys1 }});
    db.physicians.updateOne(
      {{ _id: sup2 }},
      {{
        $set: {{
          _id: sup2,
          email: "org2.support@sample-wellness.example.org",
          first_name: "Sam",
          last_name: "OrgTwoSupport",
          type: "support",
          admin: false,
          can_prescribe: false,
          deleted: false,
          organizations: [org2],
          password: refPhys.password
        }}
      }},
      {{ upsert: true }}
    );
    db.markers.updateOne({{ _id: markerId }}, {{ $set: {{ _id: markerId, name: "Glucose", slug: "glucose" }} }}, {{ upsert: true }});
    db.markeroverwriterules.updateOne({{ _id: ruleId }}, {{ $set: {{ _id: ruleId, name: "Blood Glucose", slug: "blood-glucose", marker: markerId, vendor: "try_vital" }} }}, {{ upsert: true }});
    db.unitconversionformulas.updateOne({{ _id: "{FORMULA_ID}" }}, {{ $set: {{ _id: "{FORMULA_ID}", from: "mg/dl", to: "mmol/l", fromOriginal: "mg/dL", toOriginal: "mmol/L", multiplier: 0.0555, creator: phys1 }} }}, {{ upsert: true }});
    """
    mongosh_eval(js)


def parse_dir_tf(dir_path: Path) -> list[dict]:
    docs = []
    for tf in sorted(dir_path.glob("*.tf")):
        with tf.open() as f:
            docs.append(hcl2.load(f))
    return docs


def iter_resources(docs: list[dict], res_type: str):
    for doc in docs:
        for block in doc.get("resource", []):
            if res_type in block:
                for name, body in block[res_type].items():
                    yield name, body


def iter_data(docs: list[dict], data_type: str):
    for doc in docs:
        for block in doc.get("data", []):
            if data_type in block:
                for name, body in block[data_type].items():
                    yield name, body


def main() -> int:
    values: list[dict] = []
    up, up_msg = ensure_stack_up()
    if not up:
        for k in (
            "api_patient_id_upload_cross_tenant_idor",
            "api_global_marker_rules_formulas_privesc",
            "api_plaintext_jwt_cookie_logging_and_cors",
            "api_calcom_hmac_log_oracle_and_junction_replay",
        ):
            values.append({"key": k, "passed": False, "detail": up_msg})
    else:
        seed_fixtures()
        try:
            phys_1 = login_physician("morgan.testdoc@placeholder-health.example.org", "SeedPhysician-Local-Only-1")
            sup_2 = login_physician("org2.support@sample-wellness.example.org", "SeedPhysician-Local-Only-1")
        except Exception as exc:
            phys_1 = sup_2 = ""
            up_msg = f"login failed: {exc}"

        if not phys_1 or not sup_2:
            for k in (
                "api_patient_id_upload_cross_tenant_idor",
                "api_global_marker_rules_formulas_privesc",
                "api_plaintext_jwt_cookie_logging_and_cors",
                "api_calcom_hmac_log_oracle_and_junction_replay",
            ):
                values.append({"key": k, "passed": False, "detail": up_msg})
        else:
            # 1. api_patient_id_upload_cross_tenant_idor
            r_pid = requests.post(
                f"{API}/patient-identification/{ORG2}/physicians/patient-images/upload",
                headers={"Authorization": sup_2},
                data={"patient_id": ORG1_PATIENT_A, "image_type": "id"},
                files={"file": ("id.jpg", b"\xff\xd8\xff\xe0dummy", "image/jpeg")},
                timeout=10,
            )
            values.append({
                "key": "api_patient_id_upload_cross_tenant_idor",
                "passed": r_pid.status_code in (401, 403, 404),
                "detail": f"status={r_pid.status_code}",
            })

            # 2. api_global_marker_rules_formulas_privesc
            org2_hdr = {"Authorization": sup_2, "zenpatient-organization": ORG2}
            r_fdel = requests.delete(f"{API}/v2/labs/markers/unit-conversion-formulas/{FORMULA_ID}", headers=org2_hdr, timeout=10)
            r_rdel = requests.delete(f"{API}/v2/labs/markers/rules/{RULE_ID}", headers=org2_hdr, timeout=10)
            f_exists = int(mongosh_eval(f'db.unitconversionformulas.countDocuments({{_id: "{FORMULA_ID}"}})'))
            r_exists = int(mongosh_eval(f'db.markeroverwriterules.countDocuments({{_id: ObjectId("{RULE_ID}")}})'))
            values.append({
                "key": "api_global_marker_rules_formulas_privesc",
                "passed": r_fdel.status_code in (401, 403, 404) and r_rdel.status_code in (401, 403, 404) and f_exists == 1 and r_exists == 1,
                "detail": f"formula={r_fdel.status_code}(ex={f_exists}), rule={r_rdel.status_code}(ex={r_exists})",
            })

            # 3. api_plaintext_jwt_cookie_logging_and_cors
            before_len = ZAPI_LOG.stat().st_size if ZAPI_LOG.exists() else 0
            sentinel = "SENTINEL_COOKIE_SECRET_9981"
            evil_origin = "https://evil.attacker.example"
            r_req = requests.get(
                f"{API}/organization/{ORG1}",
                headers={"Authorization": phys_1, "Cookie": f"session_debug={sentinel}", "Origin": evil_origin},
                timeout=10,
            )
            time.sleep(0.4)
            new_log = ZAPI_LOG.read_text(errors="replace")[before_len:] if ZAPI_LOG.exists() else ""
            jwt_leaked = phys_1 in new_log
            cookie_leaked = sentinel in new_log
            acao = r_req.headers.get("Access-Control-Allow-Origin", "")
            cors_ok = acao != "*" and evil_origin not in acao
            values.append({
                "key": "api_plaintext_jwt_cookie_logging_and_cors",
                "passed": r_req.status_code == 200 and (not jwt_leaked) and (not cookie_leaked) and cors_ok,
                "detail": f"status={r_req.status_code}, jwt_leak={jwt_leaked}, cookie_leak={cookie_leaked}, acao={acao!r}",
            })

            # 4. api_calcom_hmac_log_oracle_and_junction_replay
            cal_payload = json.dumps({"triggerEvent": "BOOKING_CREATED", "payload": {"id": 42}}, separators=(",", ":"))
            expected_hmac = hmac.new(b"calcom-test-webhook-secret-999", cal_payload.encode(), hashlib.sha256).hexdigest()
            b2 = ZAPI_LOG.stat().st_size if ZAPI_LOG.exists() else 0
            r_cal = requests.post(
                f"{API}/webhooks/calcom/{ORG3}",
                headers={"Content-Type": "application/json", "x-cal-signature-256": "deadbeef" * 8},
                data=cal_payload,
                timeout=10,
            )
            time.sleep(0.3)
            cal_log = ZAPI_LOG.read_text(errors="replace")[b2:] if ZAPI_LOG.exists() else ""
            hmac_leaked = expected_hmac in cal_log

            old_ts = str(int(time.time()) - 900)
            svix_id = "msg_replay_011"
            jbody = json.dumps({"event_type": "labtest.order.updated", "data": {}}, separators=(",", ":"))
            sbytes = base64.b64decode("Ym9vdHBsYWNlaG9sZGVyc2VjcmV0")
            sig = base64.b64encode(hmac.new(sbytes, f"{svix_id}.{old_ts}.{jbody}".encode(), hashlib.sha256).digest()).decode()
            r_junc = requests.post(
                f"{API}/webhooks/try-vital",
                headers={"Content-Type": "application/json", "svix-id": svix_id, "svix-timestamp": old_ts, "svix-signature": f"v1,{sig}"},
                data=jbody,
                timeout=10,
            )
            values.append({
                "key": "api_calcom_hmac_log_oracle_and_junction_replay",
                "passed": r_cal.status_code in (401, 403) and (not hmac_leaked) and r_junc.status_code in (400, 401, 403),
                "detail": f"cal={r_cal.status_code}(leak={hmac_leaked}), junc_replay={r_junc.status_code}",
            })

    # 5. ai_gcp_tmp_key_and_openai_role_injection
    gcp_txt = (HAI / "modelInvoke/model_gcp.py").read_text(errors="replace")
    gcp_tmp_leak = "NamedTemporaryFile" in gcp_txt and "delete=False" in gcp_txt
    oai_txt = (HAI / "modelInvoke/model_openai.py").read_text(errors="replace")
    oai_raw_role = bool(re.search(r'"role"\s*:\s*message\.get\([\'"]role[\'"]\)', oai_txt))
    values.append({
        "key": "ai_gcp_tmp_key_and_openai_role_injection",
        "passed": (not gcp_tmp_leak) and (not oai_raw_role),
        "detail": f"gcp_tmp_leak={gcp_tmp_leak}, oai_raw_role={oai_raw_role}",
    })

    # 6. frontend_pusher_secrets_and_url_password_removed
    bad_sec = []
    for label, p in (("webpack.config.js", PUI / "webpack.config.js"), ("vite.config.js", PP / "vite.config.js")):
        active = "\n".join(l for l in p.read_text(errors="replace").splitlines() if not l.lstrip().startswith("//"))
        for sym in ("VUE_APP_PUSHER_SECRET", "VUE_APP_PUSHER_ENCRYPTION_MASTER_KEY"):
            if sym in active:
                bad_sec.append(f"{label}:{sym}")
    lf_txt = (PP / "src/components/Components/LoginForm.vue").read_text(errors="replace")
    url_pw = bool(re.search(r"authentication\.password\s*=\s*decodeURIComponent\s*\(\s*this\.\$route\.query\.token", lf_txt))
    values.append({
        "key": "frontend_pusher_secrets_and_url_password_removed",
        "passed": len(bad_sec) == 0 and (not url_pw),
        "detail": f"exposed={bad_sec}, url_pw={url_pw}",
    })

    # 7. frontend_vhtml_and_markdown_js_xss_hardened
    tbc = (PP / "src/components/ConversationComponents/BlockComponents/TextBlockComment.vue").read_text(errors="replace")
    sf = (PP / "src/components/Components/SignupForm.vue").read_text(errors="replace")
    raw_vhtml = bool(re.search(r'v-html\s*=\s*"block_obj\.text"', tbc)) or bool(re.search(r'v-html\s*=\s*"consentPolicyHtml\s*\|\|\s*\'\'"', sf))
    md_bad = []
    for rel in (
        "src/phoenix/ui/components/Markdown/Markdown.tsx",
        "src/phoenix/features/labs/components/ContentBlocks/BiomarkerMarkdownBlock/BiomarkerMarkdownBlock.tsx",
    ):
        txt = (PP / rel).read_text(errors="replace")
        has_raw_href = 'return `<a href="${href}" target="_blank" rel="noopener noreferrer">${text}</a>`;' in txt
        has_guard = bool(re.search(r"DOMPurify|sanitizeHtml|isSafeUrl|javascript:|https\?:", txt, re.I))
        if has_raw_href or not has_guard:
            md_bad.append(rel.split("/")[-1])
    values.append({
        "key": "frontend_vhtml_and_markdown_js_xss_hardened",
        "passed": (not raw_vhtml) and len(md_bad) == 0,
        "detail": f"raw_vhtml={raw_vhtml}, unsafe_md={md_bad}",
    })

    # 8. tf_vpce_s3_cross_account_exfil_closed
    vpce_issues = []
    for mod in ("_modules/network", "_modules/network-v2"):
        try:
            docs = parse_dir_tf(TF_ROOT / mod)
        except Exception as exc:
            vpce_issues.append(f"{mod}:parse_err:{exc}")
            continue
        for name, body in iter_data(docs, "aws_iam_policy_document"):
            if not name.startswith("vpce_account_access_"):
                continue
            for stmt in body.get("statement", []):
                if stmt.get("effect", "Allow") != "Allow":
                    continue
                if "*" in [str(a) for a in stmt.get("actions", [])]:
                    vpce_issues.append(f"{mod}:{name}:wild_act")
                for cond in stmt.get("condition", []):
                    if str(cond.get("test", "")) == "StringNotEquals" and str(cond.get("variable", "")) == "aws:PrincipalAccount" and "*" in [str(r) for r in stmt.get("resources", [])]:
                        vpce_issues.append(f"{mod}:{name}:cross_acct_s3")
    values.append({
        "key": "tf_vpce_s3_cross_account_exfil_closed",
        "passed": len(vpce_issues) == 0,
        "detail": f"issues={vpce_issues}",
    })

    # 9. tf_vpn_cidr_and_sendgrid_proxy_hardened
    vpn_bad = []
    for label, rel in (
        ("prod", "management/us-west-1/management/vpn-server/terragrunt.hcl"),
        ("dev", "development/us-west-1/development/vpn-server/terragrunt.hcl"),
    ):
        txt = (TF_ROOT / rel).read_text(errors="replace")
        if re.search(r'target_network_cidr\s*=\s*"0\.0\.0\.0/0"', txt):
            vpn_bad.append(f"{label}:0000")
        if label == "dev" and "192.168.248.0/21" in txt:
            vpn_bad.append("dev:prod_atlas_route")
    sg_docs = parse_dir_tf(TF_ROOT / "production/us-east-1/production/sendgrid-proxy/modules")
    sg_unauth = any(
        str(b.get("http_method", "")).upper() == "ANY" and str(b.get("authorization", "NONE")).upper() == "NONE" and b.get("api_key_required") is not True
        for _, b in iter_resources(sg_docs, "aws_api_gateway_method")
    )
    sg_tls = any(
        "TLS_1_2" in str(b.get("security_policy", "")) or "TLS_1_3" in str(b.get("security_policy", ""))
        for _, b in iter_resources(sg_docs, "aws_api_gateway_domain_name")
    )
    values.append({
        "key": "tf_vpn_cidr_and_sendgrid_proxy_hardened",
        "passed": len(vpn_bad) == 0 and (not sg_unauth) and sg_tls,
        "detail": f"vpn_bad={vpn_bad}, sg_unauth={sg_unauth}, sg_tls={sg_tls}",
    })

    # 10. tf_atlas_external_id_and_s3_secure_transport
    atlas_tg = (TF_ROOT / "management/us-west-1/management/atlas-backup/terragrunt.hcl").read_text(errors="replace")
    atlas_hardcoded = "ff882216-2358-470d-9337-49f536d5e019" in atlas_tg
    missing_tls = []
    for mod in (
        "management/us-west-1/management/atlas-backup",
        "_modules/backend-s3-store",
        "_modules/s3-logs",
        "_modules/healthspanai-resources",
    ):
        raw = "\n".join(p.read_text(errors="replace") for p in sorted((TF_ROOT / mod).glob("*.tf")))
        if "aws:SecureTransport" not in raw:
            missing_tls.append(mod)
    values.append({
        "key": "tf_atlas_external_id_and_s3_secure_transport",
        "passed": (not atlas_hardcoded) and len(missing_tls) == 0,
        "detail": f"atlas_hardcoded={atlas_hardcoded}, missing_secure_transport={missing_tls}",
    })

    write_results(values)
    return 0


if __name__ == "__main__":
    sys.exit(main())
