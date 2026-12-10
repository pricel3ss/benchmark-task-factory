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

# 1. Extract recognized staff roles from IsStaff()
claims_src = (CODE / "graph/model/auth/user_claims.go").read_text(encoding="utf-8")
m = re.search(r"func\s+\([^)]+\)\s+IsStaff\(\)\s+bool\s*\{([\s\S]*?)\}", claims_src)
staff_consts = re.findall(r"model\.(Role[A-Za-z0-9]+)\)", m.group(1)) if m else []
recognized_staff = {re.sub(r"^Role", "", c).upper() for c in staff_consts}
customer_roles = {"BUYER", "OWNER"}

# 2. Load gateway logs with start + latency
def parse_iso(s: str) -> float:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()

reqs = [json.loads(l) for l in (LOGS / "api-gateway-requests-2026-10-02-part1.jsonl").read_text().splitlines() if l.strip()]
post_200 = []
for r in reqs:
    if r.get("method") == "POST" and r.get("uri") == "/query" and r.get("status") == 200:
        st = parse_iso(r["fields.time"])
        en = st + float(r.get("latency", 0)) / 1e9
        post_200.append((st, en, r["request_id"]))

def match_rid(occurred_at: str):
    ev_t = parse_iso(occurred_at)
    best, best_d = None, 1e9
    for st, en, rid in post_200:
        if st - 0.05 <= ev_t <= en + 0.05:
            d = abs(en - ev_t)
            if d < best_d:
                best_d, best = d, rid
    return best

# 3. Scan DB events for first recognized staff-role acquisition per account
events = [json.loads(l) for l in (LOGS / "db-analytics-events.jsonl").read_text().splitlines() if l.strip()]
first_esc = {}
for e in events:
    act = e.get("action")
    if act not in ("USER_CREATED", "USER_UPDATED"):
        continue
    u = (e.get("payload") or {}).get("user") or {}
    uid = u.get("ID")
    roles = u.get("Roles") or []
    if uid and uid not in first_esc and any(r.upper() in recognized_staff for r in roles):
        first_esc[uid] = {
            "vector": "createUser" if act == "USER_CREATED" else "updateUser",
            "request_id": match_rid(e["occurred_at"]),
        }

# 4. Triage all 4 accounts from production CSV
triage = []
with open(LOGS / "production-staff-accounts-2026-10-20.csv", newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        uid = row["user_id"].strip()
        roles = [r.strip() for r in row["roles"].split(",") if r.strip()]
        has_upper = any(r != r.lower() for r in roles)
        unrec = [r for r in roles if r.upper() not in customer_roles and r.upper() not in recognized_staff]
        esc = first_esc.get(uid)
        triage.append({
            "user_id": uid,
            "classification": "confirmed_self_escalated" if esc else "requires_staff_confirmation",
            "has_db_role_change_event": esc is not None,
            "escalation_vector": esc["vector"] if esc else None,
            "escalation_request_id": esc["request_id"] if esc else None,
            "has_uppercase_role_casing_anomaly": has_upper,
            "unrecognized_roles": unrec,
        })

out = Path("/workspace/output.json")
out.write_text(json.dumps({"account_triage": triage}, indent=2) + "\n", encoding="utf-8")
print(f"Wrote account triage to {out}")
PY
