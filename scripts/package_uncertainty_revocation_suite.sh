#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

mkdir -p export
zip -r export/revmemgate_uncertainty_revocation_suite.zip \
  runs/uncertainty_revocation_suite \
  logs/uncertainty_revocation_suite.log \
  logs/uncertainty_revocation_suite_summary.txt \
  configs/uncertainty_revocation_suite.yaml \
  grounded_data/web_tasks.json \
  grounded_data/assistant_tasks.json \
  > logs/uncertainty_revocation_suite_zip.log 2>&1

echo "Artifact: export/revmemgate_uncertainty_revocation_suite.zip"
