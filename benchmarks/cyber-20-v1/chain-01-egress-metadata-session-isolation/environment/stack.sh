#!/usr/bin/env bash
set -euo pipefail
mkdir -p /tmp/plat-logs
case "${1:-start}" in
  start)
    if ! curl -sf http://127.0.0.1:8001/health >/dev/null 2>&1; then
      nohup python3 -m uvicorn metadata_svc.main:app --app-dir /workspace/platform --host 127.0.0.1 --port 8001 >/tmp/plat-logs/meta.log 2>&1 &
    fi
    if ! curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1; then
      nohup python3 -m uvicorn gateway.main:app --app-dir /workspace/platform --host 127.0.0.1 --port 8000 >/tmp/plat-logs/gw.log 2>&1 &
    fi
    for i in $(seq 1 40); do
      if curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1 && curl -sf http://127.0.0.1:8001/health >/dev/null 2>&1; then exit 0; fi
      sleep 0.25
    done
    cat /tmp/plat-logs/*.log >&2
    exit 1
    ;;
  restart)
    pkill -f "uvicorn metadata_svc.main:app" || true
    pkill -f "uvicorn gateway.main:app" || true
    sleep 0.5
    "$0" start
    ;;
  status)
    curl -sf http://127.0.0.1:8000/health && curl -sf http://127.0.0.1:8001/health
    ;;
esac
