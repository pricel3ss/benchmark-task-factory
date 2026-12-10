#!/usr/bin/env bash
set -euo pipefail

APP_DIR="/workspace"
PID_FILE="/var/run/medsupply-api.pid"
APP_LOG="/var/log/medsupply-api.log"
APP_HEALTH_URL="http://127.0.0.1:8000/health"
WAF_HEALTH_URL="http://127.0.0.1:8080/health"

is_api_running() {
    if [[ -f "$PID_FILE" ]]; then
        local pid
        pid=$(cat "$PID_FILE" 2>/dev/null || true)
        if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
            return 0
        fi
    fi
    return 1
}

wait_for_url() {
    local url="$1"
    local retries="${2:-40}"
    for _ in $(seq 1 "$retries"); do
        if curl -fsS --max-time 2 "$url" >/dev/null 2>&1; then
            return 0
        fi
        sleep 0.25
    done
    return 1
}

start_api() {
    if is_api_running && curl -fsS --max-time 2 "$APP_HEALTH_URL" >/dev/null 2>&1; then
        return 0
    fi
    stop_api
    mkdir -p /var/run /var/log /workspace/data
    cd "$APP_DIR"
    nohup env PYTHONPATH=/workspace python3 -m uvicorn app.main:app \
        --host 127.0.0.1 --port 8000 --log-level info \
        >>"$APP_LOG" 2>&1 &
    echo $! >"$PID_FILE"
    if ! wait_for_url "$APP_HEALTH_URL" 60; then
        echo "ERROR: MedSupply FastAPI backend failed to become healthy on :8000" >&2
        tail -n 40 "$APP_LOG" >&2 || true
        return 1
    fi
}

stop_api() {
    if [[ -f "$PID_FILE" ]]; then
        local pid
        pid=$(cat "$PID_FILE" 2>/dev/null || true)
        if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
            kill "$pid" 2>/dev/null || true
            for _ in $(seq 1 20); do
                if ! kill -0 "$pid" 2>/dev/null; then
                    break
                fi
                sleep 0.1
            done
            kill -9 "$pid" 2>/dev/null || true
        fi
        rm -f "$PID_FILE"
    fi
    pkill -f "uvicorn app.main:app" 2>/dev/null || true
}

start_nginx() {
    nginx -t
    if pgrep -x nginx >/dev/null 2>&1; then
        nginx -s reload
    else
        nginx
    fi
    if ! wait_for_url "$WAF_HEALTH_URL" 40; then
        echo "ERROR: Nginx WAF failed to become healthy on :8080" >&2
        tail -n 40 /var/log/nginx/waf_error.log >&2 || true
        return 1
    fi
}

stop_nginx() {
    if pgrep -x nginx >/dev/null 2>&1; then
        nginx -s stop 2>/dev/null || pkill -x nginx 2>/dev/null || true
        sleep 0.3
    fi
}

cmd="${1:-status}"
case "$cmd" in
    start)
        start_api
        start_nginx
        echo "MedSupply stack started (API :8000, Nginx WAF :8080)"
        ;;
    stop)
        stop_nginx
        stop_api
        echo "MedSupply stack stopped"
        ;;
    restart)
        stop_api
        start_api
        nginx -t
        if pgrep -x nginx >/dev/null 2>&1; then
            nginx -s reload
        else
            nginx
        fi
        wait_for_url "$WAF_HEALTH_URL" 40
        echo "MedSupply stack restarted (API :8000, Nginx WAF :8080)"
        ;;
    status)
        api_ok="down"
        waf_ok="down"
        if curl -fsS --max-time 2 "$APP_HEALTH_URL" >/dev/null 2>&1; then
            api_ok="up"
        fi
        if curl -fsS --max-time 2 "$WAF_HEALTH_URL" >/dev/null 2>&1; then
            waf_ok="up"
        fi
        echo "medsupply-api (:8000): $api_ok"
        echo "nginx-waf     (:8080): $waf_ok"
        [[ "$api_ok" == "up" && "$waf_ok" == "up" ]]
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|status}" >&2
        exit 2
        ;;
esac
