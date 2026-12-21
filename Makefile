PYTHON = uv run --frozen python
RELEASE = $(PYTHON) -m pipeline.release
TARGET ?= .release/target.local.json
export TARGET STAGE APPROVAL

.PHONY: check estimate test lint sdk package validate plan apply verify probe destroy

check: lint test sdk estimate

test:
	$(PYTHON) -m unittest discover -s tests -v

lint:
	uv lock --check
	uv run --frozen cfn-lint -t infra/*/*.yaml -r eu-west-2 us-east-1 us-west-2

sdk:
	npm ci --ignore-scripts --no-fund --no-audit
	node acxd/validate.mjs
	node --test tests/mobile-mic.mjs
	npm run laptop

estimate:
	python3 finops/estimate.py

package: check
	$(RELEASE) package

validate:
	$(RELEASE) validate --target "$$TARGET"

plan verify:
	$(RELEASE) $@ --target "$$TARGET" --stage "$$STAGE"

apply destroy:
	$(RELEASE) $@ --target "$$TARGET" --stage "$$STAGE" --approval "$$APPROVAL"

probe: sdk
	$(RELEASE) probe --target "$$TARGET"
