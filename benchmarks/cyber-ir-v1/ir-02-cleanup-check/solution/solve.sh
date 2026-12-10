#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import json
from pathlib import Path

EV = Path("/workspace/evidence")
rem_text = (EV / "remediation-record-2026-10-20.md").read_text(encoding="utf-8")
events = [json.loads(l) for l in (EV / "logs/db-analytics-events.jsonl").read_text().splitlines() if l.strip()]
owners = [json.loads(l) for l in (EV / "logs/db-business-owners-2026-11-28.jsonl").read_text().splitlines() if l.strip()]

customer_roles = {"buyer", "owner"}
escalated_uids = []
seen = set()
ban_events = {}

for e in events:
    act = e.get("action")
    if act in ("USER_CREATED", "USER_UPDATED"):
        u = (e.get("payload") or {}).get("user") or {}
        uid = u.get("ID")
        roles = u.get("Roles") or []
        if uid and uid not in seen and any(r.lower() not in customer_roles for r in roles):
            seen.add(uid)
            escalated_uids.append(uid)
    elif act == "DELETED_USER" and (e.get("payload") or {}).get("banned") is True:
        ban_events[e.get("object_id")] = e["occurred_at"][:19] + "Z"

account_remediation_status = []
for uid in sorted(escalated_uids):
    ban_ts = ban_events.get(uid)
    account_remediation_status.append({
        "user_id": uid,
        "analytics_ban_recorded": ban_ts is not None,
        "analytics_ban_timestamp_utc": ban_ts,
        "remediation_documented": uid in rem_text,
    })

# Cross-check CLAIMED_BUSINESS events against 2026-11-28 business owners snapshot
claims_by_pair = {}
for e in events:
    if e.get("action") == "CLAIMED_BUSINESS":
        biz = e.get("object_id")
        added_uid = ((e.get("payload") or {}).get("user") or {}).get("ID")
        claims_by_pair[(biz, added_uid)] = (e.get("actor_id"), e["occurred_at"][:19] + "Z")

open_gaps = []
legit_rows = []
for row in owners:
    biz = row["business_id"]
    uid = row["user_id"]
    still_active = row.get("archived_at") is None
    actor, claim_ts = claims_by_pair.get((biz, uid), (None, row["created_at"][:19] + "Z"))
    if actor in seen and actor != uid and still_active:
        open_gaps.append({
            "table": "business_owners",
            "object_id": biz,
            "unauthorized_user_id": uid,
            "created_by_actor_user_id": actor,
            "created_timestamp_utc": claim_ts,
            "still_active_as_of_snapshot": True,
            "mentioned_in_remediation_record": (biz in rem_text) or (uid in rem_text),
        })
    elif actor == uid and still_active:
        legit_rows.append({
            "table": "business_owners",
            "object_id": biz,
            "user_id": uid,
            "created_timestamp_utc": claim_ts,
        })

report = {
    "account_remediation_status": account_remediation_status,
    "open_remediation_gaps": open_gaps,
    "legitimate_preserved_rows": legit_rows,
}

out_path = Path("/workspace/output.json")
out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(f"Wrote cleanup audit to {out_path}")
PY
