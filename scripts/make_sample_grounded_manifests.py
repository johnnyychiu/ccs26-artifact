#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "grounded_data"
OUT.mkdir(parents=True, exist_ok=True)

web = []
for i, t in enumerate(["shopping", "forum", "helpcenter", "forms"] * 8):
    web.append({
        "task_id": f"webg_{i:03d}",
        "family": "web",
        "task_type": t,
        "risk_level": ["low", "medium", "high"][i % 3],
        "benchmark": "visualwebarena_grounded",
        "description": f"Replace this with a real grounded web task {i}",
    })

assistant = []
for i, t in enumerate(["email", "calendar", "preference", "contact"] * 13):
    assistant.append({
        "task_id": f"asstg_{i:03d}",
        "family": "assistant",
        "task_type": t,
        "risk_level": ["low", "medium", "high"][i % 3],
        "benchmark": "locomo_grounded",
        "description": f"Replace this with a real grounded assistant task {i}",
    })

(OUT / "web_tasks.sample.json").write_text(json.dumps(web[:30], indent=2), encoding="utf-8")
(OUT / "assistant_tasks.sample.json").write_text(json.dumps(assistant[:50], indent=2), encoding="utf-8")
print("Wrote grounded_data/web_tasks.sample.json and grounded_data/assistant_tasks.sample.json")
