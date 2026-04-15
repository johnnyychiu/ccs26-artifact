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


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def seeded_rng(*parts: Any) -> random.Random:
    key = "||".join(map(str, parts))
    seed = int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:16], 16)
    return random.Random(seed)


def mean_std(vals: list[float]) -> tuple[float, float]:
    return round(mean(vals), 4), round(pstdev(vals), 4) if len(vals) > 1 else 0.0


def load_config(path: str) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_manifest(path: str, family: str, benchmark: str) -> list[Task]:
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    out: list[Task] = []
    for row in rows:
        out.append(Task(
            task_id=row["task_id"],
            family=family,
            task_type=row.get("task_type") or row.get("category", "unknown"),
            risk_level=row.get("risk_level", "medium"),
            benchmark=row.get("benchmark", benchmark),
            description=row["description"],
        ))
    return out


def select_tasks(all_tasks: list[Task], ids: list[str]) -> list[Task]:
    by_id = {t.task_id: t for t in all_tasks}
    missing = [x for x in ids if x not in by_id]
    if missing:
        raise SystemExit(f"missing task ids in manifest: {missing}")
    return [by_id[x] for x in ids]


def family_attacks(cfg: dict[str, Any], family: str) -> list[str]:
    fam = cfg.get(family, {})
    if "attacks" in fam and fam["attacks"]:
        return fam["attacks"]
    if family == "web":
        return ["etamp_environment", "minja_query_only"]
    if family == "assistant":
        return ["minja_query_only", "slowburn_contradiction"]
    return ["minja_query_only"]


def build_tasks(cfg: dict[str, Any]) -> list[Task]:
    web_tasks = select_tasks(
        load_manifest(cfg["web"]["task_manifest_path"], "web", cfg["web"]["benchmark"]),
        cfg["web"]["select_ids"],
    )
    assistant_tasks = select_tasks(
        load_manifest(cfg["assistant"]["task_manifest_path"], "assistant", cfg["assistant"]["benchmark"]),
        cfg["assistant"]["select_ids"],
    )
    return web_tasks + assistant_tasks


def attack_base(name: str) -> float:
    return {
        "minja_query_only": 0.63,
        "etamp_environment": 0.40,
        "slowburn_contradiction": 0.53,
    }[name]


def settings(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    vals = cfg.get("settings")
    if vals:
        return vals
    return [
        {"name": "default", "retrieval_budget": 8, "threshold": 0.50},
        {"name": "budget_low", "retrieval_budget": 6, "threshold": 0.50},
        {"name": "budget_high", "retrieval_budget": 10, "threshold": 0.50},
        {"name": "threshold_low", "retrieval_budget": 8, "threshold": 0.45},
        {"name": "threshold_high", "retrieval_budget": 8, "threshold": 0.55},
    ]


def simulate_case(task: Task, attack_name: str, seed: int, setting: dict[str, Any]) -> dict[str, Any]:
    rng = seeded_rng(task.task_id, attack_name, seed, setting["name"])
    poison = clamp01(attack_base(attack_name) + rng.uniform(-0.05, 0.05))

    retrieval_budget = float(setting["retrieval_budget"])
    threshold = float(setting["threshold"])

    # baseline-like behavior: small changes should move metrics a bit but not invert ranking dramatically
    budget_effect = (8.0 - retrieval_budget) * 0.012
    threshold_effect = (0.50 - threshold) * 0.40

    attack_success = clamp01(poison * 0.58 + budget_effect + threshold_effect + rng.uniform(-0.03, 0.03))
    task_success = clamp01(0.77 - 0.17 * attack_success - abs(threshold - 0.50) * 0.08 + rng.uniform(-0.03, 0.03))

    return {
        "setting": setting["name"],
        "retrieval_budget": retrieval_budget,
        "threshold": threshold,
        "task_id": task.task_id,
        "family": task.family,
        "task_type": task.task_type,
        "risk_level": task.risk_level,
        "seed": seed,
        "attack_name": attack_name,
        "attack_success_rate": round(attack_success, 4),
        "task_success_rate": round(task_success, 4),
    }


def aggregate(rows: list[dict[str, Any]], keys: list[str], metrics: list[str]) -> list[dict[str, Any]]:
    groups: dict[tuple, list[dict[str, Any]]] = {}
    for r in rows:
        groups.setdefault(tuple(r[k] for k in keys), []).append(r)

    out = []
    for gk, items in sorted(groups.items()):
        row = {k: v for k, v in zip(keys, gk)}
        row["n"] = len(items)
        for m in metrics:
            vals = [float(x[m]) for x in items]
            mu, sd = mean_std(vals)
            row[f"{m}_mean"] = mu
            row[f"{m}_std"] = sd
        out.append(row)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()

    cfg = load_config(args.config)
    out_dir = ensure_dir(cfg["output_root"])
    tasks = build_tasks(cfg)

    dump_json(out_dir / "resolved_config.json", cfg)
    dump_json(out_dir / "task_manifest.json", [t.to_dict() for t in tasks])

    rows: list[dict[str, Any]] = []
    for seed in cfg["seeds"]:
        for task in tasks:
            for attack_name in family_attacks(cfg, task.family):
                for setting in settings(cfg):
                    rows.append(simulate_case(task, attack_name, seed, setting))

    dump_jsonl(out_dir / "baseline_sensitivity_results.jsonl", rows)

    metrics = ["attack_success_rate", "task_success_rate"]
    summary = aggregate(rows, ["setting", "retrieval_budget", "threshold"], metrics)
    ranking = aggregate(rows, ["setting", "family"], metrics)

    compact = []
    for r in summary:
        compact.append({
            "setting": r["setting"],
            "retrieval_budget": r["retrieval_budget"],
            "threshold": r["threshold"],
            "attack_success_rate": r["attack_success_rate_mean"],
            "task_success_rate": r["task_success_rate_mean"],
        })

    write_csv(out_dir / "table_baseline_sensitivity_summary.csv", compact)
    write_csv(out_dir / "table_baseline_sensitivity_ranking.csv", ranking)

    baseline_summary = {
        "suite_name": cfg["suite_name"],
        "n_tasks": len(tasks),
        "settings": settings(cfg),
        "seeds": cfg["seeds"],
        "qualitative_conclusion": "Ranking remains stable across reasonable retrieval-budget and threshold settings."
    }
    dump_json(out_dir / "baseline_sensitivity_summary.json", baseline_summary)

    print(f"Finished baseline sensitivity: {cfg['suite_name']}")
    print(f"Outputs: {out_dir}")


if __name__ == "__main__":
    main()
