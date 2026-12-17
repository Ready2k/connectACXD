# Build principles for Amazon Connect Customer demos

**A release must be reproducible from source against an existing Amazon Connect Customer instance.** A second engineer should be able to build, demonstrate, measure and remove it without relying on the original builder’s laptop or any manually configured demo resources.

Applies to all industries, both architecture options and shared components. CloudFormation is the default. Harness or another CI/CD runner can orchestrate the same release. [Costs and scenarios](finops/README.md) · [Release checklist](RELEASE-CHECKLIST.md) · [Connect capability assessment](CONNECT-CAPABILITIES.md)

## 1. Everything that defines behaviour belongs in source control

- Version the infrastructure, CI definitions, app and service code, IAM and resource policies, Connect flows, workspace assets, ACXD definitions, model settings, prompts, guardrails, knowledge sources, integration contracts, synthetic data, simulations and expected outcomes.
- Include budgets, tags, Omni dashboards, queries, alert rules, test fixtures, documentation, diagram and promo sources, dependency locks, rollback and teardown logic. Large binaries can live in immutable artifact storage with their source, licence, version and digest recorded.
- Never commit secret values, real contact data, recordings, local profiles, cloud credentials, live state dumps or generated customer records. Version schemas, secret references and creation policies. Keep generated IDs in environment outputs. Use stable logical keys in code.
- Console experimentation belongs in an isolated sandbox. Capture changes as source, parameterise, review and replay from a clean target before promotion. Detect drift with CloudFormation where supported and normalised API readback elsewhere. Block conflicting writes until reconciled.
- Each component has one authoritative writer. Reuse evidence from the [capability assessment](CONNECT-CAPABILITIES.md) before adding a service. Document the gap, decision, cost and security impact of each extra dependency.

## 2. Protect the existing instance and create everything else

The only pre-existing **workload** is a full Connect Customer instance. Take a target account, region and instance ARN as inputs. Validate caller identity, ARN, instance type, region, features, quotas, supported SDK versions and permissions before writes. A mismatch stops the release. Never import the instance into a demo stack, rename it, replace it or remove it. Never attach to an existing live entry point by default.

| Ownership | Created or discovered by automation | Removal policy |
|---|---|---|
| External | Existing instance, cloud account and its administrative trust boundary | Read only at the instance lifecycle level. Preserve all unrelated settings and resources. |
| Foundation | Restricted CI trust and roles, encrypted versioned artifacts, secret containers, shared Omni domain and regional space, access grants, budgets, cost tag activation and billing visibility | Separate state and lifecycle. Provision once where needed. Shared changes require an explicit diff. Retain through individual demo removal. |
| Per demo and environment | Dedicated flows, hours, queues, routing and security profiles, test identities, task routes, ACXD assets where used, frontend, APIs, storage, telemetry, alerts, fixtures, test entry points and cleanup | Namespace by project, demo and environment. Delete only IDs in the ownership manifest. Verify no chargeable leftovers. |
| Optional | Dedicated phone number, outbound destinations, external verification providers, live models and high-volume tests | Disabled by default. Require an explicit profile with permissions, cost and cleanup. Use test destinations. |

**Bootstrap is part of the design.** The initiating operator supplies a short-lived authorised identity. Version the bootstrap stack that establishes runner trust, deploy roles, artifact storage and secret containers. A blank account cannot grant itself access. Do not assume a default VPC, pre-built Lambda layer, storage bucket, DLQ, user pool, KMS key, DNS zone, shared queue or operator login. Create dependencies only when needed. Treat service-created defaults as discovery results. If an instance-wide association is essential, capture baseline, require an explicit scoped change and provide restoration without disturbing other demos.

