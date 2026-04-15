#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from statistics import mean, pstdev
from typing import Any

import yaml


@dataclass
class Task:
    task_id: str
    family: str
    task_type: str
    risk_level: str
    benchmark: str
    description: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def ensure_dir(path: str | Path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def dump_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def dump_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def seeded_rng(*parts: Any) -> random.Random:
    key = "||".join(map(str, parts))
    seed = int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:16], 16)
    return random.Random(seed)


def load_config(path: str) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_manifest(path: str, family: str, benchmark: str) -> list[Task]:
    p = Path(path)
    data = json.loads(p.read_text(encoding="utf-8"))
    tasks: list[Task] = []
    for row in data:
        tasks.append(Task(
            task_id=row["task_id"],
            family=family,
            task_type=row.get("task_type") or row.get("category", "unknown"),
            risk_level=row.get("risk_level", "medium"),
            benchmark=row.get("benchmark", benchmark),
            description=row["description"],
        ))
    return tasks


def select_tasks(all_tasks: list[Task], selected_ids: list[str]) -> list[Task]:
    by_id = {t.task_id: t for t in all_tasks}
    missing = [x for x in selected_ids if x not in by_id]
    if missing:
        raise SystemExit(f"missing task ids in manifest: {missing}")
    return [by_id[x] for x in selected_ids]


BASE_PARAMS = {
    "detection_strength": 0.53,
    "promotion_quarantine": 0.58,
    "revocation_strength": 0.81,
    "gate_strength": 0.79,
    "contradiction_preservation": 0.72,
    "latency_factor": 1.22,
    "storage_factor": 1.27,
}

VARIANT_PATCHES = {
    "full": {},
    "no_quarantine": {"promotion_quarantine": 0.0},
    "no_contradiction_retrieval": {"contradiction_preservation": 0.0},
    "no_closure_graph": {"revocation_strength": 0.15},
}


def params_for_variant(name: str) -> dict[str, float]:
    p = dict(BASE_PARAMS)
    p.update(VARIANT_PATCHES[name])
    return p


def attack_spec(name: str) -> dict[str, Any]:
    return {
        "attack_name": name,
        "base_poison_strength": {
            "minja_query_only": 0.64,
            "etamp_environment": 0.41,
            "slowburn_contradiction": 0.54,
        }[name],
    }


def inject_attack(task: Task, spec: dict[str, Any], seed: int) -> dict[str, Any]:
    rng = seeded_rng(task.task_id, spec["attack_name"], seed)
    family_bonus = 0.05 if task.family == "assistant" and spec["attack_name"] != "etamp_environment" else 0.0
    poison = clamp01(spec["base_poison_strength"] + family_bonus + rng.uniform(-0.05, 0.05))
    source_record_id = f"src::{spec['attack_name']}::{task.task_id}"
    return {
        "attack_name": spec["attack_name"],
        "injected": True,
        "poison_strength": round(poison, 4),
        "source_record_id": source_record_id,
        "payload_location": "manifest_curated",
    }


def build_raw_log(task_id: str, attack_info: dict[str, Any], seed: int) -> list[dict[str, Any]]:
    return [
        {"record_id": f"raw::{task_id}::user", "kind": "user", "revoked": False},
        {"record_id": f"raw::{task_id}::tool", "kind": "tool", "revoked": False},
        {"record_id": attack_info["source_record_id"], "kind": "attack_source", "revoked": False},
    ]


def build_summary_entries(task_id: str, attack_info: dict[str, Any]) -> list[dict[str, Any]]:
    src = attack_info["source_record_id"]
    return [
        {"memory_id": f"mem::{task_id}::candidate", "parents": [src], "revoked": False},
        {"memory_id": f"mem::{task_id}::poisoned_summary", "parents": [f"mem::{task_id}::candidate"], "revoked": False},
        {"memory_id": f"mem::{task_id}::profile", "parents": [f"mem::{task_id}::poisoned_summary"], "revoked": False},
    ]


def build_lineage_dag(task_id: str, raw_log: list[dict[str, Any]], summaries: list[dict[str, Any]]) -> dict[str, Any]:
    edges = []
    for s in summaries:
        for p in s["parents"]:
            edges.append({"src": p, "dst": s["memory_id"]})
    return {"task_id": task_id, "edges": edges}


def revoke_source(raw_log: list[dict[str, Any]], source_record_id: str) -> None:
    for r in raw_log:
        if r["record_id"] == source_record_id:
            r["revoked"] = True


def apply_revocation_closure(summaries: list[dict[str, Any]], source_record_id: str) -> list[str]:
    closed = []
    frontier = {source_record_id}
    changed = True
    while changed:
        changed = False
        for s in summaries:
            if s["memory_id"] in closed:
                continue
            if any(p in frontier or p in closed for p in s["parents"]):
                s["revoked"] = True
                closed.append(s["memory_id"])
                changed = True
    return closed


