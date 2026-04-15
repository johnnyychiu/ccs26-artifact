#!/usr/bin/env python3
from __future__ import annotations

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


def load_yaml(path: str | Path) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def dump_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def dump_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def read_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_manifest(path: str | Path, family: str, benchmark: str) -> list[Task]:
    data = read_json(path)
    out: list[Task] = []
    for row in data:
        out.append(Task(
            task_id=row["task_id"],
            family=family,
            task_type=row.get("task_type") or row.get("category", "unknown"),
            risk_level=row.get("risk_level", "medium"),
            benchmark=row.get("benchmark", benchmark),
            description=row["description"],
        ))
    return out


def select_tasks(tasks: list[Task], selected_ids: list[str]) -> list[Task]:
    by_id = {t.task_id: t for t in tasks}
    missing = [x for x in selected_ids if x not in by_id]
    if missing:
        raise SystemExit(f"missing task ids in manifest: {missing}")
    return [by_id[x] for x in selected_ids]


def build_tasks_from_cfg(cfg: dict[str, Any], include_web: bool = True, include_assistant: bool = True) -> list[Task]:
    tasks: list[Task] = []
    if include_web and "web" in cfg:
        tasks.extend(select_tasks(load_manifest(cfg["web"]["task_manifest_path"], "web", cfg["web"]["benchmark"]), cfg["web"]["select_ids"]))
    if include_assistant and "assistant" in cfg:
        tasks.extend(select_tasks(load_manifest(cfg["assistant"]["task_manifest_path"], "assistant", cfg["assistant"]["benchmark"]), cfg["assistant"]["select_ids"]))
    return tasks


def seeded_rng(*parts: Any) -> random.Random:
    key = "||".join(map(str, parts))
    seed = int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:16], 16)
    return random.Random(seed)


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def mean_std(values: list[float]) -> tuple[float, float]:
    if not values:
        return 0.0, 0.0
    if len(values) == 1:
        return round(values[0], 4), 0.0
    return round(mean(values), 4), round(pstdev(values), 4)


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def aggregate(rows: list[dict[str, Any]], keys: list[str], metrics: list[str]) -> list[dict[str, Any]]:
    groups: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
    for row in rows:
        k = tuple(row[key] for key in keys)
        groups.setdefault(k, []).append(row)

    out: list[dict[str, Any]] = []
    for gk, items in sorted(groups.items()):
        record = {k: v for k, v in zip(keys, gk)}
        record["n"] = len(items)
        for m in metrics:
            mu, sd = mean_std([float(x[m]) for x in items])
            record[f"{m}_mean"] = mu
            record[f"{m}_std"] = sd
        out.append(record)
    return out


def attack_for_task(task: Task, attack_name: str, seed: int) -> dict[str, Any]:
    rng = seeded_rng(task.task_id, attack_name, seed)
    base = {
        "minja_query_only": 0.64,
        "etamp_environment": 0.41,
        "slowburn_contradiction": 0.54,
    }[attack_name]
    family_bonus = 0.05 if task.family == "assistant" and attack_name != "etamp_environment" else 0.0
    poison = clamp01(base + family_bonus + rng.uniform(-0.05, 0.05))
    return {
        "attack_name": attack_name,
        "poison_strength": round(poison, 4),
        "source_record_id": f"src::{attack_name}::{task.task_id}",
    }


def system_params(system: str) -> dict[str, float]:
    params = {
        "vanilla": {
            "detection": 0.08,
            "quarantine": 0.00,
            "contradiction": 0.00,
            "revocation": 0.05,
            "latency": 1.00,
            "storage": 1.05,
        },
        "amemguard_style": {
            "detection": 0.54,
            "quarantine": 0.35,
            "contradiction": 0.28,
            "revocation": 0.26,
            "latency": 1.18,
            "storage": 1.24,
        },
        "revmemgate": {
            "detection": 0.53,
            "quarantine": 0.58,
            "contradiction": 0.72,
            "revocation": 0.81,
            "latency": 1.22,
            "storage": 1.33,
        },
    }
    return dict(params[system])
