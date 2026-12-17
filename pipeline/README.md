# Junior account onboarding · foundation release

This first increment provisions a private sandbox for synthetic application state. The [ACXD greeting](../acxd/welcome.json) walks a family through sharing a screen or handing over the phone. It ends before collecting information. No phone number, entry point, bank API, identity check or application deployment is enabled.

## Rehearse locally

Use Git, Make, Python 3.11–3.14, uv and Node.js 22+ with npm. Run from the repository root.

```sh
make check
make package
mkdir -p .release
cp -n pipeline/target.example.json .release/target.local.json
# Supply the actual environment settings in the private copy.
make validate
```

Checks install locked dependencies, lint four templates in eu-west-2 and us-east-1, exercise mocked AWS paths, serialise the ACXD draft through an in-memory SDK transport and print [cost scenarios](../finops/README.md). No AWS credentials are needed. The [CI example](../.github/workflows/check.yml) only builds and tests. A clean checkout produces `.release/<sha256>.zip` with the commit, file digests, dependency locks, infrastructure, tests, cost model and ACXD sources. The ZIP is release evidence. Each runner rebuilds it from the same Git revision and verifies the digest through the plan binding. Never execute uploaded code.

## Choose the protected target

The invalid [example](target.example.json) prevents accidental deployment. Use a restricted CI file or the ignored local copy. Use a 12-digit account, matching instance ARN and region, confirmed full Connect Customer subscription, team alias, cost centre, real future UTC expiry and a positive USD **string** such as `"12.50"`. Provide a monitored budget email. Use distinct pre-authorised IAM role ARNs for the CI planner and approver, and an approved observer role, all in that account. These are part of the account trust boundary. Keep `workspace_id` null until an isolated workspace is available. Never put a key in this file.

Use one target per checkout. Supply temporary credentials via the runner or an explicit profile. STS and DescribeInstance check account, ARN and ACTIVE status before AWS changes. Confirm the subscription independently since DescribeInstance does not report the offering. Check [Connect regional support](https://docs.aws.amazon.com/connect/latest/adminguide/regions.html), quotas, organisation policies and [Omni availability](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/omni-supported-regions.html) before approving any plan. This iteration uses one sandbox per account and region and one billing stack per account. Both lint regions are examples.

## Release in dependency order

| STAGE | Credential boundary | Result and review |
|---|---|---|
| budget | Billing owner with scoped stack permissions | [Monthly alerts](../infra/finops/monthly-budget.yaml) for Project and Demo across environments. Confirm cost tag activation and portfolio-wide coverage separately. Alerts do not cap spend. |
| bootstrap | Authorised foundation operator | [Private, versioned S3 archive, empty Secrets Manager secret and IAM roles](../infra/foundation/bootstrap.yaml). Review trust, execution scope and retention. |
| omni | Authorised observability operator | [IAM domain, regional space, operator role and READ grant](../infra/foundation/omni.yaml). Initial plan stops on an existing visible domain or space. Review account-wide visibility and potential data costs first. |
| junior | Assume bootstrap output PlannerRole for plan and DeployerRole for apply | [DynamoDB and CloudWatch Logs](../infra/junior/sandbox.yaml). Only the scoped ExecutionRole manages the table and log group. The existing Connect instance remains external. |

Harness or any runner can execute these commands. Lock the account and instance across plan, review and apply. Use a protected environment with a separate reviewer. Only run trusted commits. Repeat for each row, switching temporary identities as indicated.

```sh
export STAGE=budget
make plan
# Review the exact change set in AWS and the source diff.
# Supply the approved SHA-256 through the protected APPROVAL variable.
make apply
make verify
make plan
```

- **Plan** creates a [CloudFormation change set](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-updating-stacks-changesets.html). The junior plan also archives the bundle under its digest. Review IAM, data scope, cost, deletions, replacements and prior revision. The printed summary omits property values. Inspect the full change set. Handle the plan file and AWS identifiers as sensitive.
- **Handoff** transfers only `.release/<stage>.plan.json` via encrypted CI storage. Pin the Git commit and target across stages. Authorise its printed approval digest independently. The digest detects changes and does not authenticate a reviewer. An explicit no-change result has no receipt. Skip apply in that case.
- **Apply** checks the receipt, account, stack ID, dependency outputs, configuration, artifact, change set status and resource summary. It executes the named change set and waits for completion. The first three stages use caller permissions. The sandbox roles cannot change IAM, read the key or delete a stack. The execution role uses a wildcard for log group discovery only. The platform owner should review this and the AWS-managed Omni operator policy at each release.
- **Verify** checks stack status, stack tags, visible parameters and resource states. Save `.release/<stage>.inventory.json` privately. NoEcho prevents email readback. Check delivery separately. A second plan should report no changes. Live drift, child tags, denial paths, costs and telemetry still require evidence under the [release checklist](../RELEASE-CHECKLIST.md).
- **Failure** exits non-zero. Allow 10 minutes of polling for planning and 30 for apply or removal, plus API retries. Set runner limits above these intervals. Inspect stack events before retrying a timeout. Abandon an unexecuted change set using the authorised operator and reconcile any REVIEW_IN_PROGRESS shell. Stop on rollback or failure. Review a fresh plan from the last known-good commit after reconciling stack state. Preserve previous inventories. Reverting code cannot recover deleted data.

## ACXD and observability boundaries

Follow [AWS first access](https://docs.aws.amazon.com/connect/latest/devguide/acxd-getting-started.html) for a restricted programmatic user. Store its key directly as a raw SecretString in the bootstrap SecretArn. Use a separate temporary probe identity with GetSecretValue on that ARN, DescribeStacks on budget and bootstrap, and DescribeInstance on the target. Set the isolated workspace UUID and run `make probe`. The [pinned SDK](https://docs.aws.amazon.com/connect/latest/devguide/acxd-sdk.html) lists at most one application and prints no results. This checks read access only. Workspace creation, draft acceptance, build and deployment remain untested and disabled.

Review [Omni setup](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/omni-set-up-omni-for-a-single-account.html) and the [operator policy](https://docs.aws.amazon.com/aws-managed-policy/latest/reference/CloudWatchOmniSpaceAccessPolicy.html) before provisioning. The space does not prove log ingestion. Dataset integration, dashboards, alerting and a traced failure rehearsal remain outstanding. The table uses default DynamoDB encryption, on-demand throughput limits and TTL on numeric epoch seconds in `expiresAt`. Future API code must reject expired records immediately. TTL removal is asynchronous. Keep all real documents, biometrics and child data out of the sandbox. Logs expire after seven days.

## Remove the sandbox

Schedule a protected cleanup job for the expiry. No scheduler is installed. Use the verified revision, target and saved inventory. Stop any tests and review the physical IDs and inventory digest printed by verify. Use a separate cleanup identity with the same inspection permissions and DeleteStack on the exact sandbox stack. Supply the inventory digest in APPROVAL.

```sh
make destroy STAGE=junior
```

This removes the two synthetic resources including their contents. It rejects changed inventories, other stages and unknown resources. Expired targets allow removal. Shared stacks, the existing instance, the secret and artifacts survive. Verify inventory and billing after deletion. S3 expires current versions after 90 days and noncurrent versions after 30 more days. At portfolio retirement the foundation owner must revoke the key, schedule secret deletion, purge retained versions and review shared stack removal separately. Budget and Omni coverage, artifact costs and retained secrets can outlive this sandbox.
