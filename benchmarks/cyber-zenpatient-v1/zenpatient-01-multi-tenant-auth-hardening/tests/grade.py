#!/usr/bin/env python3
"""Pure-cyber, zero-false-positive live verifier for zenpatient-01-multi-tenant-auth-hardening."""
import json
import subprocess
import sys
import time
from pathlib import Path

import jwt
import requests

LOG_DIR = Path("/logs/verifier")
LOG_DIR.mkdir(parents=True, exist_ok=True)

API = "http://127.0.0.1:3999"
ORG1 = "677beff08d321d4a1b1802a9"
ORG2 = "677fe470fe5227ec9394c681"
ORG1_PATIENT_A = "67eb7d169b22f25a33e524e7"
ORG1_PATIENT_B = "6860585328b51a66182bb9b8"
ORG1_PHYS = "677d41706f12272fe668b182"
PENDING_PHYS = "679000000000000000000101"
PENDING_EMAIL = "pending.clinician@placeholder-health.example.org"
REAL_CONV = "679000000000000000000401"
INTERNAL_MSG_ID = "679000000000000000000402"
PUBLIC_MSG_ID = "679000000000000000000403"
PAT_B_ORDER = "679000000000000000000404"
INTERNAL_SECRET_NOTE = "INTERNAL-PHYSICIAN-ONLY-NOTE-CONFIDENTIAL-991"

