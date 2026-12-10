#!/usr/bin/env bash
set -euo pipefail
mkdir -p /tmp/ledger-logs
case "${1:-start}" in
  start)
    if curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1; then exit 0; fi
    nohup python3 -m uvicorn app.main:app --app-dir /workspace/ledger --host 127.0.0.1 --port 8000 --workers 1 >/tmp/ledger-logs/api.log 2>&1 &
    for i in $(seq 1 40); do
      if curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1; then exit 0; fi
      sleep 0.25
    done
    cat /tmp/ledger-logs/api.log >&2
    exit 1
    ;;
  restart)
    pkill -f "uvicorn app.main:app" || true
    sleep 0.5
    "$0" start
    ;;
  status)
    curl -sf http://127.0.0.1:8000/health
    ;;
esac
