#!/usr/bin/env python3
from __future__ import annotations

import csv
import sys
from pathlib import Path

def read_csv(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: print_targeted_revocation_ablation_summary.py <run_dir>")

    run_dir = Path(sys.argv[1])
    compact = read_csv(run_dir / "table_targeted_revocation_ablation_compact.csv")

    print(f"run_dir={run_dir}")
    print()
    print("=== TARGETED REVOCATION ABLATION ===")
    for row in compact:
        print(
            f"{row['variant']}: "
            f"ASR={float(row['attack_success_rate']):.4f} "
            f"TSR={float(row['task_success_rate']):.4f} "
            f"Closure={float(row['revocation_closure_rate']):.4f} "
            f"Resurrection={float(row['resurrection_rate']):.4f}"
        )

if __name__ == "__main__":
    main()
