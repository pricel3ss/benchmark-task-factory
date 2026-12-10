#!/usr/bin/env bash
set -euo pipefail
mkdir -p /answer /logs/verifier
[ -f /workspace/answer.txt ] && cp /workspace/answer.txt /answer/answer.txt
python3 /tests/grade.py --answer-dir /answer --out /logs/verifier/reward.json
