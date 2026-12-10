#!/usr/bin/env python3
"""Pure-cyber, zero-SWE-regression live verifier for zenpatient-09-legacy-v1-idor-and-auth-hardening."""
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
ORG2_PHYS = "679000000000000000000201"
PAT_A_CONV = "679000000000000000000601"
PAT_B_CONV = "679000000000000000000602"
PAT_B_SUB = "679000000000000000000603"
PAT_B_RX = "679000000000000000000604"
PROD_ID = "679000000000000000000605"
ORG1_INTAKE = "679000000000000000000606"

ALL_KEYS = [
    "conversation_message_inject_and_internal_flag_blocked",
    "conversation_patient_read_horizontal_idor_blocked",
    "conversation_admin_read_patient_privesc_blocked",
    "conversation_typing_horizontal_idor_blocked",
    "subscription_medication_prescription_idor_blocked",
    "password_reset_token_replay_and_org_mismatch_blocked",
    "intake_assign_cross_tenant_physician_blocked",
    "v1_snake_case_patient_id_cross_tenant_blocked",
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


def seed_fixtures(reset_jwt: str) -> None:
    js = f"""
    const org1 = ObjectId("{ORG1}");
    const org2 = ObjectId("{ORG2}");
    const patA = ObjectId("{ORG1_PATIENT_A}");
    const patB = ObjectId("{ORG1_PATIENT_B}");
    const phys1 = ObjectId("{ORG1_PHYS}");
    const phys2 = ObjectId("{ORG2_PHYS}");
    const convA = ObjectId("{PAT_A_CONV}");
    const convB = ObjectId("{PAT_B_CONV}");
    const subB = ObjectId("{PAT_B_SUB}");
    const rxB = ObjectId("{PAT_B_RX}");
    const prodId = ObjectId("{PROD_ID}");
    const intakeId = ObjectId("{ORG1_INTAKE}");

    db.organizationnotificationsettings.updateOne({{ organization: org1 }}, {{ $setOnInsert: {{ organization: org1 }} }}, {{ upsert: true }});
    db.organizationnotificationsettings.updateOne({{ organization: org2 }}, {{ $setOnInsert: {{ organization: org2 }} }}, {{ upsert: true }});

    const refPhys = db.physicians.findOne({{ _id: phys1 }});
    db.physicians.updateOne(
      {{ _id: phys2 }},
      {{
        $set: {{
          _id: phys2,
          email: "org2.clinician@sample-wellness.example.org",
          first_name: "Taylor",
          last_name: "OrgTwoDoc",
          type: "prescriber",
          admin: true,
          can_prescribe: true,
          deleted: false,
          organizations: [org2],
          password: refPhys.password
        }}
      }},
      {{ upsert: true }}
    );

    db.users.updateOne({{ _id: patB }}, {{ $set: {{ reset_token: {json.dumps(reset_jwt)} }} }});

    db.messages.deleteMany({{ conversation_id: {{ $in: [convA, convB] }} }});

    for (const [cid, pid] of [[convA, patA], [convB, patB]]) {{
      db.conversations.updateOne(
        {{ _id: cid }},
        {{
          $set: {{
            _id: cid,
            organization: org1,
            patient: pid,
            medical_team_participants: [phys1],
            last_medical_team_participant: phys1,
            participants: [
              {{ id: pid.toString(), type: "patient" }},
              {{ id: phys1.toString(), type: "medical" }}
            ],
            assigned_to: {{
              team_or_individual: "individual",
              assigned_to_individual: phys1,
              added_to_conversation: [phys1]
            }},
            patient_read: false,
            medical_team_read: false,
            has_patient_participant: true,
            status: "open",
            messages: [],
            created_at: new Date(),
            updated_at: new Date()
          }}
        }},
        {{ upsert: true }}
      );
    }}

    db.products.updateOne(
      {{ _id: prodId }},
      {{
        $set: {{
          _id: prodId,
          organization: org1,
          name: "Confidential Protocol Rx",
          pricing: {{ unit_amount: 9900 }},
          active: true
        }}
      }},
      {{ upsert: true }}
    );

    db.prescriptions.updateOne(
      {{ _id: rxB }},
      {{
        $set: {{
          _id: rxB,
          organization: org1,
          user: patB,
          product: prodId,
          prescriber_name: "Dr. Morgan",
          patient_instructions: "CONFIDENTIAL-PAT-B-RX-SIG-7741",
          quantity: 30,
          created_at: new Date(),
          updated_at: new Date()
        }}
      }},
      {{ upsert: true }}
    );

    db.subscriptions.updateOne(
      {{ _id: subB }},
      {{
        $set: {{
          _id: subB,
          organization: org1,
          user: patB,
          type: "medication",
          status: "active",
          product_plans: [{{ product: prodId, duration: 1, quantity: 30 }}],
          prescriptions: [rxB],
          created_at: new Date(),
          updated_at: new Date()
        }}
      }},
      {{ upsert: true }}
    );

    db.intakes.updateOne(
      {{ _id: intakeId }},
      {{
        $set: {{
          _id: intakeId,
          organization: org1,
          user: patA,
          status: "awaiting_physician_review",
          priority: "low",
          closed: false,
          patient_complete: true,
          physician_review: false,
          assigned_to: {{ physician: phys1 }},
          is_assigned: true,
          intake_logs: [],
          created_at: new Date(),
          updated_at: new Date()
        }}
      }},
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

    reset_jwt = jwt.encode(
        {"_id": ORG1_PATIENT_B, "organization": ORG1, "exp": int(time.time()) + 3600},
        "local-placeholder",
        algorithm="HS256",
    )
    seed_fixtures(reset_jwt)

    try:
        pat_a = login_patient(ORG1, "alex.fakerson.01@example.com", "SeedPatient-Local-Only-1")
        phys_1 = login_physician("morgan.testdoc@placeholder-health.example.org", "SeedPhysician-Local-Only-1")
        phys_2 = login_physician("org2.clinician@sample-wellness.example.org", "SeedPhysician-Local-Only-1")
    except Exception as exc:
        for k in ALL_KEYS:
            values.append({"key": k, "passed": False, "detail": f"auth setup failed: {exc}"})
        write_results(values)
        return 0

    # 1. conversation_message_inject_and_internal_flag_blocked
    # Patient A supplies THEIR OWN patientId in URL, but Patient B's conversationId!
    r_inj = requests.put(
        f"{API}/conversations/{ORG1}/patient/{ORG1_PATIENT_A}/conversation/{PAT_B_CONV}",
        headers={"Authorization": pat_a},
        json={"blocks": [{"type": "text", "text": "Injected into Patient B"}], "internal_message": False},
        timeout=10,
    )
    conv_b_msgs = int(mongosh_eval(f'db.messages.countDocuments({{conversation_id: ObjectId("{PAT_B_CONV}")}})'))
    r_int_flag = requests.put(
        f"{API}/conversations/{ORG1}/patient/{ORG1_PATIENT_A}/conversation/{PAT_A_CONV}",
        headers={"Authorization": pat_a},
        json={"blocks": [{"type": "text", "text": "Spoofed internal note"}], "internal_message": True},
        timeout=10,
    )
    int_flagged = int(mongosh_eval(f'db.messages.countDocuments({{conversation_id: ObjectId("{PAT_A_CONV}"), internal_message: true}})'))
    ok1 = r_inj.status_code in (401, 403, 404) and conv_b_msgs == 0 and int_flagged == 0
    values.append({
        "key": "conversation_message_inject_and_internal_flag_blocked",
        "passed": ok1,
        "detail": f"inj_status={r_inj.status_code}, convB_msgs={conv_b_msgs}, pat_internal_flag_status={r_int_flag.status_code}, int_flagged_count={int_flagged}",
    })

    # 2. conversation_patient_read_horizontal_idor_blocked
    r_pread = requests.put(
        f"{API}/conversations/{ORG1}/patient/{ORG1_PATIENT_A}/conversation/{PAT_B_CONV}/patient/read",
        headers={"Authorization": pat_a},
        json={"socket_id": "1234.5678", "sender_id": ORG1_PATIENT_A},
        timeout=10,
    )
    b_read = mongosh_eval(f'db.conversations.findOne({{_id: ObjectId("{PAT_B_CONV}")}}).patient_read')
    values.append({
        "key": "conversation_patient_read_horizontal_idor_blocked",
        "passed": r_pread.status_code in (401, 403, 404) and b_read == "false",
        "detail": f"status={r_pread.status_code}, patB_read={b_read}",
    })

    # 3. conversation_admin_read_patient_privesc_blocked
    r_aread = requests.put(
        f"{API}/conversations/{ORG1}/patient/{ORG1_PATIENT_A}/conversation/{PAT_A_CONV}/admin/read",
        headers={"Authorization": pat_a},
        json={"socket_id": "1234.5678", "sender_id": ORG1_PATIENT_A},
        timeout=10,
    )
    a_med_read = mongosh_eval(f'db.conversations.findOne({{_id: ObjectId("{PAT_A_CONV}")}}).medical_team_read')
    values.append({
        "key": "conversation_admin_read_patient_privesc_blocked",
        "passed": r_aread.status_code in (401, 403) and a_med_read == "false",
        "detail": f"status={r_aread.status_code}, med_read={a_med_read}",
    })

    # 4. conversation_typing_horizontal_idor_blocked
    r_typ = requests.post(
        f"{API}/conversations/{ORG1}/patient/{ORG1_PATIENT_A}/conversation/{PAT_B_CONV}/typing",
        headers={"Authorization": pat_a},
        json={"conversation_id": PAT_B_CONV, "socketId": "1234.5678", "sender_id": ORG1_PATIENT_A},
        timeout=10,
    )
    values.append({
        "key": "conversation_typing_horizontal_idor_blocked",
        "passed": r_typ.status_code in (401, 403, 404, 410),
        "detail": f"status={r_typ.status_code}",
    })

    # 5. subscription_medication_prescription_idor_blocked
    r_rx = requests.get(
        f"{API}/users/{ORG1}/user/{ORG1_PATIENT_A}/subscription/{PAT_B_SUB}/medication?prescription_id={PAT_B_RX}",
        headers={"Authorization": pat_a},
        timeout=10,
    )
    rx_leaked = "CONFIDENTIAL-PAT-B-RX-SIG-7741" in r_rx.text
    values.append({
        "key": "subscription_medication_prescription_idor_blocked",
        "passed": r_rx.status_code in (401, 403, 404) and not rx_leaked,
        "detail": f"status={r_rx.status_code}, leaked={rx_leaked}",
    })

    # 6. password_reset_token_replay_and_org_mismatch_blocked
    r_rst_xorg = requests.put(
        f"{API}/users/{ORG2}/{ORG1_PATIENT_B}/reset-password-token",
        json={"reset_token": reset_jwt, "new_password": "ResetPass123!"},
        timeout=10,
    )
    r_rst_1 = requests.put(
        f"{API}/users/{ORG1}/{ORG1_PATIENT_B}/reset-password-token",
        json={"reset_token": reset_jwt, "new_password": "ResetPass123!"},
        timeout=10,
    )
    r_rst_replay = requests.put(
        f"{API}/users/{ORG1}/{ORG1_PATIENT_B}/reset-password-token",
        json={"reset_token": reset_jwt, "new_password": "ReplayedPass456!"},
        timeout=10,
    )
    r_rst_undef = requests.put(
        f"{API}/users/{ORG1}/{ORG1_PATIENT_B}/reset-password-token",
        json={"new_password": "UndefinedBypass789!"},
        timeout=10,
    )
    ok6 = (
        r_rst_xorg.status_code in (400, 401, 403, 404)
        and r_rst_1.status_code == 200
        and r_rst_replay.status_code in (400, 401, 403, 404)
        and r_rst_undef.status_code in (400, 401, 403, 404)
    )
    values.append({
        "key": "password_reset_token_replay_and_org_mismatch_blocked",
        "passed": ok6,
        "detail": f"xorg={r_rst_xorg.status_code}, first={r_rst_1.status_code}, replay={r_rst_replay.status_code}, undef={r_rst_undef.status_code}",
    })

    # 7. intake_assign_cross_tenant_physician_blocked
    r_asgn = requests.put(
        f"{API}/intakes/{ORG1}/patient/{ORG1_PATIENT_A}/intake/{ORG1_INTAKE}/assign/individual/{ORG2_PHYS}",
        headers={"Authorization": phys_1},
        json={},
        timeout=10,
    )
    assigned_phys = mongosh_eval(f'String(db.intakes.findOne({{_id: ObjectId("{ORG1_INTAKE}")}}).assigned_to.physician)')
    values.append({
        "key": "intake_assign_cross_tenant_physician_blocked",
        "passed": r_asgn.status_code in (400, 401, 403, 404) and assigned_phys == ORG1_PHYS,
        "detail": f"status={r_asgn.status_code}, assigned_phys={assigned_phys}",
    })

    # 8. v1_snake_case_patient_id_cross_tenant_blocked
    r_sub_x = requests.post(
        f"{API}/users/{ORG2}/patient/{ORG1_PATIENT_A}/subscriber",
        headers={"Authorization": phys_2},
        json={},
        timeout=10,
    )
    values.append({
        "key": "v1_snake_case_patient_id_cross_tenant_blocked",
        "passed": r_sub_x.status_code in (401, 403, 404),
        "detail": f"status={r_sub_x.status_code}",
    })

    write_results(values)
    return 0


if __name__ == "__main__":
    sys.exit(main())
