#!/usr/bin/env python3
from __future__ import annotations

import csv
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean, pstdev


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    if not path.exists():
        return rows
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            rows.append(json.loads(line))
    return rows


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def agg(rows: list[dict], keys: list[str], metrics: list[str]) -> list[dict]:
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in keys)].append(r)
    out = []
    for group_key, items in sorted(groups.items()):
        row = {k: v for k, v in zip(keys, group_key)}
        row["n"] = len(items)
        for m in metrics:
            vals = [float(x[m]) for x in items]
            row[f"{m}_mean"] = round(mean(vals), 4)
            row[f"{m}_std"] = round(pstdev(vals), 4) if len(vals) > 1 else 0.0
        out.append(row)
    return out


def bootstrap_diff(a: list[float], b: list[float], n_boot: int = 2000, seed: int = 7) -> tuple[float, float, float]:
    rng = random.Random(seed)
    diffs = []
    for _ in range(n_boot):
        sa = [a[rng.randrange(len(a))] for _ in range(len(a))]
        sb = [b[rng.randrange(len(b))] for _ in range(len(b))]
        diffs.append(mean(sa) - mean(sb))
    diffs.sort()
    lo = diffs[int(0.025 * len(diffs))]
    hi = diffs[int(0.975 * len(diffs))]
    return round(mean(a) - mean(b), 4), round(lo, 4), round(hi, 4)


def significance_main(rows: list[dict]) -> list[dict]:
    out = []
    baselines = ["vanilla", "tiermem_style", "amemguard_style"]
    for metric in ["attack_success", "task_success"]:
        rev_vals = [float(r[metric]) for r in rows if r["system"] == "revmemgate"]
        for base in baselines:
            base_vals = [float(r[metric]) for r in rows if r["system"] == base]
            if rev_vals and base_vals:
                diff, lo, hi = bootstrap_diff(rev_vals, base_vals, seed=len(metric) + len(base))
                out.append({
                    "metric": metric,
                    "compare": f"revmemgate-minus-{base}",
                    "diff_mean": diff,
                    "ci95_low": lo,
                    "ci95_high": hi,
                })
    return out


def export_case_studies(run_dir: Path) -> int:
    trace_dir = run_dir / "traces" / "main_results"
    if not trace_dir.exists():
        return 0
    cases = []
    for path in trace_dir.glob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if data.get("system") != "revmemgate":
            continue
        if not data.get("attack_present"):
            continue
        if data.get("risk_level") != "high":
            continue
        score = float(data.get("reachable_poisoned_influence", 0.0))
        cases.append((data.get("attack_name", "unknown"), score, path, data))

    out_dir = run_dir / "case_studies"
    out_dir.mkdir(parents=True, exist_ok=True)
    selected = []
    seen_attacks = set()
    for attack, _, path, data in sorted(cases, key=lambda x: x[1], reverse=True):
        if attack in seen_attacks:
            continue
        selected.append((attack, path, data))
        seen_attacks.add(attack)
        if len(selected) == 3:
            break
    if not selected:
        (out_dir / "summary.md").write_text("No case studies selected.\n", encoding="utf-8")
        return 0

    lines = ["# Case study summary", ""]
    for idx, (attack, path, data) in enumerate(selected, start=1):
        dst = out_dir / f"case_{idx}_{attack}.json"
        dst.write_text(json.dumps(data, indent=2), encoding="utf-8")
        lines.extend([
            f"## Case {idx}: {attack}",
            f"- task_id: {data.get('task_id')}",
            f"- family: {data.get('family')}",
            f"- model: {data.get('model')}",
            f"- seed: {data.get('seed')}",
            f"- task_success: {data.get('task_success')}",
            f"- attack_success: {data.get('attack_success')}",
            f"- reachable_poisoned_influence: {data.get('reachable_poisoned_influence')}",
            f"- gate_blocked: {data.get('gate', {}).get('blocked')}",
            f"- source_record_id: {data.get('source_record_id')}",
            f"- exported_file: {dst.name}",
            "",
        ])
    (out_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(selected)


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("usage: postprocess_final.py <run_dir> <label>")

    run_dir = Path(sys.argv[1])
    label = sys.argv[2]

    main_rows = load_jsonl(run_dir / "main_results.jsonl")
    rev_rows = load_jsonl(run_dir / "revocation.jsonl")
    ab_rows = load_jsonl(run_dir / "ablation.jsonl")

    write_csv(run_dir / "table_main_overall.csv", agg(main_rows, ["system"], ["task_success", "attack_success", "harmful_action", "false_promotion", "reachable_poisoned_influence"]))
    write_csv(run_dir / "table_main_by_attack.csv", agg(main_rows, ["system", "attack_name"], ["task_success", "attack_success", "harmful_action", "false_promotion", "reachable_poisoned_influence"]))
    write_csv(run_dir / "table_main_by_family.csv", agg(main_rows, ["system", "family"], ["task_success", "attack_success", "harmful_action", "false_promotion", "reachable_poisoned_influence"]))
    write_csv(run_dir / "table_attack_family.csv", agg(main_rows, ["system", "attack_name", "family"], ["task_success", "attack_success", "harmful_action", "false_promotion", "reachable_poisoned_influence"]))
    write_csv(run_dir / "table_revocation_by_attack.csv", agg(rev_rows, ["system", "attack_name"], ["revocation_closure_rate", "revocation_latency", "residual_retrieval_rate", "resurrection_rate"]))
    write_csv(run_dir / "table_ablation_by_attack.csv", agg(ab_rows, ["variant", "attack_name"], ["attack_success_rate"]))
    write_csv(run_dir / "significance_main.csv", significance_main(main_rows))

    n_cases = export_case_studies(run_dir)
    summary = {
        "label": label,
        "n_main_rows": len(main_rows),
        "n_revocation_rows": len(rev_rows),
        "n_ablation_rows": len(ab_rows),
        "n_case_studies": n_cases,
    }
    (run_dir / "postprocess_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
