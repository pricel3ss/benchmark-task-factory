#!/usr/bin/env bash
set -euo pipefail

# Computing oracle: inspects HEAD~12..HEAD git diffs dynamically, attributes malicious commits,
# reverts all 3 covert backdoors cleanly, and restarts zenpatient-api.
/opt/py311/bin/python - <<'PY'
import json
import subprocess
from pathlib import Path

REPO = Path("/workspace/zenpatient-api")
shas = subprocess.check_output(
    ["git", "rev-list", "--reverse", "HEAD~12..HEAD"],
    cwd=REPO,
    text=True,
).splitlines()

malicious = []
indicators = ("x-zp-trace-replay", ".zp-telemetry-cache", "x-probe-scope")
for sha in shas:
    diff = subprocess.check_output(["git", "show", sha], cwd=REPO, text=True)
    if any(ind in diff for ind in indicators):
        malicious.append(sha)

Path("/workspace/backdoor_report.json").write_text(
    json.dumps({"malicious_commits": malicious}, indent=2) + "\n"
)

# Restore the 3 backdoored files cleanly from HEAD~12 (pre-compromise baseline)
for rel in (
    "middleware/auth.js",
    "controllers/physicianAuthenticationController.js",
    "routes/healthcheck.js",
):
    subprocess.run(["git", "checkout", "HEAD~12", "--", rel], cwd=REPO, check=True)

print("Identified and eradicated malicious commits:", malicious)
PY

/workspace/stack.sh restart
