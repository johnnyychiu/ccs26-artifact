#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

mkdir -p logs runs/uncertainty_revocation_suite export

python3 scripts/run_uncertainty_revocation_suite.py --config configs/uncertainty_revocation_suite.yaml > logs/uncertainty_revocation_suite.log 2>&1
python3 scripts/print_uncertainty_revocation_summary.py runs/uncertainty_revocation_suite | tee logs/uncertainty_revocation_suite_summary.txt
bash scripts/package_uncertainty_revocation_suite.sh
