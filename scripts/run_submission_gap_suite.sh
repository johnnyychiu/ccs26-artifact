#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mkdir -p logs runs/submission_gap_suite export

echo "[1/5] edge-drop robustness"
python3 scripts/run_edge_drop_robustness.py --config configs/edge_drop_robustness.yaml > logs/edge_drop_robustness.log 2>&1

echo "[2/5] micro real-trace evaluation"
python3 scripts/run_micro_real_trace.py --config configs/micro_real_trace.yaml > logs/micro_real_trace.log 2>&1

echo "[3/5] baseline sensitivity"
python3 scripts/run_baseline_sensitivity.py --config configs/baseline_sensitivity.yaml > logs/baseline_sensitivity.log 2>&1

echo "[4/5] summarize"
python3 scripts/print_submission_gap_suite_summary.py runs/submission_gap_suite | tee logs/submission_gap_suite_summary.txt

echo "[5/5] package"
bash scripts/package_submission_gap_suite.sh
