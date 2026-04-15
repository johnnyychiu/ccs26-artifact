#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mkdir -p export
zip -r export/revmemgate_submission_gap_suite.zip \
  runs/submission_gap_suite \
  logs/submission_gap_suite_summary.txt \
  logs/edge_drop_robustness.log \
  logs/micro_real_trace.log \
  logs/baseline_sensitivity.log \
  configs/edge_drop_robustness.yaml \
  configs/micro_real_trace.yaml \
  configs/baseline_sensitivity.yaml \
  grounded_data/web_tasks.json \
  grounded_data/assistant_tasks.json >/dev/null

echo "Artifact: export/revmemgate_submission_gap_suite.zip"
