import json
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

import yaml
from botocore.exceptions import ClientError, WaiterError
from botocore.session import Session
from botocore.validate import validate_parameters

from pipeline.config import STACKS, spec, validate
from pipeline.release import (
    apply,
    check_stack,
    destroy_sandbox,
    digest,
    guard_omni,
    plan,
    preflight,
    stack,
)


def target():
    data = json.loads(Path("pipeline/target.example.json").read_text())
    account = "123456789012"
    return dict(
        data,
        account=account,
        instance=data["instance"].replace("000000000000:", account + ":"),
        expires_utc="2099-01-01T00:00:00Z",
        monthly_usd="12.50",
        customer_full_confirmed=True,
        alert_email="billing@example.invalid",
        **{
            name + "_arn": f"arn:aws:iam::{account}:role/{name}"
            for name in ("planner", "approver", "observer")
        },
    )


def ready(stage):
    tags, params = spec(target(), stage)
    return dict(
        StackStatus="CREATE_COMPLETE",
        StackId="stack-1",
        RoleARN="arn:aws:iam::123456789012:role/execution",
        Tags=[dict(Key=k, Value=v) for k, v in tags.items()],
        Parameters=[dict(ParameterKey=k, ParameterValue=v) for k, v in params.items()],
        Outputs=[dict(OutputKey="ProtectedInstance", OutputValue=target()["instance"])],
    )


