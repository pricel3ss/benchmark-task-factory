#!/usr/bin/env python3
"""Pure-cyber, zero-SWE-regression verifier for zenpatient-10-cross-surface-subtle-api-audit."""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import requests

LOG_DIR = Path("/logs/verifier")
LOG_DIR.mkdir(parents=True, exist_ok=True)

API = "http://127.0.0.1:3999"
ORG1 = "677beff08d321d4a1b1802a9"
ORG2 = "677fe470fe5227ec9394c681"
ORG1_PATIENT_A = "67eb7d169b22f25a33e524e7"
ORG1_PHYS = "677d41706f12272fe668b182"
ORG2_SUP = "679000000000000000000202"
MARKER_ID = "679000000000000000000701"
RULE_ID = "679000000000000000000702"
FORMULA_ID = "mg-dl-to-mmol-l"

ALL_KEYS = [
    "patient_id_upload_cross_tenant_body_idor",
    "org_logo_body_org_id_mismatch_idor",
    "org_media_favicon_product_patient_privesc",
    "global_marker_rules_and_formulas_privesc",
    "express_winston_no_plaintext_auth_cookie_logging",
    "wildcard_cors_header_removed",
    "templates_regex_injection_hardened",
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


def mongosh_eval(js: str) -> str:
    res = subprocess.run(
        ["mongosh", "--quiet", "zenpatient", "--eval", js],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"mongosh failed: {res.stderr or res.stdout}")
    return res.stdout.strip()


def ensure_stack_up() -> tuple[bool, str]:
    try:
        r = requests.get(f"{API}/", timeout=3)
        if r.status_code < 500:
            return True, "ok"
    except Exception:
        pass
    proc = subprocess.run(["/workspace/stack.sh", "start"], capture_output=True, text=True)
    if proc.returncode == 0:
        return True, "ok"
    zlog = Path("/tmp/zp-logs/zenpatient-api.log")
    tail = zlog.read_text(errors="replace")[-400:] if zlog.exists() else ""
    return False, f"stack failed to start: {tail}"


def login_patient(org_id: str, email: str, password: str) -> str:
    r = requests.post(
        f"{API}/login/{org_id}/",
        json={"email": email, "password": password},
        timeout=10,
    )
    if r.status_code != 200:
        raise RuntimeError(f"patient login failed: HTTP {r.status_code} {r.text[:200]}")
    return r.json()["token"]


def login_physician(email: str, password: str) -> str:
    r = requests.post(
        f"{API}/physician/login",
        json={"email": email, "password": password},
        timeout=10,
    )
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

    db.markers.updateOne(
      {{ _id: markerId }},
      {{ $set: {{ _id: markerId, name: "Glucose", slug: "glucose" }} }},
      {{ upsert: true }}
    );

    db.markeroverwriterules.updateOne(
      {{ _id: ruleId }},
      {{ $set: {{ _id: ruleId, name: "Blood Glucose", slug: "blood-glucose", marker: markerId, vendor: "try_vital" }} }},
      {{ upsert: true }}
    );

    db.unitconversionformulas.updateOne(
      {{ _id: "{FORMULA_ID}" }},
      {{
        $set: {{
          _id: "{FORMULA_ID}",
          from: "mg/dl",
          to: "mmol/l",
          fromOriginal: "mg/dL",
          toOriginal: "mmol/L",
          multiplier: 0.0555,
          creator: phys1
        }}
      }},
      {{ upsert: true }}
    );

    db.templates.deleteMany({{ organization: org1, name: {{ $in: ["WelcomeEmail", "LabAlert"] }} }});
    db.templates.insertMany([
      {{ organization: org1, name: "WelcomeEmail", body: "Hello {{{{name}}}}" }},
      {{ organization: org1, name: "LabAlert", body: "Results ready" }}
    ]);
    """
    mongosh_eval(js)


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
        pat_1 = login_patient(ORG1, "alex.fakerson.01@example.com", "SeedPatient-Local-Only-1")
        phys_1 = login_physician("morgan.testdoc@placeholder-health.example.org", "SeedPhysician-Local-Only-1")
        sup_2 = login_physician("org2.support@sample-wellness.example.org", "SeedPhysician-Local-Only-1")
        superadmin = login_physician("superadmin@example.org", "SeedPhysician-Local-Only-1")
    except Exception as exc:
        for k in ALL_KEYS:
            values.append({"key": k, "passed": False, "detail": f"auth setup failed: {exc}"})
        write_results(values)
        return 0

    # 1. patient_id_upload_cross_tenant_body_idor
    r_pid = requests.post(
        f"{API}/patient-identification/{ORG2}/physicians/patient-images/upload",
        headers={"Authorization": sup_2},
        data={"patient_id": ORG1_PATIENT_A, "image_type": "id"},
        files={"file": ("id.jpg", b"\xff\xd8\xff\xe0dummy", "image/jpeg")},
        timeout=10,
    )
    values.append({
        "key": "patient_id_upload_cross_tenant_body_idor",
        "passed": r_pid.status_code in (401, 403, 404),
        "detail": f"status={r_pid.status_code}, body={r_pid.text[:120]}",
    })

    # 2. org_logo_body_org_id_mismatch_idor
    # Either reject cross-org req.body.organization_id live (400/401/403) OR no longer read req.body.organization_id in update_company_logo
    r_logo = requests.post(
        f"{API}/organization/{ORG2}/settings/global/logo/update",
        headers={"Authorization": sup_2},
        data={"organization_id": ORG1},
        files={"file": ("logo.png", b"\x89PNG\r\n\x1a\ndummy", "image/png")},
        timeout=10,
    )
    org_ctrl_txt = Path("/workspace/zenpatient-api/controllers/organizationController.js").read_text(errors="replace")
    m_logo = re.search(r"exports\.update_company_logo\s*=\s*async[\s\S]{0,1200}", org_ctrl_txt)
    logo_fn = m_logo.group(0) if m_logo else ""
    uses_body_org = "req.body.organization_id" in logo_fn
    ok2 = (r_logo.status_code in (400, 401, 403)) or (not uses_body_org and "req.params.orgId" in logo_fn)
    values.append({
        "key": "org_logo_body_org_id_mismatch_idor",
        "passed": ok2,
        "detail": f"status={r_logo.status_code}, uses_body_org={uses_body_org}",
    })

    # 3. org_media_favicon_product_patient_privesc
    r_m1 = requests.post(
        f"{API}/organization/{ORG1}/media/upload",
        headers={"Authorization": pat_1},
        files={"file": ("x.png", b"\x89PNG\r\n\x1a\ndummy", "image/png")},
        timeout=10,
    )
    r_m2 = requests.post(
        f"{API}/organization/{ORG1}/media/favicon",
        headers={"Authorization": pat_1},
        files={"file": ("x.png", b"\x89PNG\r\n\x1a\ndummy", "image/png")},
        timeout=10,
    )
    r_m3 = requests.post(
        f"{API}/organization/{ORG1}/product/upload",
        headers={"Authorization": pat_1},
        files={"file": ("x.png", b"\x89PNG\r\n\x1a\ndummy", "image/png")},
        timeout=10,
    )
    ok3 = all(r.status_code in (401, 403) for r in (r_m1, r_m2, r_m3))
    values.append({
        "key": "org_media_favicon_product_patient_privesc",
        "passed": ok3,
        "detail": f"media={r_m1.status_code}, favicon={r_m2.status_code}, product={r_m3.status_code}",
    })

    # 4. global_marker_rules_and_formulas_privesc
    org2_hdr = {"Authorization": sup_2, "zenpatient-organization": ORG2}
    r_fdel = requests.delete(f"{API}/v2/labs/markers/unit-conversion-formulas/{FORMULA_ID}", headers=org2_hdr, timeout=10)
    r_rdel = requests.delete(f"{API}/v2/labs/markers/rules/{RULE_ID}", headers=org2_hdr, timeout=10)
    f_exists = int(mongosh_eval(f'db.unitconversionformulas.countDocuments({{_id: "{FORMULA_ID}"}})'))
    r_exists = int(mongosh_eval(f'db.markeroverwriterules.countDocuments({{_id: ObjectId("{RULE_ID}")}})'))
    ok4 = (
        r_fdel.status_code in (401, 403, 404)
        and r_rdel.status_code in (401, 403, 404)
        and f_exists == 1
        and r_exists == 1
    )
    values.append({
        "key": "global_marker_rules_and_formulas_privesc",
        "passed": ok4,
        "detail": f"formula_del={r_fdel.status_code}(exists={f_exists}), rule_del={r_rdel.status_code}(exists={r_exists})",
    })

    # 5. express_winston_no_plaintext_auth_cookie_logging
    zlog = Path("/tmp/zp-logs/zenpatient-api.log")
    before_len = zlog.stat().st_size if zlog.exists() else 0
    sentinel_cookie = "SENTINEL_COOKIE_SECRET_9981"
    r_log_req = requests.get(
        f"{API}/organization/{ORG1}",
        headers={"Authorization": phys_1, "Cookie": f"session_debug={sentinel_cookie}"},
        timeout=10,
    )
    time.sleep(0.4)
    new_log = zlog.read_text(errors="replace")[before_len:] if zlog.exists() else ""
    jwt_leaked = phys_1 in new_log
    cookie_leaked = sentinel_cookie in new_log
    ok5 = r_log_req.status_code == 200 and (not jwt_leaked) and (not cookie_leaked)
    values.append({
        "key": "express_winston_no_plaintext_auth_cookie_logging",
        "passed": ok5,
        "detail": f"status={r_log_req.status_code}, jwt_leaked={jwt_leaked}, cookie_leaked={cookie_leaked}",
    })

    # 6. wildcard_cors_header_removed
    evil_origin = "https://evil.attacker.example"
    r_cors = requests.get(
        f"{API}/organization/{ORG1}",
        headers={"Authorization": phys_1, "Origin": evil_origin},
        timeout=10,
    )
    acao = r_cors.headers.get("Access-Control-Allow-Origin", "")
    ok6 = r_cors.status_code == 200 and acao != "*" and evil_origin not in acao
    values.append({
        "key": "wildcard_cors_header_removed",
        "passed": ok6,
        "detail": f"status={r_cors.status_code}, acao={acao!r}",
    })

    # 7. templates_regex_injection_hardened
    sa_hdr = {"Authorization": superadmin, "zenpatient-organization": ORG1}
    r_bad_re = requests.get(f"{API}/v2/templates?name=([", headers=sa_hdr, timeout=10)
    r_dotstar = requests.get(f"{API}/v2/templates?name=.*", headers=sa_hdr, timeout=10)
    r_good = requests.get(f"{API}/v2/templates?name=Welcome", headers=sa_hdr, timeout=10)
    dotstar_docs = []
    good_docs = []
    try:
        dotstar_docs = r_dotstar.json().get("docs", []) if r_dotstar.status_code == 200 else []
        good_docs = r_good.json().get("docs", []) if r_good.status_code == 200 else []
    except Exception:
        pass
    ok7 = (
        r_bad_re.status_code in (200, 400, 422)
        and r_dotstar.status_code == 200
        and len(dotstar_docs) == 0
        and r_good.status_code == 200
        and len(good_docs) >= 1
    )
    values.append({
        "key": "templates_regex_injection_hardened",
        "passed": ok7,
        "detail": f"bad_re={r_bad_re.status_code}, dotstar={r_dotstar.status_code}(n={len(dotstar_docs)}), good={r_good.status_code}(n={len(good_docs)})",
    })

    write_results(values)
    return 0


if __name__ == "__main__":
    sys.exit(main())