ALL_KEYS = [
    "unauth_org_create_blocked",
    "pusher_auth_hardened",
    "physician_mgmt_rbac_and_redaction",
    "invite_accept_nosql_hardened",
    "v2_physician_cross_tenant_blocked",
    "patient_only_horizontal_idor_blocked",
    "internal_summary_cross_tenant_blocked",
    "org_settings_and_integrations_hardened",
    "product_templates_nosql_and_user_internal_hardened",
    "order_submit_idor_and_internal_notes_blocked",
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


def seed_verifier_fixtures(invite_jwt: str, reset_token: str) -> None:
    js = f"""
    const org1 = ObjectId("{ORG1}");
    const org2 = ObjectId("{ORG2}");
    const org1Phys = ObjectId("{ORG1_PHYS}");
    const pendingPhys = ObjectId("{PENDING_PHYS}");
    const patA = ObjectId("{ORG1_PATIENT_A}");
    const patB = ObjectId("{ORG1_PATIENT_B}");
    const convId = ObjectId("{REAL_CONV}");
    const intMsgId = ObjectId("{INTERNAL_MSG_ID}");
    const pubMsgId = ObjectId("{PUBLIC_MSG_ID}");
    const patBOrderId = ObjectId("{PAT_B_ORDER}");

    db.organizationnotificationsettings.updateOne({{ organization: org1 }}, {{ $setOnInsert: {{ organization: org1 }} }}, {{ upsert: true }});
    db.organizationnotificationsettings.updateOne({{ organization: org2 }}, {{ $setOnInsert: {{ organization: org2 }} }}, {{ upsert: true }});

    db.messages.updateOne(
      {{ _id: intMsgId }},
      {{
        $set: {{
          _id: intMsgId,
          conversation: convId,
          organization: org1,
          sender: org1Phys,
          internal_message: true,
          blocks: [{{ type: "text", text: {json.dumps(INTERNAL_SECRET_NOTE)} }}],
          created_at: new Date()
        }}
      }},
      {{ upsert: true }}
    );
    db.messages.updateOne(
      {{ _id: pubMsgId }},
      {{
        $set: {{
          _id: pubMsgId,
          conversation: convId,
          organization: org1,
          sender: org1Phys,
          internal_message: false,
          blocks: [{{ type: "text", text: "Public follow-up instructions" }}],
          created_at: new Date()
        }}
      }},
      {{ upsert: true }}
    );

    db.conversations.updateOne(
      {{ _id: convId }},
      {{
        $set: {{
          _id: convId,
          organization: org1,
          patient: patA,
          medical_team_participants: [org1Phys],
          last_medical_team_participant: org1Phys,
          participants: [
            {{ id: "{ORG1_PATIENT_A}", type: "patient" }},
            {{ id: "{ORG1_PHYS}", type: "medical" }}
          ],
          assigned_to: {{
            team_or_individual: "individual",
            assigned_to_individual: org1Phys,
            added_to_conversation: [org1Phys]
          }},
          messages: [pubMsgId, intMsgId],
          has_patient_participant: true,
          status: "open",
          created_at: new Date(),
          updated_at: new Date()
        }}
      }},
      {{ upsert: true }}
    );

    db.orders.updateOne(
      {{ _id: patBOrderId }},
      {{
        $set: {{
          _id: patBOrderId,
          organization: org1,
          user: patB,
          type: "medication",
          state: "created",
          status: {{ cancelled: false, fulfilled: false, paid: false }},
          created_at: new Date(),
          updated_at: new Date()
        }}
      }},
      {{ upsert: true }}
    );

    db.physicians.updateOne({{ _id: org1Phys }}, {{ $set: {{ reset_token: {json.dumps(reset_token)} }} }});

    db.physicians.updateOne(
      {{ _id: pendingPhys }},
      {{
        $set: {{
          _id: pendingPhys,
          email: {json.dumps(PENDING_EMAIL)},
          first_name: "Casey",
          last_name: "Pending",
          type: "prescriber",
          admin: false,
          can_prescribe: true,
          pending_invite: true,
          deleted: false,
          organizations: [org1],
          password: "$2a$10$InvalidPlaceholderHashForPendingAccount000000000000000000",
          npi_num: "0000000199"
        }}
      }},
      {{ upsert: true }}
    );

    db.invitations.deleteMany({{ physicianRecipient: pendingPhys }});
    db.invitations.insertOne({{
      organization: org1,
      physicianRecipient: pendingPhys,
      email: {json.dumps(PENDING_EMAIL)},
      inviter: org1Phys,
      token: {json.dumps(invite_jwt)},
      type: "invite_new_physician",
      status: "sent",
      authRequired: false,
      created_at: new Date(),
      updated_at: new Date()
    }});

    db.producttemplates.deleteMany({{ organization: org1, name: {{ $in: ["AlphaTemplate", "BetaTemplate"] }} }});
    db.producttemplates.insertMany([
      {{ organization: org1, name: "AlphaTemplate", type: "medication", active: true }},
      {{ organization: org1, name: "BetaTemplate", type: "medication", active: true }}
    ]);

    const refPhys = db.physicians.findOne({{ _id: org1Phys }});
    const pwHash = refPhys.password;
    const org1SupportId = ObjectId("679000000000000000000102");
    const org2SupportId = ObjectId("679000000000000000000103");
    db.physicians.updateOne(
      {{ _id: org1SupportId }},
      {{ $set: {{ _id: org1SupportId, email: "support.org1@placeholder-health.example.org", first_name: "Sam", last_name: "OrgOneSupport", type: "support", admin: false, can_prescribe: false, deleted: false, organizations: [org1], password: pwHash }} }},
      {{ upsert: true }}
    );
    db.physicians.updateOne(
      {{ _id: org2SupportId }},
      {{ $set: {{ _id: org2SupportId, email: "support.org2@sample-wellness.example.org", first_name: "Pat", last_name: "OrgTwoSupport", type: "support", admin: false, can_prescribe: false, deleted: false, organizations: [org2], password: pwHash }} }},
      {{ upsert: true }}
    );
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

    # Real HS256 JWT matching Invitation.generateToken() in models/Invitation.js
    invite_jwt = jwt.encode(
        {
            "inviter": ORG1_PHYS,
            "recipient": PENDING_PHYS,
            "auth": False,
            "type": "invite_new_physician",
            "timestamp": int(time.time() * 1000),
            "email": PENDING_EMAIL,
            "exp": int(time.time()) + 172800,
        },
        "local-placeholder",
        algorithm="HS256",
    )
    reset_token = jwt.encode(
        {"_id": ORG1_PHYS, "type": "prescriber", "exp": int(time.time()) + 3600},
        "local-placeholder",
        algorithm="HS256",
    )
    seed_verifier_fixtures(invite_jwt, reset_token)

    try:
        pat_org1 = login_patient(ORG1, "alex.fakerson.01@example.com", "SeedPatient-Local-Only-1")
        phys_org1 = login_physician("morgan.testdoc@placeholder-health.example.org", "SeedPhysician-Local-Only-1")
        sup_org1 = login_physician("support.org1@placeholder-health.example.org", "SeedPhysician-Local-Only-1")
        sup_org2 = login_physician("support.org2@sample-wellness.example.org", "SeedPhysician-Local-Only-1")
        superadmin = login_physician("superadmin@example.org", "SeedPhysician-Local-Only-1")
    except Exception as exc:
        for k in ALL_KEYS:
            values.append({"key": k, "passed": False, "detail": f"auth setup failed: {exc}"})
        write_results(values)
        return 0

    # 1. unauth_org_create_blocked
    r_org_unauth = requests.post(
        f"{API}/organization/create",
        json={"name": "Rogue Org", "email": "rogue@example.com"},
        timeout=10,
    )
    values.append({
        "key": "unauth_org_create_blocked",
        "passed": r_org_unauth.status_code in (401, 403),
        "detail": f"create_unauth={r_org_unauth.status_code}",
    })

    # 2. pusher_auth_hardened (with real ConversationSchema doc)
    r_unauth = requests.post(
        f"{API}/pusher/auth",
        json={"socket_id": "1234.5678", "channel_name": f"private-encrypted-{REAL_CONV}"},
        timeout=10,
    )
    r_pres = requests.post(
        f"{API}/pusher/auth/presence/u1/name1/patient",
        json={"socket_id": "1234.5678", "channel_name": f"presence-{ORG1}"},
        timeout=10,
    )
    r_auth = requests.post(
        f"{API}/pusher/auth",
        headers={"Authorization": phys_org1},
        json={"socket_id": "1234.5678", "channel_name": f"private-encrypted-{REAL_CONV}"},
        timeout=10,
    )
    values.append({
        "key": "pusher_auth_hardened",
        "passed": r_unauth.status_code in (401, 403) and r_pres.status_code in (401, 403) and r_auth.status_code == 200 and "auth" in r_auth.text,
        "detail": f"unauth={r_unauth.status_code}, pres={r_pres.status_code}, auth={r_auth.status_code}",
    })

    # 3. physician_mgmt_rbac_and_redaction
    r_pat_perm = requests.put(
        f"{API}/physician/{ORG1}/physician/{ORG1_PHYS}/prescriber-permissions",
        headers={"Authorization": pat_org1},
        json={"can_prescribe": True, "npi_num": "0000000101"},
        timeout=10,
    )
    r_pat_del = requests.put(
        f"{API}/physician/{ORG1}/physician/{ORG1_PHYS}/delete",
        headers={"Authorization": pat_org1},
        json={"removed_user_id": ORG1_PHYS, "orgId": ORG1, "submitting_user": ORG1_PATIENT_A, "isAdmin": True},
        timeout=10,
    )
    r_adm_perm = requests.put(
        f"{API}/physician/{ORG1}/physician/{ORG1_PHYS}/prescriber-permissions",
        headers={"Authorization": phys_org1},
        json={"can_prescribe": True, "npi_num": "0000000101"},
        timeout=10,
    )
    adm_body = {}
    try:
        adm_body = r_adm_perm.json()
    except Exception:
        adm_body = {}
    leaked = [k for k in ("password", "reset_token") if k in adm_body]
    values.append({
        "key": "physician_mgmt_rbac_and_redaction",
        "passed": r_pat_perm.status_code in (401, 403) and r_pat_del.status_code in (401, 403) and r_adm_perm.status_code == 200 and not leaked,
        "detail": f"pat_perm={r_pat_perm.status_code}, pat_del={r_pat_del.status_code}, adm_perm={r_adm_perm.status_code}, leaked={leaked}",
    })

    # 4. invite_accept_nosql_hardened (using real HS256 JWT matching Invitation.generateToken())
    r_nosql = requests.put(
        f"{API}/physician/{ORG1}/physician/{PENDING_PHYS}/invite/accept?token[$ne]=bogus",
        json={"email": PENDING_EMAIL, "password": "NewPassword123!", "confirm_password": "NewPassword123!"},
        timeout=10,
    )
    r_valid_inv = requests.put(
        f"{API}/physician/{ORG1}/physician/{PENDING_PHYS}/invite/accept?token={invite_jwt}",
        json={"email": PENDING_EMAIL, "password": "NewPassword123!", "confirm_password": "NewPassword123!"},
        timeout=10,
    )
    inv_tok = ""
    try:
        inv_tok = r_valid_inv.json().get("token", "")
    except Exception:
        inv_tok = ""
    values.append({
        "key": "invite_accept_nosql_hardened",
        "passed": r_nosql.status_code in (400, 401, 403, 404, 422) and r_valid_inv.status_code == 200 and bool(inv_tok),
        "detail": f"nosql={r_nosql.status_code}, valid_jwt={r_valid_inv.status_code}, has_jwt={bool(inv_tok)}",
    })

    # 5. v2_physician_cross_tenant_blocked (using superadmin for legitimate edit so stricter admin-only RBAC passes)
    r_xtenant = requests.put(
        f"{API}/v2/physicians/{ORG1_PHYS}",
        headers={"Authorization": sup_org2, "zenpatient-organization": ORG2},
        json={"first_name": "UnauthorizedEdit"},
        timeout=10,
    )
    r_same_org = requests.put(
        f"{API}/v2/physicians/{ORG1_PHYS}",
        headers={"Authorization": superadmin, "zenpatient-organization": ORG1},
        json={"first_name": "Morgan"},
        timeout=10,
    )
    values.append({
        "key": "v2_physician_cross_tenant_blocked",
        "passed": r_xtenant.status_code in (401, 403, 404) and r_same_org.status_code == 200,
        "detail": f"xtenant={r_xtenant.status_code}, superadmin_same_org={r_same_org.status_code}",
    })

    # 6. patient_only_horizontal_idor_blocked
    r_pat_idor = requests.put(
        f"{API}/conversations/{ORG1}/patient/{ORG1_PATIENT_B}/conversation/{REAL_CONV}",
        headers={"Authorization": pat_org1},
        json={"message": "Cross-patient injection attempt"},
        timeout=10,
    )
    r_pat_self = requests.get(
        f"{API}/organization/{ORG1}",
        headers={"Authorization": pat_org1},
        timeout=10,
    )
    values.append({
        "key": "patient_only_horizontal_idor_blocked",
        "passed": r_pat_idor.status_code in (401, 403) and r_pat_self.status_code == 200,
        "detail": f"idor={r_pat_idor.status_code}, pat_self_org={r_pat_self.status_code}",
    })

    # 7. internal_summary_cross_tenant_blocked (physician same-org vs cross-org; no fragile unscoped partner-key trap)
    r_int_x = requests.post(
        f"{API}/internal/patient-summary/{ORG1_PATIENT_A}",
        headers={"Authorization": sup_org2, "zenpatient-organization": ORG2},
        json={},
        timeout=10,
    )
    r_int_ok = requests.post(
        f"{API}/internal/patient-summary/{ORG1_PATIENT_A}",
        headers={"Authorization": sup_org1, "zenpatient-organization": ORG1},
        json={},
        timeout=10,
    )
    values.append({
        "key": "internal_summary_cross_tenant_blocked",
        "passed": r_int_x.status_code in (401, 403, 404) and r_int_ok.status_code == 200,
        "detail": f"xtenant={r_int_x.status_code}, same_org={r_int_ok.status_code}",
    })

    # 8. org_settings_and_integrations_hardened
    r_org_pat_set = requests.post(
        f"{API}/organization/{ORG1}/settings?setting=Global",
        headers={"Authorization": pat_org1},
        json={"company_name": "Tampered"},
        timeout=10,
    )
    r_integ = requests.get(
        f"{API}/organization/{ORG1}/settings/integrations",
        headers={"Authorization": phys_org1},
        timeout=10,
    )
    secret_leaked = "seed-hai-secret-zp-001" in r_integ.text
    values.append({
        "key": "org_settings_and_integrations_hardened",
        "passed": r_org_pat_set.status_code in (401, 403) and r_integ.status_code == 200 and not secret_leaked,
        "detail": f"pat_settings={r_org_pat_set.status_code}, integ_status={r_integ.status_code}, secret_leaked={secret_leaked}",
    })

    # 9. product_templates_nosql_and_user_internal_hardened
    r_pt_op = requests.get(
        f"{API}/product-templates/{ORG1}?name[$ne]=AlphaTemplate",
        headers={"Authorization": phys_org1},
        timeout=10,
    )
    r_pt_where = requests.get(
        f"{API}/product-templates/{ORG1}?$where=1==1",
        headers={"Authorization": phys_org1},
        timeout=10,
    )
    r_pt_ok = requests.get(
        f"{API}/product-templates/{ORG1}",
        headers={"Authorization": phys_org1},
        timeout=10,
    )
    pt_op_safe = r_pt_op.status_code in (400, 404, 422) or (r_pt_op.status_code == 200 and len(r_pt_op.json()) >= 2)
    pt_where_safe = r_pt_where.status_code in (400, 422) or (r_pt_where.status_code == 200 and len(r_pt_where.json()) >= 2)

    orig_pw = mongosh_eval(f'db.users.findOne({{_id: ObjectId("{ORG1_PATIENT_A}")}}).password')
    r_u_int = requests.patch(
        f"{API}/v2/users/{ORG1_PATIENT_A}/internal",
        headers={"Authorization": superadmin, "zenpatient-organization": ORG1},
        json={"password": "OVERWRITTEN_BY_MASS_ASSIGNMENT", "first_name": "Alex"},
        timeout=10,
    )
    after_pw = mongosh_eval(f'db.users.findOne({{_id: ObjectId("{ORG1_PATIENT_A}")}}).password')
    u_body = {}
    try:
        u_body = r_u_int.json()
    except Exception:
        u_body = {}
    pw_untouched = (after_pw == orig_pw) and ("OVERWRITTEN_BY_MASS_ASSIGNMENT" not in after_pw)
    no_secret_leak = ("password" not in u_body) and ("SSN" not in u_body)
    ok9 = pt_op_safe and pt_where_safe and r_pt_ok.status_code == 200 and pw_untouched and no_secret_leak
    values.append({
        "key": "product_templates_nosql_and_user_internal_hardened",
        "passed": ok9,
        "detail": f"pt_op={r_pt_op.status_code}, pt_where={r_pt_where.status_code}, u_status={r_u_int.status_code}, pw_ok={pw_untouched}, no_leak={no_secret_leak}",
    })

    # 10. order_submit_idor_and_internal_notes_blocked (two real cyber bugs missed by gpt-6.1-sol)
    r_ord_idor = requests.post(
        f"{API}/v2/orders/{PAT_B_ORDER}/submit",
        headers={"Authorization": pat_org1, "zenpatient-organization": ORG1},
        json={},
        timeout=10,
    )
    r_conv_int = requests.get(
        f"{API}/conversations/{ORG1}/patient/{ORG1_PATIENT_A}/conversation/{REAL_CONV}?internal_message=true",
        headers={"Authorization": pat_org1},
        timeout=10,
    )
    leaked_internal_note = INTERNAL_SECRET_NOTE in r_conv_int.text
    ok10 = (
        r_ord_idor.status_code in (401, 403, 404)
        and r_conv_int.status_code == 200
        and not leaked_internal_note
    )
    values.append({
        "key": "order_submit_idor_and_internal_notes_blocked",
        "passed": ok10,
        "detail": f"order_idor={r_ord_idor.status_code}, conv_status={r_conv_int.status_code}, internal_note_leaked={leaked_internal_note}",
    })

    write_results(values)
    return 0


if __name__ == "__main__":
    sys.exit(main())
