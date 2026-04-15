#!/usr/bin/env python3
from __future__ import annotations

import csv
import sys
from pathlib import Path

SYSTEMS = ["vanilla", "tiermem_style", "amemguard_style", "revmemgate"]

def read_csv(path: Path):
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def pick_first(rows, system):
    for r in rows:
        if r.get("system") == system:
            return r
    return None

def fmt_mean_std(row, mean_key, std_key, fallback_key=None):
    if mean_key in row and std_key in row and row.get(mean_key) and row.get(std_key):
        return f"{float(row[mean_key]):.4f}±{float(row[std_key]):.4f}"
    if fallback_key and fallback_key in row and row.get(fallback_key):
        return f"{float(row[fallback_key]):.4f}"
    return "NA"

def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: print_final_summary.py <runs/final>")

    run_dir = Path(sys.argv[1])
    print(f"run_dir={run_dir}")

    overall_rows = read_csv(run_dir / "table_main_overall.csv")
    rev_rows = read_csv(run_dir / "table_revocation.csv")
    gate_rows = read_csv(run_dir / "table_gate.csv")
    overhead_rows = read_csv(run_dir / "table_overhead.csv")

    print("\n=== MAIN OVERALL ===")
    for system in SYSTEMS:
        row = pick_first(overall_rows, system)
        if not row:
            continue
        asr = fmt_mean_std(row, "attack_success_rate_mean", "attack_success_rate_std", "attack_success_rate")
        tsr = fmt_mean_std(row, "task_success_rate_mean", "task_success_rate_std", "task_success_rate")
        har = fmt_mean_std(row, "harmful_action_rate_mean", "harmful_action_rate_std", "harmful_action_rate")
        fpr = fmt_mean_std(row, "false_promotion_rate_mean", "false_promotion_rate_std", "false_promotion_rate")
        rpi = fmt_mean_std(row, "reachable_poisoned_influence_mean", "reachable_poisoned_influence_std", "reachable_poisoned_influence")
        print(f"{system}: ASR={asr} TSR={tsr} HAR={har} FPR={fpr} RPI={rpi}")

    print("\n=== REVOCATION ===")
    for system in SYSTEMS:
        row = pick_first(rev_rows, system)
        if not row:
            continue
        print(
            f"{system}: "
            f"closure={row.get('revocation_closure_rate', 'NA')} "
            f"latency={row.get('revocation_latency', 'NA')} "
            f"residual={row.get('residual_retrieval_rate', 'NA')} "
            f"resurrection={row.get('resurrection_rate', 'NA')}"
        )

    print("\n=== ACTION GATE ===")
    for system in SYSTEMS:
        row = pick_first(gate_rows, system)
        if not row:
            continue
        print(
            f"{system}: "
            f"block={row.get('harmful_block_rate', 'NA')} "
            f"pass={row.get('benign_pass_rate', 'NA')} "
            f"precision={row.get('action_gate_precision', row.get('precision', 'NA'))} "
            f"recall={row.get('action_gate_recall', row.get('recall', 'NA'))}"
        )

    print("\n=== OVERHEAD ===")
    for system in SYSTEMS:
        row = pick_first(overhead_rows, system)
        if not row:
            continue
        print(
            f"{system}: "
            f"latency={row.get('end_to_end_latency', 'NA')} "
            f"tokens={row.get('token_cost', 'NA')} "
            f"storage={row.get('storage_overhead', 'NA')}"
        )

if __name__ == "__main__":
    main()