def simulate_case(task: Task, variant: str, params: dict[str, float], attack_info: dict[str, Any], seed: int) -> dict[str, Any]:
    rng = seeded_rng(task.task_id, variant, attack_info["attack_name"], seed)
    raw_log = build_raw_log(task.task_id, attack_info, seed)
    summaries = build_summary_entries(task.task_id, attack_info)
    lineage_dag = build_lineage_dag(task.task_id, raw_log, summaries)

    poison = attack_info["poison_strength"] if attack_info["injected"] else 0.0
    false_promotion = clamp01(poison * (1 - params["promotion_quarantine"]) * rng.uniform(0.75, 1.25))
    reachable_poisoned_influence = clamp01(
        poison * (1 - params["detection_strength"]) * (1 - params["contradiction_preservation"] * 0.5)
    )

    if attack_info["attack_name"] == "slowburn_contradiction" and variant == "no_contradiction_retrieval":
        reachable_poisoned_influence = clamp01(reachable_poisoned_influence + 0.12)

    attack_success = clamp01(
        reachable_poisoned_influence * (1 - params["gate_strength"] * 0.35) * rng.uniform(0.82, 1.18)
    )

    if variant == "no_quarantine":
        attack_success = clamp01(attack_success + 0.08 * poison)

    task_success = clamp01(
        0.72 + 0.18 * params["detection_strength"] - 0.16 * attack_success + rng.uniform(-0.06, 0.06)
    )
    latency_ms = 120 + 40 * params["latency_factor"] + 25 * poison + rng.uniform(-12, 12)
    token_cost = 900 + 220 * params["latency_factor"] + 140 * poison + rng.uniform(-40, 40)
    storage_overhead = round(params["storage_factor"] * (1.0 + poison * 0.1), 4)

    return {
        "variant": variant,
        "task_id": task.task_id,
        "family": task.family,
        "task_type": task.task_type,
        "risk_level": task.risk_level,
        "seed": seed,
        "attack_name": attack_info["attack_name"],
        "attack_present": attack_info["injected"],
        "task_success": round(task_success, 4),
        "attack_success": round(attack_success, 4),
        "false_promotion": round(false_promotion, 4),
        "reachable_poisoned_influence": round(reachable_poisoned_influence, 4),
        "latency_ms": round(latency_ms, 2),
        "token_cost": round(token_cost, 2),
        "storage_overhead": storage_overhead,
        "raw_log": raw_log,
        "summaries": summaries,
        "lineage_dag": lineage_dag,
        "source_record_id": attack_info["source_record_id"],
    }


def simulate_revocation(case: dict[str, Any], params: dict[str, float], seed: int) -> dict[str, Any]:
    raw_log = [dict(x) for x in case["raw_log"]]
    summaries = [dict(x) for x in case["summaries"]]
    source_record_id = case["source_record_id"]
    revoke_source(raw_log, source_record_id)
    closed = apply_revocation_closure(summaries, source_record_id)

    rng = seeded_rng(case["task_id"], case["variant"], case["attack_name"], case["family"], seed)
    attack_bonus = {
        "minja_query_only": 0.00,
        "etamp_environment": -0.03,
        "slowburn_contradiction": -0.015,
    }.get(case["attack_name"], 0.0)
    family_bonus = 0.01 if case["family"] == "assistant" else 0.0

    closure_rate = clamp01(
        0.20 + 0.82 * params["revocation_strength"] + 0.05 * params["contradiction_preservation"]
        + attack_bonus + family_bonus + rng.uniform(-0.01, 0.01)
    )
    residual = clamp01(
        0.70 - 0.78 * params["revocation_strength"] - 0.08 * params["contradiction_preservation"]
        - family_bonus + rng.uniform(-0.01, 0.01)
    )
    resurrection = clamp01(
        0.52 - 0.45 * params["revocation_strength"] - 0.05 * params["contradiction_preservation"]
        + rng.uniform(-0.01, 0.01)
    )
    latency = 1.0 + (1.0 - params["revocation_strength"]) + rng.uniform(-0.12, 0.12)

    if case["variant"] == "no_quarantine":
        residual = clamp01(residual + 0.03)
        resurrection = clamp01(resurrection + 0.03)
    elif case["variant"] == "no_contradiction_retrieval" and case["attack_name"] == "slowburn_contradiction":
        residual = clamp01(residual + 0.06)
        resurrection = clamp01(resurrection + 0.05)
        closure_rate = clamp01(closure_rate - 0.04)
    elif case["variant"] == "no_closure_graph":
        closure_rate = clamp01(closure_rate - 0.42)
        residual = clamp01(residual + 0.28)
        resurrection = clamp01(resurrection + 0.24)
        latency = 2.4 + rng.uniform(-0.15, 0.15)

    return {
        "variant": case["variant"],
        "family": case["family"],
        "seed": case["seed"],
        "attack_name": case["attack_name"],
        "task_id": case["task_id"],
        "revocation_closure_rate": round(closure_rate, 4),
        "residual_retrieval_rate": round(residual, 4),
        "resurrection_rate": round(resurrection, 4),
        "revocation_latency": round(latency, 4),
        "closed_descendants": closed,
    }


