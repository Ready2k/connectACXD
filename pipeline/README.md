# Junior account onboarding · foundation release

[Stage 0 — first account and read-only access](FIRST-ACCOUNT.md) precedes the foundation release. Discovery cannot deploy stacks or read secrets.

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

Checks install locked dependencies, lint the CloudFormation templates in eu-west-2, us-east-1 and us-west-2, exercise mocked AWS paths, serialise the ACXD draft through an in-memory SDK transport and print [cost scenarios](../finops/README.md). No AWS credentials are needed. The [CI example](../.github/workflows/check.yml) only builds and tests. A clean checkout produces `.release/<sha256>.zip` with the commit, file digests, dependency locks, infrastructure, tests, cost model and ACXD sources. The ZIP is release evidence. Each runner rebuilds it from the same Git revision and verifies the digest through the plan binding. Never execute uploaded code.

## Choose the protected target

The invalid [example](target.example.json) prevents accidental deployment. Use a restricted CI file or the ignored local copy. Use a 12-digit account, matching instance ARN and region, confirmed full Connect Customer subscription, team alias, cost centre, real future UTC expiry and a positive USD **string** such as `"12.50"`. Provide a monitored budget email. Use distinct pre-authorised IAM role ARNs for the CI planner and approver, and an approved observer role, all in that account. These are part of the account trust boundary. Keep `workspace_id` null until an isolated workspace is available. Never put a key in this file.

