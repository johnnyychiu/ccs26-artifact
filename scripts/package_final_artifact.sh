#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

mkdir -p export

ZIP_PATH="export/revmemgate_final_artifact.zip"
rm -f "$ZIP_PATH"

ARGS=(
  runs/final
  logs/final.log
  logs/final_smoke.log
  logs/final_postprocess.log
  logs/final_validate.log
  logs/final_summary.txt
  configs/final.yaml
  configs/final_grounded.yaml
  grounded_data/README_GROUNDED.md
)

if [[ -f logs/final_grounded.log ]]; then
  ARGS+=(logs/final_grounded.log logs/final_grounded_postprocess.log logs/final_grounded_validate.log runs/final_grounded)
fi
if [[ -f grounded_data/web_tasks.json ]]; then
  ARGS+=(grounded_data/web_tasks.json)
fi
if [[ -f grounded_data/assistant_tasks.json ]]; then
  ARGS+=(grounded_data/assistant_tasks.json)
fi

zip -r "$ZIP_PATH" "${ARGS[@]}"
echo "$ZIP_PATH"
