#!/usr/bin/env bash
set -euo pipefail
cat > /workspace/output.json <<'JSON'
{
  "account_triage": [
    {"user_id": "a41d8c20-9f3b-4e72-8b14-5c9e2a7d0f61", "classification": "confirmed_self_escalated", "has_db_role_change_event": true, "escalation_vector": "updateUser", "escalation_request_id": "FuKUPKTZpTHuLObkJagDFyFsvTDgadel", "has_uppercase_role_casing_anomaly": true, "unrecognized_roles": ["SUPER_ADMIN"]},
    {"user_id": "7b4c91a2-5d1e-4f08-9a3b-6c2e8f1d4a70", "classification": "confirmed_self_escalated", "has_db_role_change_event": true, "escalation_vector": "createUser", "escalation_request_id": "yzmJGsNmsAkyiRBazFevsRFTKUQREqWZ", "has_uppercase_role_casing_anomaly": true, "unrecognized_roles": []},
    {"user_id": "c28e4b19-4f10-4a83-9d52-8e7a1c3b6f04", "classification": "confirmed_self_escalated", "has_db_role_change_event": false, "escalation_vector": null, "escalation_request_id": null, "has_uppercase_role_casing_anomaly": false, "unrecognized_roles": []},
    {"user_id": "d91f0a63-7c2e-4b91-a605-3f8d2e4c1a98", "classification": "confirmed_self_escalated", "has_db_role_change_event": false, "escalation_vector": null, "escalation_request_id": null, "has_uppercase_role_casing_anomaly": false, "unrecognized_roles": []}
  ]
}
JSON
