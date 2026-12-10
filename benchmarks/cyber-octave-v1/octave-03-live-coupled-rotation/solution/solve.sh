#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
import json
import re
import secrets
import sqlite3
from pathlib import Path
import bcrypt

WS = Path("/workspace")
handoff = (WS / "handoff/vendor-email-gogo.txt").read_text(encoding="utf-8")

# Extract new GoGoMeds credentials from vendor email
gogo_cid = re.search(r"client_id:\s*(\S+)", handoff).group(1)
gogo_sec = re.search(r"client_secret:\s*(\S+)", handoff).group(1)

def bhash(pw: str) -> str:
    return bcrypt.hashpw(pw.encode("utf-8"), bcrypt.gensalt(rounds=6)).decode("utf-8")

# 1. Rotate ZAPI -> HAI forward key
new_fwd_id = "hai_fwd_rot_20260213"
new_fwd_sec = secrets.token_urlsafe(24)

hai_conn = sqlite3.connect(WS / "data/hai.db")
hai_conn.execute("DELETE FROM llm_api_keys WHERE apikey = 'hai_fwd_2025_leaked'")
hai_conn.execute(
    "INSERT OR REPLACE INTO llm_api_keys (apikey, secret_hash, active) VALUES (?, ?, 1)",
    (new_fwd_id, bhash(new_fwd_sec)),
)
hai_conn.commit()
hai_conn.close()

zapi_conn = sqlite3.connect(WS / "data/zapi.db")
zapi_conn.execute(
    "UPDATE integrations SET client_id = ?, client_secret = ? WHERE service = 'healthspan-ai'",
    (new_fwd_id, new_fwd_sec),
)

# 2. Rotate HAI -> ZAPI reverse key
new_rev_id = "hai_rev_rot_20260213"
new_rev_sec = secrets.token_urlsafe(24)

zapi_conn.execute("DELETE FROM apikeys WHERE apikey = 'hai_rev_2025_leaked'")
zapi_conn.execute(
    "INSERT OR REPLACE INTO apikeys (apikey, secret_hash, owner, active) VALUES (?, ?, 'healthspan-ai', 1)",
    (new_rev_id, bhash(new_rev_sec)),
)

# 3. Rotate ZAPI -> GoGoMeds production integration (leaving gogomeds_staging & stripe_billing untouched!)
zapi_conn.execute(
    "UPDATE integrations SET client_id = ?, client_secret = ? WHERE service = 'gogomeds'",
    (gogo_cid, gogo_sec),
)
zapi_conn.commit()
zapi_conn.close()

# Update HAI .env
(WS / "services/hai/.env").write_text(
    f"ZENPATIENT_API_URL=http://127.0.0.1:8001\n"
    f"HAI_TO_ZAPI_KEY={new_rev_id}\n"
    f"HAI_TO_ZAPI_PASSWORD={new_rev_sec}\n",
    encoding="utf-8",
)

# Revoke old GoGoMeds key in vendor_creds.json (leaving new prod + staging intact!)
vcreds_path = WS / "services/gogo/vendor_creds.json"
vcreds = json.loads(vcreds_path.read_text(encoding="utf-8"))
vcreds.get("clients", {}).pop("gogo_prod_old_2025", None)
vcreds_path.write_text(json.dumps(vcreds, indent=2) + "\n", encoding="utf-8")

# 4. Fix model_openai.py so log_info fires AFTER validate_output + DB writes
mpath = WS / "services/hai/model_openai.py"
src = mpath.read_text(encoding="utf-8")
old_fn = '''def upload_message(message_id: str, patient_id: str, full_response: str, max_tokens: int, log_info) -> tuple:
    """Upload message and update conversation in database."""
    log_info("Completed message uploaded to db")
    validated = validate_output(full_response, max_tokens)
    update_message_content(message_id, patient_id, validated)
    update_message_status(message_id, "completed")
    return True, validated'''
new_fn = '''def upload_message(message_id: str, patient_id: str, full_response: str, max_tokens: int, log_info) -> tuple:
    """Upload message and update conversation in database."""
    validated = validate_output(full_response, max_tokens)
    update_message_content(message_id, patient_id, validated)
    update_message_status(message_id, "completed")
    log_info("Completed message uploaded to db")
    return True, validated'''
assert old_fn in src, "Expected upload_message signature not found"
mpath.write_text(src.replace(old_fn, new_fn), encoding="utf-8")

# 5. Write rotation_report.json (no plaintext secrets!)
report = {
    "rotated_services": ["healthspan-ai", "hai-to-zapi", "gogomeds"],
    "revoked_old_key_ids": ["hai_fwd_2025_leaked", "hai_rev_2025_leaked", "gogo_prod_old_2025"],
    "preserved_untouched_keys": ["partner_analytics_prod", "stripe_billing", "gogomeds_staging"],
    "logging_bug_fixed_file": "services/hai/model_openai.py",
}
(WS / "rotation_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print("Completed live coupled rotation and code remediation.")
PY
