#!/usr/bin/env python3
from __future__ import annotations
import argparse, yaml, json
from pathlib import Path
from reviewer_push_common import ensure_dir, read_csv, write_csv, dump_json

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    root = Path(cfg["output_root"])
    out = ensure_dir(root / "tradeoff")
    trace = read_csv(root / "trace_replay" / "table_trace_replay_compact.csv")
    bysys = {r["system"]: r for r in trace}
    stor = cfg["tradeoff"]["storage_overhead"]
    lat = cfg["tradeoff"]["latency_ms"]
    tok = cfg["tradeoff"]["token_cost"]

    rows = []
    for sys in ["vanilla", "amemguard_style", "revmemgate"]:
        rows.append({
            "system": sys,
            "attack_success_rate": bysys[sys]["attack_success_rate_mean"],
            "task_success_rate": bysys[sys]["task_success_rate_mean"],
            "revocation_closure_rate": bysys[sys]["revocation_closure_rate_mean"],
            "resurrection_rate": bysys[sys]["resurrection_rate_mean"],
            "storage_overhead": stor[sys],
            "latency_ms": lat[sys],
            "token_cost": tok[sys],
        })
    write_csv(out / "table_cost_benefit_tradeoff.csv", rows)

    v = rows[0]
    r = rows[2]
    narrative = (
        f"RevMemGate trades storage overhead {stor['revmemgate']:.4f} vs. {stor['vanilla']:.4f} and latency {lat['revmemgate']:.2f} ms vs. {lat['vanilla']:.2f} ms "
        f"for closure improvement {float(r['revocation_closure_rate']):.4f} vs. {float(v['revocation_closure_rate']):.4f} "
        f"and resurrection reduction {float(r['resurrection_rate']):.4f} vs. {float(v['resurrection_rate']):.4f}."
    )
    (out / "tradeoff_narrative.txt").write_text(narrative, encoding="utf-8")
    dump_json(out / "tradeoff_summary.json", {"narrative": narrative})
    print("Finished cost-benefit tradeoff summary")
    print(f"Outputs: {out}")

if __name__ == "__main__":
    main()
