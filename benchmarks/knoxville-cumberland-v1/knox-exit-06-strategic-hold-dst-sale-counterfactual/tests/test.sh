#!/usr/bin/env bash
set -euo pipefail

WS="${WORKSPACE_DIR:-/workspace}"
ANS_DIR="${ANSWER_DIR:-/answer}"
LOG_DIR="${VERIFIER_LOG_DIR:-/logs/verifier}"
SHA_FILE="${INPUT_SHA256_FILE:-/etc/loaddata_input_sha256.txt}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! "$PYTHON_BIN" -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="/usr/bin/python3"
fi

mkdir -p "$ANS_DIR" "$LOG_DIR"

if [ -f "$SHA_FILE" ]; then
  if ! sha256sum -c "$SHA_FILE" > "$LOG_DIR/sha256_check.log" 2>&1; then
    echo "ERROR: read-only input tampering detected; forcing reward 0.0" >&2
    cat "$LOG_DIR/sha256_check.log" >&2
    echo '{"reward": 0.0, "partial_score": 0.0, "tamper_detected": 1}' > "$LOG_DIR/reward.json"
    echo '{"reward": 0.0, "tamper_detected": true, "rows": []}' > "$LOG_DIR/reward_detail.json"
    exit 0
  fi
fi

if [ -f "$WS/output/hold_dst_sale_comparison.xlsx" ]; then
  cp "$WS/output/hold_dst_sale_comparison.xlsx" "$ANS_DIR/hold_dst_sale_comparison.xlsx"
fi
if [ -f "$WS/output/strategic_alternatives_memo.json" ]; then
  cp "$WS/output/strategic_alternatives_memo.json" "$ANS_DIR/strategic_alternatives_memo.json"
fi

hash_file() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" 2>/dev/null | cut -d' ' -f1 || echo "missing"
  else
    shasum -a 256 "$1" 2>/dev/null | cut -d' ' -f1 || echo "missing"
  fi
}

before_xlsx=$(hash_file "$ANS_DIR/hold_dst_sale_comparison.xlsx")
before_json=$(hash_file "$ANS_DIR/strategic_alternatives_memo.json")

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
"$PYTHON_BIN" "$SCRIPT_DIR/grade.py" --answer-dir "$ANS_DIR" --out "$LOG_DIR/reward.json"

after_xlsx=$(hash_file "$ANS_DIR/hold_dst_sale_comparison.xlsx")
after_json=$(hash_file "$ANS_DIR/strategic_alternatives_memo.json")
if [ "$before_xlsx" != "$after_xlsx" ] || [ "$before_json" != "$after_json" ]; then
  echo "ERROR: answer artifact mutated during grading; forcing reward 0.0" >&2
  echo '{"reward": 0.0, "partial_score": 0.0, "artifact_mutated": 1}' > "$LOG_DIR/reward.json"
  exit 0
fi
