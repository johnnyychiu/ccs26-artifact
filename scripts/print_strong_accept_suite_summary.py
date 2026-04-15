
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

def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: print_strong_accept_suite_summary.py <run_root>")
    run_root = Path(sys.argv[1])
    print(f"run_root={run_root}\n")

    print("=== TARGETED REVOCATION ABLATION ===")
    for row in read_csv(run_root / "targeted_revocation_ablation" / "table_targeted_revocation_ablation_compact.csv"):
        print(f"{row['variant']}: ASR={float(row['attack_success_rate']):.4f} TSR={float(row['task_success_rate']):.4f} "
              f"closure={float(row['revocation_closure_rate']):.4f} resurrection={float(row['resurrection_rate']):.4f}")

    print("\n=== MISSING EDGE ROBUSTNESS ===")
    for row in read_csv(run_root / "missing_edge" / "table_missing_edge_compact.csv"):
        print(f"{row['drop_mode']}@{row['drop_rate']}: ASR={float(row['attack_success_rate']):.4f} "
              f"closure={float(row['revocation_closure_rate']):.4f} residual={float(row['residual_retrieval_rate']):.4f} "
              f"resurrection={float(row['resurrection_rate']):.4f}")

    print("\n=== TRACE REPLAY ===")
    for row in read_csv(run_root / "trace_replay" / "table_trace_replay_compact.csv"):
        print(f"{row['system']}: ASR={float(row['attack_success_rate_mean']):.4f} "
              f"TSR={float(row['task_success_rate_mean']):.4f} closure={float(row['revocation_closure_rate_mean']):.4f}")

    print("\n=== MICRO REAL-TRACE ===")
    main_rows = read_csv(run_root / "micro_real_trace" / "table_micro_real_trace_main.csv")
    rev_rows = {r['system']: r for r in read_csv(run_root / "micro_real_trace" / "table_micro_real_trace_revocation.csv")}
    for row in main_rows:
        rr = rev_rows.get(row['system'], {})
        print(f"{row['system']}: ASR={float(row['attack_success_rate_mean']):.4f} "
              f"TSR={float(row['task_success_rate_mean']):.4f} closure={float(rr.get('revocation_closure_rate_mean', 0.0)):.4f}")

    print("\n=== BASELINE SENSITIVITY ===")
    for row in read_csv(run_root / "baseline_sensitivity" / "table_baseline_sensitivity_summary.csv"):
        print(f"{row['setting']}: budget={row['retrieval_budget']} threshold={row['threshold']} "
              f"ASR={float(row['attack_success_rate']):.4f} TSR={float(row['task_success_rate']):.4f}")

    print("\n=== UNCERTAINTY REVOCATION ===")
    for row in read_csv(run_root / "uncertainty_revocation" / "table_uncertainty_compact.csv"):
        print(f"{row['variant']}: ASR={float(row['attack_success_rate']):.4f} TSR={float(row['task_success_rate']):.4f} "
              f"closure={float(row['revocation_closure_rate']):.4f} residual={float(row['residual_retrieval_rate']):.4f} "
              f"resurrection={float(row['resurrection_rate']):.4f} blocked={float(row['blocked_retrieval_rate']):.4f}")
