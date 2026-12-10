#!/usr/bin/env bash
set -euo pipefail
mkdir -p /tmp/svc-logs /var/cache/nginx/app_cache
case "${1:-start}" in
  start)
    if ! curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1; then
      nohup python3 -m uvicorn app.main:app --app-dir /workspace/service --host 127.0.0.1 --port 8000 >/tmp/svc-logs/backend.log 2>&1 &
    fi
    for i in $(seq 1 30); do
      if curl -sf http://127.0.0.1:8000/health >/dev/null 2>&1; then break; fi
      sleep 0.25
    done
    nginx -t
    if pgrep -x nginx >/dev/null 2>&1; then nginx -s reload; else nginx; fi
    ;;
  restart)
    rm -rf /var/cache/nginx/app_cache/*
    pkill -f "uvicorn app.main:app" || true
    sleep 0.4
    "$0" start
    ;;
  status)
    curl -sf http://127.0.0.1:8080/health
    ;;
esac