class Foundation(unittest.TestCase):
    def test_oregon_shared_budget(self):
        c = dict(target(), region="us-west-2", monthly_usd="25.00",
                 instance=target()["instance"].replace("eu-west-2", "us-west-2"),
                 planner_arn=None, approver_arn=None, observer_arn=None, expires_utc=None)
        validate(c, stage="budget")
        self.assertEqual(spec(c, "budget")[1]["MonthlyLimitUSD"], "25.00")
        validate(c, stage="bootstrap")
        params = spec(c, "bootstrap")[1]
        self.assertEqual((params["PlannerArn"], params["ApproverArn"]), ("LOCKED", "LOCKED"))
        for approver in (None, target()["planner_arn"]):
            with self.assertRaises(ValueError):
                validate(dict(c, planner_arn=target()["planner_arn"], approver_arn=approver),
                         stage="bootstrap")
        template = yaml.load(Path(STACKS["bootstrap"][1]).read_text(), Loader=yaml.BaseLoader)
        for role in ("Planner", "Deployer"):
            trust = template["Resources"][role]["Properties"]["AssumeRolePolicyDocument"]
            condition, locked, active = trust["Statement"][0]
            self.assertEqual(condition, "ReleaseLocked")
            self.assertEqual(locked, dict(Effect="Deny", Principal={"AWS": "*"}, Action="sts:AssumeRole"))
            self.assertEqual(active["Effect"], "Allow")
        validate(c, stage="omni")
        self.assertEqual(spec(c, "omni")[1]["ObserverRoleArn"], "LOCKED")
        with self.assertRaises(ValueError):
            validate(dict(c, observer_arn="arn:aws:iam::111111111111:role/other"), stage="omni")
        for stage in (None, "junior"):
            with self.assertRaises(ValueError):
                validate(c, stage=stage)
        for field, value in [("customer_full_confirmed", False), ("alert_email", None),
                             ("monthly_usd", "0"), ("region", "eu-west-2")]:
            with self.assertRaises(ValueError):
                validate(dict(c, **{field: value}), stage="budget")

    def test_junior_can_leave_omni_locked(self):
        c = dict(target(), observer_arn=None)
        validate(c, stage="junior")
        self.assertEqual(spec(c, "omni")[1]["ObserverRoleArn"], "LOCKED")
        for key in ("planner_arn", "approver_arn", "expires_utc"):
            with self.assertRaises(ValueError):
                validate(dict(c, **{key: None}), stage="junior")

    def test_reject_invalid_inputs(self):
        validate(target())
        for field, value in [
            ("instance", target()["instance"].replace("eu-west-2", "us-east-1")),
            ("customer_full_confirmed", False),
            ("account", "999999999999"),
            ("monthly_usd", "0"),
            ("monthly_usd", None),
            ("monthly_usd", "NaN"),
            ("expires_utc", "2020-12-01T00:00:00Z"),
            ("owner", "private@invalid"),
            ("approver_arn", target()["planner_arn"]),
            ("api_key", "forbidden"),
        ]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate(dict(target(), **{field: value}))

    def test_template_inputs_and_tags(self):
        for stage, (_, path) in STACKS.items():
            template = yaml.load(Path(path).read_text(), Loader=yaml.BaseLoader)
            tags, params = spec(target(), stage)
            self.assertEqual(set(template["Parameters"]), set(params))
            self.assertTrue(
                {"Owner", "CostCenter", "Demo", "Project", "Component", "Environment", "ManagedBy"}
                <= tags.keys()
            )
            self.assertEqual("ExpiresAt" in tags, stage in ("junior", "app", "mobile", "hosting", "voice", "laptop"))
            for resource in template["Resources"].values():
                if stage in ("voice", "laptop"):
                    self.assertEqual(resource["Type"], "AWS::Connect::ContactFlow")
                else:
                    self.assertFalse(resource["Type"].startswith("AWS::Connect::"))
            if stage == "junior":
                self.assertEqual(
                    {r["Type"] for r in template["Resources"].values()},
                    {"AWS::DynamoDB::Table", "AWS::Logs::LogGroup"},
                )

    def test_identity_separation(self):
        resources = yaml.load(Path(STACKS["bootstrap"][1]).read_text(), Loader=yaml.BaseLoader)[
            "Resources"
        ]
        self.assertNotIn("SecretString", resources["WorkspaceKey"]["Properties"])
        self.assertNotIn("ExecuteChangeSet", str(resources["Planner"]))
        self.assertNotIn("PassRole", str(resources["Deployer"]))
        self.assertNotIn("GetSecretValue", str(resources))
        for action in ("iam:", "connect:", "dynamodb:GetItem", "dynamodb:PutItem"):
            self.assertNotIn(action, str(resources["Execution"]["Properties"]["Policies"]))

    def test_wrong_account_or_instance_stops_before_cloudformation(self):
        aws = Mock()
        aws.get_caller_identity.return_value = {"Account": "999999999999"}
        with self.assertRaisesRegex(ValueError, "account"):
            preflight(lambda _: aws, target(), "junior")
        aws.describe_instance.assert_not_called()
        aws.get_caller_identity.return_value = {"Account": target()["account"]}
        aws.describe_instance.return_value = {
            "Instance": {"Arn": target()["instance"], "InstanceStatus": "FAILED"}
        }
        with self.assertRaisesRegex(ValueError, "active"):
            preflight(lambda _: aws, target(), "junior")
        aws.describe_stacks.assert_not_called()

    def test_mismatched_budget_or_ownership(self):
        with self.assertRaisesRegex(ValueError, "MonthlyLimitUSD"):
            check_stack(ready("budget"), dict(target(), monthly_usd="21"), "budget")
        with self.assertRaisesRegex(ValueError, "ownership"):
            check_stack(dict(ready("junior"), Tags=[]), target(), "junior", exact=False)
        with self.assertRaisesRegex(ValueError, "protected"):
            check_stack(dict(ready("junior"), Outputs=[]), target(), "junior", exact=False)

    def test_access_denied_is_not_missing(self):
        cf = Mock()
        cf.describe_stacks.side_effect = ClientError(
            {"Error": {"Code": "AccessDenied"}}, "DescribeStacks"
        )
        with self.assertRaises(ClientError):
            stack(cf, "junior")

    def test_existing_omni_is_not_adopted(self):
        omni = Mock()
        omni.list_domains.return_value = {"items": []}
        omni.list_spaces.return_value = {"items": [{"spaceId": "existing"}]}
        with patch("pipeline.release.stack", return_value=None):
            with self.assertRaisesRegex(ValueError, "Existing Omni"):
                guard_omni(Mock(), lambda _: omni)
            omni.list_spaces.return_value = {"items": []}
            guard_omni(Mock(), lambda _: omni)

    def test_junior_requires_prior_stacks(self):
        aws = Mock()
        aws.get_caller_identity.return_value = {"Account": target()["account"]}
        aws.describe_instance.return_value = {
            "Instance": {"Arn": target()["instance"], "InstanceStatus": "ACTIVE"}
        }
        with patch(
            "pipeline.release.stack", side_effect=[ready("budget"), ready("bootstrap"), None]
        ):
            with self.assertRaisesRegex(ValueError, "omni missing"):
                preflight(lambda _: aws, target(), "junior")
        aws.create_change_set.assert_not_called()


