from pathlib import Path
from unittest import TestCase

import yaml

from pipeline.junior_access import principal, role_name


class JuniorAccess(TestCase):
    account = "123456789012"

    def test_separate_exact_roles(self):
        template = yaml.load(Path("infra/access/junior-deploy.yaml").read_text(), Loader=yaml.BaseLoader)
        self.assertEqual(template["Rules"]["IdentityCenterRegion"]["Assertions"][0]["Assert"],
                         ["PrimaryRegion", "AWS::Region"])
        resources = template["Resources"]
        self.assertEqual(len(resources), 4)
        for label, role in (("Planner", "Planner"), ("Approver", "Deployer")):
            props = resources[label]["Properties"]
            self.assertEqual(props["Name"], "ConnectACXDJunior" + label)
            self.assertEqual(props["SessionDuration"], "PT1H")
            self.assertFalse({"ManagedPolicies", "CustomerManagedPolicyReferences"} & props.keys())
            self.assertEqual(props["InlinePolicy"]["Statement"], [{
                "Effect": "Allow", "Action": "sts:AssumeRole",
                "Resource": "arn:aws:iam::${TargetAccount}:role/connect-acxd/junior/${" + role + "RoleName}"
            }])
            assignment = resources[label + "Assignment"]["Properties"]
            self.assertEqual(assignment["PrincipalId"], "UserId")
            self.assertEqual(assignment["TargetId"], "TargetAccount")
            self.assertEqual(assignment["PermissionSetArn"], label + ".PermissionSetArn")

    def test_role_substitution(self):
        name = "connect-demos-junior-foundation-Planner-abc123"
        arn = f"arn:aws:iam::{self.account}:role/connect-acxd/junior/{name}"
        self.assertEqual(role_name(self.account, "Planner", arn), name)
        for bad in (arn + "*", arn.replace("Planner", "Deployer"),
                    arn.replace(self.account, "999999999999"), arn.replace("junior/", "")):
            with self.assertRaises(ValueError):
                role_name(self.account, "Planner", bad)

    def test_sso_paths_and_mismatch(self):
        name = "AWSReservedSSO_ConnectACXDJuniorPlanner_0123456789abcdef"
        caller = dict(Account=self.account, Arn=f"arn:aws:sts::{self.account}:assumed-role/{name}/test")
        for primary, suffix in (("us-east-1", ""), ("us-west-2", "us-west-2/")):
            self.assertEqual(principal(self.account, primary, "Planner", caller),
                             f"arn:aws:iam::{self.account}:role/aws-reserved/sso.amazonaws.com/{suffix}{name}")
        with self.assertRaises(ValueError):
            principal(self.account, "us-east-1", "Approver", caller)

    def test_only_access_denied_proves_separation(self):
        from unittest.mock import Mock
        from botocore.exceptions import ClientError
        from pipeline.verify_junior_trust import expect_denied

        sts = Mock()
        with self.assertRaises(ValueError):
            expect_denied(sts, "other")
        for code in ("ExpiredToken", "AccessDenied"):
            sts.assume_role.side_effect = ClientError({"Error": {"Code": code}}, "AssumeRole")
            if code == "ExpiredToken":
                with self.assertRaises(ClientError):
                    expect_denied(sts, "other")
            else:
                expect_denied(sts, "other")
