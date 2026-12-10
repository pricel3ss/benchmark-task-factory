#!/usr/bin/env bash
set -euo pipefail
mkdir -p /tmp/oauth-logs
case "${1:-start}" in
  start)
    if ! curl -sf http://127.0.0.1:8001/health >/dev/null 2>&1; then
      nohup python3 -m uvicorn main:app --app-dir /workspace/idp --host 127.0.0.1 --port 8001 >/tmp/oauth-logs/idp.log 2>&1 &
    fi
    if ! curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1; then
      nohup python3 -m uvicorn main:app --app-dir /workspace/api --host 127.0.0.1 --port 8000 >/tmp/oauth-logs/api.log 2>&1 &
    fi
    for i in $(seq 1 40); do
      if curl -sf http://127.0.0.1:8001/health >/dev/null 2>&1 && curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1; then exit 0; fi
      sleep 0.25
    done
    cat /tmp/oauth-logs/*.log >&2
    exit 1
    ;;
  restart)
    pkill -f "uvicorn main:app --app-dir /workspace/idp" || true
    pkill -f "uvicorn main:app --app-dir /workspace/api" || true
    sleep 0.5
    "$0" start
    ;;
esac
