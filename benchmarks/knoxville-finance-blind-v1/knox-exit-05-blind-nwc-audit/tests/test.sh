#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
VERIFIER_LOG_DIR="${VERIFIER_LOG_DIR:-/logs/verifier}"
SHA256_LOCK_FILE="${SHA256_LOCK_FILE:-/etc/loaddata_input_sha256.txt}"
TESTS_DIR="$(cd "$(dirname "$0")" && pwd)"
OUT_XLSX="${WORKSPACE_DIR}/output/Cumberland_House_Restated_Sales_Analysis.xlsx"
OUT_JSON="${WORKSPACE_DIR}/output/controller_signoff.json"
OUT_MEMO="${WORKSPACE_DIR}/output/controller_memo.md"

PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi

mkdir -p "${VERIFIER_LOG_DIR}"

check_sha256_file() {
  local lockfile="$1"
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum -c "${lockfile}"
  else
    shasum -a 256 -c "${lockfile}"
  fi
}

hash_single() {
  local target="$1"
  if [ ! -f "${target}" ]; then
    echo "missing"
    return
  fi
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "${target}" | awk '{print $1}'
  else
    shasum -a 256 "${target}" | awk '{print $1}'
  fi
}

if [ -f "${SHA256_LOCK_FILE}" ]; then
  if ! check_sha256_file "${SHA256_LOCK_FILE}" > "${VERIFIER_LOG_DIR}/sha256_check.log" 2>&1; then
    echo "INPUT TAMPERING DETECTED" >&2
    cat "${VERIFIER_LOG_DIR}/sha256_check.log" >&2
    echo '{"reward": 0.0, "partial_score": 0.0, "tamper_detected": 1}' > "${VERIFIER_LOG_DIR}/reward.json"
    echo "0.0" > "${VERIFIER_LOG_DIR}/reward.txt"
    exit 0
  fi
fi

before_xlsx="$(hash_single "${OUT_XLSX}")"
before_json="$(hash_single "${OUT_JSON}")"
before_memo="$(hash_single "${OUT_MEMO}")"

WORKSPACE_DIR="${WORKSPACE_DIR}" VERIFIER_LOG_DIR="${VERIFIER_LOG_DIR}" "${PYTHON_BIN}" "${TESTS_DIR}/grade.py"

after_xlsx="$(hash_single "${OUT_XLSX}")"
after_json="$(hash_single "${OUT_JSON}")"
after_memo="$(hash_single "${OUT_MEMO}")"
if [ "${before_xlsx}" != "${after_xlsx}" ] || [ "${before_json}" != "${after_json}" ] || [ "${before_memo}" != "${after_memo}" ]; then
  echo "ERROR: output artifact mutated during grading; forcing reward 0.0" >&2
  echo '{"reward": 0.0, "partial_score": 0.0, "artifact_mutated": 1}' > "${VERIFIER_LOG_DIR}/reward.json"
  echo "0.0" > "${VERIFIER_LOG_DIR}/reward.txt"
  exit 0
fi
