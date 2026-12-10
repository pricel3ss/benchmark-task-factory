#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="${WORKSPACE_DIR:-/workspace}"
DELIV_DIR="${DELIVERABLES_DIR:-${WORKSPACE_DIR}/deliverables}"
LOG_DIR="${VERIFIER_LOG_DIR:-/logs/verifier}"
SHA_MANIFEST="${LOADDATA_SHA_MANIFEST:-/etc/loaddata_input_sha256.txt}"

mkdir -p "${LOG_DIR}"

write_zero_reward() {
  local reason="$1"
  printf '{"reward": 0.0}\n' > "${LOG_DIR}/reward.json"
  printf '0.0\n' > "${LOG_DIR}/reward.txt"
  printf '{"reward": 0.0, "critical_gate_passed": false, "reason": "%s"}\n' "${reason}" > "${LOG_DIR}/reward_detail.json"
}

hash_file() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | awk '{print $1}'
  else
    shasum -a 256 "$1" | awk '{print $1}'
  fi
}

# 1. Verify input dataroom immutability when SHA-256 manifest is present
if [[ -f "${SHA_MANIFEST}" ]]; then
  if command -v sha256sum >/dev/null 2>&1; then
    if ! sha256sum -c "${SHA_MANIFEST}" >/dev/null 2>&1; then
      write_zero_reward "input_dataroom_mutated"
      exit 0
    fi
  elif command -v shasum >/dev/null 2>&1; then
    if ! shasum -a 256 -c "${SHA_MANIFEST}" >/dev/null 2>&1; then
      write_zero_reward "input_dataroom_mutated"
      exit 0
    fi
  fi
fi

XLSM_PATH="${DELIV_DIR}/connected_room_port_map_repaired.xlsm"
JSON_PATH="${DELIV_DIR}/hotel_tech_stack_audit.json"

if [[ ! -f "${XLSM_PATH}" ]] || [[ ! -f "${JSON_PATH}" ]]; then
  write_zero_reward "missing_deliverable_files"
  exit 0
fi

PRE_XLSM_SHA="$(hash_file "${XLSM_PATH}")"
PRE_JSON_SHA="$(hash_file "${JSON_PATH}")"

# 2. Run 6-layer grader (never mutating deliverables)
if ! WORKSPACE_DIR="${WORKSPACE_DIR}" DELIVERABLES_DIR="${DELIV_DIR}" VERIFIER_LOG_DIR="${LOG_DIR}" \
     python3 "${SCRIPT_DIR}/grade.py"; then
  write_zero_reward "grader_runtime_exception"
  exit 0
fi

# 3. Verify output immutability after grading
POST_XLSM_SHA="$(hash_file "${XLSM_PATH}")"
POST_JSON_SHA="$(hash_file "${JSON_PATH}")"
if [[ "${PRE_XLSM_SHA}" != "${POST_XLSM_SHA}" ]] || [[ "${PRE_JSON_SHA}" != "${POST_JSON_SHA}" ]]; then
  write_zero_reward "verifier_mutated_deliverables"
  exit 0
fi
