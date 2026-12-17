# Release evidence checklist

Use one copy per demo release. Link evidence from the pipeline. A checked item needs an artifact or a recorded result. Record an owner and reason for genuinely inapplicable items.

Demo / environment · commit and artifact digest · target account and region · protected Connect instance ARN · owner · expiry · budget reference · rollback target

## Before provisioning

- [ ] Verify all behavioural assets, code, templates, IAM, dependencies, tests, runbooks and telemetry definitions can be recovered from this revision.
- [ ] Document each native feature, custom adapter and simulation. Resolve missing deployment coverage before labelling a release reproducible.
- [ ] Confirm temporary credentials, isolated bootstrap and release roles, target identity, available quotas and regional feature support. Keep secrets out of logs and change sets.
- [ ] Pass tests, secret scanning, security checks, policy review, CloudFormation validation and negative access tests.
- [ ] Review the budget, rates, fixed costs, maximum planned activity, volume controls, expiry and allocation tags. Verify billing scope and alert destination.
- [ ] Review change sets and API diffs for IAM expansion, shared account changes, deletion or replacement. The existing instance must remain external.

## Before enabling the demo

- [ ] Prove bootstrap in a clean sandbox containing only the existing instance and administrative trust. Record first credential issuance separately. Repeat the same release and confirm a no-op.
- [ ] Verify actual resource tags, contact tags, task tags where supported, untaggable inventory and activated billing keys. Track any pending billing evidence.
- [ ] Run synthetic happy path, cancellation, denied access, dependency failure, timeout after write, duplicate delivery and assisted fallback. Confirm no false success, disclosure or duplicate side effect.
- [ ] Demonstrate CloudWatch Omni correlation, redaction, restricted access, retention, an induced fault, delivered alert and recovery. Test the usage limiter independently of billing alerts.
- [ ] Verify only the test entry point is enabled. Promote the tested bundle and record service versions, deployment IDs, plan digest and results.

## Recovery and retirement

- [ ] Roll back to the recorded known-good configuration, including non-CloudFormation resources. Verify previous behaviour and preserved data.
- [ ] Reset synthetic data without infrastructure changes. Rehearse expiry and safe removal. Retest the protected instance and check unrelated resources against the baseline.
- [ ] Reconcile measured usage and charges after billing catches up. Document residuals, cleanup owner, retained assets, review deadline and changes to the published example.
