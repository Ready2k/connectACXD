from pathlib import Path
import unittest

import yaml


class OmniAccess(unittest.TestCase):
    def setUp(self):
        self.access = yaml.load(Path("infra/access/omni-deploy.yaml").read_text(), Loader=yaml.BaseLoader)
        self.resources = self.access["Resources"]
        self.workload = yaml.load(Path("infra/foundation/omni.yaml").read_text(), Loader=yaml.BaseLoader)
        self.props = self.resources["OmniDeploy"]["Properties"]

    def test_access_only(self):
        self.assertEqual(set(self.resources), {"Assignment", "Operator", "OmniDeploy"})
        self.assertEqual(self.props["SessionDuration"], "PT1H")
        self.assertEqual(self.access["Rules"]["IdentityCenterRegion"]["Assertions"][0]["Assert"],
                         ["PrimaryRegion", "AWS::Region"])
        self.assertNotIn("AWS::Region", str(self.resources))
        operator = self.resources["Operator"]["Properties"]
        trust = operator["AssumeRolePolicyDocument"]["Statement"][0]
        self.assertEqual(trust["Principal"], {"Service": "cloudwatch.amazonaws.com"})
        self.assertEqual(trust["Condition"]["StringEquals"]["aws:SourceAccount"], "AWS::AccountId")
        self.assertEqual(operator["ManagedPolicyArns"], [operator["PermissionsBoundary"]])
        space = self.workload["Resources"]["Space"]["Properties"]
        self.assertTrue(space["DataAccessRoleArn"].endswith(operator["Path"] + operator["RoleName"]))
        self.assertEqual(self.workload["Resources"]["Reader"]["Condition"], "HasObserver")
        self.assertEqual(self.workload["Conditions"]["HasObserver"], [["ObserverRoleArn", "LOCKED"]])

    def test_deployment_scope(self):
        for statement in self.props["InlinePolicy"]["Statement"]:
            actions = statement["Action"]
            for action in actions if isinstance(actions, list) else [actions]:
                self.assertNotIn("*", action)
                service, name = action.split(":")
                self.assertIn(service, ("cloudwatch", "iam", "connect", "cloudformation"))
                if service == "connect":
                    self.assertEqual(name, "DescribeInstance")
                if service == "iam":
                    self.assertEqual(name, "PassRole")
                    self.assertEqual(statement["Resource"], "Operator.Arn")
                    self.assertEqual(statement["Condition"]["StringEquals"]["iam:PassedToService"],
                                     "cloudwatch.amazonaws.com")
                if statement["Resource"] == "*":
                    self.assertIn(name, ("ListDomains", "ListSpaces", "CreateDomain",
                                         "CreateSpace", "CreateAccessGrant"))
                    self.assertEqual(statement["Condition"]["StringEquals"]["aws:RequestedRegion"],
                                     "ConnectRegion")
                if service in ("cloudwatch", "iam") and name not in ("ListDomains", "ListSpaces"):
                    self.assertEqual(statement["Condition"]["StringEquals"]["aws:CalledViaLast"],
                                     "cloudformation.amazonaws.com")
                if service == "cloudformation" and name != "DescribeStacks":
                    self.assertIn("stack/connect-demos-omni/*", statement["Resource"])

    def test_preflight_rejects_wrong_role(self):
        from unittest.mock import Mock
        import json
        from pipeline.omni_access import check

        target = json.loads(Path("pipeline/target.example.json").read_text())
        target.update(alert_email="billing@example.invalid", monthly_usd="25", account="123456789012", customer_full_confirmed=True,
                      instance=target["instance"].replace("000000000000:", "123456789012:"))
        client = Mock()
        client.return_value.get_caller_identity.return_value = {
            "Arn": "arn:aws:sts::123456789012:assumed-role/admin/session"
        }
        with self.assertRaisesRegex(ValueError, "Unexpected Omni role"):
            check(client, target)
        client.assert_called_once_with("sts")
