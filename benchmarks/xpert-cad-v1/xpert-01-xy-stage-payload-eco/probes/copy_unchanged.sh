#!/usr/bin/env bash
set -euo pipefail
mkdir -p /workspace/output/ASM-LIN-A064
cp /workspace/cad/ASM-LIN-A064/*.STEP /workspace/output/ASM-LIN-A064/
cp /workspace/cad/ASM-LIN-A064/bom.csv /workspace/output/ASM-LIN-A064/bom.csv
