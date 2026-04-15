#!/usr/bin/env python3
from __future__ import annotations

import csv
import sys
from pathlib import Path

def read_csv(path: Path):
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def val(row, *names, default="NA"):
    for n in names:
        if n in row and row[n] not in ("", None):
            return row[n]
    return default

def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: print_submission_gap_suite_summary.py <run_root>")

    run_root = Path(sys.argv[1])
    print(f"run_root={run_root}")
    print()

    edge_rows = read_csv(run_root / "edge_drop_robustness" / "table_edge_drop_compact.csv")
    micro_main = read_csv(run_root / "micro_real_trace" / "table_micro_real_trace_main.csv")
    micro_rev = read_csv(run_root / "micro_real_trace" / "table_micro_real_trace_revocation.csv")
    base_rows = read_csv(run_root / "baseline_sensitivity" / "table_baseline_sensitivity_summary.csv")

    print("=== EDGE-DROP ROBUSTNESS ===")
    for row in edge_rows:
        print(
            f"{val(row, 'drop_mode')}@{val(row, 'drop_rate')}: "
            f"ASR={float(val(row, 'attack_success_rate')):.4f} "
            f"TSR={float(val(row, 'task_success_rate')):.4f} "
            f"closure={float(val(row, 'revocation_closure_rate', 'closure')):.4f} "
            f"residual={float(val(row, 'residual_retrieval_rate', 'residual')):.4f} "
            f"resurrection={float(val(row, 'resurrection_rate', 'resurrection')):.4f}"
        )

    print()
    print("=== MICRO REAL-TRACE MAIN ===")
    for row in micro_main:
        label = val(row, "system", "variant", "name")
        print(
            f"{label}: "
            f"ASR={float(val(row, 'attack_success_rate', 'attack_success_rate_mean')):.4f} "
            f"TSR={float(val(row, 'task_success_rate', 'task_success_rate_mean')):.4f}"
        )

    print()
    print("=== MICRO REAL-TRACE REVOCATION ===")
    for row in micro_rev:
        label = val(row, "system", "variant", "name")
        print(
            f"{label}: "
            f"closure={float(val(row, 'revocation_closure_rate', 'revocation_closure_rate_mean')):.4f} "
            f"residual={float(val(row, 'residual_retrieval_rate', 'residual_retrieval_rate_mean')):.4f} "
            f"resurrection={float(val(row, 'resurrection_rate', 'resurrection_rate_mean')):.4f}"
        )

    print()
    print("=== BASELINE SENSITIVITY ===")
    for row in base_rows:
        print(
            f"{val(row, 'setting')}: "
            f"budget={val(row, 'retrieval_budget')} "
            f"threshold={val(row, 'threshold')} "
            f"ASR={float(val(row, 'attack_success_rate', 'attack_success_rate_mean')):.4f} "
            f"TSR={float(val(row, 'task_success_rate', 'task_success_rate_mean')):.4f}"
        )

if __name__ == "__main__":
    main()