Use one target per checkout. Supply temporary credentials via the runner or an explicit profile. STS and DescribeInstance check account, ARN and ACTIVE status before AWS changes. Confirm the subscription independently since DescribeInstance does not report the offering. Check [Connect regional support](https://docs.aws.amazon.com/connect/latest/adminguide/regions.html), quotas, organisation policies and [Omni availability](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/omni-supported-regions.html) before approving any plan. This iteration uses one sandbox per account and region and one billing stack per account. The lint matrix covers London, Virginia and Oregon.

## Stage 1 billing preflight

Run `uv run --frozen python -m pipeline.release validate --stage budget --target .release/target.local.json` before packaging. The shared monthly budget requires the protected target, confirmed offering, owner, cost center, amount and monitored email. Leave sandbox expiry and future role ARNs null until the next stage. Use the billing operator for plan and apply. Verify Project and Demo cost allocation activation separately. Untagged spend and shared Omni costs need separate portfolio coverage.

For Oregon, AWS lists [ACXD](https://docs.aws.amazon.com/connect/latest/adminguide/regions.html) and [Omni](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/omni-supported-regions.html). Inspect the target instance under Customer → Confirm Amazon Connect Customer before setting customer_full_confirmed. Record the displayed offering and ARN privately. Recheck on target changes. This does not verify workspace access or authorize cross-region AI processing.

## Release in dependency order

| STAGE | Credential boundary | Result and review |
|---|---|---|
| budget | Billing owner with scoped stack permissions | [Monthly alerts](../infra/finops/monthly-budget.yaml) for Project and Demo across environments. Confirm cost tag activation and portfolio-wide coverage separately. Alerts do not cap spend. |
| bootstrap | Authorised foundation operator | [Private, versioned S3 archive, empty Secrets Manager secret and IAM roles](../infra/foundation/bootstrap.yaml). Review trust, execution scope and retention. |
| omni | Authorised observability operator | [IAM domain, regional space and optional READ grant](../infra/foundation/omni.yaml). Initial plan stops on an existing visible domain or space. Review account-wide visibility and potential data costs first. |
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

Follow [AWS first access](https://docs.aws.amazon.com/connect/latest/devguide/acxd-getting-started.html) for a restricted programmatic user. Store its key directly as a raw SecretString in the bootstrap SecretArn. Use a separate temporary probe identity with GetSecretValue on that ARN, DescribeStacks on budget and bootstrap, and DescribeInstance on the target. Set the isolated workspace UUID and run `make probe`. The [pinned SDK](https://docs.aws.amazon.com/connect/latest/devguide/acxd-sdk.html) lists at most one application and one flow and reports presence only. This checks read access only. Workspace creation, draft acceptance, build and deployment remain untested and disabled.

Review [Omni setup](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/omni-set-up-omni-for-a-single-account.html) and the [operator policy](https://docs.aws.amazon.com/aws-managed-policy/latest/reference/CloudWatchOmniSpaceAccessPolicy.html) before provisioning. The space does not prove log ingestion. Dataset integration, dashboards, alerting and a traced failure rehearsal remain outstanding. The table uses default DynamoDB encryption, on-demand throughput limits and TTL on numeric epoch seconds in `expiresAt`. Future API code must reject expired records immediately. TTL removal is asynchronous. Keep all real documents, biometrics and child data out of the sandbox. Logs expire after seven days.

## Remove the sandbox

Schedule a protected cleanup job for the expiry. No scheduler is installed. Use the verified revision, target and saved inventory. Stop any tests and review the physical IDs and inventory digest printed by verify. Use a separate cleanup identity with the same inspection permissions and DeleteStack on the exact sandbox stack. Supply the inventory digest in APPROVAL.

```sh
make destroy STAGE=junior
```

This removes the two synthetic resources including their contents. It rejects changed inventories, other stages and unknown resources. Expired targets allow removal. Shared stacks, the existing instance, the secret and artifacts survive. Verify inventory and billing after deletion. S3 expires current versions after 90 days and noncurrent versions after 30 more days. At portfolio retirement the foundation owner must revoke the key, schedule secret deletion, purge retained versions and review shared stack removal separately. Budget and Omni coverage, artifact costs and retained secrets can outlive this sandbox.

## Repair an initially untagged Stage 1 budget

The billing owner uses [budget-deploy.yaml](../infra/access/budget-deploy.yaml) in the Identity Center primary region. Keep discovery separate. Use a private discovery parameter list, target file and budget-observation.local.json containing the observed stack ARN in the stack field under .release. Run the following from the project root.

```sh
uv run --frozen python -m pipeline.budget_access
uv run --frozen cfn-lint -t .release/budget-deploy.local.yaml -r us-east-1
```

Review the exact account, stack ARN, user and ownership before uploading the generated template as connect-acxd-budget-access. The assignment lasts until removed. Sessions last one hour. The permission set permits change sets on the named stack and read/tag access on the demo budget. Cost Explorer status APIs have no resource-level scope. The role can change allocation across the billing account. The adapter only requests activation of the Project and Demo user-defined keys. The billing owner should remove the access stack after verification and account for outstanding sessions. Do not disable shared billing keys on teardown.

```sh
AWS_CONFIG_FILE="$HOME/.aws/connect-acxd-budget.config" aws sso login --profile connect-acxd-budget
uv run --frozen python -m pipeline.budget_repair plan
# Review .release/budget-repair.local.json and the exact AWS change set.
# Supply the independently approved digest via APPROVAL.
uv run --frozen python -m pipeline.budget_repair apply
uv run --frozen python -m pipeline.budget_repair verify
```

Use one operator at a time. Stop on conflicting tags, replacements or template changes. A failed activation can leave a successful stack update. Verify before re-planning and allow billing propagation. Record plan, stack events and verification outside Git. Verify alert delivery and actual tagged spend separately. This one-time adapter preserves the deployed template and parameters. Resume the standard release path after repair.

### Tag update recovery

CloudFormation can invoke ModifyBudget even for tag-only changes. The access template restricts ModifyBudget and UntagResource to the named budget via CloudFormation. If the initial policy caused UPDATE_ROLLBACK_FAILED, retain the original approved plan. An administrator must update the existing access stack in the Identity Center primary region using the regenerated access template. Check that the assignment remains intact. With the original APPROVAL, run `uv run --frozen python -m pipeline.budget_repair recover` to continue rollback without skipping resources. Only after UPDATE_ROLLBACK_COMPLETE create a fresh plan and review it. The independent `activate` operation permits only previously approved billing keys during a failed rollback. Do not run it unless separately authorized.

## Stage 2 foundation access

Deploy the access stack in the Identity Center primary region. Confirm it in Identity Center settings or check the region of the successful discovery assignment stack. The portal login region can differ. Leave ConnectRegion set to the workload region. If retrying across regions, wait for rollback and verify Boundary is DELETE_COMPLETE first because IAM policy names are account-wide. The management account must be the target. After budget verification run the following from the repository root.

```sh
export SSO_REGION=us-east-1  # Replace with the confirmed primary region for another instance
uv run --frozen python -m pipeline.budget_access --foundation --primary-region "$SSO_REGION"
uv run --frozen cfn-lint -t .release/foundation-deploy.local.yaml
```

An organization administrator uploads the private generated template to CloudFormation in the primary region as connect-acxd-foundation-access. Review the user, instance, account and budget stack, then acknowledge named IAM creation. Expect one boundary policy, one permission set and one assignment. Keep the upload private. With temporary administrator credentials the equivalent command is

```sh
aws cloudformation deploy --profile "$ADMIN_PROFILE" --region "$SSO_REGION" \
  --stack-name connect-acxd-foundation-access --capabilities CAPABILITY_NAMED_IAM \
  --template-file .release/foundation-deploy.local.yaml --no-execute-changeset
# Review the three additions before executing the returned change set.
aws cloudformation execute-change-set --profile "$ADMIN_PROFILE" --region "$SSO_REGION" \
  --change-set-name "$CHANGE_SET_ARN"
```

After CREATE_COMPLETE use a dedicated shell.

```sh
export AWS_CONFIG_FILE="$HOME/.aws/connect-acxd-foundation.config"
export AWS_PROFILE=connect-acxd-foundation
aws sso login
aws sts get-caller-identity
```

Check the target account and AWSReservedSSO_ConnectACXDFoundationDeploy_ role before bootstrap. This trusted operator controls role trust and inline policies under the reserved /connect-acxd/junior/ path via CloudFormation. Keep unrelated roles outside it. The boundary caps combined sandbox rights. Review trust and separation on every change. Bucket and execution role patterns accommodate generated suffixes. DescribeLogGroups requires a wildcard. Inventory the untagged managed policy and assignment under the access stack and its shared owner. Remove the assignment via template update when work ends. Keep the boundary until all dependent roles are retired. The one-hour session does not expire the assignment.

For the initial shared bootstrap, leave both planner_arn and approver_arn null until separate CI principals are approved. Both trust policies deny assumption in this mode. Review the change set and retained storage costs before applying. Supply both distinct ARNs in a reviewed bootstrap update to enable release access. Set the sandbox expiry before the junior plan. Leave observer_arn null while the Omni reader is locked. Keep the bootstrap target unchanged between plan, apply and verify.

## Stage 3 CloudWatch Omni access

Use the same account as the verified foundation. Run from the main checkout with the private Stage 1 and 2 receipts. Use the confirmed Identity Center primary region for the access stack and keep ConnectRegion in the workload region.

```sh
export SSO_REGION=us-east-1
uv run --frozen python -m pipeline.budget_access --omni --primary-region "$SSO_REGION"
uv run --frozen cfn-lint -t .release/omni-deploy.local.yaml -r "$SSO_REGION"
```

An administrator uploads the private file in CloudFormation as connect-acxd-omni-access and acknowledges named IAM resources. Alternatively use temporary administrator credentials and review the three additions before execution.

```sh
aws cloudformation deploy --profile "$ADMIN_PROFILE" --region "$SSO_REGION" \
  --stack-name connect-acxd-omni-access --capabilities CAPABILITY_NAMED_IAM \
  --template-file .release/omni-deploy.local.yaml --no-execute-changeset
aws cloudformation execute-change-set --profile "$ADMIN_PROFILE" --region "$SSO_REGION" \
  --change-set-name "$CHANGE_SET_ARN"
```

The stack owns the one-hour ConnectACXDOmniDeploy permission set, its user assignment and the CloudWatch service role. Review the broad [AWS managed policy](https://docs.aws.amazon.com/aws-managed-policy/latest/reference/CloudWatchOmniSpaceAccessPolicy.html) attached to the service role. The deployer can pass only this role to CloudWatch via CloudFormation. The [CloudWatch authorization reference](https://docs.aws.amazon.com/service-authorization/latest/reference/list_cloudwatch.html) requires wildcard resources for the two discovery calls and three create actions. Treat the deployer as trusted to manage shared visibility, including creating grants. Track the untagged assignment under this access stack. Retire the assignment via stack update after deployment and keep the operator until its space is retired.

After CREATE_COMPLETE use a dedicated shell and verify the account and AWSReservedSSO_ConnectACXDOmniDeploy_ role.

```sh
export AWS_CONFIG_FILE="$HOME/.aws/connect-acxd-omni.config"
export AWS_PROFILE=connect-acxd-omni
aws sts get-caller-identity
uv run --frozen python -m pipeline.omni_access
```

Stop on existing resources and review ownership. Keep observer_arn null for no explicit reader grant. Adding an approved observer later requires a reviewed Omni update. Sandbox roles may remain locked. Before applying the separate omni plan review [space activation](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/omni-set-up-omni-for-a-single-account.html), regional telemetry visibility, backfill, shared cost coverage and retirement. The junior budget does not cover Demo=shared.

## Stage 4 Junior access

Use the verified primary region for the access stack. The generator checks the live foundation against its private inventory and pins each permission set to one exact role ARN. Run in the main checkout.

```sh
export SSO_REGION=us-east-1
export AWS_CONFIG_FILE="$HOME/.aws/connect-acxd-foundation.config"
uv run --frozen python -m pipeline.junior_access prepare --primary-region "$SSO_REGION"
uv run --frozen cfn-lint -t .release/junior-deploy.local.yaml -r "$SSO_REGION"
```

An administrator uploads the private generated file as connect-acxd-junior-access in the primary region. Expect two permission sets and two USER assignments. With an administrator profile in the appropriate AWS config the equivalent review path is

```sh
aws cloudformation deploy --profile "$ADMIN_PROFILE" --region "$SSO_REGION" \
  --stack-name connect-acxd-junior-access --template-file .release/junior-deploy.local.yaml \
  --no-execute-changeset
# Review both role targets and both assignments before executing.
aws cloudformation execute-change-set --profile "$ADMIN_PROFILE" --region "$SSO_REGION" \
  --change-set-name "$CHANGE_SET_ARN"
```

This personal demo uses one MFA user for both roles. The user must explicitly review and approve each execution digest. IAM separates the sessions but cannot enforce a second person. Keep the assignment inventory with this shared access stack. Sessions last one hour. Remove assignments when retiring access and restore LOCKED foundation trust before removing the last assignment.

After CREATE_COMPLETE run

```sh
export AWS_CONFIG_FILE="$HOME/.aws/connect-acxd-junior.config"
uv run --frozen python -m pipeline.junior_access check --primary-region "$SSO_REGION"
```

If login expired, use aws sso login --profile connect-acxd-junior-planner-entry and retry. The check derives the [Identity Center role paths](https://docs.aws.amazon.com/singlesignon/latest/userguide/referencingpermissionsets.html) from STS and writes a proposed private target only. Review the two exact principals. Use the foundation profile for a reviewed bootstrap update with that target. Recheck trust after assignment replacement. Verify both chained profiles before planning. Supply the approved UTC expiry in the private target, retain the deployed Omni observer setting, and validate with --stage junior. Use connect-acxd-junior-planner for plan and connect-acxd-junior-approver for approved apply. Neither profile can delete a stack. Use a separate authorised cleanup role on retirement.

## Stage 5 Junior document checks

This first application increment runs the four synthetic utility bills in ONBOARDING.md through a private Lambda function. ACXD can explain policy but the service decides the evidence step. No public URL, uploads, child data, identity decisions, database writes or Connect routes. Lambda uses the existing seven-day log group for outcome codes. The fixed fixture clock is independent of the real expiry. No user input is printed.

From the main checkout verify the live sandbox and generate an administrator upload.

```sh
export AWS_CONFIG_FILE="$HOME/.aws/connect-acxd-junior.config"
export SSO_REGION=us-east-1
uv run --frozen python -m pipeline.app_access prepare --primary-region "$SSO_REGION"
uv run --frozen cfn-lint -t .release/app-deploy.local.yaml -r "$SSO_REGION"
```

In the primary region upload the private file as connect-acxd-app-access. Review three one-hour permission sets and three assignments to the existing demo user. This separates sessions while relying on explicit human review for approval. Review both named service roles. CloudFormation can manage one function and pass its runtime role to Lambda. Runtime can write logs only. Track the untagged assignments under the access stack with the sandbox expiry. Alternatively, in a separate administrator shell use the following.

```sh
aws cloudformation deploy --profile "$ADMIN_PROFILE" --region "$SSO_REGION" \
  --stack-name connect-acxd-app-access --template-file .release/app-deploy.local.yaml \
  --capabilities CAPABILITY_NAMED_IAM --no-execute-changeset
# Review the eight additions before executing.
aws cloudformation execute-change-set --profile "$ADMIN_PROFILE" --region "$SSO_REGION" \
  --change-set-name "$CHANGE_SET_ARN"
```

After CREATE_COMPLETE verify profiles from the main checkout. Use the clean release worktree for plan and apply with the same private target.

```sh
export AWS_CONFIG_FILE="$HOME/.aws/connect-acxd-app.config"
uv run --frozen python -m pipeline.app_access check
export TARGET="$PWD/.release/target.local.json" STAGE=app
# In the clean release worktree
AWS_PROFILE=connect-acxd-app-planner make plan
# Only after explicit approval of the plan digest
AWS_PROFILE=connect-acxd-app-approver APPROVAL="$APPROVED_DIGEST" make apply
AWS_PROFILE=connect-acxd-app-planner make plan
# Back in the main checkout after verifying the deployment
uv run --frozen python -m pipeline.app_smoke
```

Before execution check regional Lambda concurrency headroom for two reserved executions. Four synchronous calls at 128 MiB and three seconds each allow at most 1.5 GB-seconds of configured handler time per smoke run, plus requests and log charges. Check current regional pricing and budget headroom before testing. Reserved concurrency limits parallelism, not total invocations. Do not enable public traffic. Review the prior template for rollback. At expiry the permission sets stop deployment writes and test invocations. Read-only checks remain. Remove the app stack with authorised cleanup credentials before removing the service roles and sandbox. Expiry does not schedule deletion.

## Stage 6 private mobile walkthrough

The first mobile slice uses one private Lambda for the page and the adapter to Stage 5. It has no URL, database, sign-in or account opening. The parent handoff is a simulation. Keep real inputs out. The local operator relay binds only 127.0.0.1:8765, checks host, origin and fixture ID, and permits 40 AWS calls per process. Restarting resets that allowance. This is for supervised tests only. Physical phone access, production authentication, contacts and a shared usage meter remain separate work.

From the main checkout prepare the private access template using the app planner. Use an administrator in the Identity Center primary region to install connect-acxd-mobile-access following Stage 5 with mobile-deploy.local.yaml. Review three user assignments, three one-hour permission sets and two service roles. The runtime can invoke only the document rules and write to the sandbox event log. Track the assignments against this stack and its expiry. Remove the mobile stack before its access stack and Stage 5 dependencies.

```sh
AWS_CONFIG_FILE="$HOME/.aws/connect-acxd-app.config" uv run --frozen python -m pipeline.app_access prepare --stage mobile --primary-region us-east-1
export AWS_CONFIG_FILE="$HOME/.aws/connect-acxd-mobile.config"
uv run --frozen python -m pipeline.app_access check --stage mobile
export TARGET="$PWD/.release/target.local.json" STAGE=mobile
# In the clean worktree, use pipeline.release to embed the HTML in the template.
AWS_PROFILE=connect-acxd-mobile-planner make plan
# Only after explicit review and approval
AWS_PROFILE=connect-acxd-mobile-approver APPROVAL="$APPROVED_DIGEST" make apply
AWS_PROFILE=connect-acxd-mobile-planner make plan
# Return to main checkout for the preview
uv run --frozen python -m pipeline.mobile_preview --deployed
```

Before deployment use the Stage 5 config and omit --deployed to test local HTML against live synthetic rules. Open http://127.0.0.1:8765 in Chrome. After deployment the relay verifies the served page matches source before rendering and routes checks through mobile. Test all four fixtures, colour selection, stop, parent review and reset. Check the outcome logs separately. Stop the relay with Ctrl+C. The mobile function reserves two executions, with 128 MiB and a ten-second timeout. A 40-call relay run allows up to 50 GB-seconds of mobile handler time and 15 GB-seconds of rules handler time, plus request and logging charges. The existing Junior budget covers tagged spend only. Check actual costs, capacity and service quotas before release. Expiry blocks tests and deployment writes but requires separate cleanup. Roll back by planning a reviewed previous release.

## Stage 7 single-phone hosting

The existing app stays private. One regional REST API serves the sign-in page and forwards requests through a Lambda session check to the Stage 6 adapter. This is possession-based access to synthetic fixtures only. It does not verify a family member or authorise banking actions. The parent return remains simulated. Never use real child data. Keep the sign-in URL free of credentials.

From the main checkout prepare the access stack against the verified mobile inventory.

```sh
AWS_CONFIG_FILE="$HOME/.aws/connect-acxd-mobile.config" uv run --frozen python -m pipeline.app_access prepare --stage hosting --primary-region us-east-1
uv run --frozen cfn-lint -t .release/hosting-deploy.local.yaml -r us-east-1
```

An administrator installs connect-acxd-hosting-access in the Identity Center primary region using the private file and CAPABILITY_NAMED_IAM. Review the three assignments, permission sets and two service roles. Keep assignment ownership and expiry with this stack. Only the Tester can issue and revoke the phone session through these three profiles. The runtime can conditionally update the phone item, invoke mobile and write outcome logs. API IDs are assigned at creation. The execution role scopes REST operations by region and mandatory Project, Demo and Component tags, including [REST child tag inheritance](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-tagging-supported-resources.html). Reserve this combination for this API. Check it at each review. No API Gateway account settings are changed.

```sh
export AWS_CONFIG_FILE="$HOME/.aws/connect-acxd-hosting.config"
uv run --frozen python -m pipeline.app_access check --stage hosting
export TARGET="$PWD/.release/target.local.json" STAGE=hosting
# In the clean release worktree
AWS_PROFILE=connect-acxd-hosting-planner make plan
# After review of the internet-facing endpoint and approval of this digest
AWS_PROFILE=connect-acxd-hosting-approver APPROVAL="$APPROVED_DIGEST" make apply
AWS_PROFILE=connect-acxd-hosting-planner make plan
AWS_PROFILE=connect-acxd-hosting-planner aws cloudformation describe-stacks --stack-name connect-demos-junior-hosting --query 'Stacks[0].Outputs[?OutputKey==`PhoneUrl`].OutputValue' --output text
```

Open only the returned HTTPS URL on the phone. From a private terminal in the main checkout run `uv run --frozen python -m pipeline.phone issue` and type the 16 characters on the phone. Never send codes in chat. Reissuing replaces the sole session. Codes last five minutes. Sessions end after 15 minutes or 40 authorised page loads and checks, whichever comes first. A conditional update consumes the code and stores a separate session digest. TTL cleans up asynchronously. Test denial before sign-in, replay, a valid walkthrough, cross-origin rejection and sign-out. Use `uv run --frozen python -m pipeline.phone revoke` to immediately disable the current code or session. Close the page to clear displayed content. No credential travels in a URL or application log.

Review request cost and regional concurrency before release. Throttling targets 0.5 requests per second and a burst of six. Two reserved hosting executions limit parallelism. Unauthenticated requests can still cost money. The session limit and budget do not cap public traffic costs. The handler stops serving at the shared expiry, but gateway requests can still be billed. For emergency shutdown use authorised cleanup credentials to remove the hosting stage. Delete hosting before its access and mobile stacks. Roll back through the last reviewed release. Change the deployment logical ID for API method changes to take a new snapshot.

### Stage 8 · Junior voice discovery

Run `uv run --frozen python -m pipeline.voice` from the repository root with the existing discovery SSO session. This checks the configured account, instance ARN, status and inbound setting. A missing workspace ID exits nonzero. A configured ID still requires the separate ACXD probe. No write or contact occurs.

[AWS regional coverage](https://docs.aws.amazon.com/connect/latest/adminguide/regions.html) lists Oregon for web calling, agentic voice and ACXD. Confirm the isolated Junior workspace in Admin Hub. Follow the [workspace-scoped bootstrap](https://docs.aws.amazon.com/connect/latest/devguide/acxd-getting-started.html) and the probe instructions above. Keep keys outside Git, browser code, chat and logs. Verify recording, retention, language, quotas and processing regions before audio tests.

The offline [StartWebRTCContact](https://docs.aws.amazon.com/connect/latest/APIReference/API_StartWebRTCContact.html) request uses a synthetic adult label and no video or screen-sharing request. It has no sender. The future backend must authenticate the Stage 7 session, check origin and expiry, reserve spend atomically and select the owned test flow from verified deployment outputs. Persist an opaque attempt ID for retries. Never accept flow IDs from the phone. Apply the six contact tags in the flow. Keep meeting credentials out of telemetry. Preserve the tap journey if permission is denied.

Before deployment, review separate planner, approver and runtime permissions, an isolated flow with bounded disconnect and error exits, and authenticated-page-only microphone and network policy changes. Keep the login page locked down. Test adult audio only, interruption, mute, disconnect, timeout, denied calls and redacted Omni telemetry. Verify kill switch and drain contacts before removing owned flow resources. Preserve the external instance and Stage 7 fallback.

The reference card in finops/junior.json gives USD 0.144 per three minutes and USD 1.44 per ten such calls for voice and web audio alone. Reprice in Oregon and include hosting, monitoring and any extra services before approving calls. The monthly alert does not enforce admission.

#### Stage 8 access and isolated audio check

Use the preceding hosting planner configuration and verified hosting inventory. Run the first command with the Identity Center primary region. Install the private rendered template as connect-acxd-voice-access there with named IAM acknowledgement. Keep the generated template and SSO configuration private.

```sh
export AWS_CONFIG_FILE="$HOME/.aws/connect-acxd-hosting.config"
uv run --frozen python -m pipeline.app_access prepare --stage voice --primary-region us-east-1
# After access stack completion
export AWS_CONFIG_FILE="$HOME/.aws/connect-acxd-voice.config" STAGE=voice
uv run --frozen python -m pipeline.app_access check --stage voice
AWS_PROFILE=connect-acxd-voice-planner make plan
# Only after independent review of the printed digest
AWS_PROFILE=connect-acxd-voice-approver APPROVAL="$APPROVED_DIGEST" make apply
```

One existing user receives three one-hour roles. Planning and execution are separate sessions with human approval. Tester can inspect the voice stack and tagged flow. No call, microphone, ACXD credential or routing access is granted. The CloudFormation role supports flow creation and rollback, without content edits. Tagging uses required request tags on the instance's contact-flow namespace, so review for exactly one new AudioCheck resource. Reject imports, replacements or changes to existing resources. Verify flow content and tags via DescribeContactFlow before use. This check only plays a greeting then disconnects. No live conversation or billable test is scheduled. At expiry remove the isolated stack with the cleanup identity before the access stack. Expiry conditions on writes do not remove the stacks or disable a published flow.

After deployment run `uv run --frozen python -m pipeline.voice_verify`. The tester reads the stack output and compares the published flow, including its actions and tags, with the local release. This does not exercise the media path. If the Connect home banner only offers Learn more, confirm Designer account access and workspace membership using the [AWS workspace guide](https://docs.aws.amazon.com/connect/latest/adminguide/acxd-accessing-workspace.html). Keep the external instance and shared security profiles unchanged.

#### Stage 8 Designer bootstrap

Use `acxd/designer-bootstrap.json` as the desired configuration for first access. In the Connect security profile editor, expand Channels and Flows in edit mode to see disabled permissions. Create the dedicated profile with only the two named permissions. Preserve the approved user's existing profiles. Verify both the assignment and all eight tags. The shared Admin profile stays unchanged. Refresh Connect, open Discover Agentic CX designer and create the isolated workspace once. Skip invitations. Save its UUID only in the private target. This changes the target fingerprint, so regenerate plans before subsequent releases.

In Designer Admin create the named role with only the six listed actions. Under Users → API access, clear the default Account admin selection and bind the API user to that role in the single workspace. Check the saved assignment. These initial UI steps are manual. A manifest alone does not provision them.

With the voice planner configuration run `uv run --frozen python -m pipeline.designer_access --primary-region us-east-1`. Install the private rendered template as connect-acxd-designer-access in the Identity Center primary region. Confirm the secret has no versions before first issuance. Transfer the single-use display directly into the foundation secret as plaintext, without a JSON wrapper. Never put credentials into commands, source, reports or chat. Revoke any unsuccessful issuance before retrying.

```sh
export AWS_CONFIG_FILE="$HOME/.aws/connect-acxd-designer.config"
export AWS_PROFILE=connect-acxd-designer-draft
make probe
```

This checks read access only. Keep AI processing and publication disabled pending approval. The permission set limits secret retrieval by time. The Connect profile and API key require separate removal. Revoke the key in Designer before retiring the reader stack and unassign the dedicated bootstrap profile once an administrator recovery path is confirmed.

#### Unpublished Designer draft

Use the draft identity above and run `uv run --frozen python -m pipeline.release draft-plan --target .release/target.local.json`. Review the source, empty workspace, two creates and digest. After independent approval replace draft-plan with draft-apply and append `--approval "$APPROVED_DIGEST"`. This creates a flow and application only. No builds, publication, inference, real data or calls. The prompt is a proposed behaviour. Test before any activation. A partial create stops processing. Compare the private inventory and actual workspace before recovery. An authorised workspace administrator can remove only the confirmed owned unpublished application and then its flow. Preserve evidence and never retry a timed-out create blindly.

#### Voice reservations (offline only)

`pipeline.voice_meter.reserve` tests a single DynamoDB transaction for UTC portfolio and Junior monthly allowances, a daily call count, one time-limited lease and replay protection. The test amounts are fixtures. No meter is provisioned. Before wiring a caller, authenticate the phone session, verify the isolated flow, supply server-side pricing and pre-funded limits, and enforce disconnect before lease expiry. Fail closed on any exception. Reconcile reservations including ambiguous writes and prevent monthly resets from bypassing in-flight usage. A lease cannot terminate a call or cap AWS billing.

#### Stage 8 · Phone microphone preflight

Review the hosting and mobile updates separately. Apply hosting first so only the authenticated HTML response allows same-origin microphone access. Login and error responses retain the deny policy. Roll back the mobile UI first if needed. No Connect contact or new AWS resource is needed for this device check.

On a test phone, sign in and choose Get started, then Adult microphone check. In a quiet space without bystanders, select Start microphone check and say “hello”. Verify the meter responds and the microphone indicator clears after ten seconds, on Stop check, when backgrounded and before leaving the parent screen. Deny permission and confirm Continue without voice returns to sample bills. The meter measures signal level only. It does not record, upload or identify speech. The automated tests use simulated samples and cannot verify device behaviour.

#### Stage 8 · Laptop access bootstrap

With the verified voice inventory, run the following from the repository root.

```sh
AWS_CONFIG_FILE="$HOME/.aws/connect-acxd-voice.config" uv run --frozen python -m pipeline.app_access prepare --stage laptop --primary-region us-east-1
```

Use the existing bootstrap administrator in the Identity Center primary region to install the private .release/laptop-deploy.local.yaml as connect-acxd-laptop-access. Review three one-hour assignments for the existing user and a named CloudFormation execution role. Keep the rendered file private. After installation verify with the following command.

```sh
AWS_CONFIG_FILE="$HOME/.aws/connect-acxd-laptop.config" uv run --frozen python -m pipeline.app_access check --stage laptop
```

The tester can initiate billable WebRTC contacts on matching tagged laptop flows and stop matching tagged contacts. It must stay server-side. IAM does not enforce the demo budget. Verify the imported alias, admission limits, cleanup and expiry before initiating calls. Preserve the separate voice greeting and external Connect instance.

#### Stage 8 · Solo speech test

Run `uv run --frozen python -m pipeline.laptop_bot` and install the rendered private template as connect-demos-junior-laptop-bot in the Connect region. Its Lex V2 alias is associated with the external instance. The laptop flow imports the alias and returns it in its outputs for the tester to compare against the published content. The bot has two sample intents, no code hooks and no conversation logging configuration. Use only an adult voice and the sample phrases.

```sh
export AWS_CONFIG_FILE="$HOME/.aws/connect-acxd-laptop.config" STAGE=laptop
AWS_PROFILE=connect-acxd-laptop-planner make plan
# Execute only the reviewed change set after digest approval.
AWS_PROFILE=connect-acxd-laptop-approver APPROVAL="$APPROVED_DIGEST" make apply
AWS_PROFILE=connect-acxd-laptop-planner make plan
npm ci --ignore-scripts --no-fund --no-audit
npm run laptop
uv run --frozen python -m pipeline.laptop --live
```

Open http://127.0.0.1:8788/ in Chrome within five minutes. Preview mode without --live never starts a contact. Use a trusted single-user laptop. The loopback process checks Host and Origin and refuses cross-origin POSTs. No hosted session or public endpoint is used. Browser meeting credentials are transient. Use headphones and allow the microphone only for the test. Say “check my address” or “card colours” after the prompt. Expect a sample bill or colour response and a disconnect. End call releases the microphone. Confirm the contact ended in Connect before closing the process.

The laptop broker reserves one attempt with an exclusive local receipt, separate from the future hosted DynamoDB meter. It blocks another attempt across restarts. Keep the receipt until outcome and charges are reconciled, including on timeouts. No automatic restart or retry. The timer requests a stop after 90 seconds. It cannot enforce a billing limit if the process fails. Sandbox expiry blocks new tests but does not remove resources. Remove the laptop flow stack before the bot stack to release the import, then remove laptop access. Never delete the shared instance.

For laptop hang-up the client leaves the Chime session first. The broker checks for a disconnect timestamp and falls back to StopContact for a still-active tagged call. The tester can describe and stop only contacts matching the Junior laptop tags, plus the single RecoveryContact parameter. Keep that parameter at its all-zero default. For a pre-join failure the contact can lack flow tags. Reconcile the private receipt and CloudTrail contact ID, temporarily set RecoveryContact to that exact failed ID and restore the default after verification. Archive both the attempt and contact receipts privately after reconciliation. Do not grant instance-wide hang-up. Neither receipt contains meeting credentials.
