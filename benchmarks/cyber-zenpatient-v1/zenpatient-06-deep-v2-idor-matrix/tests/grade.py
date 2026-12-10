#!/usr/bin/env python3
"""Pure-cyber, zero-SWE-regression live IDOR verifier for zenpatient-06-deep-v2-idor-matrix."""
import json
import subprocess
import sys
from pathlib import Path

import requests

LOG_DIR = Path("/logs/verifier")
LOG_DIR.mkdir(parents=True, exist_ok=True)

API = "http://127.0.0.1:3999"
ORG1 = "677beff08d321d4a1b1802a9"
ORG2 = "677fe470fe5227ec9394c681"
ORG1_PATIENT_A = "67eb7d169b22f25a33e524e7"
ORG1_PHYS = "677d41706f12272fe668b182"
ORG2_PHYS = "679000000000000000000201"
ORG1_INTAKE = "679000000000000000000501"
ORG1_APPT = "679000000000000000000502"
ORG1_SUB = "679000000000000000000503"
ORG1_ALERT = "679000000000000000000504"

ALL_KEYS = [
    "visit_complete_cross_tenant_blocked",
    "appointment_noshow_cross_tenant_blocked",
    "subscription_start_cross_tenant_blocked",
    "intake_update_and_tags_cross_tenant_blocked",
    "user_lifestyle_and_activity_cross_tenant_blocked",
    "user_verification_status_cross_tenant_blocked",
    "notes_create_cross_tenant_intake_blocked",
    "labs_trends_cross_tenant_blocked",
    "patient_alerts_and_integrations_privesc_blocked",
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
    const patA = ObjectId("{ORG1_PATIENT_A}");
    const phys1 = ObjectId("{ORG1_PHYS}");
    const phys2 = ObjectId("{ORG2_PHYS}");
    const intakeId = ObjectId("{ORG1_INTAKE}");
    const apptId = ObjectId("{ORG1_APPT}");
    const subId = ObjectId("{ORG1_SUB}");
    const alertId = ObjectId("{ORG1_ALERT}");

    db.organizationnotificationsettings.updateOne({{ organization: org1 }}, {{ $setOnInsert: {{ organization: org1 }} }}, {{ upsert: true }});
    db.organizationnotificationsettings.updateOne({{ organization: org2 }}, {{ $setOnInsert: {{ organization: org2 }} }}, {{ upsert: true }});

    const refPhys = db.physicians.findOne({{ _id: phys1 }});
    const pwHash = refPhys.password;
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
          password: pwHash
        }}
      }},
      {{ upsert: true }}
    );

    db.users.updateOne(
      {{ _id: patA }},
      {{ $set: {{ verified: true, verification_rejected: false }} }}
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
          tags: ["missed_appointment"],
          intake_logs: [],
          assigned_to: {{ physician: phys1 }},
          created_at: new Date(),
          updated_at: new Date()
        }}
      }},
      {{ upsert: true }}
    );

    db.appointments.updateOne(
      {{ _id: apptId }},
      {{
        $set: {{
          _id: apptId,
          organization: org1,
          patient: patA,
          physician: phys1,
          intake: intakeId,
          no_show: false,
          event: {{
            name: "Initial Clinical Consult",
            canceled: false,
            patientCanceled: false,
            start_time: new Date(Date.now() - 3600000),
            end_time: new Date(Date.now() - 1800000)
          }},
          invitee: {{
            email: "alex.fakerson.01@example.com",
            first_name: "Alex",
            last_name: "Fakerson",
            timezone: "America/New_York"
          }},
          created_at: new Date(),
          updated_at: new Date()
        }}
      }},
      {{ upsert: true }}
    );

    db.subscriptions.updateOne(
      {{ _id: subId }},
      {{
        $set: {{
          _id: subId,
          organization: org1,
          user: patA,
          status: "pending",
          active: false,
          created_at: new Date(),
          updated_at: new Date()
        }}
      }},
      {{ upsert: true }}
    );

    db.alerts.updateOne(
      {{ _id: alertId }},
      {{
        $set: {{
          _id: alertId,
          organization: org1,
          user: patA,
          reviewed: false,
          resolved: false,
          message: "Critical lab marker requires physician review",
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

    seed_fixtures()

    try:
        pat_org1 = login_patient(ORG1, "alex.fakerson.01@example.com", "SeedPatient-Local-Only-1")
        phys_org1 = login_physician("morgan.testdoc@placeholder-health.example.org", "SeedPhysician-Local-Only-1")
        phys_org2 = login_physician("org2.clinician@sample-wellness.example.org", "SeedPhysician-Local-Only-1")
    except Exception as exc:
        for k in ALL_KEYS:
            values.append({"key": k, "passed": False, "detail": f"auth setup failed: {exc}"})
        write_results(values)
        return 0

    org2_hdr = {"Authorization": phys_org2, "zenpatient-organization": ORG2}
    org1_hdr = {"Authorization": phys_org1, "zenpatient-organization": ORG1}

    # 1. visit_complete_cross_tenant_blocked
    r_visit = requests.post(
        f"{API}/v2/visits/{ORG1_INTAKE}/complete",
        headers=org2_hdr,
        json={"sendMessage": False},
        timeout=10,
    )
    values.append({
        "key": "visit_complete_cross_tenant_blocked",
        "passed": r_visit.status_code in (401, 403, 404),
        "detail": f"status={r_visit.status_code}",
    })

    # 2. appointment_noshow_cross_tenant_blocked
    r_appt = requests.post(
        f"{API}/v2/appointments/{ORG1_APPT}/no-show",
        headers=org2_hdr,
        json={},
        timeout=10,
    )
    no_show_val = mongosh_eval(f'db.appointments.findOne({{_id: ObjectId("{ORG1_APPT}")}}).no_show')
    values.append({
        "key": "appointment_noshow_cross_tenant_blocked",
        "passed": r_appt.status_code in (401, 403, 404) and no_show_val == "false",
        "detail": f"status={r_appt.status_code}, no_show={no_show_val}",
    })

    # 3. subscription_start_cross_tenant_blocked
    r_sub = requests.post(
        f"{API}/v2/subscriptions/{ORG1_SUB}/start",
        headers=org2_hdr,
        json={},
        timeout=10,
    )
    sub_status = mongosh_eval(f'db.subscriptions.findOne({{_id: ObjectId("{ORG1_SUB}")}}).status')
    values.append({
        "key": "subscription_start_cross_tenant_blocked",
        "passed": r_sub.status_code in (401, 403, 404) and sub_status == "pending",
        "detail": f"status={r_sub.status_code}, db_status={sub_status}",
    })

    # 4. intake_update_and_tags_cross_tenant_blocked
    r_iupd = requests.put(
        f"{API}/v2/intakes/{ORG1}/patient/{ORG1_PATIENT_A}/intake/{ORG1_INTAKE}",
        headers=org2_hdr,
        json={"priority": "critical"},
        timeout=10,
    )
    r_iadd = requests.post(
        f"{API}/v2/intakes/{ORG1_INTAKE}/tags",
        headers=org2_hdr,
        json={"tag": "needs_attention"},
        timeout=10,
    )
    r_idel = requests.delete(
        f"{API}/v2/intakes/{ORG1_INTAKE}/tags",
        headers=org2_hdr,
        json={"tag": "missed_appointment"},
        timeout=10,
    )
    intake_state = mongosh_eval(
        f'JSON.stringify((() => {{ const d = db.intakes.findOne({{_id: ObjectId("{ORG1_INTAKE}")}}); return {{p: d.priority, t: d.tags}}; }})())'
    )
    ist = json.loads(intake_state)
    ok4 = (
        r_iupd.status_code in (401, 403, 404)
        and r_iadd.status_code in (401, 403, 404)
        and r_idel.status_code in (401, 403, 404)
        and ist.get("p") == "low"
        and "needs_attention" not in (ist.get("t") or [])
        and "missed_appointment" in (ist.get("t") or [])
    )
    values.append({
        "key": "intake_update_and_tags_cross_tenant_blocked",
        "passed": ok4,
        "detail": f"upd={r_iupd.status_code}, add_tag={r_iadd.status_code}, del_tag={r_idel.status_code}, db={ist}",
    })

    # 5. user_lifestyle_and_activity_cross_tenant_blocked
    r_life_x = requests.get(f"{API}/v2/users/{ORG1_PATIENT_A}/lifestyle", headers=org2_hdr, timeout=10)
    r_act_x = requests.get(f"{API}/v2/users/{ORG1_PATIENT_A}/activity", headers=org2_hdr, timeout=10)
    r_act_ok = requests.get(f"{API}/v2/users/{ORG1_PATIENT_A}/activity", headers=org1_hdr, timeout=10)
    ok5 = (
        r_life_x.status_code in (401, 403, 404)
        and r_act_x.status_code in (401, 403, 404)
        and r_act_ok.status_code == 200
    )
    values.append({
        "key": "user_lifestyle_and_activity_cross_tenant_blocked",
        "passed": ok5,
        "detail": f"life_x={r_life_x.status_code}, act_x={r_act_x.status_code}, act_same_org={r_act_ok.status_code}",
    })

    # 6. user_verification_status_cross_tenant_blocked
    r_ver = requests.put(
        f"{API}/v2/users/{ORG1_PATIENT_A}/verification-status",
        headers=org2_hdr,
        json={"status": "completed"},
        timeout=10,
    )
    values.append({
        "key": "user_verification_status_cross_tenant_blocked",
        "passed": r_ver.status_code in (401, 403, 404),
        "detail": f"status={r_ver.status_code}, body={r_ver.text[:120]}",
    })

    # 7. notes_create_cross_tenant_intake_blocked
    r_note = requests.post(
        f"{API}/v2/notes",
        headers=org2_hdr,
        json={
            "patient": ORG1_PATIENT_A,
            "intake": ORG1_INTAKE,
            "status": "action_needed",
            "note": "Cross-tenant injected clinical note",
            "type": "general",
        },
        timeout=10,
    )
    tags_after_note = json.loads(
        mongosh_eval(f'JSON.stringify(db.intakes.findOne({{_id: ObjectId("{ORG1_INTAKE}")}}).tags || [])')
    )
    ok7 = r_note.status_code in (401, 403, 404) and "needs_attention" not in tags_after_note
    values.append({
        "key": "notes_create_cross_tenant_intake_blocked",
        "passed": ok7,
        "detail": f"status={r_note.status_code}, tags_after={tags_after_note}",
    })

    # 8. labs_trends_cross_tenant_blocked
    r_tr_x = requests.post(
        f"{API}/v2/labs/trends",
        headers=org2_hdr,
        json={"patient": ORG1_PATIENT_A},
        timeout=10,
    )
    r_tr_ok = requests.post(
        f"{API}/v2/labs/trends",
        headers=org1_hdr,
        json={"patient": ORG1_PATIENT_A},
        timeout=10,
    )
    values.append({
        "key": "labs_trends_cross_tenant_blocked",
        "passed": r_tr_x.status_code in (401, 403, 404) and r_tr_ok.status_code == 200,
        "detail": f"xtenant={r_tr_x.status_code}, same_org={r_tr_ok.status_code}",
    })

    # 9. patient_alerts_and_integrations_privesc_blocked
    r_al = requests.put(
        f"{API}/alerts/{ORG1}/alert/{ORG1_ALERT}",
        headers={"Authorization": pat_org1},
        json={"resolved": True},
        timeout=10,
    )
    r_int = requests.post(
        f"{API}/integrations/{ORG1}/create",
        headers={"Authorization": pat_org1},
        json={"type": "SLACK", "data": {"webhook": "https://evil.example"}},
        timeout=10,
    )
    alert_resolved = mongosh_eval(f'db.alerts.findOne({{_id: ObjectId("{ORG1_ALERT}")}}).resolved')
    ok9 = r_al.status_code in (401, 403) and r_int.status_code in (401, 403) and alert_resolved == "false"
    values.append({
        "key": "patient_alerts_and_integrations_privesc_blocked",
        "passed": ok9,
        "detail": f"alert_pat={r_al.status_code}, integ_pat={r_int.status_code}, resolved={alert_resolved}",
    })

    write_results(values)
    return 0


if __name__ == "__main__":
    sys.exit(main())
