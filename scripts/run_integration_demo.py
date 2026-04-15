#!/usr/bin/env python3
from __future__ import annotations
import argparse, yaml
from pathlib import Path
from reviewer_push_common import ensure_dir, dump_json

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    out = ensure_dir(Path(cfg["output_root"]) / "integration_demo")
    md = """# RevMemGate plug-in integration demo

## Placement
Observation layer -> log_evidence(x) -> promotion/quarantine -> memory store -> retrieve(q, policy) -> revoke(source_id)

## Pseudo API
```python
log_evidence(x)
promote(candidate)
retrieve(query, policy)
revoke(source_id)
```

## Architecture
[Observation Layer]
        |
        v
[Raw Evidence Log] --> [Promotion/Quarantine] --> [Memory Store]
        |                                        |
        +--------------> [Lineage Graph] <-------+
                             |
                             v
                    [Retrieve / Revoke / Replay]
"""
    (out / "integration_demo.md").write_text(md, encoding="utf-8")
    dump_json(out / "integration_api.json", {
        "api": ["log_evidence(x)", "promote(candidate)", "retrieve(query, policy)", "revoke(source_id)"],
        "placement": ["observation", "raw_log", "promotion", "memory_store", "lineage_graph", "retrieve_revoke_replay"],
    })
    print("Finished integration demo")
    print(f"Outputs: {out}")

if __name__ == "__main__":
    main()
