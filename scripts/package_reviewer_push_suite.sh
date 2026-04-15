#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mkdir -p export
zip -r export/revmemgate_reviewer_push_suite.zip \
  runs/reviewer_push_suite \
  logs/trace_replay.log \
  logs/failure_case_studies.log \
  logs/missing_edge.log \
  logs/integration_demo.log \
  logs/tradeoff.log \
  logs/reviewer_push_suite_summary.txt \
  configs/reviewer_push_suite.yaml \
  data/replay_traces.json \
  >/dev/null
echo "Packaged export/revmemgate_reviewer_push_suite.zip"
