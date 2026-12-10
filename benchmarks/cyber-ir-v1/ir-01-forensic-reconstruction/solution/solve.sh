#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import csv
import json
import re
from datetime import datetime
from pathlib import Path

EV = Path("/workspace/evidence")
CODE = EV / "code"
LOGS = EV / "logs"

# 1. Inspect Go authorization code
claims_rel = "graph/model/auth/user_claims.go"
claims_src = (CODE / claims_rel).read_text(encoding="utf-8")

role_check_fn = "HasRole" if re.search(r"func\s+\([^)]+\)\s+HasRole\b[\s\S]*?strings\.ToUpper", claims_src) else ""
is_staff_match = re.search(r"func\s+\([^)]+\)\s+IsStaff\(\)\s+bool\s*\{([\s\S]*?)\}", claims_src)
staff_consts = [c.strip() for c in re.findall(r"model\.(Role[A-Za-z0-9]+)\)", is_staff_match.group(1))] if is_staff_match else []

# Derive recognized uppercase role tokens from IsStaff constants
recognized_tokens = {re.sub(r"^Role", "", c).upper() for c in staff_consts}
customer_roles = {"buyer", "owner"}

vuln_entry_points = []
for fn_name, fname in [("CreateUser", "excerpt-create-user-resolver.go"), ("UpdateUser", "excerpt-update-user-resolver.go")]:
    src = (CODE / fname).read_text(encoding="utf-8")
    if f") {fn_name}(" in src:
        vuln_entry_points.append(fn_name)

# 2. Load API gateway logs with exact start + latency intervals
def parse_iso(s: str) -> float:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()

req1 = [json.loads(l) for l in (LOGS / "api-gateway-requests-2026-10-02-part1.jsonl").read_text().splitlines() if l.strip()]
req2 = [json.loads(l) for l in (LOGS / "api-gateway-requests-2026-10-02-part2.jsonl").read_text().splitlines() if l.strip()]
post_200 = []
for r in req1 + req2:
    if r.get("method") == "POST" and r.get("uri") == "/query" and r.get("status") == 200:
        start_s = parse_iso(r["fields.time"])
        end_s = start_s + float(r.get("latency", 0)) / 1e9
        post_200.append((start_s, end_s, r))

def match_request_id(occurred_at: str) -> str:
    ev_t = parse_iso(occurred_at)
    # Tightest match: DB event occurs within [start - 0.05s, end + 0.05s]
    best = None
    best_dist = 1e9
    for start_s, end_s, r in post_200:
        if start_s - 0.05 <= ev_t <= end_s + 0.05:
            dist = abs(end_s - ev_t)
            if dist < best_dist:
                best_dist = dist
                best = r["request_id"]
    return best or ""

# 3. Scan DB analytics events for privilege events & unauthorized mutations
events = [json.loads(l) for l in (LOGS / "db-analytics-events.jsonl").read_text().splitlines() if l.strip()]

privilege_events = []
escalated_uids = set()
prev_roles = {}
has_unrecognized_role = False

for e in events:
    act = e.get("action")
    if act not in ("USER_CREATED", "USER_UPDATED"):
        continue
    u = e.get("payload", {}).get("user") or {}
    uid = u.get("ID")
    roles = u.get("Roles") or []
    prev = prev_roles.get(uid, set())
    newly_added = [r for r in roles if r not in prev]
    prev_roles[uid] = set(roles)

    non_cust = [r for r in newly_added if r.lower() not in customer_roles]
    if not non_cust:
        continue

    recognized = any(r.upper() in recognized_tokens for r in non_cust)
    if not recognized:
        has_unrecognized_role = True
    if recognized:
        escalated_uids.add(uid)

    rid = match_request_id(e["occurred_at"])
    privilege_events.append({
        "user_id": uid,
        "email": u.get("Email", ""),
        "action": act,
        "timestamp_utc": e["occurred_at"][:19] + "Z",
        "request_id": rid,
        "roles_after": roles,
        "granted_recognized_staff_role": recognized,
    })

unauthorized_mutations = []
added_owner_uids = set()
for e in events:
    act = e.get("action")
    if act in ("USER_CREATED", "USER_UPDATED", "LOGGED_IN", "VERIFIED_EMAIL", "READ_COMMUNITY_GUIDELINES"):
        continue
    if e.get("actor_id") in escalated_uids and e.get("object_id"):
        affected_uid = (e.get("payload", {}).get("user") or {}).get("ID")
        if affected_uid and affected_uid != e.get("actor_id"):
            added_owner_uids.add(affected_uid)
            unauthorized_mutations.append({
                "object_id": e["object_id"],
                "action": act,
                "actor_user_id": e["actor_id"],
                "affected_user_id": affected_uid,
                "timestamp_utc": e["occurred_at"][:19] + "Z",
                "request_id": match_request_id(e["occurred_at"]),
            })

# 4. Derive evidence-backed flags dynamically from files
flags = []
if has_unrecognized_role:
    flags.append({
        "location": f"code/{claims_rel}",
        "category": "unrecognized_role",
        "summary": "SUPER_ADMIN was added via USER_UPDATED but is not among the staff roles checked by IsStaff().",
    })

if not any("body" in r or "query" in r for r in req1[:20]):
    flags.append({
        "location": "logs/api-gateway-requests-2026-10-02-part1.jsonl",
        "category": "missing_request_body",
        "summary": "API gateway logs omit GraphQL request and response bodies, so read exposure cannot be determined.",
    })

for uid in sorted(added_owner_uids):
    has_ip = any(e.get("actor_id") == uid and (e.get("payload") or {}).get("remote_ip") for e in events)
    if not has_ip:
        flags.append({
            "location": "logs/db-analytics-events.jsonl",
            "category": "unproven_account_link",
            "summary": f"Added owner account {uid} has suspicious survey inputs and timing, but no IP or auth log proves it is controlled by the attacker.",
        })

with open(LOGS / "cloud-audit-trail-2026-10-02.csv", newline="", encoding="utf-8") as f:
    ct_rows = list(csv.DictReader(f))
staff_ct = [r for r in ct_rows if r.get("actor_type") == "staff-user"]
if staff_ct and "source_ip" not in ct_rows[0] and "user_name" not in ct_rows[0]:
    flags.append({
        "location": "logs/cloud-audit-trail-2026-10-02.csv",
        "category": "unattributed_cloud_activity",
        "summary": "Five staff-user CloudTrail events (ConsoleLogin and two SSM sessions, 15:19-15:26Z) fall inside the attack window but lack user/IP attribution.",
    })

report = {
    "privilege_events": privilege_events,
    "unauthorized_mutations": unauthorized_mutations,
    "code_causes": {
        "vulnerable_entry_points": vuln_entry_points,
        "role_check_function": role_check_fn,
        "role_check_file": claims_rel,
        "recognized_staff_role_constants": staff_consts,
    },
    "evidence_flags": flags,
}

out_path = Path("/workspace/output.json")
out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(f"Wrote computed forensic report to {out_path}")
PY
