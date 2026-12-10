#!/usr/bin/env bash
set -euo pipefail
mkdir -p /logs/verifier
/workspace/healthspan-ai/.venv/bin/python /tests/grade.py
