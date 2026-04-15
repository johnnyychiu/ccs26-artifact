#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

RUN_ROOT="runs/strong_accept_suite"
LOG_DIR="logs"
EXPORT_DIR="export"

mkdir -p "$RUN_ROOT" "$LOG_DIR" "$EXPORT_DIR"

python3 scripts/run_strong_accept_suite.py --config configs/strong_accept_suite.yaml > "$LOG_DIR/strong_accept_suite.log" 2>&1
python3 scripts/print_strong_accept_suite_summary.py "$RUN_ROOT" | tee "$LOG_DIR/strong_accept_suite_summary.txt"
bash scripts/package_strong_accept_suite.sh
