# Stage 0 · first AWS account and read-only Connect discovery

This procedure assumes a new, personally administered AWS organization with the built-in Identity Center directory. If your Connect account belongs to an existing organization, use its administrator, existing directory and primary region. Do not change shared MFA settings or create a second organization. An external identity provider must enforce MFA itself.

## 1 · Establish the first trusted operator

1. Use the existing AWS account containing Connect as the target. Record the 12-digit account ID from the account menu and the region from the Connect console. If the account is new, complete AWS account activation first. The existing full Connect Customer instance remains a separate prerequisite.
2. Use an authorized management-account administrator. If only root exists, secure root first via **Security credentials → Multi-factor authentication → Assign MFA device**. Register a passkey or security key and a backup. Protect the recovery mailbox. Never create root access keys. Use root only for initial setup, then sign out. For a root-only start use the console stack upload below.
3. Open **AWS Organizations** in the account. For a standalone account, review the account-wide billing and governance implications, choose **Create an organization** and verify the emailed invitation if prompted. This account becomes the management account. If you already have an organization, skip creation. AWS recommends keeping workloads in member accounts. Creating or moving accounts is outside this stack.
4. In the management account select the desired Identity Center primary region. Open **IAM Identity Center → Enable** and choose the **organization instance** with AWS Organizations. An account instance cannot assign AWS account access. Retain the default Identity Center directory for a new setup. Record the primary region, instance ARN and AWS access portal URL from the dashboard or Settings. This ARN starts with arn:aws:sso:::instance/ssoins- and differs from a Connect ARN.
5. In **Settings → Authentication → Multi-factor authentication → Configure**, select **Every time they sign in**, enable security keys and built-in authenticators, and require users without a device to register one at sign-in. Save. This applies across the directory. The one-hour AWS role session is separate from the portal sign-in duration.
6. In **Users → Add user**, enter your own username, monitored email and name, choose email invitation, skip groups and confirm. Accept the invitation, set your password and enroll MFA at the access portal. Register a backup device. Copy the **User ID** from the user details page. Verify MFA with a fresh private browser login. No manual account assignment, IAM user or access key is needed.

## 2 · Provision the assignment once

Use [discovery.yaml](../infra/access/discovery.yaml) in the management account in the **Identity Center primary region**. Supply IdentityCenterArn, UserId, TargetAccount, ConnectRegion, Owner (team alias) and CostCenter. ConnectRegion must be eu-west-2, us-east-1 or us-west-2. Stop for any other target. Do not substitute the SSO region.

**Console for first access** — CloudFormation → Create stack → With new resources → Choose an existing template → Upload a template file. Select discovery.yaml. Choose Next, name it connect-acxd-discovery, enter the six parameters above, retain default stack options and review. Confirm only AWS::SSO::PermissionSet and AWS::SSO::Assignment are added, then submit. Wait for CREATE_COMPLETE. The console upload can leave a template in S3. Retain or remove that object per account policy. Sign out of root. Keep an independent administrator recovery path for updates and removal.

**Repeatable CLI alternative** — with an existing temporary organization administrator session, from the repository root, set the variables below to your actual inputs. Do not run both paths.

```sh
aws cloudformation deploy --profile "$ADMIN_PROFILE" --region "$SSO_REGION" \
  --stack-name connect-acxd-discovery --template-file infra/access/discovery.yaml \
  --parameter-overrides IdentityCenterArn="$SSO_ARN" UserId="$USER_ID" \
  TargetAccount="$ACCOUNT" ConnectRegion="$REGION" Owner="$OWNER" CostCenter="$COST_CENTER" \
  --no-execute-changeset
# Review the returned change set in CloudFormation. After approval use its ARN.
aws cloudformation execute-change-set --profile "$ADMIN_PROFILE" --region "$SSO_REGION" \
  --change-set-name "$CHANGE_SET_ARN"
```

Identity Center provisions the AWSReservedSSO role. Never edit that role directly. ListInstances requires wildcard resource scope for regional discovery. DescribeInstance covers all instances in the chosen account and region until the protected ARN is known. No contact data APIs, secret reads, deployment or ACXD permissions are granted. This is persistent administrative access infrastructure. The team owner reviews it at sandbox retirement. Track the untaggable assignment under the stack and the generated role under the permission set.

## 3 · Sign in locally

From the repository root in a clean shell with AWS CLI v2 and uv, replace the four placeholders. Keep this shell for the check.

```sh
export ACCOUNT='<12-digit target account>'
export REGION='<Connect region>'
export SSO_REGION='<Identity Center primary region>'
export PORTAL='<AWS access portal URL>'
export AWS_CONFIG_FILE="$HOME/.aws/connect-acxd.config"
uv run --frozen python -m pipeline.discovery configure --account "$ACCOUNT" --region "$REGION" --home "$SSO_REGION" --portal "$PORTAL"
aws sso login --profile connect-acxd
# Approve your own CLI login in the browser and complete MFA when prompted.
uv run --frozen python -m pipeline.discovery check --account "$ACCOUNT" --region "$REGION" --home "$SSO_REGION" --portal "$PORTAL"
```

For a regional https://ssoins-….portal.REGION.app.aws URL, login uses the region in the URL. For a legacy https://ALIAS.awsapps.com/start URL, login uses SSO_REGION. Always manage the assignment stack in the primary region. The dedicated config leaves ~/.aws/config untouched. Re-export AWS_CONFIG_FILE in new shells or unset it to return to normal profiles. AWS CLI caches tokens locally. Never share the cache. Re-run login on session expiry. The check verifies the STS account and role name before listing and describing instances. It prints ARNs and status only. Confirm the intended ACTIVE ARN and full Customer offering independently before entering it into the private target file. Do not use this role as planner, approver or ACXD probe. Budget and foundation operations require separate authorization.

## 4 · Remove access

The administrator reviews assignments and deletes only connect-acxd-discovery in the primary region. Confirm assignment removal and account for already issued sessions until expiry. Remove the dedicated local config when retired. AWS CLI sso logout clears all cached SSO sessions on the machine, so consider other profiles first. Leave the organization, directory, user and Connect instance intact.

AWS references include [enablement](https://docs.aws.amazon.com/singlesignon/latest/userguide/enable-identity-center.html), [MFA](https://docs.aws.amazon.com/singlesignon/latest/userguide/mfa-configure.html), [CLI SSO](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sso.html) and [Connect permissions](https://docs.aws.amazon.com/service-authorization/latest/reference/list_connect.html).
