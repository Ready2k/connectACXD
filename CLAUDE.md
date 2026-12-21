# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Amazon Connect Customer demo portfolio. The only implemented workload is **junior account onboarding**: CloudFormation stacks, Python release and access adapters, ACXD draft definitions and small static web clients. The other demos in `README.md` and `VISION.md` are plans.

Also follow `AGENTS.md`: read `BUILD-PRINCIPLES.md` before changing a workload, `finops/README.md` for cost and tag rules, and `RELEASE-CHECKLIST.md` for delivery evidence.

## Commands

Run everything from the repository root; code and tests open files by relative path. Needs uv, Python 3.11–3.14 and Node 22+.

```sh
make check      # lint, test, sdk, estimate; no AWS credentials needed
make lint       # uv lock --check + cfn-lint on infra/*/*.yaml in three regions
make test       # Python unittest suite
make sdk        # npm ci, offline ACXD validation, mobile mic test, laptop client bundle
make package    # check, then .release/<sha256>.zip

uv run --frozen python -m unittest tests.test_voice_meter
uv run --frozen python -m unittest tests.test_pipeline.Foundation.test_oregon_shared_budget
node --test tests/mobile-mic.mjs
node acxd/validate.mjs
uv run --frozen python -m pipeline.laptop   # preview on 127.0.0.1:8788; run `npm run laptop` first
```

There is no Python linter or formatter configured. CI (`.github/workflows/check.yml`) runs `npm audit`, `pip-audit` on the uv lock, then `make package`.

`make package` and every `plan`/`apply`/`verify`/`destroy` fail on uncommitted changes under the release inputs (`INPUTS` in `pipeline/bundle.py`, which includes `tests/`, `infra/`, `pipeline/` and `acxd/`).

## Architecture

**Release pipeline.** `pipeline/release.py` drives reviewed CloudFormation change sets: `plan` writes `.release/<stage>.plan.json`, and `apply` executes it only when `APPROVAL` equals its SHA-256. The plan is bound to a fingerprint of the bundle, target and dependency outputs, so any change to these needs a new plan.

**Stages.** `pipeline/config.py` is the registry. `STACKS` maps each stage to a stack name and template, and **its order is the dependency order**: preflight requires every earlier stack to exist and match (`budget → bootstrap → omni → junior → app → mobile → hosting → voice → laptop`). `spec()` defines each stage's tags and parameters, which are checked exactly on readback, and `validate()` sets which target fields each stage needs. A new or changed stage usually also touches the execution-role and expiry branches in `release.py`, an `infra/access/*.yaml` and the tests.

**Rendered templates.** `template_body()` in `release.py` inlines source into the `hosting` (`handler.py`, `login.html`) and `mobile` (`index.html`) templates by replacing a marker, within the 51,200-byte inline limit. Edit the source files, and keep each marker intact.

**Two sets of templates.** `infra/{finops,foundation,junior}` are workloads. `infra/access/*.yaml` are Identity Center permission sets that an administrator uploads by hand, usually after a `pipeline/*_access.py` or `budget_access.py` generator fills in private parameters. `infra/junior/laptop-bot.yaml` is likewise outside `STACKS`, rendered by `pipeline/laptop_bot.py`.

**ACXD.** `acxd/welcome.json` and `application.json` are the draft flow and app. `validate.mjs` checks the graph and SDK request bodies against an in-memory transport. Live reads and writes go through `release.py` (`probe`, `draft-plan`, `draft-apply`), which passes the API key from Secrets Manager to `probe.mjs` on stdin. `draft.mjs` writes only into an empty workspace and never retries a create.

**Live adapters.** Modules such as `laptop.py`, `voice_verify.py`, `phone.py`, `mobile_preview.py` and the `*_smoke.py` files use dedicated `connect-acxd-*` profiles, most of which assert the assumed role before acting; do the same in new ones.

**Tests** are offline: stubbed clients, `moto` for DynamoDB, and assertions on the parsed YAML of the IAM templates. Changing a permission or resource usually means updating the matching assertion deliberately. `tests/test_costs.py` pins the totals published in `finops/README.md`.

## Constraints

- The Connect instance is external: never create, import, rename or delete it.
- Private inputs and receipts live in the ignored `.release/` directory (start from `pipeline/target.example.json`). It also holds git worktrees for earlier stage branches (`git worktree list`), so don't clear it as build output. Keep account IDs, ARNs, keys and contact IDs out of Git and docs.
- Synthetic data only; no real child documents, faces or voices.
- State whether a behaviour is proposed, statically validated or proven live. A passing `make check` is not live proof.
- The order of operations for any AWS action is in `pipeline/README.md`; ACXD draft access status is in `acxd/DESIGNER-ACCESS.md`.
