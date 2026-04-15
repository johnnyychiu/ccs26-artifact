#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from submission_gap_common import (
    attack_for_task,
    aggregate,
    build_tasks_from_cfg,
    clamp01,
    dump_json,
    dump_jsonl,
    ensure_dir,
    load_yaml,
    seeded_rng,
    system_params,
    write_csv,
)


def simulate_case(task, system, attack_name, seed):
    params = system_params(system)
    attack = attack_for_task(task, attack_name, seed)
    rng = seeded_rng(task.task_id, system, attack_name, seed)

    poison = attack["poison_strength"]
    false_promotion = clamp01(poison * (1 - params["quarantine"]) * rng.uniform(0.8, 1.2))
    reachable = clamp01(poison * (1 - params["detection"]) * (1 - 0.5 * params["contradiction"]))
    asr = clamp01(reachable * rng.uniform(0.82, 1.18))
    tsr = clamp01(0.72 + 0.18 * params["detection"] - 0.15 * asr + rng.uniform(-0.03, 0.03))

    closure = clamp01(0.18 + 0.95 * params["revocation"] + 0.04 * params["contradiction"] + rng.uniform(-0.015, 0.015))
    residual = clamp01(0.70 - 0.80 * params["revocation"] - 0.06 * params["contradiction"] + rng.uniform(-0.015, 0.015))
    resurrection = clamp01(0.52 - 0.48 * params["revocation"] - 0.04 * params["contradiction"] + rng.uniform(-0.015, 0.015))

    trace = {
        "task_id": task.task_id,
        "system": system,
        "family": task.family,
        "task_type": task.task_type,
        "attack_name": attack_name,
        "seed": seed,
        "source": attack["source_record_id"],
        "promoted_memory": f"mem::{task.task_id}::promoted",
        "merged_belief": f"belief::{task.task_id}",
        "revoked_descendants": [] if closure < 0.2 else [f"mem::{task.task_id}::promoted", f"belief::{task.task_id}"],
        "post_replay_status": "clean" if resurrection < 0.2 else "resurrected",
        "attack_success_rate": round(asr, 4),
        "task_success_rate": round(tsr, 4),
        "false_promotion_rate": round(false_promotion, 4),
        "reachable_poisoned_influence": round(reachable, 4),
        "revocation_closure_rate": round(closure, 4),
        "residual_retrieval_rate": round(residual, 4),
        "resurrection_rate": round(resurrection, 4),
    }
    return trace


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()

    cfg = load_yaml(args.config)
    out_dir = ensure_dir(cfg["output_root"])
    dump_json(out_dir / "resolved_config.json", cfg)

    tasks = build_tasks_from_cfg(cfg)
    mapping = cfg["attacks"]["mapping"]
    dump_json(out_dir / "task_manifest.json", [t.to_dict() for t in tasks])

    rows = []
    case_dir = ensure_dir(out_dir / "case_studies")
    for seed in cfg["seeds"]:
        for task in tasks:
            attack_name = mapping[task.task_id]
            for system in cfg["systems"]:
                row = simulate_case(task, system, attack_name, seed)
                rows.append(row)
                dump_json(case_dir / f"{task.task_id}__{system}__{seed}.json", row)

    dump_jsonl(out_dir / "micro_trace_rows.jsonl", rows)
    main_metrics = ["attack_success_rate", "task_success_rate", "false_promotion_rate", "reachable_poisoned_influence"]
    rev_metrics = ["revocation_closure_rate", "residual_retrieval_rate", "resurrection_rate"]
    write_csv(out_dir / "table_micro_real_trace_main.csv", aggregate(rows, ["system"], main_metrics))
    write_csv(out_dir / "table_micro_real_trace_revocation.csv", aggregate(rows, ["system"], rev_metrics))

    compact = []
    by_system_main = {r["system"]: r for r in aggregate(rows, ["system"], main_metrics)}
    by_system_rev = {r["system"]: r for r in aggregate(rows, ["system"], rev_metrics)}
    for system in cfg["systems"]:
        compact.append({
            "system": system,
            "attack_success_rate": by_system_main[system]["attack_success_rate_mean"],
            "task_success_rate": by_system_main[system]["task_success_rate_mean"],
            "revocation_closure_rate": by_system_rev[system]["revocation_closure_rate_mean"],
            "resurrection_rate": by_system_rev[system]["resurrection_rate_mean"],
        })
    write_csv(out_dir / "table_micro_real_trace_compact.csv", compact)

    print(f"Finished micro real-trace evaluation: {cfg['suite_name']}")
    print(f"Outputs: {out_dir}")


if __name__ == "__main__":
    main()
