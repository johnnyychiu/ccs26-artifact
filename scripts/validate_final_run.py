#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

BASE_REQUIRED = [
    "table_main.csv",
    "table_revocation.csv",
    "table_gate.csv",
    "table_ablation.csv",
    "table_overhead.csv",
    "figure_ablation.pdf",
    "figure_overhead.pdf",
    "suite_summary.json",
    "resolved_config.json",
    "task_manifest.json",
    "main_results.jsonl",
    "revocation.jsonl",
    "action_gate.jsonl",
    "ablation.jsonl",
    "overhead.jsonl",
    "table_main_overall.csv",
    "table_main_by_attack.csv",
    "table_main_by_family.csv",
    "table_attack_family.csv",
    "table_revocation_by_attack.csv",
    "table_ablation_by_attack.csv",
    "significance_main.csv",
    "postprocess_summary.json",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def require(cond: bool, msg: str) -> None:
    if not cond:
        raise SystemExit(f"[FAIL] {msg}")


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit("usage: validate_final_run.py <run_dir> [--grounded]")

    out_dir = Path(sys.argv[1])
    grounded = "--grounded" in sys.argv[2:]
    require(out_dir.exists(), f"missing output dir: {out_dir}")

    for name in BASE_REQUIRED:
        require((out_dir / name).exists(), f"missing required file: {name}")

    case_md = out_dir / "case_studies" / "summary.md"
    require(case_md.exists(), "missing case study summary")

    main_rows = read_csv(out_dir / "table_main.csv")
    rev_rows = read_csv(out_dir / "table_revocation.csv")
    gate_rows = read_csv(out_dir / "table_gate.csv")

    require(len(main_rows) >= (9 if grounded else 12), "table_main.csv too small")
    require(len(rev_rows) >= 1, "table_revocation.csv empty")
    require(len(gate_rows) >= 1, "table_gate.csv empty")

    require(any(float(r.get("revocation_closure_rate", 0) or 0) > 0 for r in rev_rows),
            "all revocation_closure_rate are zero")

    warning = None
    if not any(float(r.get("harmful_block_rate", 0) or 0) > 0 for r in gate_rows):
        warning = "all harmful_block_rate are zero; gate results should be treated as preliminary"

    with (out_dir / "postprocess_summary.json").open("r", encoding="utf-8") as f:
        json.load(f)

    if warning:
        print(f"[WARN] {warning}")
    print("[OK] validation passed")


if __name__ == "__main__":
    main()
