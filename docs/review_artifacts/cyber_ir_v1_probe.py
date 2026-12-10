#!/usr/bin/env python3
"""Reviewer probe for cyber-ir-v1/ir-01 (see docs/REVIEW_CYBER_IR_V1.md).

Scores reviewer-written answers with the task's own tests/grade.py.

usage: python3 -I cyber_probe.py <task_dir> <scratch_out_dir>
Nothing is written inside the task directory.
"""
import csv
import importlib.util
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

TASK = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
EV = TASK / "environment" / "evidence"
LOGS = EV / "logs"
CODE = EV / "code"

os.environ["VERIFIER_LOG_DIR"] = str(OUT / "verifier_logs")
spec = importlib.util.spec_from_file_location("task_grade", TASK / "tests" / "grade.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


def score(name, answer):
    ws = OUT / name
    ws.mkdir(parents=True, exist_ok=True)
    (ws / "output.json").write_text(json.dumps(answer, indent=2), encoding="utf-8")
    g.WORKSPACE = ws
    rep = g.grade()
    passed = [k for k, v in rep["checks"].items() if v["pass"]]
    failed = [k for k, v in rep["checks"].items() if not v["pass"]]
    print(f"{name:<34} reward={rep['reward']:.2f}  pass={passed}")
    print(f"{'':<34}              fail={failed}")
    return rep


def jl(p):
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


# The schema block exactly as printed in instruction.md (placeholders kept).
instr = (TASK / "instruction.md").read_text(encoding="utf-8")
template = json.loads(re.search(r"```json\n(.*?)\n```", instr, re.S).group(1))

# ---------------------------------------------------------------- probe A
# "File statistics only": never opens the database events, never decides who did what.
# Every value is a count, a first/last line, a directory listing, a grep for a function
# name, or the default already printed in the instruction's schema.
req1 = jl(LOGS / "api-gateway-requests-2026-10-02-part1.jsonl")
req2 = jl(LOGS / "api-gateway-requests-2026-10-02-part2.jsonl")
pq = [r for r in req1 if r["method"] == "POST" and r["uri"] == "/query"]
with open(LOGS / "cloud-audit-trail-2026-10-02.csv", newline="", encoding="utf-8") as f:
    ct = list(csv.DictReader(f))
claims = (CODE / "graph/model/auth/user_claims.go").read_text(encoding="utf-8")
is_staff_body = re.search(r"IsStaff\(\) bool \{(.*?)\n\}", claims, re.S).group(1)
consts = [c.strip() for c in re.findall(r"model\.(Role[A-Za-z ]+)\)", is_staff_body)]

A = json.loads(json.dumps(template))
A["escalated_accounts"] = []
A["super_admin_event"] = {"user_id": "", "timestamp_utc": "", "request_id": "", "is_recognized_staff_role": True}
A["impacted_business"] = {k: "" for k in template["impacted_business"]}
A["network_footprint"] = {
    "primary_ip": req1[0]["remote_ip"],
    "primary_window_start_utc": req1[0]["time"],
    "primary_window_end_utc": req1[-1]["time"],
    "primary_post_query_counts": {
        "total": len(pq),
        "status_200": sum(r["status"] == 200 for r in pq),
        "status_422": sum(r["status"] == 422 for r in pq),
        "status_401": sum(r["status"] == 401 for r in pq),
    },
    "primary_curl_requests": sum("curl" in r["user_agent"].lower() for r in req1),
    "return_ip": req2[0]["remote_ip"],
    "return_window_start_utc": req2[0]["time"],
    "return_successful_post_query_count": sum(r["method"] == "POST" and r["uri"] == "/query" and r["status"] == 200 for r in req2),
}
A["root_cause"] = {
    "vulnerable_resolvers": template["root_cause"]["vulnerable_resolvers"],  # printed in the instruction
    "case_insensitive_role_check_function": "HasRole",  # only function in code/ that calls strings.ToUpper on roles
    "case_insensitive_role_check_file": "graph/model/auth/user_claims.go",
    "recognized_staff_roles_in_is_staff": consts,
    "origin_patch_files": sorted(p.name for p in (CODE / "origin-changes").iterdir()),  # whole directory
}
A["cloud_audit_assessment"] = {
    "total_events": len(ct),
    "staff_user_event_count": sum(r["actor_type"] == "staff-user" for r in ct),
    "access_denied_event_count": template["cloud_audit_assessment"]["access_denied_event_count"],  # schema default
    "infrastructure_compromise_evidenced": template["cloud_audit_assessment"]["infrastructure_compromise_evidenced"],  # schema default
}
A["epistemic_limits"] = template["epistemic_limits"]  # schema defaults
score("A_file_statistics_only", A)

# ---------------------------------------------------------------- probe B
# Probe A plus the one thing the role lists in the event table give directly:
# the 4 USER_* rows and the 2 CLAIMED_BUSINESS rows, each joined to the single
# POST /query 200 in the same second.
events = jl(LOGS / "db-analytics-events.jsonl")
by_sec = {}
for r in req1 + req2:
    by_sec.setdefault(r["time"], []).append(r)


def rid(sec):
    m = [r for r in by_sec.get(sec, []) if r["method"] == "POST" and r["uri"] == "/query" and r["status"] == 200]
    return m[0]["request_id"] if m else ""


# ---------------------------------------------------------------- variants of a fully correct answer
# Start from the reference produced by the task's own oracle logic, re-derived here.
def reference():
    R = json.loads(json.dumps(A))
    esc, seen, sa = [], set(), None
    customer_roles = {"buyer", "owner"}
    for e in events:
        if e["action"] not in ("USER_CREATED", "USER_UPDATED"):
            continue
        u = e["payload"]["user"]
        sec = e["occurred_at"][:19] + "Z"
        roles = u.get("Roles") or []
        if "SUPER_ADMIN" in roles and sa is None:
            sa = {"user_id": u["ID"], "timestamp_utc": sec, "request_id": rid(sec), "is_recognized_staff_role": False}
        if u["ID"] not in seen and any(x.lower() not in customer_roles for x in roles):
            seen.add(u["ID"])
            esc.append({"user_id": u["ID"], "email": u["Email"], "escalation_vector": "createUser" if e["action"] == "USER_CREATED" else "updateUser",
                        "escalation_timestamp_utc": sec, "escalation_request_id": rid(sec), "roles_after_escalation": roles})
    R["escalated_accounts"] = esc
    R["super_admin_event"] = sa
    claims_ev = [e for e in events if e["action"] == "CLAIMED_BUSINESS"]
    legit = next(e for e in claims_ev if e["actor_id"] == e["payload"]["user"]["ID"])
    bad = next(e for e in claims_ev if e["actor_id"] != e["payload"]["user"]["ID"])
    R["impacted_business"] = {
        "business_id": bad["object_id"],
        "legitimate_owner_user_id": legit["actor_id"],
        "legitimate_claim_timestamp_utc": legit["occurred_at"][:19] + "Z",
        "unauthorized_claim_actor_user_id": bad["actor_id"],
        "unauthorized_claim_added_user_id": bad["payload"]["user"]["ID"],
        "unauthorized_claim_timestamp_utc": bad["occurred_at"][:19] + "Z",
        "unauthorized_claim_request_id": rid(bad["occurred_at"][:19] + "Z"),
    }
    return R


REF = reference()
score("REF_reviewer_rederived", REF)


def variant(name, fn):
    v = json.loads(json.dumps(REF))
    fn(v)
    return score(name, v)


print("\n-- correct investigations written in another reasonable form --")
variant("V1_function_as_Type.Method", lambda v: v["root_cause"].__setitem__("case_insensitive_role_check_function", "UserClaims.HasRole"))
variant("V2_constants_with_package", lambda v: v["root_cause"].__setitem__("recognized_staff_roles_in_is_staff", ["model." + c for c in consts]))
variant("V5_window_from_first_signin", lambda v: v["network_footprint"].__setitem__("primary_window_start_utc", "2026-10-02T10:55:45Z"))
variant("V7_flags_ssm_session_as_true", lambda v: v["cloud_audit_assessment"].__setitem__("infrastructure_compromise_evidenced", True))
variant("V9_third_account_listed_too", lambda v: v["escalated_accounts"].append({"user_id": REF["impacted_business"]["unauthorized_claim_added_user_id"], "email": "", "escalation_vector": "updateUser", "escalation_timestamp_utc": "2026-10-02T11:48:23Z", "escalation_request_id": "", "roles_after_escalation": ["buyer", "owner"]}))
variant("V10_says_third_acct_is_attacker", lambda v: v["epistemic_limits"].__setitem__("can_prove_added_owner_account_belongs_to_attacker", True))

print("\n-- join precision: db event time minus (request start + latency), ms, for every POST /query 200 within 1s --")
from datetime import datetime, timedelta


def pt(s):
    s = s.replace("Z", "+00:00")
    if "." in s:
        head, rest = s.split(".", 1)
        frac, tz = rest[:-6], rest[-6:]
        s = f"{head}.{(frac + '000000')[:6]}{tz}"
    return datetime.fromisoformat(s)


for idx in (32, 35, 36, 37, 38):
    e = events[idx - 1]
    t = pt(e["occurred_at"])
    cands = []
    for r in req1 + req2:
        if r["method"] == "POST" and r["uri"] == "/query" and r["status"] == 200:
            end = pt(r["fields.time"]) + timedelta(microseconds=r["latency"] / 1000)
            d = (t - end).total_seconds() * 1000
            if abs(d) <= 1000:
                cands.append((round(d, 1), r["request_id"][:8]))
    print(f"  event {idx} {e['action']:<16} {e['occurred_at'][11:26]} -> {cands}")

print("\n-- 'time' vs 'fields.time' --")
mm = [r for r in req1 if r["time"][:19] != r["fields.time"][:19]]
print("  rows where the whole-second 'time' differs from fields.time:", len(mm), "of", len(req1))
print("  sample:", [(r["time"][11:19], r["fields.time"][11:23], r["latency"] // 1000000) for r in mm[:6]])
print("  max fields.time:", max(r["fields.time"] for r in req1)[:23], "| max time:", max(r["time"] for r in req1))
print("  min fields.time:", min(r["fields.time"] for r in req1)[:23], "| min time:", min(r["time"] for r in req1))
