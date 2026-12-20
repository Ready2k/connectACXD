from pathlib import Path
import unittest

import yaml


class FoundationAccess(unittest.TestCase):
    def test_primary_region_guard(self):
        template = yaml.load(Path("infra/access/foundation-deploy.yaml").read_text(),
                             Loader=yaml.BaseLoader)
        rule = template["Rules"]["IdentityCenterRegion"]["Assertions"][0]
        self.assertEqual(rule["Assert"], ["PrimaryRegion", "AWS::Region"])

    def test_privilege_limits(self):
        access, bootstrap = [
            yaml.load(Path("infra", path).read_text(), Loader=yaml.BaseLoader)["Resources"]
            for path in ("access/foundation-deploy.yaml", "foundation/bootstrap.yaml")
        ]
        self.assertNotIn("AWS::Region", str(access))
        for resource in ("FoundationDeploy", "Boundary"):
            self.assertIn("cloudformation:${ConnectRegion}:", str(access[resource]))
        props = access["FoundationDeploy"]["Properties"]
        self.assertEqual(props["SessionDuration"], "PT1H")
        statements = props["InlinePolicy"]["Statement"]
        for statement in statements:
            actions = statement["Action"]
            if isinstance(actions, str):
                actions = [actions]
            for action in actions:
                self.assertNotIn("*", action)
                if action.startswith(("iam:", "secretsmanager:", "s3:")):
                    self.assertEqual(statement["Condition"]["StringEquals"]["aws:CalledViaLast"],
                                     "cloudformation.amazonaws.com")
                if action.startswith("connect:"):
                    self.assertEqual(action, "connect:DescribeInstance")
        create = next(s for s in statements if s["Action"] == "iam:CreateRole")
        self.assertEqual(create["Condition"]["StringEquals"]["iam:PermissionsBoundary"], "Boundary")
        for action in ("iam:PutRolePermissionsBoundary", "iam:DeleteRolePermissionsBoundary",
                       "secretsmanager:GetSecretValue", "cloudformation:DeleteStack"):
            self.assertNotIn(action, str(access))
        for role in ("Execution", "Planner", "Deployer"):
            resource = bootstrap[role]["Properties"]
            self.assertEqual(resource["Path"], "/connect-acxd/junior/")
            self.assertIn(access["Boundary"]["Properties"]["ManagedPolicyName"],
                          resource["PermissionsBoundary"])
