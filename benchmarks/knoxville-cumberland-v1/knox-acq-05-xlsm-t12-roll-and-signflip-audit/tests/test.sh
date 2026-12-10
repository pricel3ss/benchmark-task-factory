#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
TESTS_DIR="${TESTS_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)}"
VERIFIER_LOG_DIR="${VERIFIER_LOG_DIR:-/logs/verifier}"
INPUT_SHA256_FILE="${INPUT_SHA256_FILE:-/etc/loaddata_input_sha256.txt}"

mkdir -p "${VERIFIER_LOG_DIR}"

PYTHON_BIN="python3"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi

# 1. Input Tamper Guard (cross-platform SHA256 check + file-count check)
if ! "${PYTHON_BIN}" - "${INPUT_SHA256_FILE}" "${WORKSPACE_DIR}/deal" > "${VERIFIER_LOG_DIR}/sha256_check.log" 2>&1 <<'PY'
import hashlib, sys
from pathlib import Path

manifest_path = Path(sys.argv[1])
deal_dir = Path(sys.argv[2])
if not manifest_path.exists():
    print(f"Missing manifest: {manifest_path}")
    sys.exit(1)

expected = {}
for line in manifest_path.read_text(encoding="utf-8").splitlines():
    line = line.strip()
    if not line:
        continue
    parts = line.split(None, 1)
    if len(parts) != 2:
        print(f"Malformed manifest line: {line}")
        sys.exit(1)
    expected[parts[1].lstrip("*")] = parts[0]

if not expected:
    print("Empty input sha256 manifest")
    sys.exit(1)

for fpath, exp_hex in expected.items():
    p = Path(fpath)
    if not p.exists() or not p.is_file():
        print(f"MISSING_OR_NOT_FILE: {fpath}")
        sys.exit(1)
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    if h != exp_hex:
        print(f"HASH_MISMATCH: {fpath} expected={exp_hex} got={h}")
        sys.exit(1)

actual_files = [str(p) for p in deal_dir.rglob("*") if p.is_file()]
if len(actual_files) != len(expected):
    print(f"FILE_COUNT_MISMATCH: expected={len(expected)} actual={len(actual_files)}")
    sys.exit(1)

print(f"SHA256_OK ({len(expected)} files verified)")
PY
then
  echo "INPUT TAMPERING DETECTED"
  cat "${VERIFIER_LOG_DIR}/sha256_check.log" || true
  cat > "${VERIFIER_LOG_DIR}/reward.json" <<'EOF'
{
  "reward": 0.0,
  "partial_score": 0.0,
  "tamper_detected": 1
}
EOF
  echo "0.0" > "${VERIFIER_LOG_DIR}/reward.txt"
  cat > "${VERIFIER_LOG_DIR}/reward_detail.json" <<'EOF'
{
  "error": "Input files under /workspace/deal were modified, added, or deleted."
}
EOF
  exit 0
fi

# 2. Run 6-layer .xlsm + JSON deterministic grader
WORKSPACE_DIR="${WORKSPACE_DIR}" \
TESTS_DIR="${TESTS_DIR}" \
VERIFIER_LOG_DIR="${VERIFIER_LOG_DIR}" \
"${PYTHON_BIN}" "${TESTS_DIR}/grade.py"
