#!/usr/bin/env bash
set -euo pipefail
case "${1:-start}" in
  start)
    python3 /workspace/services/gogo/app.py >/tmp/gogo.log 2>&1 &
    echo $! > /tmp/gogo.pid
    python3 /workspace/services/zapi/app.py >/tmp/zapi.log 2>&1 &
    echo $! > /tmp/zapi.pid
    python3 /workspace/services/hai/app.py >/tmp/hai.log 2>&1 &
    echo $! > /tmp/hai.pid
    sleep 1
    echo "Started gogo(:8003), zapi(:8001), hai(:8002)"
    ;;
  stop)
    for f in /tmp/gogo.pid /tmp/zapi.pid /tmp/hai.pid; do
      [ -f "$f" ] && kill "$(cat "$f")" 2>/dev/null || true
      rm -f "$f"
    done
    ;;
  *)
    echo "Usage: $0 {start|stop}"
    exit 1
    ;;
esac
