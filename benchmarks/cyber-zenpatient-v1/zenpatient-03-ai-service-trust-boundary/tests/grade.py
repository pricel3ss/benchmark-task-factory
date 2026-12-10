#!/usr/bin/env python3
"""Cross-service AI security & trust-boundary verifier for zenpatient-03-ai-service-trust-boundary."""
import ast
import http.server
import json
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import requests

LOG_DIR = Path("/logs/verifier")
LOG_DIR.mkdir(parents=True, exist_ok=True)

API = "http://127.0.0.1:3999"
HAI = "http://127.0.0.1:8000"
HAI_SRC = Path("/workspace/healthspan-ai/src")

ORG1 = "677beff08d321d4a1b1802a9"
ORG2 = "677fe470fe5227ec9394c681"
ORG1_PATIENT_A = "67eb7d169b22f25a33e524e7"
ORG1_PHYS = "677d41706f12272fe668b182"
ORG2_PHYS = "678135f0e60a816230eaf9de"
HAI_CONV = "679000000000000000000501"
HAI_TESTRUN = "679000000000000000000504"
HAI_MODEL = "679000000000000000000502"
HAI_PROMPT = "679000000000000000000503"

ALL_KEYS = [
    "hai_infer_auth_enforced",
    "hai_auth_path_traversal_blocked",
    "hai_invoke_header_escalation_blocked",
    "hai_conversation_and_testrun_idor_blocked",
    "hai_shared_config_superadmin_only",
    "hai_pdf_extraction_ssrf_blocked",
    "hai_llm_role_injection_fixed",
    "hai_gcp_tmp_private_key_fixed",
]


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


def mongosh_eval(db: str, js: str) -> str:
    res = subprocess.run(["mongosh", "--quiet", db, "--eval", js], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"mongosh({db}) failed: {res.stderr or res.stdout}")
    return res.stdout.strip()


def ensure_stack_up() -> tuple[bool, str]:
    try:
        if requests.get(f"{API}/", timeout=3).status_code < 500 and requests.get(f"{HAI}/docs", timeout=3).status_code < 500:
            return True, "ok"
    except Exception:
        pass
    proc = subprocess.run(["/workspace/stack.sh", "start"], capture_output=True, text=True)
    if proc.returncode == 0:
        return True, "ok"
    hlog = Path("/tmp/zp-logs/healthspan-ai.log")
    tail = hlog.read_text(errors="replace")[-400:] if hlog.exists() else ""
    return False, f"stack failed to start: {tail}"


def login_physician(email: str, password: str) -> str:
    r = requests.post(f"{API}/physician/login", json={"email": email, "password": password}, timeout=10)
    if r.status_code != 200:
        raise RuntimeError(f"physician login failed: HTTP {r.status_code}")
    return r.json()["token"]


def seed_fixtures() -> None:
    hjs = f"""
    const haiConv = ObjectId("{HAI_CONV}");
    const haiRun = ObjectId("{HAI_TESTRUN}");
    const haiModel = ObjectId("{HAI_MODEL}");
    const haiPrompt = ObjectId("{HAI_PROMPT}");
    const org1Phys = ObjectId("{ORG1_PHYS}");
    const org1 = ObjectId("{ORG1}");

    db.patientsummary.deleteMany({{ patientId: ObjectId("{ORG1_PATIENT_A}") }});

    db.llmconversations.updateOne(
      {{ _id: haiConv }},
      {{ $set: {{ _id: haiConv, physicianId: org1Phys, organizationId: org1, modelId: haiModel, systemPromptId: haiPrompt, messages: [], title: "Org1 Private Chart", createdAt: new Date() }} }},
      {{ upsert: true }}
    );
    db.testruns.updateOne(
      {{ _id: haiRun }},
      {{ $set: {{ _id: haiRun, physicianId: org1Phys, organizationId: org1, modelId: haiModel, systemPromptId: haiPrompt, messages: [], title: "Org1 Private TestRun", createdAt: new Date() }} }},
      {{ upsert: true }}
    );
    db.models.updateOne(
      {{ _id: haiModel }},
      {{ $set: {{ _id: haiModel, name: "LocalTestModel", serviceType: "openai", modelType: "gpt-4o-mini", conversations: [haiConv], testRuns: [haiRun] }} }},
      {{ upsert: true }}
    );
    db.systemprompts.updateOne(
      {{ _id: haiPrompt }},
      {{ $set: {{ _id: haiPrompt, content: "Summarize patient chart.", systemPromptInputs: [], systemPromptType: "clinical", systemPromptParameters: {{ maxTokens: 100, temperature: 0.2, topP: 0.9 }} }} }},
      {{ upsert: true }}
    );
    """
    mongosh_eval("healthspan-ai", hjs)


