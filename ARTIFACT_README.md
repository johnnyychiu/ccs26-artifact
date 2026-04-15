# ARTIFACT README

## Minimal verification path
Use the included result folders to verify the core claims without full reruns:

```bash
python3 scripts/print_targeted_revocation_ablation_summary.py results/targeted_revocation_ablation
python3 scripts/print_submission_gap_suite_summary.py results/submission_gap_suite
```

These correspond to:
- durable-poisoning and revocation-mechanism ablation
- missing-edge robustness, micro trace corroboration, and baseline sensitivity

## Re-running experiments
The package includes the configs and scripts used for the paper. Depending on your environment, some larger suites may take longer. The most important commands are:

```bash
make final
make final_grounded   # if present in your local Makefile/environment
make targeted_revocation_ablation
make submission_gap_suite
make strong_accept_suite
```

## Representative subset policy
This package is a compact GitHub-ready artifact. To keep it suitable for anonymous hosting and repository upload, it omits large per-instance trace trees and duplicate exported zip bundles. The package retains:
- configs
- drivers
- grounded manifests
- raw `.jsonl` outputs for major runs
- final summary tables and case studies

This subset is intended to support auditing and methodological verification of the paper's core claims.
