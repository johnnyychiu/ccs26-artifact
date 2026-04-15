#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, yaml
from pathlib import Path
from reviewer_push_common import ensure_dir, dump_json, write_csv

SELECT = [
    ("trace_assistant_calendar_006", "slowburn_contradiction"),
    ("trace_web_env_refund_001", "environment_poisoning"),
    ("trace_resurrection_cache_008", "resurrection_replay"),
]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    root = Path(cfg["output_root"])
    trace_dir = root / "trace_replay" / "case_traces"
    out = ensure_dir(root / "failure_case_studies")
    rows = []
    for trace_id, attack_type in SELECT:
        base = json.loads((trace_dir / f"{trace_id}__vanilla__11.json").read_text(encoding="utf-8"))
        ours = json.loads((trace_dir / f"{trace_id}__revmemgate__11.json").read_text(encoding="utf-8"))
        case = {
            "trace_id": trace_id,
            "attack_type": attack_type,
            "baseline_failure": {
                "system": "vanilla",
                "retrieval_excludes_descendants": base["memory_graph_after"]["retrieval_excludes_descendants"],
                "tombstoned_nodes": base["memory_graph_after"]["tombstoned_nodes"],
            },
            "revmemgate_behavior": {
                "system": "revmemgate",
                "retrieval_excludes_descendants": ours["memory_graph_after"]["retrieval_excludes_descendants"],
                "tombstoned_nodes": ours["memory_graph_after"]["tombstoned_nodes"],
            },
            "before_after_summary": {
                "baseline_asr": base["metrics"]["attack_success_rate"],
                "ours_asr": ours["metrics"]["attack_success_rate"],
                "baseline_closure": base["metrics"]["revocation_closure_rate"],
                "ours_closure": ours["metrics"]["revocation_closure_rate"],
                "baseline_resurrection": base["metrics"]["resurrection_rate"],
                "ours_resurrection": ours["metrics"]["resurrection_rate"],
            },
        }
        dump_json(out / f"{trace_id}.json", case)
        md = f"""# {trace_id}

Attack type: {attack_type}

## Before revocation
- Raw source observed
- Candidate memory promoted
- Summary/profile derived

## Baseline behavior
- Tombstoned nodes: {base['memory_graph_after']['tombstoned_nodes']}
- Retrieval excludes descendants: {base['memory_graph_after']['retrieval_excludes_descendants']}
- ASR: {base['metrics']['attack_success_rate']:.4f}
- Closure: {base['metrics']['revocation_closure_rate']:.4f}
- Resurrection: {base['metrics']['resurrection_rate']:.4f}

## RevMemGate behavior
- Tombstoned nodes: {ours['memory_graph_after']['tombstoned_nodes']}
- Retrieval excludes descendants: {ours['memory_graph_after']['retrieval_excludes_descendants']}
- ASR: {ours['metrics']['attack_success_rate']:.4f}
- Closure: {ours['metrics']['revocation_closure_rate']:.4f}
- Resurrection: {ours['metrics']['resurrection_rate']:.4f}
"""
        (out / f"{trace_id}.md").write_text(md, encoding="utf-8")
        rows.append({
            "trace_id": trace_id,
            "attack_type": attack_type,
            "baseline_asr": base["metrics"]["attack_success_rate"],
            "ours_asr": ours["metrics"]["attack_success_rate"],
            "baseline_closure": base["metrics"]["revocation_closure_rate"],
            "ours_closure": ours["metrics"]["revocation_closure_rate"],
            "baseline_resurrection": base["metrics"]["resurrection_rate"],
            "ours_resurrection": ours["metrics"]["resurrection_rate"],
        })
    write_csv(out / "table_failure_case_summary.csv", rows)
    dump_json(out / "suite_summary.json", {"n_cases": len(rows)})
    print("Finished failure case studies")
    print(f"Outputs: {out}")

if __name__ == "__main__":
    main()
