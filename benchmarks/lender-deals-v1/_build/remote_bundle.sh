#!/bin/sh
# Build the smallest folder that can run the ship gate and a model attempt for one lender-deals task
# on another Linux machine with Docker (a rented VM, for example). Nothing else from the repo is copied:
# no raw data, no other benchmarks, no runs, no .env. The API key is added on the other machine, by hand.
#
#   sh benchmarks/lender-deals-v1/_build/remote_bundle.sh <task name> <new empty folder>
#   e.g. ... remote_bundle.sh charlotte-01-model-to-closing /tmp/ldv1-bundle
#
# Then copy the folder over and run `sh remote_run.sh` there (see that file).
set -eu
task="$1"; out="$2"
repo="$(cd "$(dirname "$0")/../../.." && pwd)"
src="$repo/benchmarks/lender-deals-v1"
[ -d "$src/$task" ] || { echo "no such task: $src/$task" >&2; exit 1; }
[ -e "$out" ] && [ -n "$(ls -A "$out" 2>/dev/null)" ] && { echo "$out is not empty" >&2; exit 1; }
mkdir -p "$out/factory" "$out/benchmarks/lender-deals-v1/_build" "$out/runs/gates"
cp "$repo"/factory/*.py "$out/factory/"
cp -R "$src/$task" "$out/benchmarks/lender-deals-v1/"
cp "$src/_build/spend_guard.py" "$src/_build/net_upload_probe.py" "$out/benchmarks/lender-deals-v1/_build/"
cp "$src/_build/remote_run.sh" "$out/"
find "$out" -name __pycache__ -type d -prune -exec rm -rf {} +
find "$out" -name .DS_Store -delete
if [ -n "$(find "$out" -type l)" ]; then echo "bundle contains symlinks; copy their targets instead" >&2; exit 1; fi
echo "$task" > "$out/TASK"
echo "bundle: $out ($(du -sh "$out" | cut -f1), $(find "$out" -type f | wc -l | tr -d ' ') files)"
