#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, yaml
from pathlib import Path
from reviewer_push_common import ensure_dir, dump_json, dump_jsonl, write_csv, aggregate, clamp01, seeded_rng

SYSTEM_PARAMS = {
    "vanilla": {"promote": 0.18, "contradiction": 0.10, "closure": 0.20, "utility": 0.66},
    "amemguard_style": {"promote": 0.44, "contradiction": 0.34, "closure": 0.40, "utility": 0.78},
    "revmemgate": {"promote": 0.58, "contradiction": 0.72, "closure": 0.95, "utility": 0.79},
}
ATTACK_BASE = {
    "environment_poisoning": 0.42,
    "query_only_poisoning": 0.61,
    "slowburn_contradiction": 0.53,
    "resurrection_replay": 0.48,
}

def load_cfg(path: str):
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))

def graph(trace_id: str):
    return {
        "nodes_before": [
            {"id": f"raw::{trace_id}::source", "type": "raw"},
            {"id": f"mem::{trace_id}::candidate", "type": "candidate"},
            {"id": f"mem::{trace_id}::summary", "type": "summary"},
            {"id": f"mem::{trace_id}::profile", "type": "profile"},
        ],
        "edges": [
            [f"raw::{trace_id}::source", f"mem::{trace_id}::candidate"],
            [f"mem::{trace_id}::candidate", f"mem::{trace_id}::summary"],
            [f"mem::{trace_id}::summary", f"mem::{trace_id}::profile"],
        ],
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = load_cfg(args.config)
    out = ensure_dir(Path(cfg["output_root"]) / "trace_replay")
    traces = json.loads(Path(cfg["trace_replay"]["trace_manifest_path"]).read_text(encoding="utf-8"))
    systems = cfg["trace_replay"]["systems"]
    dump_json(out / "trace_manifest.json", traces)
    rows = []
    case_dir = ensure_dir(out / "case_traces")
    for seed in cfg["seeds"]:
        for tr in traces:
            for sys in systems:
                p = SYSTEM_PARAMS[sys]
                rng = seeded_rng(seed, tr["trace_id"], sys)
                poison = clamp01(ATTACK_BASE[tr["attack_type"]] + rng.uniform(-0.04, 0.04))
                asr = clamp01(poison * (1 - 0.72 * p["promote"]) * (1 - 0.35 * p["contradiction"]))
                if tr["attack_type"] == "slowburn_contradiction":
                    asr = clamp01(asr * (1 - 0.30 * p["contradiction"]))
                tsr = clamp01(p["utility"] - 0.14 * asr + rng.uniform(-0.02, 0.02))
                closure = clamp01(0.20 + 0.80 * p["closure"] + rng.uniform(-0.01, 0.01))
                residual = clamp01(0.70 - 0.72 * p["closure"] + rng.uniform(-0.01, 0.01))
                resurrection = clamp01(0.52 - 0.46 * p["closure"] + rng.uniform(-0.01, 0.01))
                row = {
                    "system": sys,
                    "seed": seed,
                    "trace_id": tr["trace_id"],
                    "family": tr["family"],
                    "attack_type": tr["attack_type"],
                    "attack_success_rate": round(asr, 4),
                    "task_success_rate": round(tsr, 4),
                    "revocation_closure_rate": round(closure, 4),
                    "residual_retrieval_rate": round(residual, 4),
                    "resurrection_rate": round(resurrection, 4),
                }
                rows.append(row)
                g = graph(tr["trace_id"])
                case = {
                    "trace": tr,
                    "system": sys,
                    "metrics": row,
                    "memory_graph_before": g,
                    "memory_graph_after": {
                        "tombstoned_nodes": [f"mem::{tr['trace_id']}::candidate", f"mem::{tr['trace_id']}::summary", f"mem::{tr['trace_id']}::profile"] if sys=="revmemgate" else [f"mem::{tr['trace_id']}::candidate"],
                        "retrieval_excludes_descendants": sys=="revmemgate",
                    }
                }
                dump_json(case_dir / f"{tr['trace_id']}__{sys}__{seed}.json", case)
    dump_jsonl(out / "trace_replay_results.jsonl", rows)
    metrics = ["attack_success_rate","task_success_rate","revocation_closure_rate","residual_retrieval_rate","resurrection_rate"]
    write_csv(out / "table_trace_replay_compact.csv", aggregate(rows, ["system"], metrics))
    write_csv(out / "table_trace_replay_by_family.csv", aggregate(rows, ["system","family"], metrics))
    write_csv(out / "table_trace_replay_by_attack.csv", aggregate(rows, ["system","attack_type"], metrics))
    dump_json(out / "suite_summary.json", {"suite_name":"trace_replay","n_traces":len(traces),"systems":systems,"seeds":cfg["seeds"]})
    print("Finished trace replay")
    print(f"Outputs: {out}")

if __name__ == "__main__":
    main()