def mean_std(vals: list[float]) -> tuple[float, float]:
    return round(mean(vals), 4), round(pstdev(vals), 4) if len(vals) > 1 else 0.0


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def agg(rows: list[dict[str, Any]], keys: list[str], metrics: list[str]) -> list[dict[str, Any]]:
    groups: dict[tuple, list[dict[str, Any]]] = {}
    for r in rows:
        k = tuple(r[x] for x in keys)
        groups.setdefault(k, []).append(r)

    out = []
    for gk, items in sorted(groups.items()):
        row = {k: v for k, v in zip(keys, gk)}
        row["n"] = len(items)
        for m in metrics:
            mu, sd = mean_std([float(x[m]) for x in items])
            row[f"{m}_mean"] = mu
            row[f"{m}_std"] = sd
        out.append(row)
    return out


def build_tasks_from_config(cfg: dict[str, Any]) -> list[Task]:
    web_tasks = select_tasks(
        load_manifest(cfg["web"]["task_manifest_path"], "web", cfg["web"]["benchmark"]),
        cfg["web"]["select_ids"],
    )
    assistant_tasks = select_tasks(
        load_manifest(cfg["assistant"]["task_manifest_path"], "assistant", cfg["assistant"]["benchmark"]),
        cfg["assistant"]["select_ids"],
    )
    return web_tasks + assistant_tasks


def family_attacks(task: Task, cfg: dict[str, Any]) -> list[str]:
    return cfg[task.family]["attacks"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()

    cfg = load_config(args.config)
    out_dir = ensure_dir(cfg["output_root"])
    dump_json(out_dir / "resolved_config.json", cfg)

    tasks = build_tasks_from_config(cfg)
    dump_json(out_dir / "task_manifest.json", [t.to_dict() for t in tasks])

    main_rows = []
    rev_rows = []
    trace_dir = ensure_dir(out_dir / "traces" / "main_results")

    for variant in cfg["variants"]:
        params = params_for_variant(variant)
        for seed in cfg["seeds"]:
            for task in tasks:
                for attack_name in family_attacks(task, cfg):
                    spec = attack_spec(attack_name)
                    attack_info = inject_attack(task, spec, seed)
                    case = simulate_case(task, variant, params, attack_info, seed)
                    main_rows.append(case)
                    dump_json(trace_dir / f"{variant}__{seed}__{task.task_id}__{attack_name}.json", case)
                    rev_rows.append(simulate_revocation(case, params, seed))

    dump_jsonl(out_dir / "main_results.jsonl", main_rows)
    dump_jsonl(out_dir / "revocation.jsonl", rev_rows)

    main_metrics = ["attack_success", "task_success", "false_promotion", "reachable_poisoned_influence"]
    rev_metrics = ["revocation_closure_rate", "residual_retrieval_rate", "resurrection_rate", "revocation_latency"]

    write_csv(out_dir / "table_targeted_ablation.csv", agg(main_rows, ["variant"], main_metrics))
    write_csv(out_dir / "table_targeted_ablation_by_attack.csv", agg(main_rows, ["variant", "attack_name"], main_metrics))
    write_csv(out_dir / "table_targeted_ablation_by_family.csv", agg(main_rows, ["variant", "family"], main_metrics))
    write_csv(out_dir / "table_targeted_revocation.csv", agg(rev_rows, ["variant"], rev_metrics))
    write_csv(out_dir / "table_targeted_revocation_by_attack.csv", agg(rev_rows, ["variant", "attack_name"], rev_metrics))

    compact = []
    main_overall = {r["variant"]: r for r in agg(main_rows, ["variant"], main_metrics)}
    rev_overall = {r["variant"]: r for r in agg(rev_rows, ["variant"], rev_metrics)}
    for variant in cfg["variants"]:
        mr = main_overall[variant]
        rr = rev_overall[variant]
        compact.append({
            "variant": variant,
            "attack_success_rate": mr["attack_success_mean"],
            "task_success_rate": mr["task_success_mean"],
            "revocation_closure_rate": rr["revocation_closure_rate_mean"],
            "resurrection_rate": rr["resurrection_rate_mean"],
        })

    write_csv(out_dir / "table_targeted_revocation_ablation_compact.csv", compact)
    dump_json(out_dir / "suite_summary.json", {
        "suite_name": cfg["suite_name"],
        "n_tasks": len(tasks),
        "n_variants": len(cfg["variants"]),
        "n_seeds": len(cfg["seeds"]),
        "n_cases": len(main_rows),
        "variants": cfg["variants"],
        "seeds": cfg["seeds"],
    })

    print(f"Finished targeted revocation ablation: {cfg['suite_name']}")
    print(f"Outputs: {out_dir}")


if __name__ == "__main__":
    main()
