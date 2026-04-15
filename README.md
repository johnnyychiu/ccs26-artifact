# RevMemGate Artifact Package

This repository contains the anonymous artifact package for RevMemGate.

## What is included
- Implementation scripts and experiment drivers under `scripts/`
- Experiment configurations under `configs/`
- Grounded task manifests under `grounded_data/`
- Reproduction outputs for the main paper tables under `results/`

## Quick start
1. Install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Run a lightweight sanity check using one of the smaller suites:

```bash
python3 scripts/print_targeted_revocation_ablation_summary.py results/targeted_revocation_ablation
python3 scripts/print_submission_gap_suite_summary.py results/submission_gap_suite
```

3. Re-run selected experiments:

```bash
make targeted_revocation_ablation
make submission_gap_suite
make strong_accept_suite
```

## Mapping to paper
- Aggregate controlled / grounded results: `results/final/` and `results/final_grounded/`
- Targeted revocation ablation (Table 4 style evidence): `results/targeted_revocation_ablation/`
- Submission-gap suites (edge drop, micro traces, baseline sensitivity): `results/submission_gap_suite/`
- Strong-accept suites (trace replay, uncertainty-aware fallback, missing-edge analysis): `results/strong_accept_suite/`

## Notes
- Large per-instance trace directories are omitted from this GitHub-ready package to keep the artifact compact and upload-friendly.
- The included results directories retain the raw `.jsonl` files, summary tables, and case-study outputs needed to audit the core claims.
