# FinOps standard and junior account example

**Planning only.** No spend is authorised. The example uses public USD prices checked on 17 December 2026, with US East (N. Virginia) as the reference for regional services. This is a pricing example, not a deployment region selection. Reprice in the actual Connect region, including London, before release.

## How much could a walkthrough cost?

For the ACXD option, three minutes of web voice plus two minutes of Live Sync costs **$0.164 in channel and Live Sync charges**. A specialist task adds $0.070. This assumes one contact with one Live Sync session. Live Sync is metered in addition to the channel.

| Alternative month | Usage | Connect including tasks | Other modelled costs including base | Monthly subtotal |
|---|---|---:|---:|---:|
| Idle | Deployed, no contacts | $0.00 | $0.40 | **$0.40** |
| Chat rehearsal | 10 runs, 12 messages and 90 seconds of Live Sync each | $1.35 | $0.42 | **$1.77** |
| Web voice | 50 runs, 3 minutes of audio and 2 minutes of Live Sync each, 5 tasks total | $8.55 | $0.48 | **$9.03** |
| Showcase month | 250 equivalent voice runs, 50 tasks total | $44.50 | $0.79 | **$45.29** |

The rows are alternatives. Keep all inputs in [junior.json](junior.json). Run from the project root with Python 3.

```sh
python3 finops/estimate.py
# To compare an alternative, copy the JSON, change usage, region and rates together.
python3 finops/estimate.py path/to/scenario.json
```

The calculator is offline. The optional `monthly_budget_usd` field highlights scenarios at or above a planning amount. It neither creates an AWS Budget nor blocks spend. Leave it null to compare usage. Per-run fields are multiplied by runs. The tasks field is a monthly count. The model supports one channel and up to one Live Sync session per run. For mixed workloads aggregate the usage, applying session minimums separately and counting shared base charges only once.

### Rate card and assumptions

