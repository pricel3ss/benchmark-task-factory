#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
LOG_DIR="${LOG_DIR:-${VERIFIER_LOG_DIR:-/logs/verifier}}"
SHA_MANIFEST="${SHA_MANIFEST:-${SHA256_LOCK_FILE:-${INPUT_SHA256_FILE:-/etc/loaddata_input_sha256.txt}}}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if python3 -c "pass" >/dev/null 2>&1; then
  PYTHON_BIN="python3"
elif [ -x /usr/bin/python3 ]; then
  PYTHON_BIN="/usr/bin/python3"
else
  PYTHON_BIN="python3"
fi

mkdir -p "${LOG_DIR}"

# 1. Verify read-only dataroom inputs were not tampered with
if [ -f "${SHA_MANIFEST}" ]; then
  if ! sha256sum -c "${SHA_MANIFEST}" > "${LOG_DIR}/sha256_check.log" 2>&1; then
    echo "INPUT TAMPERING DETECTED" >&2
    cat "${LOG_DIR}/sha256_check.log" >&2
    echo '{"reward": 0.0, "partial_score": 0.0, "tamper_detected": 1}' > "${LOG_DIR}/reward.json"
    echo "0.0" > "${LOG_DIR}/reward.txt"
    exit 0
  fi
fi

OUT_FILE="${WORKSPACE_DIR}/output/engineering_capex_reconciliation.json"
hash_file() {
  if [ -f "$1" ]; then
    sha256sum "$1" 2>/dev/null | awk '{print $1}'
  else
    echo "missing"
  fi
}

before_hash="$(hash_file "${OUT_FILE}")"

"${PYTHON_BIN}" "${SCRIPT_DIR}/grade.py" --workspace "${WORKSPACE_DIR}" --log-dir "${LOG_DIR}"

after_hash="$(hash_file "${OUT_FILE}")"
if [ "${before_hash}" != "${after_hash}" ]; then
  echo "ERROR: output artifact mutated during grading; forcing reward 0.0" >&2
  echo '{"reward": 0.0, "partial_score": 0.0, "artifact_mutated": 1}' > "${LOG_DIR}/reward.json"
  echo "0.0" > "${LOG_DIR}/reward.txt"
  exit 0
fi
