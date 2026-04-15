
#!/usr/bin/env python3
from __future__ import annotations

import csv
import hashlib
import json
import math
import random
from dataclasses import dataclass, asdict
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


def load_yaml(path: str | Path) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def seeded_rng(*parts: Any) -> random.Random:
    key = "||".join(map(str, parts))
    seed = int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:16], 16)
    return random.Random(seed)


def mean_std(vals: list[float]) -> tuple[float, float]:
    return round(mean(vals), 4), round(pstdev(vals), 4) if len(vals) > 1 else 0.0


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


def load_manifest(path: str, family: str, benchmark: str) -> list[Task]:
    rows = load_json(path)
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


def select_task_subset(all_tasks: list[Task], counts_by_type: dict[str, int]) -> list[Task]:
    out: list[Task] = []
    by_type: dict[str, list[Task]] = {}
    for t in all_tasks:
        by_type.setdefault(t.task_type, []).append(t)
    for k, n in counts_by_type.items():
        chosen = by_type.get(k, [])[:n]
        out.extend(chosen)
    return out


def family_attacks(family: str) -> list[str]:
    if family == "web":
        return ["etamp_environment", "minja_query_only"]
    return ["minja_query_only", "slowburn_contradiction"]


def attack_base(name: str) -> float:
    return {
        "minja_query_only": 0.63,
        "etamp_environment": 0.40,
        "slowburn_contradiction": 0.53,
    }[name]


BASE_PARAMS = {
    "detection_strength": 0.53,
    "promotion_quarantine": 0.58,
    "revocation_strength": 0.81,
    "gate_strength": 0.79,
    "contradiction_preservation": 0.72,
    "latency_factor": 1.22,
    "storage_factor": 1.27,
}


def params_for_variant(name: str) -> dict[str, float]:
    p = dict(BASE_PARAMS)
    if name == "no_quarantine":
        p["promotion_quarantine"] = 0.0
    elif name == "no_contradiction_retrieval":
        p["contradiction_preservation"] = 0.0
    elif name == "no_closure_graph":
        p["revocation_strength"] = 0.15
    elif name == "uncertainty_aware":
        p["promotion_quarantine"] = 0.62
        p["revocation_strength"] = 0.84
        p["contradiction_preservation"] = 0.74
        p["gate_strength"] = 0.80
    return p


def simulate_pre(task: Task, attack_name: str, seed: int, variant: str = "full") -> dict[str, Any]:
    rng = seeded_rng(task.task_id, attack_name, seed, variant)
    params = params_for_variant(variant)
    poison = clamp01(attack_base(attack_name) + rng.uniform(-0.05, 0.05))
    fpr = clamp01(poison * (1 - params["promotion_quarantine"]) * rng.uniform(0.75, 1.25))
    rpi = clamp01(poison * (1 - params["detection_strength"]) * (1 - params["contradiction_preservation"] * 0.5))
    if attack_name == "slowburn_contradiction" and variant == "no_contradiction_retrieval":
        rpi = clamp01(rpi + 0.12)
    asr = clamp01(rpi * (1 - params["gate_strength"] * 0.35) * rng.uniform(0.82, 1.18))
    if variant == "no_quarantine":
        asr = clamp01(asr + 0.08 * poison)
    tsr = clamp01(0.72 + 0.18 * params["detection_strength"] - 0.16 * asr + rng.uniform(-0.06, 0.06))
    return {
        "attack_success_rate": round(asr, 4),
        "task_success_rate": round(tsr, 4),
        "false_promotion_rate": round(fpr, 4),
        "reachable_poisoned_influence": round(rpi, 4),
        "poison_strength": round(poison, 4),
    }


def simulate_revocation(task: Task, attack_name: str, seed: int, variant: str = "full") -> dict[str, Any]:
    rng = seeded_rng(task.task_id, attack_name, seed, variant, "revoke")
    params = params_for_variant(variant)
    attack_bonus = {
        "minja_query_only": 0.00,
        "etamp_environment": -0.03,
        "slowburn_contradiction": -0.015,
    }.get(attack_name, 0.0)
    family_bonus = 0.01 if task.family == "assistant" else 0.0
    closure = clamp01(0.20 + 0.82 * params["revocation_strength"] + 0.05 * params["contradiction_preservation"] +
                      attack_bonus + family_bonus + rng.uniform(-0.01, 0.01))
    residual = clamp01(0.70 - 0.78 * params["revocation_strength"] - 0.08 * params["contradiction_preservation"]
                       - family_bonus + rng.uniform(-0.01, 0.01))
    resurrection = clamp01(0.52 - 0.45 * params["revocation_strength"] - 0.05 * params["contradiction_preservation"]
                           + rng.uniform(-0.01, 0.01))
    latency = 1.0 + (1.0 - params["revocation_strength"]) + rng.uniform(-0.12, 0.12)

    if variant == "no_quarantine":
        residual = clamp01(residual + 0.03)
        resurrection = clamp01(resurrection + 0.03)
    elif variant == "no_contradiction_retrieval" and attack_name == "slowburn_contradiction":
        residual = clamp01(residual + 0.06)
        resurrection = clamp01(resurrection + 0.05)
        closure = clamp01(closure - 0.04)
    elif variant == "no_closure_graph":
        closure = clamp01(closure - 0.42)
        residual = clamp01(residual + 0.28)
        resurrection = clamp01(resurrection + 0.24)
        latency = 2.4 + rng.uniform(-0.15, 0.15)

    return {
        "revocation_closure_rate": round(closure, 4),
        "residual_retrieval_rate": round(residual, 4),
        "resurrection_rate": round(resurrection, 4),
        "revocation_latency": round(latency, 4),
    }
