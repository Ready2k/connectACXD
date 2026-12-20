import json
from pathlib import Path
import unittest

import yaml


class DesignerAccess(unittest.TestCase):
    def test_workspace_scope(self):
        policy = json.loads(Path("acxd/designer-bootstrap.json").read_text())
        self.assertFalse(policy["accountAdmin"])
        self.assertTrue(policy["retainExistingProfiles"])
        self.assertEqual(policy["assignment"], "single-approved-connect-user")
        self.assertEqual(set(policy["actions"]), {
            "ListApplications", "CreateApplication", "GetApplication",
            "ListFlows", "CreateFlow", "GetFlow"})
        self.assertEqual(len(policy["tags"] | policy["targetTags"]), 8)

    def test_credential_reader(self):
        template = yaml.load(Path("infra/access/designer-deploy.yaml").read_text(), Loader=yaml.BaseLoader)
        resources = template["Resources"]
        self.assertEqual(set(resources), {"Draft", "DraftAssignment"})
        rules = resources["Draft"]["Properties"]["InlinePolicy"]["Statement"]
        self.assertEqual([r["Action"] for r in rules], [
            "connect:DescribeInstance", "cloudformation:DescribeStacks",
            ["secretsmanager:DescribeSecret", "secretsmanager:GetSecretValue"]])
        self.assertEqual(rules[-1]["Resource"], "SecretArn")
        self.assertEqual(rules[-1]["Condition"]["DateLessThan"]["aws:CurrentTime"], "ExpiresAt")