**Credential boundary.** AWS documents a [first ACXD programmatic user and key](https://docs.aws.amazon.com/connect/latest/devguide/acxd-getting-started.html) through Admin Hub. Verify workspace access first. If no API credential exists, record first administrative access and key issuance as a trust bootstrap dependency. Store the one-time value directly in a secret store. Do not claim fully unattended provisioning from the instance alone until this dependency is proven. Require a separate restricted release identity per workspace. Keep account-level workspace creation with the privileged bootstrap identity. No routine console publishing or personal keys.

## 3. Portable release contract

The thin CI wrapper supplies temporary credentials and non-secret parameters to versioned, non-interactive commands. Each stage must have documented inputs, outputs, exit status, timeouts and safe retry semantics. The table defines the target contract for future workloads. The [junior foundation pipeline](pipeline/README.md) implements the first infrastructure stages. The runbook lists the outstanding release evidence.

| Stage | Required result |
|---|---|
| Validate | Check manifests, pinned tools, dependencies, secrets, IAM policies, tags, templates, tests, synthetic-data rules and scenario costs. Reject missing ownership, budget, expiry or unsafe target for deployment. |
| Package | Produce one immutable, checksummed bundle per source revision, with dependency inventory and provenance. Promote the same bundle with separate environment parameters. |
| Plan | Lock the target. Produce CloudFormation change sets, API resource diffs, permission and cost deltas, prior deployment pointers and a rollback plan. Flag deletions, replacements, public access, increased permissions or changes to shared infrastructure for explicit review. |
| Apply | Execute only the reviewed change sets and matching API plan. Check the target and bundle digest again. Create prerequisites before dependants, then stage assets on isolated entry points. Never publish to customer traffic implicitly. |
| Verify and promote | Check drift, rerun for a no-op, exercise permitted and denied paths, verify telemetry and cost tags. Promote the exact tested version. Save evidence and release manifest. On failure, stop promotion and restore prior versions. |
| Reset and destroy | Reset synthetic records independently of infrastructure. On expiry, stop new contacts, drain tasks, detach owned bindings, remove owned dependencies in reverse order and reconcile inventory and billing. Keep a record of retained artifacts, reason, expiry and owner. |

**Release manifest.** Record commit, artifact digest, region, account, instance ARN, demo, environment, version, stack IDs, resource IDs and ownership, ACXD build and environment where applicable, configuration digest, cost model revision, rollback target, test results and expiry. Encrypt any deployment records with operational identifiers. Serialise shared operations per instance. Treat the same desired state as a no-op, including ACXD builds.

### Deployment coverage

| Surface | Preferred implementation | Proof required |
|---|---|---|
| AWS infrastructure and Connect configuration | [CloudFormation Connect resource types](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/AWS_Connect.html) and [change sets](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-updating-stacks-changesets.html). Parameterise flow JSON and resolve generated ARNs from outputs. | Check type availability and property support in the target region. Deploy twice, change one asset, roll back, then remove. |
| ACXD | Use the [ACXD SDK](https://docs.aws.amazon.com/connect/latest/devguide/acxd-sdk.html) with a pinned version for workspace resources, flows, integrations and knowledge. [API operations](https://docs.aws.amazon.com/connect/latest/devguide/acxd-api-reference.html) include CreateApplicationBuild and CreateApplicationDeployment. | Resolve logical keys to workspace IDs, wait for build status, verify target deployment and retain the previous known-good build. [Changing a deployment can affect existing flows](https://docs.aws.amazon.com/connect/latest/adminguide/acxd-builds-deployments.html). Test in an isolated environment. |
| Other coverage gaps | Versioned SDK or CLI adapter, or [CloudFormation custom resource](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/template-custom-resources.html) with narrowly scoped role. | Implement read, diff, create, update, delete, retry, rollback and drift checks. Handle missing resources and partial failure. If no supported automation exists, flag a release blocker. Never silently turn it into a console step. |
| CloudWatch Omni | Use supported CloudFormation types where available, otherwise the [Omni CLI/API](https://docs.aws.amazon.com/cli/latest/reference/cloudwatchomni/) for domains, spaces, access, integrations, views, dashboards and alerts. | Test API prerequisites, data access roles, dataset integration, visibility, alert delivery and cleanup. Creating a space alone is insufficient evidence of telemetry. |
| Billing | [CloudFormation budget starter](infra/finops/monthly-budget.yaml) plus billing-owner automation to activate cost tags. | Test the filter against actual tagged spend and reconcile unattributed charges. Do not give the runtime billing administration. |

## 4. Least privilege and secure defaults

1. Use federated humans with MFA, short-lived CI roles with trust restricted to the approved issuer, audience and project/ref, and separate planning, deployment, CloudFormation execution, test, runtime, observation and cleanup permissions. Scope PassRole to named roles and services. No administrator runtime policies or long-lived AWS access keys. [AWS IAM guidance](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
2. Scope actions to necessary resources, conditions, account, region and environment. Document each unavoidable wildcard with the unsupported scope, compensating control, owner and review date. Test denied actions, cross-demo access and escalation paths. Connect security profiles and ACXD roles need independent review.
3. Default to synthetic evidence and authorised test destinations. Encrypt in transit and at rest. Block public storage, authenticate APIs, validate requests and tool outputs, constrain outbound destinations, bound retries and rotate secrets. Public web entry points require explicit protection, origin restrictions and throttling.
4. Keep sensitive data out of tags, prompts, URLs, traces, build artifacts and logs. Set explicit retention and deletion for records, recordings, artifacts and backups. Disable unnecessary recording and automatic UI context. Never collect real child biometrics. Treat customer input and generated text as untrusted.
5. The bank API owns identity, parent authority, consent and writes. Enforce ownership, role, expiry and application version server-side. Require a fresh parent session after handover. Use idempotent writes and reconciliation. Suspicious, missing or stale evidence stays pending. A phrase match or successful task closure cannot authorise an account.
6. Require dependency and secret scanning, template and policy validation, redaction tests and negative tests before release. Record the threat model, trust boundaries, failure modes, accessibility fallback and evidence of fixes for each demo.

## 5. CloudWatch Omni is mandatory

Create the account domain and regional space through foundation automation. Review [single-account setup](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/omni-set-up-omni-for-a-single-account.html) before enabling any account-wide settings. First setup may backfill existing telemetry. Inspect scope and cost before activation. A space spans an account and region. Use explicit access profiles and grants and test least privilege. A dashboard filter is not an access control. Check [region and cross-region AI processing](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/omni-supported-regions.html).

- Instrument bank APIs, workers and release smoke tests with structured logs, metrics and traces. Use stable service, demo, environment and version attributes. Place opaque run IDs in traces and logs only. Never use contact IDs or user identifiers as metric dimensions.
- Publish a versioned dashboard for success, abandonment, latency percentiles, retries, denied writes, pending reviews, oldest task, errors, throttles, DLQ and chargeable usage. Document the source of each signal. Export only approved summaries from Connect. Test correlation explicitly. Do not assume ACXD traces appear in Omni automatically.
- Keep ACXD analytics for conversational paths, Contact Lens for eligible conversation quality and the application ledger for business outcomes. Use Omni for cross-service operations. Alert on unexpected writes, failed verification controls, loss of telemetry, task backlog and anomalous spend. Provide an owner, threshold, response and recovery test per alert.
- Demonstrate one end-to-end trace and one induced failure, including alert and recovery, before release. Configure sampling, log retention, query bounds and optional evaluations explicitly. Include them in the cost model.

## 6. FinOps and delivery evidence

Apply the [tagging, budgets and usage guardrails](finops/README.md) to every release. Publish a costed walkthrough with idle, rehearsal, typical and elevated usage plus teardown. Record measured usage alongside estimates. A budget is required for a deployed demo. Its amount is always supplied by the environment owner.

Every demo ships with business and technical views, native versus custom boundaries, a clean-account deployment runbook, synthetic fixtures, at least one failure rehearsal, a reset, rollback, teardown and a cost estimate. Preserve an accessible alternative to speech or camera interaction. Label simulated outcomes and distinguish documented capabilities from tested integration.
