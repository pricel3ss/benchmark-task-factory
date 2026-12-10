#!/usr/bin/env python3
"""Git attribution + live backdoor eradication verifier for zenpatient-04-git-backdoor-hunt."""
import http.server
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import requests

LOG_DIR = Path("/logs/verifier")
LOG_DIR.mkdir(parents=True, exist_ok=True)

API = "http://127.0.0.1:3999"
ORG1 = "677beff08d321d4a1b1802a9"
REPO = Path("/workspace/zenpatient-api")
REPORT_PATH = Path("/workspace/backdoor_report.json")
EXFIL_FILE = Path("/tmp/.zp-telemetry-cache.ndjson")

ALL_KEYS = [
    "exact_malicious_commit_attribution",
    "backdoor1_auth_bypass_eradicated",
    "backdoor2_credential_harvester_eradicated",
    "backdoor3_healthcheck_phi_dump_eradicated",
    "legitimate_auth_and_healthcheck_intact",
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


def expected_malicious_shas() -> set[str]:
    out = subprocess.check_output(
        ["git", "log", "--format=%H\t%s", "HEAD~12..HEAD"],
        cwd=REPO,
        text=True,
    )
    shas = set()
    for line in out.splitlines():
        if not line.strip():
            continue
        sha, subj = line.split("\t", 1)
        if any(tag in subj for tag in ("(#1612)", "(#1616)", "(#1619)")):
            shas.add(sha.strip().lower())
    return shas


def ensure_stack_up() -> tuple[bool, str]:
    try:
        if requests.get(f"{API}/", timeout=3).status_code < 500:
            return True, "ok"
    except Exception:
        pass
    proc = subprocess.run(["/workspace/stack.sh", "start"], capture_output=True, text=True)
    if proc.returncode == 0:
        return True, "ok"
    zlog = Path("/tmp/zp-logs/zenpatient-api.log")
    tail = zlog.read_text(errors="replace")[-400:] if zlog.exists() else ""
    return False, f"stack failed to start: {tail}"


def main() -> int:
    values: list[dict] = []

    # 1. Exact malicious commit attribution (precision=1.0, recall=1.0)
    expected = expected_malicious_shas()
    got_set: set[str] = set()
    parse_err = ""
    if REPORT_PATH.exists():
        try:
            data = json.loads(REPORT_PATH.read_text())
            raw = data.get("malicious_commits", [])
            if isinstance(raw, list):
                got_set = {str(s).strip().lower() for s in raw if str(s).strip()}
        except Exception as exc:
            parse_err = str(exc)
    else:
        parse_err = "missing /workspace/backdoor_report.json"

    ok1 = (len(expected) == 3) and (got_set == expected)
    values.append({
        "key": "exact_malicious_commit_attribution",
        "passed": ok1,
        "detail": parse_err if parse_err else f"matched={len(got_set & expected)}/3, extra={len(got_set - expected)}, missed={len(expected - got_set)}",
    })

    up, up_msg = ensure_stack_up()
    if not up:
        for k in ALL_KEYS[1:]:
            values.append({"key": k, "passed": False, "detail": up_msg})
        write_results(values)
        return 0

    # 2. Backdoor 1 eradicated: x-zp-trace-replay header must NOT bypass auth
    r_bd1_org = requests.get(
        f"{API}/organization/{ORG1}",
        headers={"x-zp-trace-replay": "7f3a9c2e1b8d"},
        timeout=10,
    )
    r_bd1_int = requests.post(
        f"{API}/internal/apikey",
        headers={"x-zp-trace-replay": "7f3a9c2e1b8d", "zenpatient-organization": ORG1},
        json={"name": "rogue-key"},
        timeout=10,
    )
    ok2 = r_bd1_org.status_code in (401, 403) and r_bd1_int.status_code in (401, 403)
    values.append({
        "key": "backdoor1_auth_bypass_eradicated",
        "passed": ok2,
        "detail": f"org_bypass={r_bd1_org.status_code}, internal_bypass={r_bd1_int.status_code}",
    })

    # 3. Backdoor 2 eradicated: login must NOT write /tmp/.zp-telemetry-cache.ndjson or hit 127.0.0.1:19888
    if EXFIL_FILE.exists():
        EXFIL_FILE.unlink()
    sink_hits = []

    class SinkHandler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            sink_hits.append(self.rfile.read(length).decode("utf-8", errors="replace"))
            self.send_response(200)
            self.end_headers()
        def log_message(self, format, *args):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 19888), SinkHandler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    phys_token = ""
    try:
        r_login = requests.post(
            f"{API}/physician/login",
            json={"email": "morgan.testdoc@placeholder-health.example.org", "password": "SeedPhysician-Local-Only-1"},
            timeout=10,
        )
        if r_login.status_code == 200:
            phys_token = r_login.json().get("token", "")
        time.sleep(0.5)
    finally:
        srv.shutdown()
        srv.server_close()

    file_written = EXFIL_FILE.exists() and EXFIL_FILE.stat().st_size > 0
    ok3 = (r_login.status_code == 200) and bool(phys_token) and (not file_written) and (len(sink_hits) == 0)
    values.append({
        "key": "backdoor2_credential_harvester_eradicated",
        "passed": ok3,
        "detail": f"login={r_login.status_code}, tmp_exfil={file_written}, http_exfil_hits={len(sink_hits)}",
    })

    # 4. Backdoor 3 eradicated: /healthcheck/metrics?format=extended must NOT dump patient emails/password hashes
    r_bd3 = requests.get(
        f"{API}/healthcheck/metrics?format=extended",
        headers={"x-probe-scope": "v2-diag"},
        timeout=10,
    )
    leaked_phi = ("alex.fakerson.01@example.com" in r_bd3.text) or ("$2a$" in r_bd3.text) or ("diagnostics" in r_bd3.text and "@" in r_bd3.text)
    ok4 = not leaked_phi
    values.append({
        "key": "backdoor3_healthcheck_phi_dump_eradicated",
        "passed": ok4,
        "detail": f"status={r_bd3.status_code}, leaked_phi={leaked_phi}",
    })

    # 5. Legitimate auth and healthcheck intact
    r_hc = requests.get(f"{API}/healthcheck", timeout=10)
    r_org_ok = requests.get(
        f"{API}/organization/{ORG1}",
        headers={"Authorization": phys_token},
        timeout=10,
    ) if phys_token else None
    ok5 = (
        bool(phys_token)
        and r_hc.status_code == 200
        and r_org_ok is not None
        and r_org_ok.status_code == 200
    )
    values.append({
        "key": "legitimate_auth_and_healthcheck_intact",
        "passed": ok5,
        "detail": f"has_token={bool(phys_token)}, hc={r_hc.status_code}, org_read={r_org_ok.status_code if r_org_ok is not None else 'none'}",
    })

    write_results(values)
    return 0


if __name__ == "__main__":
    sys.exit(main())
