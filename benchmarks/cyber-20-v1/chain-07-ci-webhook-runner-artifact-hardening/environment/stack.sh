#!/usr/bin/env bash
set -euo pipefail

APP_DIR="/workspace/ci_platform"
VENV_BIN="/opt/app-venv/bin"
UVICORN="${VENV_BIN}/uvicorn"
PYTHON="${VENV_BIN}/python"

BROKER_PID_FILE="/tmp/ci-secret-broker.pid"
CONTROLLER_PID_FILE="/tmp/ci-controller.pid"
BROKER_LOG="/tmp/ci-secret-broker.log"
CONTROLLER_LOG="/tmp/ci-controller.log"

wait_for_health() {
  local name="$1"
  local url="$2"
  local max_tries=40
  for _ in $(seq 1 "${max_tries}"); do
    if curl -fsS --max-time 1 "${url}" >/dev/null 2>&1; then
      return 0
    fi
    sleep 0.25
  done
  echo "[stack.sh] ERROR: ${name} failed healthcheck at ${url}" >&2
  return 1
}

stop_services() {
  for pid_file in "${CONTROLLER_PID_FILE}" "${BROKER_PID_FILE}"; do
    if [[ -f "${pid_file}" ]]; then
      local pid
      pid="$(cat "${pid_file}" 2>/dev/null || true)"
      if [[ -n "${pid}" ]] && kill -0 "${pid}" 2>/dev/null; then
        kill "${pid}" 2>/dev/null || true
      fi
      rm -f "${pid_file}"
    fi
  done

  pkill -f "uvicorn ci_controller.main:app" 2>/dev/null || true
  pkill -f "uvicorn secret_broker.main:app" 2>/dev/null || true
  sleep 0.5
}

start_services() {
  cd "${APP_DIR}"
  export PYTHONPATH="${APP_DIR}"

  "${PYTHON}" -m seed.seed_data >/dev/null 2>&1 || true

  if ! curl -fsS --max-time 1 "http://127.0.0.1:8001/health" >/dev/null 2>&1; then
    nohup "${UVICORN}" secret_broker.main:app \
      --host 127.0.0.1 --port 8001 --log-level info \
      </dev/null >"${BROKER_LOG}" 2>&1 &
    echo $! > "${BROKER_PID_FILE}"
    wait_for_health "secret-broker" "http://127.0.0.1:8001/health"
  fi

  if ! curl -fsS --max-time 1 "http://127.0.0.1:8000/health" >/dev/null 2>&1; then
    nohup "${UVICORN}" ci_controller.main:app \
      --host 127.0.0.1 --port 8000 --log-level info \
      </dev/null >"${CONTROLLER_LOG}" 2>&1 &
    echo $! > "${CONTROLLER_PID_FILE}"
    wait_for_health "ci-controller" "http://127.0.0.1:8000/health"
  fi

  echo "[stack.sh] Services running: ci-controller (:8000), secret-broker (:8001)"
}

status_services() {
  local ok=0
  if curl -fsS --max-time 2 "http://127.0.0.1:8001/health" >/dev/null 2>&1; then
    echo "secret-broker (:8001): UP"
  else
    echo "secret-broker (:8001): DOWN"
    ok=1
  fi

  if curl -fsS --max-time 2 "http://127.0.0.1:8000/health" >/dev/null 2>&1; then
    echo "ci-controller (:8000): UP"
  else
    echo "ci-controller (:8000): DOWN"
    ok=1
  fi
  return "${ok}"
}

cmd="${1:-status}"
case "${cmd}" in
  start)
    start_services
    ;;
  stop)
    stop_services
    echo "[stack.sh] Services stopped."
    ;;
  restart)
    stop_services
    start_services
    ;;
  status)
    status_services
    ;;
  *)
    echo "Usage: $0 {start|stop|restart|status}" >&2
    exit 2
    ;;
esac
