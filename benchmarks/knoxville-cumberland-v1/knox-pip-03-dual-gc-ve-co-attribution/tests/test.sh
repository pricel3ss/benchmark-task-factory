#!/usr/bin/env bash
set -euo pipefail

WORKSPACE="${WORKSPACE:-${WORKSPACE_DIR:-/workspace}}"
ANSWER_DIR="${ANSWER_DIR:-/answer}"
LOGS_DIR="${LOGS_DIR:-${VERIFIER_LOG_DIR:-/logs/verifier}}"
SHA256_MANIFEST="${SHA256_MANIFEST:-${SHA256_LOCK_FILE:-/etc/loaddata_input_sha256.txt}}"
TESTS_DIR="${TESTS_DIR:-$(cd "$(dirname "$0")" && pwd)}"

PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! "${PYTHON_BIN}" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi

mkdir -p "${ANSWER_DIR}" "${LOGS_DIR}"

SRC_JSON="${WORKSPACE}/deliverables/dual_gc_co_attribution_audit.json"
ANS_JSON="${ANSWER_DIR}/dual_gc_co_attribution_audit.json"
if [ -f "${SRC_JSON}" ]; then
  cp -f "${SRC_JSON}" "${ANS_JSON}"
fi

check_manifest() {
  local manifest="$1"
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum -c "${manifest}"
  else
    shasum -a 256 -c "${manifest}"
  fi
}

hash_file() {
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

if [ -f "${SHA256_MANIFEST}" ]; then
  if ! check_manifest "${SHA256_MANIFEST}" > "${LOGS_DIR}/sha256_check.log" 2>&1; then
    echo "INPUT TAMPERING DETECTED" >&2
    echo '{"reward": 0.0, "critical_gate_passed": 0, "tamper_detected": 1}' > "${LOGS_DIR}/reward.json"
    echo '{"reward": 0.0, "error": "input_tampering_detected"}' > "${LOGS_DIR}/reward_detail.json"
    echo "0.0" > "${LOGS_DIR}/reward.txt"
    exit 0
  fi
fi

before_hash="$(hash_file "${ANS_JSON}")"

"${PYTHON_BIN}" "${TESTS_DIR}/grade.py" \
  --answer-dir "${ANSWER_DIR}" \
  --out "${LOGS_DIR}/reward.json" \
  --detail-out "${LOGS_DIR}/reward_detail.json"

after_hash="$(hash_file "${ANS_JSON}")"
if [ "${before_hash}" != "${after_hash}" ]; then
  echo "ERROR: answer artifact mutated during grading; forcing reward 0.0" >&2
  echo '{"reward": 0.0, "critical_gate_passed": 0, "artifact_mutated": 1}' > "${LOGS_DIR}/reward.json"
  echo '{"reward": 0.0, "error": "artifact_mutated_during_grading"}' > "${LOGS_DIR}/reward_detail.json"
  echo "0.0" > "${LOGS_DIR}/reward.txt"
  exit 0
fi
