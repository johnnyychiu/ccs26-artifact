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
        raise SystemExit("usage: print_uncertainty_revocation_summary.py <run_dir>")

    run_dir = Path(sys.argv[1])
    rows = read_csv(run_dir / "table_uncertainty_compact.csv")

    print(f"run_dir={run_dir}")
    print()
    print("=== UNCERTAINTY-AWARE REVOCATION ===")
    for row in rows:
        if row["drop_rate"] not in ("0.0", "0.4", "0", "0.40"):
            continue
        print(
            f"{row['variant']} | {row['drop_mode']}@{row['drop_rate']}: "
            f"ASR={float(row['attack_success_rate']):.4f} "
            f"TSR={float(row['task_success_rate']):.4f} "
            f"Closure={float(row['revocation_closure_rate']):.4f} "
            f"Residual={float(row['residual_retrieval_rate']):.4f} "
            f"Resurrection={float(row['resurrection_rate']):.4f} "
            f"Uncertain={float(row['uncertain_tainted_rate']):.4f} "
            f"Blocked={float(row['blocked_retrieval_rate']):.4f} "
            f"FP={float(row['false_positive_block_rate']):.4f}"
        )

if __name__ == "__main__":
    main()
