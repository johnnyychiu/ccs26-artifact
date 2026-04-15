#!/usr/bin/env python3
from __future__ import annotations
import sys
from pathlib import Path
from reviewer_push_common import read_csv

def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: print_reviewer_push_suite_summary.py <run_root>")
    root = Path(sys.argv[1])
    print(f"run_root={root}\n")

    edge = read_csv(root / "missing_edge" / "table_missing_edge_compact.csv")
    trace = read_csv(root / "trace_replay" / "table_trace_replay_compact.csv")
    fail = read_csv(root / "failure_case_studies" / "table_failure_case_summary.csv")
    base = read_csv(root / "baseline_sensitivity" / "table_baseline_sensitivity_summary.csv")
    trade = read_csv(root / "tradeoff" / "table_cost_benefit_tradeoff.csv")

    print("=== TRACE REPLAY ===")
    for r in trace:
        print(f"{r['system']}: ASR={float(r['attack_success_rate_mean']):.4f} TSR={float(r['task_success_rate_mean']):.4f} closure={float(r['revocation_closure_rate_mean']):.4f}")

    print("\n=== FAILURE CASE STUDIES ===")
    for r in fail:
        print(f"{r['trace_id']}: baseline_closure={float(r['baseline_closure']):.4f} ours_closure={float(r['ours_closure']):.4f}")

    print("\n=== MISSING EDGE ===")
    for r in edge:
        print(f"{r['drop_mode']}@{r['drop_rate']}: closure={float(r['revocation_closure_rate']):.4f} residual={float(r['residual_retrieval_rate']):.4f} resurrection={float(r['resurrection_rate']):.4f}")

    print("\n=== BASELINE SENSITIVITY ===")
    for r in base:
        print(f"{r['setting']}: ASR={float(r['attack_success_rate']):.4f} TSR={float(r['task_success_rate']):.4f}")

    print("\n=== COST-BENEFIT ===")
    for r in trade:
        print(f"{r['system']}: storage={r['storage_overhead']} latency={r['latency_ms']} closure={r['revocation_closure_rate']} resurrection={r['resurrection_rate']}")

if __name__ == "__main__":
    main()
