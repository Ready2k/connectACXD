.PHONY: check estimate test lint
check: test lint estimate

test:
	python3 -m unittest discover -s tests -v

lint:
	uvx --from cfn-lint==1.63.0 cfn-lint infra/finops/monthly-budget.yaml

estimate:
	python3 finops/estimate.py
