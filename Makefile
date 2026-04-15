.PHONY: smoke strong paper validate artifact clean

strong:
	python3 -m eval.run_suite --config configs/strong.yaml

smoke:
	python3 -m eval.run_suite --config configs/smoke.yaml

best:
	bash scripts/run_best.sh

clean:
	rm -rf runs/* logs/* export/*

paper:
	bash scripts/run_paper.sh configs/paper.yaml

validate:
	python3 scripts/validate_paper_run.py runs/paper

artifact:
	zip -r export/revmemgate_paper_artifact.zip runs/paper logs/paper.log logs/paper_summary.txt configs/paper.yaml

final:
	bash scripts/run_final.sh

.PHONY: targeted_revocation_ablation

targeted_revocation_ablation:
	bash scripts/run_targeted_revocation_ablation.sh

.PHONY: submission_gap_suite

submission_gap_suite:
	bash scripts/run_submission_gap_suite.sh

.PHONY: reviewer_push_suite

reviewer_push_suite:
	bash scripts/run_reviewer_push_suite.sh

.PHONY: uncertainty_revocation_suite

uncertainty_revocation_suite:
	bash scripts/run_uncertainty_revocation_suite.sh

.PHONY: strong_accept_suite

strong_accept_suite:
	bash scripts/run_strong_accept_suite.sh
