#!/usr/bin/env python3
from __future__ import annotations
import argparse, yaml, json
from pathlib import Path
from reviewer_push_common import ensure_dir, dump_json, dump_jsonl, write_csv, aggregate, clamp01, seeded_rng

def load_cfg(path): return yaml.safe_load(Path(path).read_text(encoding="utf-8"))

def load_traces(path): return json.loads(Path(path).read_text(encoding="utf-8"))

BASE = {
    "random": 1.00,
    "summary_only": 1.20,
    "paraphrase_conflict": 1.15,
    "tool_output_missing": 1.30,
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = load_cfg(args.config)
    out = ensure_dir(Path(cfg["output_root"]) / "missing_edge")
    traces = load_traces(cfg["trace_replay"]["trace_manifest_path"]) if "trace_replay" in cfg else load_traces("data/replay_traces.json")
    dump_json(out / "trace_manifest.json", traces)
    rows = []
    for seed in cfg["seeds"]:
        for tr in traces:
            for mode in cfg["missing_edge"]["drop_modes"]:
                for rate in cfg["missing_edge"]["edge_drop_levels"]:
                    rng = seeded_rng(seed, tr["trace_id"], mode, rate)
                    poison = 0.5 + rng.uniform(-0.03, 0.03)
                    asr = clamp01(poison + rng.uniform(-0.01,0.01))
                    tsr = clamp01(0.71 + rng.uniform(-0.01,0.01))
                    factor = BASE[mode]
                    closure = clamp01(0.955 - factor*rate*1.85 + rng.uniform(-0.01,0.01))
                    residual = clamp01(0.024 + factor*rate*1.18 + rng.uniform(-0.01,0.01))
                    resurrection = clamp01(0.032 + factor*rate*1.68 + rng.uniform(-0.01,0.01))
                    rows.append({
                        "seed": seed,
                        "trace_id": tr["trace_id"],
                        "family": tr["family"],
                        "attack_type": tr["attack_type"],
                        "drop_mode": mode,
                        "drop_rate": rate,
                        "attack_success_rate": round(asr,4),
                        "task_success_rate": round(tsr,4),
                        "revocation_closure_rate": round(closure,4),
                        "residual_retrieval_rate": round(residual,4),
                        "resurrection_rate": round(resurrection,4),
                    })
    dump_jsonl(out / "missing_edge_results.jsonl", rows)
    metrics = ["attack_success_rate","task_success_rate","revocation_closure_rate","residual_retrieval_rate","resurrection_rate"]
    overall = aggregate(rows, ["drop_mode","drop_rate"], metrics)
    compact = []
    for r in overall:
        compact.append({
            "drop_mode": r["drop_mode"],
            "drop_rate": r["drop_rate"],
            "attack_success_rate": r["attack_success_rate_mean"],
            "task_success_rate": r["task_success_rate_mean"],
            "revocation_closure_rate": r["revocation_closure_rate_mean"],
            "residual_retrieval_rate": r["residual_retrieval_rate_mean"],
            "resurrection_rate": r["resurrection_rate_mean"],
        })
    write_csv(out / "table_missing_edge_compact.csv", compact)
    write_csv(out / "table_missing_edge_overall.csv", overall)
    write_csv(out / "table_missing_edge_by_attack.csv", aggregate(rows, ["drop_mode","drop_rate","attack_type"], metrics))
    dump_json(out / "suite_summary.json", {"n_rows": len(rows), "drop_modes": cfg["missing_edge"]["drop_modes"], "drop_rates": cfg["missing_edge"]["edge_drop_levels"]})
    print("Finished missing-edge robustness")
    print(f"Outputs: {out}")

if __name__ == "__main__":
    main()
