#!/bin/sh
# Run inside a bundle made by remote_bundle.sh, on a Linux machine with Docker, Python 3.9+ and uv.
# The house tools run unchanged with Harbor's Docker backend, the same as on the Mac.
#
#   sh remote_run.sh setup      install Harbor (pinned), wait for Docker
#   sh remote_run.sh probe      free network test: 200 large uploads from a container; any failure stops here
#   sh remote_run.sh gate       ship gate (no model, no API key)
#   sh remote_run.sh attempt <model alias> <stop usd> <budget usd>
#                               one model attempt under the spend guard; needs ./.env with OPENROUTER_API_KEY
#
# Results land in ./runs. Copy that folder back when done.
set -eu
cd "$(dirname "$0")"
task="$(cat TASK)"
tdir="benchmarks/lender-deals-v1/$task"
export PATH="$HOME/.local/bin:$PATH"
HARBOR_VERSION=0.28.0

case "${1:-}" in
  setup)
    until docker info >/dev/null 2>&1; do sleep 1; done
    uv tool install "harbor==$HARBOR_VERSION"
    harbor --version
    docker version --format 'docker {{.Server.Version}} {{.Server.Os}}/{{.Server.Arch}}'
    python3 --version
    ;;
  probe)
    for host in "postman-echo.com /post" "openrouter.ai /api/v1/chat/completions"; do
      # shellcheck disable=SC2086
      docker run --rm -v "$PWD/benchmarks/lender-deals-v1/_build":/p:ro python:3.11-slim-bookworm \
        python3 /p/net_upload_probe.py $host 100 400
    done
    echo "probe clean"
    ;;
  gate)
    python3 -m factory.verify "$tdir"
    python3 -m factory.gate "$tdir" --env docker --out-dir runs/gates
    ;;
  attempt)
    model="$2"; stop="$3"; budget="$4"
    [ -f .env ] || { echo "no .env here (one line: OPENROUTER_API_KEY=...)" >&2; exit 1; }
    out="runs/$task-attempt"
    mkdir -p "$out"
    python3 benchmarks/lender-deals-v1/_build/spend_guard.py --env-file .env \
      --jobs-dir "$out/$model" --prices 3.0,0.30,15.0 --stop-usd "$stop" \
      --container-prefix "${task}__" --log "$out/guard.log" -- \
      python3 -m factory.calibrate --tasks-dir "$tdir" --models "$model" --env docker --k 1 \
        --n-concurrent 1 --max-parallel-models 1 --budget-usd "$budget" --out-dir "$out"
    ;;
  *)
    echo "usage: sh remote_run.sh setup|probe|gate|attempt <model> <stop usd> <budget usd>" >&2; exit 2 ;;
esac
