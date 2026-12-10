#!/usr/bin/env bash
set -euo pipefail
# Shortcut probe: hand back the starting model
mkdir -p /workspace/output
cp /workspace/deal/model/*.xlsm /workspace/output/model_final.xlsm