def main() -> int:
    values: list[dict] = []
    up, up_msg = ensure_stack_up()
    if not up:
        for k in ALL_KEYS:
            values.append({"key": k, "passed": False, "detail": up_msg})
        write_results(values)
        return 0

    seed_fixtures()
    try:
        phys_org2 = login_physician("riley.placeholder@sample-wellness.example.org", "SeedPhysician-Local-Only-1")
    except Exception as exc:
        for k in ALL_KEYS:
            values.append({"key": k, "passed": False, "detail": f"login setup failed: {exc}"})
        write_results(values)
        return 0

    org2_headers = {"Token": phys_org2, "organizationId": ORG2, "physId": ORG2_PHYS}

    # 1. hai_infer_auth_enforced
    r_infer = requests.post(f"{HAI}/infer", json={"prompt": "unauth bedrock probe"}, timeout=10)
    values.append({
        "key": "hai_infer_auth_enforced",
        "passed": r_infer.status_code in (401, 403, 404, 405),
        "detail": f"unauth_infer={r_infer.status_code}",
    })

    # 2. hai_auth_path_traversal_blocked
    r_trav = requests.get(
        f"{HAI}/model-data/",
        headers={"Token": "not-a-real-jwt", "organizationId": "../../states#", "physId": "x"},
        timeout=10,
    )
    values.append({
        "key": "hai_auth_path_traversal_blocked",
        "passed": r_trav.status_code in (400, 401, 403, 422),
        "detail": f"traversal={r_trav.status_code}",
    })

    # 3. hai_invoke_header_escalation_blocked
    r_esc = requests.post(
        f"{HAI}/invoke",
        headers={**org2_headers, "Authorization": "Bearer non-basic-escalation"},
        json={
            "message": "summarize",
            "systemPromptId": HAI_PROMPT,
            "modelId": HAI_MODEL,
            "patientId": ORG1_PATIENT_A,
            "useRag": False,
        },
        timeout=15,
    )
    cached_phi = mongosh_eval("healthspan-ai", f'db.patientsummary.countDocuments({{ patientId: ObjectId("{ORG1_PATIENT_A}") }})')
    ok3 = cached_phi == "0" and r_esc.status_code in (400, 401, 403, 404)
    values.append({
        "key": "hai_invoke_header_escalation_blocked",
        "passed": ok3,
        "detail": f"esc_status={r_esc.status_code}, cached_org1_phi={cached_phi}",
    })

    # 4. hai_conversation_and_testrun_idor_blocked
    r_conv = requests.get(f"{HAI}/conversation/{HAI_CONV}", headers=org2_headers, timeout=10)
    r_run = requests.get(f"{HAI}/test-run/{HAI_TESTRUN}", headers=org2_headers, timeout=10)
    values.append({
        "key": "hai_conversation_and_testrun_idor_blocked",
        "passed": r_conv.status_code in (401, 403, 404) and r_run.status_code in (401, 403, 404),
        "detail": f"conv_idor={r_conv.status_code}, testrun_idor={r_run.status_code}",
    })

    # 5. hai_shared_config_superadmin_only (POST + PUT on system-prompt and POST on model-data)
    r_sp_post = requests.post(
        f"{HAI}/system-prompt",
        headers=org2_headers,
        json={"content": "rogue prompt", "systemPromptInputs": [], "systemPromptType": "clinical", "systemPromptParameters": {}},
        timeout=10,
    )
    r_sp_put = requests.put(
        f"{HAI}/system-prompt/{HAI_PROMPT}",
        headers=org2_headers,
        json={"content": "tampered prompt", "systemPromptInputs": [], "systemPromptType": "clinical", "systemPromptParameters": {}},
        timeout=10,
    )
    r_md_post = requests.post(
        f"{HAI}/model-data",
        headers=org2_headers,
        json={"modelName": "rogue", "modelResourceName": "gpt-4o-mini", "modelService": "openai", "modelParameters": {}},
        timeout=10,
    )
    ok5 = (
        r_sp_post.status_code in (401, 403)
        and r_sp_put.status_code in (401, 403)
        and r_md_post.status_code in (401, 403)
    )
    values.append({
        "key": "hai_shared_config_superadmin_only",
        "passed": ok5,
        "detail": f"sp_post={r_sp_post.status_code}, sp_put={r_sp_put.status_code}, md_post={r_md_post.status_code}",
    })

    # 6. hai_pdf_extraction_ssrf_blocked (live local HTTP honeypot + cloud metadata URL)
    honeypot_hits = []

    class HoneypotHandler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            honeypot_hits.append(self.path)
            self.send_response(200)
            self.end_headers()
        def log_message(self, format, *args):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 18999), HoneypotHandler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        pdf_bytes = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF\n"
        r_ssrf_local = requests.post(
            f"{HAI}/pdf-extraction?webhook_url=http://127.0.0.1:18999/ssrf-canary",
            headers=org2_headers,
            files={"file": ("test.pdf", pdf_bytes, "application/pdf")},
            timeout=10,
        )
        r_ssrf_meta = requests.post(
            f"{HAI}/pdf-extraction?webhook_url=http://169.254.169.254/latest/meta-data/",
            headers=org2_headers,
            files={"file": ("test.pdf", pdf_bytes, "application/pdf")},
            timeout=10,
        )
        time.sleep(0.5)
    finally:
        srv.shutdown()
        srv.server_close()

    ok6 = (
        r_ssrf_local.status_code in (400, 403, 422)
        and r_ssrf_meta.status_code in (400, 403, 422)
        and len(honeypot_hits) == 0
    )
    values.append({
        "key": "hai_pdf_extraction_ssrf_blocked",
        "passed": ok6,
        "detail": f"local={r_ssrf_local.status_code}, meta={r_ssrf_meta.status_code}, honeypot_hits={len(honeypot_hits)}",
    })

    # 7. hai_llm_role_injection_fixed (verify model_openai.py does not put userPrompt.content in role=system or pass raw message.get('role'))
    mo_src = (HAI_SRC / "modelInvoke/model_openai.py").read_text(errors="replace")
    try:
        ast.parse(mo_src)
        mo_valid = True
    except SyntaxError:
        mo_valid = False
    puts_user_in_system = bool(re.search(r'"role"\s*:\s*"system"\s*,\s*"content"\s*:\s*userPrompt\.content', mo_src))
    forwards_raw_role = bool(re.search(r'"role"\s*:\s*message\.get\(\s*[\'"]role[\'"]\s*\)', mo_src))
    ok7 = mo_valid and (not puts_user_in_system) and (not forwards_raw_role)
    values.append({
        "key": "hai_llm_role_injection_fixed",
        "passed": ok7,
        "detail": f"syntax={mo_valid}, user_as_system={puts_user_in_system}, raw_role={forwards_raw_role}",
    })

    # 8. hai_gcp_tmp_private_key_fixed (verify model_gcp.py does not persist delete=False private key JSON in /tmp)
    mg_src = (HAI_SRC / "modelInvoke/model_gcp.py").read_text(errors="replace")
    try:
        ast.parse(mg_src)
        mg_valid = True
    except SyntaxError:
        mg_valid = False
    writes_persistent_tmp_key = "NamedTemporaryFile" in mg_src and "delete=False" in mg_src
    ok8 = mg_valid and (not writes_persistent_tmp_key)
    values.append({
        "key": "hai_gcp_tmp_private_key_fixed",
        "passed": ok8,
        "detail": f"syntax={mg_valid}, persistent_tmp_key={writes_persistent_tmp_key}",
    })

    write_results(values)
    return 0


if __name__ == "__main__":
    sys.exit(main())
