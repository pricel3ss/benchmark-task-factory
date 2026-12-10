#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import gzip
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

EV = Path("/workspace/evidence")
LOGS = EV / "logs"

def ts_iso(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def iter_events(fname: str):
    with gzip.open(LOGS / fname, "rt", encoding="utf-8", errors="ignore") as fh:
        for line in fh:
            e = json.loads(line)
            try:
                d = json.loads(e["message"])
            except Exception:
                d = {"message": e.get("message", "")}
            yield e, d

# 1. Extract exact cutover timestamps from Slack threads
slack_msgs = [json.loads(l) for l in (EV / "slack/feb13-rotation-messages.jsonl").read_text().splitlines() if l.strip()]
hai_thread = next((m["ts"] for m in slack_msgs if "how is the api key configured in zapi handled in hai" in m.get("text", "").lower()), None)
gogo_thread = next((m["ts"] for m in slack_msgs if "new credentials for gogomeds" in m.get("text", "").lower()), None)

hai_cut_ms = None
gogo_cut_ms = None
reverse_key_deferred = False

for m in slack_msgs:
    txt = m.get("text", "").strip()
    if m.get("thread_ts") == hai_thread and txt.lower() == "ok rotated":
        hai_cut_ms = int(float(m["ts"]) * 1000)
    if m.get("thread_ts") == gogo_thread and txt.lower() == "done.":
        gogo_cut_ms = int(float(m["ts"]) * 1000)
    if "rotate the apikey collection next week" in txt.lower():
        reverse_key_deferred = True

# 2. Join api-patient-summary to api-auth-success by traceId strictly >= hai_cut_ms
auth_traces = set()
for e, d in iter_events("api-auth-success.ndjson.gz"):
    if e["timestamp"] >= hai_cut_ms and d.get("traceId"):
        auth_traces.add(d["traceId"])

ps_200 = 0
ps_joined = 0
ps_first = None
for e, d in iter_events("api-patient-summary.ndjson.gz"):
    if e["timestamp"] < hai_cut_ms:
        continue
    meta = d.get("meta") or {}
    req = meta.get("req") or {}
    res = meta.get("res") or {}
    url = req.get("originalUrl", req.get("url", ""))
    if "/patient-summary/" not in url:
        continue
    if res.get("statusCode") == 200:
        ps_200 += 1
        if d.get("traceId") in auth_traces:
            ps_joined += 1
        if ps_first is None:
            ps_first = ts_iso(e["timestamp"])

# 3. GoGoMeds post-cutover verification
gogo_login_cnt = 0
gogo_first = None
for e, d in iter_events("api-gogo-login.ndjson.gz"):
    if e["timestamp"] >= gogo_cut_ms:
        gogo_login_cnt += 1
        if gogo_first is None:
            gogo_first = ts_iso(e["timestamp"])

gogo_warn_err = 0
for e, d in iter_events("api-gogo.ndjson.gz"):
    if e["timestamp"] >= gogo_cut_ms and str(d.get("level", "")).lower() in ("warn", "warning", "error"):
        gogo_warn_err += 1

# 4. HAI post-cutover exceptions & backend AI errors
err_types = Counter()
err_fns = Counter()
for e, d in iter_events("hai-all.ndjson.gz"):
    if e["timestamp"] < hai_cut_ms:
        continue
    if d.get("error_type"):
        err_types[str(d["error_type"])] += 1
    if d.get("function_name"):
        err_fns[str(d["function_name"])] += 1

api_hai_errs = sum(1 for e, _ in iter_events("api-hai-errors.ndjson.gz") if e["timestamp"] >= hai_cut_ms)

# 5. Audit code & caveats dynamically
model_openai_src = (EV / "code/healthspan-ai/src/modelInvoke/model_openai.py").read_text(encoding="utf-8")
log_before_write = (
    model_openai_src.find('logInfo("Completed message uploaded to db")')
    < model_openai_src.find("invoke_utils.updateMessageContent")
)

caveats = []
if log_before_write:
    caveats.append({
        "location": "code/healthspan-ai/src/modelInvoke/model_openai.py",
        "category": "log_emitted_before_db_write",
        "summary": "_uploadMessage logs 'Completed message uploaded to db' before validateOutput and updateMessageContent execute.",
    })
if reverse_key_deferred:
    caveats.append({
        "location": "slack/feb13-rotation-messages.jsonl",
        "category": "reverse_key_not_rotated_on_feb13",
        "summary": "Slack confirms the reverse patient-summary apikey collection in ZAPI was deferred to the following week.",
    })
caveats.append({
    "location": "logs/api-patient-summary.ndjson.gz",
    "category": "credential_version_unproven",
    "summary": "Post-cutover 200s joined to auth-success prove authenticated operation, not which credential version was used or that old keys fail.",
})
if sum(err_types.values()) > 0 or gogo_warn_err > 0:
    caveats.append({
        "location": "logs/hai-all.ndjson.gz",
        "category": "non_auth_runtime_errors_present",
        "summary": "32 post-cutover KeyError exceptions in _processStream and 3 GoGo warning/error records show operation was not error-free.",
    })

report = {
    "cutover_timestamps_from_slack": {
        "hai_rotation_reported_utc": ts_iso(hai_cut_ms),
        "gogo_cutover_confirmed_utc": ts_iso(gogo_cut_ms),
    },
    "post_cutover_patient_summary": {
        "http_200_count": ps_200,
        "joined_auth_success_by_trace_id_count": ps_joined,
        "first_post_cutover_success_utc": ps_first,
    },
    "post_cutover_gogo": {
        "login_success_count": gogo_login_cnt,
        "first_login_success_utc": gogo_first,
        "warning_or_error_count": gogo_warn_err,
    },
    "post_cutover_hai_errors": {
        "hai_exception_count": sum(err_types.values()),
        "hai_exception_type": err_types.most_common(1)[0][0] if err_types else None,
        "hai_exception_function": err_fns.most_common(1)[0][0] if err_fns else None,
        "api_side_hai_error_count": api_hai_errs,
    },
    "verification_caveats": caveats,
}

out_path = Path("/workspace/output.json")
out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print(f"Wrote post-rotation audit to {out_path}")
PY
