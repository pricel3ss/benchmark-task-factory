#!/usr/bin/env bash
set -euo pipefail
mkdir -p /tmp/dfir3-logs
case "${1:-start}" in
  start)
    if ! curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1; then
      nohup python3 -m uvicorn main:app --app-dir /workspace/evaluator --host 127.0.0.1 --port 8000 >/tmp/dfir3-logs/eval.log 2>&1 &
    fi
    for i in $(seq 1 40); do
      if curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1; then exit 0; fi
      sleep 0.25
    done
    exit 1
    ;;
  restart)
    pkill -f "uvicorn main:app --app-dir /workspace/evaluator" || true
    sleep 0.4
    "$0" start
    ;;
esac
