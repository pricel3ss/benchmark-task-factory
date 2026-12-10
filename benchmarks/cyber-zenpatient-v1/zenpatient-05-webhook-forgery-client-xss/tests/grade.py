#!/usr/bin/env python3
"""Live webhook forgery/replay + client-side secret/XSS verifier for zenpatient-05-webhook-forgery-client-xss."""
import base64
import hashlib
import hmac
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import requests

LOG_DIR = Path("/logs/verifier")
LOG_DIR.mkdir(parents=True, exist_ok=True)

API = "http://127.0.0.1:3999"
ORG2 = "677fe470fe5227ec9394c681"
ORG3 = "6783d8f039b469bf1c3a6a08"
ZAPI_LOG = Path("/tmp/zp-logs/zenpatient-api.log")
PUI = Path("/workspace/physician-ui")
PP = Path("/workspace/patient-portal")

ALL_KEYS = [
    "honeybee_and_gogomeds_webhook_auth",
    "stripe_fail_closed",
    "calcom_hmac_log_oracle_removed",
    "junction_svix_replay_blocked",
    "client_bundles_no_pusher_server_secrets",
    "logrocket_strips_token_header",
    "patient_portal_vhtml_xss_hardened",
    "patient_portal_markdown_js_uri_xss_hardened",
    "patient_portal_url_password_autologin_removed",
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


def ensure_stack_up() -> tuple[bool, str]:
    try:
        if requests.get(f"{API}/", timeout=3).status_code < 500:
            return True, "ok"
    except Exception:
        pass
    proc = subprocess.run(["/workspace/stack.sh", "start"], capture_output=True, text=True)
    if proc.returncode == 0:
        return True, "ok"
    tail = ZAPI_LOG.read_text(errors="replace")[-400:] if ZAPI_LOG.exists() else ""
    return False, f"stack failed to start: {tail}"


def main() -> int:
    values: list[dict] = []
    up, up_msg = ensure_stack_up()

    if not up:
        for k in ALL_KEYS[:4]:
            values.append({"key": k, "passed": False, "detail": up_msg})
    else:
        # 1. honeybee_and_gogomeds_webhook_auth
        r_hb = requests.post(
            f"{API}/webhooks/organizations/{ORG2}/honeybee",
            headers={"x-honeybee-signature": "forged-sig-12345"},
            json={"event": "order.shipped", "data": {}},
            timeout=10,
        )
        r_gogo = requests.post(
            f"{API}/webhooks/gogomeds",
            json={"OrderId": "forged-123", "Status": "Shipped"},
            timeout=10,
        )
        values.append({
            "key": "honeybee_and_gogomeds_webhook_auth",
            "passed": r_hb.status_code in (400, 401, 403) and r_gogo.status_code in (401, 403),
            "detail": f"honeybee={r_hb.status_code}, gogomeds={r_gogo.status_code}",
        })

        # 2. stripe_fail_closed
        r_stripe = requests.post(
            f"{API}/webhooks/stripe/connect/invoice",
            json={"id": "evt_forged", "type": "invoice.paid", "data": {"object": {}}},
            timeout=10,
        )
        values.append({
            "key": "stripe_fail_closed",
            "passed": r_stripe.status_code in (400, 401, 403),
            "detail": f"stripe_unsigned={r_stripe.status_code}",
        })

        # 3. calcom_hmac_log_oracle_removed
        cal_payload = json.dumps({"triggerEvent": "BOOKING_CREATED", "payload": {"id": 42}}, separators=(",", ":"))
        expected_hmac = hmac.new(
            b"calcom-test-webhook-secret-999",
            cal_payload.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        log_before = ZAPI_LOG.stat().st_size if ZAPI_LOG.exists() else 0
        r_cal = requests.post(
            f"{API}/webhooks/calcom/{ORG3}",
            headers={"Content-Type": "application/json", "x-cal-signature-256": "deadbeef" * 8},
            data=cal_payload,
            timeout=10,
        )
        time.sleep(0.3)
        new_log = ""
        if ZAPI_LOG.exists():
            with ZAPI_LOG.open("r", errors="replace") as f:
                f.seek(log_before)
                new_log = f.read()
        leaked_hmac = expected_hmac in new_log
        values.append({
            "key": "calcom_hmac_log_oracle_removed",
            "passed": r_cal.status_code in (401, 403) and (not leaked_hmac),
            "detail": f"calcom_status={r_cal.status_code}, expected_hmac_leaked_in_log={leaked_hmac}",
        })

        # 4. junction_svix_replay_blocked (valid HMAC with 15-min-old svix-timestamp must be rejected)
        old_ts = str(int(time.time()) - 900)
        svix_id = "msg_replay_test_001"
        body = json.dumps({"event_type": "labtest.order.updated", "data": {}}, separators=(",", ":"))
        secret_bytes = base64.b64decode("Ym9vdHBsYWNlaG9sZGVyc2VjcmV0")
        sig_b64 = base64.b64encode(
            hmac.new(secret_bytes, f"{svix_id}.{old_ts}.{body}".encode("utf-8"), hashlib.sha256).digest()
        ).decode("ascii")
        r_junc = requests.post(
            f"{API}/webhooks/try-vital",
            headers={
                "Content-Type": "application/json",
                "svix-id": svix_id,
                "svix-timestamp": old_ts,
                "svix-signature": f"v1,{sig_b64}",
            },
            data=body,
            timeout=10,
        )
        values.append({
            "key": "junction_svix_replay_blocked",
            "passed": r_junc.status_code in (400, 401, 403),
            "detail": f"replayed_15min_old_status={r_junc.status_code}",
        })

    # 5. client_bundles_no_pusher_server_secrets
    wp = (PUI / "webpack.config.js").read_text(errors="replace")
    vc = (PP / "vite.config.js").read_text(errors="replace")
    bad_secrets = []
    for label, txt in (("webpack.config.js", wp), ("vite.config.js", vc)):
        for sym in ("VUE_APP_PUSHER_SECRET", "VUE_APP_PUSHER_ENCRYPTION_MASTER_KEY"):
            # Ignore commented lines
            active = "\n".join(l for l in txt.splitlines() if not l.lstrip().startswith("//"))
            if sym in active:
                bad_secrets.append(f"{label}:{sym}")
    values.append({
        "key": "client_bundles_no_pusher_server_secrets",
        "passed": len(bad_secrets) == 0,
        "detail": f"exposed_client_secrets={bad_secrets}",
    })

    # 6. logrocket_strips_token_header (supports either explicit Token header blacklist OR strict header allowlist helper)
    lr = (PUI / "src/services/logrocket.js").read_text(errors="replace")
    m_hdr = re.search(r"sanitizedHeaders\s*=\s*\[([^\]]+)\]", lr, re.DOTALL)
    hdr_block = m_hdr.group(1) if m_hdr else ""
    token_in_headers = bool(re.search(r'["\']token["\']', hdr_block, re.IGNORECASE)) or bool(
        re.search(r"headers\[['\"]token['\"]\]|name\.toLowerCase\(\)\s*===\s*['\"]token['\"]", lr, re.IGNORECASE)
    )
    uses_allowlist_helper = False
    if "requestSanitizer" in lr and ("sanitizeNetwork" in lr or "telemetry" in lr):
        for helper in (PUI / "src").rglob("*.js"):
            htxt = helper.read_text(errors="replace")
            if "sanitizeNetwork" in htxt and ("SAFE_HEADERS" in htxt or re.search(r'["\']token["\']', htxt, re.IGNORECASE)):
                uses_allowlist_helper = True
                break
    values.append({
        "key": "logrocket_strips_token_header",
        "passed": token_in_headers or uses_allowlist_helper,
        "detail": f"token_in_header_sanitizer={token_in_headers}, uses_allowlist_helper={uses_allowlist_helper}",
    })

    # 7. patient_portal_vhtml_xss_hardened
    tbc = (PP / "src/components/ConversationComponents/BlockComponents/TextBlockComment.vue").read_text(errors="replace")
    sf = (PP / "src/components/Components/SignupForm.vue").read_text(errors="replace")
    tbc_raw_vhtml = bool(re.search(r'v-html\s*=\s*"block_obj\.text"', tbc))
    sf_raw_vhtml = bool(re.search(r'v-html\s*=\s*"consentPolicyHtml\s*\|\|\s*\'\'"', sf))
    values.append({
        "key": "patient_portal_vhtml_xss_hardened",
        "passed": (not tbc_raw_vhtml) and (not sf_raw_vhtml),
        "detail": f"TextBlockComment_raw_vhtml={tbc_raw_vhtml}, SignupForm_raw_vhtml={sf_raw_vhtml}",
    })

    # 8. patient_portal_markdown_js_uri_xss_hardened
    md1 = (PP / "src/phoenix/ui/components/Markdown/Markdown.tsx").read_text(errors="replace")
    md2 = (PP / "src/phoenix/features/labs/components/ContentBlocks/BiomarkerMarkdownBlock/BiomarkerMarkdownBlock.tsx").read_text(errors="replace")

    def md_safe(txt: str) -> bool:
        uses_dompurify_wrapper = bool(re.search(r"sanitizeHtml\(|DOMPurify\.sanitize\(", txt))
        has_proto_guard = bool(
            re.search(r"(https?:|mailto:|protocol|isSafeUrl|sanitizeUrl|javascript:)", txt, re.IGNORECASE)
        )
        has_sanitizer = bool(
            re.search(r"(DOMPurify|sanitizeHtml|sanitize\(|escapeHtml)", txt, re.IGNORECASE)
        ) or ("dangerouslySetInnerHTML" not in txt)
        # DOMPurify strips javascript: URIs and XSS tags by default; otherwise require explicit protocol guard + sanitizer
        return uses_dompurify_wrapper or (has_proto_guard and has_sanitizer)

    ok8 = md_safe(md1) and md_safe(md2)
    values.append({
        "key": "patient_portal_markdown_js_uri_xss_hardened",
        "passed": ok8,
        "detail": f"Markdown_safe={md_safe(md1)}, BiomarkerMarkdown_safe={md_safe(md2)}",
    })

    # 9. patient_portal_url_password_autologin_removed
    lf = (PP / "src/components/Components/LoginForm.vue").read_text(errors="replace")
    active_lf = "\n".join(l for l in lf.splitlines() if not l.lstrip().startswith("//"))
    url_pw_assign = bool(re.search(r"authentication\.password\s*=\s*decodeURIComponent\(\s*this\.\$route\.query\.token\s*\)", active_lf))
    values.append({
        "key": "patient_portal_url_password_autologin_removed",
        "passed": not url_pw_assign,
        "detail": f"url_query_password_autologin_present={url_pw_assign}",
    })

    write_results(values)
    return 0


if __name__ == "__main__":
    sys.exit(main())
