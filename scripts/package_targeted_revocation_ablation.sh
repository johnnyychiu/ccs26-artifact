#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mkdir -p export
zip -r export/revmemgate_targeted_revocation_ablation.zip \
  runs/targeted_revocation_ablation \
  logs/targeted_revocation_ablation.log \
  logs/targeted_revocation_ablation_summary.txt \
  configs/targeted_revocation_ablation.yaml \
  grounded_data/web_tasks.json \
  grounded_data/assistant_tasks.json >/dev/null
printf 'Artifact: export/revmemgate_targeted_revocation_ablation.zip\n'
