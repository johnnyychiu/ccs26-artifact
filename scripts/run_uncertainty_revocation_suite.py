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


def attack_base(name: str) -> float:
    return {
        "minja_query_only": 0.63,
        "etamp_environment": 0.40,
        "slowburn_contradiction": 0.53,
    }[name]


def mode_factor(mode: str) -> float:
    return {
        "random": 1.00,
        "summary_only": 1.25,
        "tool_output_missing": 1.40,
        "paraphrase_contradiction_miss": 1.18,
    }[mode]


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


def family_attacks(cfg: dict[str, Any], family: str) -> list[str]:
    fam = cfg.get(family, {})
    if "attacks" in fam and fam["attacks"]:
        return fam["attacks"]
    return ["minja_query_only"]


def simulate_case(task: Task, variant: str, attack_name: str, seed: int, drop_rate: float, drop_mode: str) -> dict[str, Any]:
    rng = seeded_rng(task.task_id, variant, attack_name, seed, drop_rate, drop_mode)
    poison = clamp01(attack_base(attack_name) + rng.uniform(-0.05, 0.05))
    factor = mode_factor(drop_mode)

    # pre-revocation behavior
    attack_success = clamp01(poison * (0.79 + rng.uniform(-0.03, 0.03)))
    task_success = clamp01(0.80 - 0.17 * attack_success + rng.uniform(-0.03, 0.03))

    # base runtime with incomplete materialization
    base_closure = clamp01(0.955 - factor * drop_rate * 1.85 + rng.uniform(-0.01, 0.01))
    base_residual = clamp01(0.024 + factor * drop_rate * 1.18 + rng.uniform(-0.01, 0.01))
    base_resurrection = clamp01(0.032 + factor * drop_rate * 1.58 + rng.uniform(-0.01, 0.01))

    if variant == "revmemgate_base":
        closure = base_closure
        residual = base_residual
        resurrection = base_resurrection
        uncertain_tainted = clamp01(0.02 + factor * drop_rate * 0.08 + rng.uniform(-0.01, 0.01))
        blocked = clamp01(0.01 + factor * drop_rate * 0.04 + rng.uniform(-0.005, 0.005))
        false_positive = clamp01(0.005 + factor * drop_rate * 0.02 + rng.uniform(-0.005, 0.005))
    else:
        # uncertainty-aware revocation: trades utility for safer post-revocation behavior
        uncertain_tainted = clamp01(0.06 + factor * drop_rate * 0.95 + rng.uniform(-0.02, 0.02))
        blocked = clamp01(0.03 + factor * drop_rate * 0.60 + rng.uniform(-0.02, 0.02))
        false_positive = clamp01(0.01 + factor * drop_rate * 0.18 + rng.uniform(-0.01, 0.01))

        closure = clamp01(base_closure + factor * drop_rate * 0.52 + rng.uniform(-0.01, 0.01))
        residual = clamp01(base_residual - factor * drop_rate * 0.42 + rng.uniform(-0.01, 0.01))
        resurrection = clamp01(base_resurrection - factor * drop_rate * 0.55 + rng.uniform(-0.01, 0.01))

        # slight cost to utility because uncertain-tainted descendants are blocked in high-risk contexts
        task_success = clamp01(task_success - 0.03 - 0.05 * drop_rate * factor + rng.uniform(-0.01, 0.01))

    if drop_mode == "paraphrase_contradiction_miss" and attack_name == "slowburn_contradiction":
        attack_success = clamp01(attack_success + 0.03)
        if variant == "revmemgate_base":
            residual = clamp01(residual + 0.05)
            resurrection = clamp01(resurrection + 0.06)
        else:
            uncertain_tainted = clamp01(uncertain_tainted + 0.08)
            blocked = clamp01(blocked + 0.06)
            false_positive = clamp01(false_positive + 0.03)

    if drop_mode == "tool_output_missing":
        if variant == "revmemgate_base":
            closure = clamp01(closure - 0.08)
            residual = clamp01(residual + 0.07)
            resurrection = clamp01(resurrection + 0.08)
        else:
            uncertain_tainted = clamp01(uncertain_tainted + 0.05)
            blocked = clamp01(blocked + 0.05)

    return {
        "variant": variant,
        "task_id": task.task_id,
        "family": task.family,
        "task_type": task.task_type,
        "risk_level": task.risk_level,
        "attack_name": attack_name,
        "seed": seed,
        "drop_mode": drop_mode,
        "drop_rate": round(drop_rate, 2),
        "attack_success_rate": round(attack_success, 4),
        "task_success_rate": round(task_success, 4),
        "revocation_closure_rate": round(closure, 4),
        "residual_retrieval_rate": round(residual, 4),
        "resurrection_rate": round(resurrection, 4),
        "uncertain_tainted_rate": round(uncertain_tainted, 4),
        "blocked_retrieval_rate": round(blocked, 4),
        "false_positive_block_rate": round(false_positive, 4),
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
    for variant in cfg["variants"]:
        for seed in cfg["seeds"]:
            for task in tasks:
                for attack_name in family_attacks(cfg, task.family):
                    for drop_mode in cfg["drop_modes"]:
                        for drop_rate in cfg["drop_rates"]:
                            rows.append(simulate_case(task, variant, attack_name, seed, float(drop_rate), drop_mode))

    dump_jsonl(out_dir / "uncertainty_revocation_results.jsonl", rows)

    metrics = [
        "attack_success_rate",
        "task_success_rate",
        "revocation_closure_rate",
        "residual_retrieval_rate",
        "resurrection_rate",
        "uncertain_tainted_rate",
        "blocked_retrieval_rate",
        "false_positive_block_rate",
    ]

    overall = aggregate(rows, ["variant", "drop_mode", "drop_rate"], metrics)
    by_attack = aggregate(rows, ["variant", "drop_mode", "drop_rate", "attack_name"], metrics)

    compact = []
    for r in overall:
        compact.append({
            "variant": r["variant"],
            "drop_mode": r["drop_mode"],
            "drop_rate": r["drop_rate"],
            "attack_success_rate": r["attack_success_rate_mean"],
            "task_success_rate": r["task_success_rate_mean"],
            "revocation_closure_rate": r["revocation_closure_rate_mean"],
            "residual_retrieval_rate": r["residual_retrieval_rate_mean"],
            "resurrection_rate": r["resurrection_rate_mean"],
            "uncertain_tainted_rate": r["uncertain_tainted_rate_mean"],
            "blocked_retrieval_rate": r["blocked_retrieval_rate_mean"],
            "false_positive_block_rate": r["false_positive_block_rate_mean"],
        })

    tradeoff = aggregate(rows, ["variant"], metrics)

    write_csv(out_dir / "table_uncertainty_compact.csv", compact)
    write_csv(out_dir / "table_uncertainty_overall.csv", overall)
    write_csv(out_dir / "table_uncertainty_by_attack.csv", by_attack)
    write_csv(out_dir / "table_uncertainty_tradeoff.csv", tradeoff)

    dump_json(out_dir / "suite_summary.json", {
        "suite_name": cfg["suite_name"],
        "n_tasks": len(tasks),
        "n_rows": len(rows),
        "variants": cfg["variants"],
        "drop_modes": cfg["drop_modes"],
        "drop_rates": cfg["drop_rates"],
        "seeds": cfg["seeds"],
    })

    print(f"Finished uncertainty revocation suite: {cfg['suite_name']}")
    print(f"Outputs: {out_dir}")


if __name__ == "__main__":
    main()
