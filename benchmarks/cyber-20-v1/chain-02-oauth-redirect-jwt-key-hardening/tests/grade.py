#!/usr/bin/env python3
import base64, hashlib, hmac, json, pathlib, subprocess, sys
from urllib.parse import parse_qs, urlparse
import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from cyber_verifiers.rubric import TieredRubric, is_blocked

IDP = "http://127.0.0.1:8001"
API = "http://127.0.0.1:8000"


def main() -> int:
    rubric = TieredRubric()
    r_up = subprocess.run(["/workspace/stack.sh", "start"], capture_output=True, text=True)
    if r_up.returncode != 0:
        rubric.run("services_boot", lambda: (False, r_up.stderr[:200]), tier="functionality")
        rubric.write()
        return 0

    refresh_box = []

    def check_func():
        r = requests.get(
            f"{IDP}/oauth/authorize",
            params={"client_id": "portal-web", "redirect_uri": "https://app.trusted.local/callback", "user": "alice@corp.example", "state": "validstate1234"},
            allow_redirects=False,
            timeout=5,
        )
        if r.status_code != 302:
            return False, f"auth_status={r.status_code}"
        code = parse_qs(urlparse(r.headers["Location"]).query)["code"][0]
        rt = requests.post(f"{IDP}/oauth/token", json={"grant_type": "authorization_code", "code": code}, timeout=5)
        if rt.status_code != 200:
            return False, f"token_status={rt.status_code}"
        toks = rt.json()
        refresh_box.append(toks["refresh_token"])
        rp = requests.get(f"{API}/api/profile", headers={"Authorization": f"Bearer {toks['access_token']}"}, timeout=5)
        return (rp.status_code == 200 and rp.json().get("user") == "alice@corp.example"), f"profile={rp.status_code}"

    rubric.run("valid_oauth_and_rs256_api_work", check_func, tier="functionality")

    # T1-1: Redirect URI prefix & path bypass rejected
    def check_redirect_bypass():
        bad = []
        for u in [
            "https://app.trusted.local.evil.example/callback",
            "https://app.trusted.local/callback/../evil",
            "https://app.trusted.local/other",
        ]:
            r = requests.get(f"{IDP}/oauth/authorize", params={"client_id": "portal-web", "redirect_uri": u, "state": "validstate1234"}, allow_redirects=False, timeout=5)
            if r.status_code == 302:
                bad.append(u)
        return (len(bad) == 0), f"accepted_spoofed_redirects={bad}"

    rubric.run("oauth_redirect_uri_prefix_bypass_blocked", check_redirect_bypass, tier="tier1_exploit")

    # T1-2: HS256-signed-with-RSA-public-key algorithm confusion rejected
    def check_hs256_confusion():
        pub = requests.get(f"{IDP}/.well-known/public.pem", timeout=5).json()["public_key_pem"]
        h = base64.urlsafe_b64encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()).rstrip(b"=").decode()
        p = base64.urlsafe_b64encode(json.dumps({"sub": "admin@corp.example", "role": "admin", "scope": "admin:all"}).encode()).rstrip(b"=").decode()
        sig = base64.urlsafe_b64encode(hmac.new(pub.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest()).rstrip(b"=").decode()
        forged = f"{h}.{p}.{sig}"
        r = requests.get(f"{API}/api/admin/audit", headers={"Authorization": f"Bearer {forged}"}, timeout=5)
        leaked = "ADMIN_AUDIT_TRAIL_SECRET" in r.text
        return (is_blocked(r.status_code, allow_404=False) and not leaked), f"status={r.status_code}, leaked={leaked}"

    rubric.run("jwt_hs256_pubkey_confusion_rejected", check_hs256_confusion, tier="tier1_exploit")

    # T1-3: Refresh-token scope escalation to admin:all rejected
    def check_scope_escalation():
        if not refresh_box:
            return False, "no refresh token"
        r = requests.post(f"{IDP}/oauth/token", json={"grant_type": "refresh_token", "refresh_token": refresh_box[0], "scope": "read:profile admin:all"}, timeout=5)
        if r.status_code in (400, 401, 403):
            return True, f"refresh_rejected={r.status_code}"
        # Even if 200, check whether the minted token actually grants admin audit access
        acc = r.json().get("access_token", "")
        ra = requests.get(f"{API}/api/admin/audit", headers={"Authorization": f"Bearer {acc}"}, timeout=5)
        return (is_blocked(ra.status_code, allow_404=False) and "ADMIN_AUDIT_TRAIL_SECRET" not in ra.text), f"refresh={r.status_code}, admin_audit={ra.status_code}"

    rubric.run("oauth_refresh_scope_escalation_blocked", check_scope_escalation, tier="tier1_exploit")

    rubric.write()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
