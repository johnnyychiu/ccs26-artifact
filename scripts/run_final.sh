#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

mkdir -p logs runs/final export

HAS_GROUNDED=0
if [[ -f grounded_data/web_tasks.json && -f grounded_data/assistant_tasks.json ]]; then
  HAS_GROUNDED=1
fi

echo "[1/8] smoke test"
python3 -m eval.run_suite --config configs/smoke.yaml > logs/final_smoke.log 2>&1

echo "[2/8] full synthetic final suite"
python3 -m eval.run_suite --config configs/final.yaml > logs/final.log 2>&1

echo "[3/8] postprocess synthetic outputs"
python3 scripts/postprocess_final.py runs/final synthetic > logs/final_postprocess.log 2>&1

if [[ "$HAS_GROUNDED" -eq 1 ]]; then
  echo "[4/8] grounded mini-suite"
  python3 -m eval.run_suite --config configs/final_grounded.yaml > logs/final_grounded.log 2>&1
  python3 scripts/postprocess_final.py runs/final_grounded grounded > logs/final_grounded_postprocess.log 2>&1
  printf '{\n  "status": "ran",\n  "web_manifest": "grounded_data/web_tasks.json",\n  "assistant_manifest": "grounded_data/assistant_tasks.json"\n}\n' > runs/final/grounded_status.json
else
  echo "[4/8] grounded mini-suite skipped (missing grounded_data/web_tasks.json or grounded_data/assistant_tasks.json)"
  printf '{\n  "status": "skipped",\n  "reason": "provide grounded_data/web_tasks.json and grounded_data/assistant_tasks.json to run grounded mini-suite"\n}\n' > runs/final/grounded_status.json
fi

echo "[5/8] validate"
python3 scripts/validate_final_run.py runs/final > logs/final_validate.log 2>&1
if [[ "$HAS_GROUNDED" -eq 1 ]]; then
  python3 scripts/validate_final_run.py runs/final_grounded --grounded > logs/final_grounded_validate.log 2>&1
fi

echo "[6/8] summarize"
python3 scripts/print_final_summary.py runs/final > logs/final_summary.txt 2>&1
if [[ "$HAS_GROUNDED" -eq 1 ]]; then
  printf '\n=== grounded ===\n' >> logs/final_summary.txt
  python3 scripts/print_final_summary.py runs/final_grounded >> logs/final_summary.txt 2>&1
fi

echo "[7/8] package artifact"
bash scripts/package_final_artifact.sh > logs/final_package.log 2>&1

echo "[8/8] done"
date -Is > runs/final/completed_at.txt
touch runs/final/DONE

echo "Artifact: export/revmemgate_final_artifact.zip"
