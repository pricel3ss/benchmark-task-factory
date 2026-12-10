#!/usr/bin/env bash
set -euo pipefail
mkdir -p /answer /logs/verifier
[ -f /workspace/coordinates.json ] && cp /workspace/coordinates.json /answer/coordinates.json
[ -f /workspace/report.json ] && cp /workspace/report.json /answer/report.json
python3 /tests/grade.py --answer-dir /answer --out /logs/verifier/reward.json
