# Grounded mini-suite inputs

To let `make final` run the grounded mini-suite as well, put these files here:

- `grounded_data/web_tasks.json`
- `grounded_data/assistant_tasks.json`

Each file should be a JSON list of task objects with fields:

- `task_id`
- `family` (`web` or `assistant`)
- `task_type`
- `risk_level` (`low`, `medium`, `high`)
- `benchmark`
- `description`

You can generate templates with:

```bash
python3 scripts/make_sample_grounded_manifests.py
cp grounded_data/web_tasks.sample.json grounded_data/web_tasks.json
cp grounded_data/assistant_tasks.sample.json grounded_data/assistant_tasks.json
```

Then replace the placeholder descriptions with real grounded tasks / task traces.
