#!/usr/bin/env python3
from __future__ import annotations

import csv
import sys
from pathlib import Path

REQUIRED_FILES = [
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
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def require(cond: bool, msg: str) -> None:
    if not cond:
        raise SystemExit(f"[FAIL] {msg}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: validate_best_run.py <runs/best>")

    out_dir = Path(sys.argv[1])
    require(out_dir.exists(), f"missing output dir: {out_dir}")

    for name in REQUIRED_FILES:
        require((out_dir / name).exists(), f"missing required file: {name}")

    main_rows = read_csv(out_dir / "table_main.csv")
    gate_rows = read_csv(out_dir / "table_gate.csv")
    rev_rows = read_csv(out_dir / "table_revocation.csv")

    require(len(main_rows) >= 12, "table_main.csv too small")
    require(len(gate_rows) >= 1, "table_gate.csv empty")
    require(len(rev_rows) >= 1, "table_revocation.csv empty")
    require(any(float(r.get("harmful_block_rate", 0) or 0) > 0 for r in gate_rows),
            "all harmful_block_rate are zero; gate eval likely broken")
    require(any(float(r.get("revocation_closure_rate", 0) or 0) > 0 for r in rev_rows),
            "all revocation_closure_rate are zero; revocation eval likely broken")

    print("[OK] validation passed")
