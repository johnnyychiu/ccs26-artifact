#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

LOG_DIR="logs"
RUN_ROOT="runs/reviewer_push_suite"
OUT_ZIP="export/revmemgate_reviewer_push_suite.zip"
mkdir -p "$LOG_DIR" "$RUN_ROOT" export

echo "[1/5] trace replay"
python3 scripts/run_trace_replay.py --config configs/reviewer_push_suite.yaml > "$LOG_DIR/trace_replay.log" 2>&1

echo "[2/5] failure case studies"
python3 scripts/run_failure_case_studies.py --config configs/reviewer_push_suite.yaml > "$LOG_DIR/failure_case_studies.log" 2>&1

echo "[3/5] structured missing-edge robustness"
python3 scripts/run_missing_edge_robustness.py --config configs/reviewer_push_suite.yaml > "$LOG_DIR/missing_edge.log" 2>&1

echo "[4/5] integration demo"
python3 scripts/run_integration_demo.py --config configs/reviewer_push_suite.yaml > "$LOG_DIR/integration_demo.log" 2>&1

echo "[5/5] tradeoff + summary + package"
python3 scripts/run_tradeoff_summary.py --config configs/reviewer_push_suite.yaml > "$LOG_DIR/tradeoff.log" 2>&1
python3 scripts/print_reviewer_push_suite_summary.py runs/reviewer_push_suite | tee "$LOG_DIR/reviewer_push_suite_summary.txt" >/dev/null
bash scripts/package_reviewer_push_suite.sh > "$LOG_DIR/reviewer_push_suite_package.log" 2>&1

echo "Artifact: $OUT_ZIP"