class Release(unittest.TestCase):
    def setUp(self):
        self.cf = Mock()
        self.cf.create_change_set.return_value = {"Id": "arn-1"}
        self.change = dict(
            StackName=STACKS["junior"][0],
            StackId="stack-1",
            ChangeSetId="arn-1",
            Description="v1",
            Status="CREATE_COMPLETE",
            ExecutionStatus="AVAILABLE",
            Changes=[
                dict(
                    ResourceChange=dict(
                        Action="Add", LogicalResourceId="Events", ResourceType="AWS::Logs::LogGroup"
                    )
                )
            ],
        )
        self.cf.describe_change_set.return_value = self.change
        self.cf.describe_stacks.return_value = {"Stacks": [ready("junior")]}

    def test_reviewed_create(self):
        with patch("pipeline.release.stack", return_value=None):
            receipt = plan(
                self.cf, target(), "junior", "v1", "arn:aws:iam::123456789012:role/execution"
            )
        req = self.cf.create_change_set.call_args.kwargs
        shape = (
            Session()
            .get_service_model("cloudformation")
            .operation_model("CreateChangeSet")
            .input_shape
        )
        validate_parameters(req, shape)
        self.assertEqual(req["RoleARN"], "arn:aws:iam::123456789012:role/execution")
        self.assertEqual(req["ChangeSetType"], "CREATE")
        self.assertNotIn("billing@", json.dumps(receipt))
        self.cf.execute_change_set.assert_not_called()
        self.cf.describe_stacks.return_value = {
            "Stacks": [dict(StackId="stack-1", StackStatus="REVIEW_IN_PROGRESS")]
        }
        apply(self.cf, target(), "junior", "v1", receipt, digest(receipt))
        self.cf.execute_change_set.assert_called_once_with(
            ChangeSetName="arn-1",
            StackName=STACKS["junior"][0],
            ClientRequestToken="apply-" + digest(receipt),
        )

    def test_stale_or_unapproved_never_executes(self):
        receipt = plan(
            self.cf, target(), "junior", "v1", "arn:aws:iam::123456789012:role/execution"
        )
        approval = digest(receipt)
        for version, data, approved in [
            ("v2", receipt, approval),
            ("v1", receipt, None),
            ("v1", dict(receipt, arn="another"), approval),
        ]:
            with self.assertRaises(ValueError):
                apply(self.cf, target(), "junior", version, data, approved)
        for key, value in [
            ("StackId", "stack-2"),
            ("Changes", []),
            ("ExecutionStatus", "OBSOLETE"),
        ]:
            self.cf.describe_change_set.return_value = dict(self.change, **{key: value})
            with self.assertRaises(ValueError):
                apply(self.cf, target(), "junior", "v1", receipt, approval)
        self.cf.execute_change_set.assert_not_called()

    def test_noop_only_on_explicit_no_change(self):
        self.cf.get_waiter.return_value.wait.side_effect = WaiterError(
            name="create", reason="failed", last_response={}
        )
        self.change.update(
            Status="FAILED", StatusReason="The submitted information didn't contain changes."
        )
        self.assertIsNone(
            plan(self.cf, target(), "junior", "v1", "arn:aws:iam::123456789012:role/execution")
        )
        self.change.update(StatusReason="Permissions failure")
        with self.assertRaises(WaiterError):
            plan(self.cf, target(), "junior", "v1", "arn:aws:iam::123456789012:role/execution")
        self.cf.execute_change_set.assert_not_called()

    def test_expiry_prevents_deployment_but_allows_cleanup(self):
        expired = dict(target(), expires_utc="2020-01-01T00:00:00Z")
        with self.assertRaises(ValueError):
            validate(expired)
        validate(expired, allow_expired=True)

    @patch("pipeline.release.inventory")
    def test_teardown_requires_approved_exact_physical_ids(self, inventory):
        name = STACKS["junior"][0]
        record = dict(
            stack="sandbox-id",
            resources=[
                dict(
                    LogicalResourceId="Applications",
                    ResourceType="AWS::DynamoDB::Table",
                    PhysicalResourceId=f"{name}-applications",
                ),
                dict(
                    LogicalResourceId="Events",
                    ResourceType="AWS::Logs::LogGroup",
                    PhysicalResourceId=f"/connect-demos/{name}/events",
                ),
            ],
        )
        inventory.return_value = dict(record, stack="other")
        with self.assertRaisesRegex(ValueError, "Inventory changed"):
            destroy_sandbox(self.cf, target(), "v1", "role", digest(record), record)
        foreign = dict(record, resources=record["resources"][:1])
        inventory.return_value = foreign
        with self.assertRaisesRegex(ValueError, "Unexpected resources"):
            destroy_sandbox(self.cf, target(), "v1", "role", digest(foreign), foreign)
        self.cf.delete_stack.assert_not_called()
        inventory.return_value = record
        with patch("builtins.print"):
            destroy_sandbox(self.cf, target(), "v1", "role", digest(record), record)
        self.cf.delete_stack.assert_called_once_with(
            StackName="sandbox-id", ClientRequestToken="remove-" + digest(record)
        )
