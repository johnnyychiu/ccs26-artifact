#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mkdir -p logs runs/targeted_revocation_ablation export
python3 scripts/run_targeted_revocation_ablation.py --config configs/targeted_revocation_ablation.yaml > logs/targeted_revocation_ablation.log 2>&1
python3 scripts/print_targeted_revocation_ablation_summary.py runs/targeted_revocation_ablation | tee logs/targeted_revocation_ablation_summary.txt
bash scripts/package_targeted_revocation_ablation.sh
