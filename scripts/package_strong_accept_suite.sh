#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

mkdir -p export
zip -rq export/revmemgate_strong_accept_suite.zip \
  runs/strong_accept_suite \
  logs/strong_accept_suite.log \
  logs/strong_accept_suite_summary.txt \
  configs/strong_accept_suite.yaml \
  grounded_data/web_tasks.json \
  grounded_data/assistant_tasks.json

echo "Artifact: export/revmemgate_strong_accept_suite.zip"
