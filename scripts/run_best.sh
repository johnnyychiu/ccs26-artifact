#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

mkdir -p logs runs/best export

python3 -m eval.run_suite --config configs/best.yaml > logs/best.log 2>&1
python3 scripts/validate_best_run.py runs/best
zip -r export/revmemgate_best_artifact.zip runs/best logs/best.log configs/best.yaml > logs/best_zip.log 2>&1

echo "Artifact: export/revmemgate_best_artifact.zip"