- [Connect Customer pricing appendix](https://aws.amazon.com/products/connect/customer/pricing/appendix/) — $0.038/min voice service (10-second minimum) plus $0.010/min web audio. Each chat message in either direction is $0.010. Live Sync is $0.010/min with a one-minute minimum per session. Close sessions explicitly. A task is $0.070. Include test contacts, failed attempts and release rehearsals in the run count. No separate Transcribe/Polly charge is assumed in this Connect-managed path.
- [API Gateway](https://aws.amazon.com/api-gateway/pricing/) and [Lambda](https://aws.amazon.com/lambda/pricing/) — 30 HTTP requests at $1/million, 40 Lambda calls at $0.20/million and 2 GB-seconds at $0.0000166667/GB-second per run. Assumes first-tier x86 on demand.
- [DynamoDB on demand](https://aws.amazon.com/dynamodb/pricing/on-demand/) and [regional price file](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonDynamoDB/current/us-east-1/index.json) — 50 read and 25 write request units per run including retries and transactions at $0.125 and $0.625 per million units. Allocate 0.01 GB-month at $0.25/GB-month.
- [Secrets Manager](https://aws.amazon.com/secrets-manager/pricing/) — one secret-month at $0.40 and two reads per run at $0.05 per 10,000. Allocate shared secrets once. Include extra secrets for new integrations.
- [CloudWatch Omni](https://aws.amazon.com/cloudwatch/omni/pricing/) — per run assume 0.002 GB application logs, 0.001 GB spans and 0.0001 GB OTel metrics at $0.50, $0.35 and $0.50 per GB respectively. Allow 0.001 compressed GB-month at $0.03 and 0.020 GB of log/trace query scans. Model $0.005 per GB beyond 5× log and span ingestion in isolation. Reconcile against the actual shared allowance. No agent evaluations or paid PromQL scans assumed.
- These are **illustrative subtotals**, before taxes, credits, discounts and free tier. Synthetic issuer, liveness and document responses incur no live verification calls. No PSTN line, outbound calls, video, paid guide messages, Cases, external knowledge stores or model endpoints assumed. The existing instance baseline, auth users, hosting, traffic, storage beyond the model, KMS, backups, CI, shared Omni history, security tooling, support and unallocated costs are excluded. This is not a quote or maximum. Price those items from the bill of materials before a live release. For option B separately model the custom speech path, Bedrock input/output, retrieval and index idle cost. Never apply A's channel rates to B’s app audio.
- After a demo teardown, attributable variable usage should stop. Reconcile retained logs, backups, artifacts, secrets, numbers and any shared foundation charges. Do not promise zero spend until verified.

## Tag contract

Use the same case-sensitive keys and stable values across stacks, direct API creates and supported child resources. The pipeline validates requested and actual tags. Example values are illustrative.

| Key | Example | Scope |
|---|---|---|
| Project | connect-demos | Resources and contacts |
| Demo | junior-accounts | Resources and contacts |
| Environment | sandbox | Resources and contacts |
| CostCenter | cx-lab | Resources and contacts |
| Owner | cx-platform | Resources and contacts, team alias only |
| Component | onboarding | Resources and contacts |
| ManagedBy | cloudformation | Resources, or the versioned adapter name |
| ExpiresAt | 2027-01-31T17:00:00Z | Ephemeral resources, with automated cleanup. Set a real UTC timestamp per release. |

Use `shared` for common assets with an explicit owner, retention and allocation rule. Maintain an inventory for unsupported tags with resource ID, parent, attribution method and expiry. No customer names, personal emails, evidence, credentials or unique run IDs in tags. Record release identifiers separately.

**Connect contacts have a six-tag limit.** Set the first six keys early via the Contact tags block or TagContact API on all demo entry paths, including separately created tasks where supported. Verify with DescribeContact and test transfer behaviour. Never rely on changes after disconnect or use these tags for authorisation. [Connect granular billing](https://docs.aws.amazon.com/connect/latest/adminguide/granular-billing.html)

Use the billing owner's automation to activate cost allocation keys, including Project and Demo, via UpdateCostAllocationTagsStatus. AWS allows up to 24 hours for discovery and another 24 hours for activation. Verify bill visibility with a tagged synthetic contact and resource. A missing tag report means unknown coverage, not zero cost. [AWS activation guidance](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/activating-tags.html)

## Budget and runtime controls

1. Supply `Demo`, `MonthlyLimitUSD`, `AlertEmail`, `CostCenter` and `Owner` through the pipeline for the [monthly budget template](../infra/finops/monthly-budget.yaml). Deploy once per demo in the chosen billing scope. Use a dedicated billing stack and review its change set. The unblended cost filter requires both Project and Demo and intentionally aggregates environments. Check the scope before using a payer account. [AWS budget resource](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-budgets-budget.html)
2. The starter sends alerts **above** 50%, 80% and 100% actual and 100% forecast. Verify delivery. At 50% review trends, at 80% suspend discretionary volume tests, and at exhaustion stop new demo admissions while preserving in-flight review, rollback and cleanup. Forecast availability depends on billing history. The template sends email only. It does not implement these operational controls.
3. Meter usage independently. Before starting work, atomically reserve a conservative per-session allowance against a configured monthly demo envelope. Bound sessions, concurrent contacts, daily runs, retries, token use, query scans, recording retention and external destinations. Reject new runs if the meter is unavailable, expired or out of allowance. Reconcile reservations using actual billable units. Close idle sessions and test a kill switch. [AWS Budgets has delayed data](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html). Neither alarms nor an app-side meter guarantee a hard cap on AWS charges.
4. Also require a configurable portfolio guard covering shared and untagged costs. Reconcile account-level totals with cost allocation reports monthly, and after major tests. Assign direct usage first and split shared spend by measured usage or a documented rule. Publish the residual. The per-demo template alone cannot see missing tags or unrelated cost increases.
5. Publish cost per attempted and successful journey, monthly idle cost, forecast, actual versus estimate and post-teardown residual. Record rate date, region, assumptions and exclusions. Update examples when service choice, region, price or usage changes.

### Junior phone hosting · Stage 7

Oregon planning example, 20 December 2026. A supervised run with two sign-in page visits, one sign-in, one app load, four checks and sign-out is nine REST requests. At the [AWS example rate](https://aws.amazon.com/api-gateway/pricing/) of $3.50 per million that is about $0.000032 for requests alone. Hosting adds at most 22.5 GB-seconds of configured handler time for those nine calls (128 MiB, 20 seconds), plus downstream mobile and document checks, logs, session table read/write and storage charges and data transfer. No provisioned concurrency. Review regional rates and actual usage separately. The existing $25 Junior budget is a delayed alert. At 0.5 requests per second for 30 days, 1,296,000 requests would cost about $4.54 for the gateway alone. [API Gateway throttles](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-request-throttling.html) are best effort and excess traffic can be billed. Monitor shared and untagged spend. Attribute untaggable deployment, method and permission resources through the hosting inventory and retire with its stage.
