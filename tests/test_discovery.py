from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

from botocore.configloader import load_config

from pipeline.discovery import configure, discover, PROFILE, ROLE


class Discovery(TestCase):
    account = "123456789012"
    region = "us-west-2"

    def test_local_config(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "config"
            args = (path, self.account, self.region, "us-east-1", "https://example.awsapps.com/start")
            configure(*args)
            configure(*args)
            config = load_config(str(path))
            self.assertEqual(config["profiles"][PROFILE]["sso_role_name"], ROLE)
            self.assertEqual(config["sso_sessions"][PROFILE]["sso_region"], "us-east-1")
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            with self.assertRaises(ValueError):
                configure(*args[:-1], "https://other.awsapps.com/start")
            with self.assertRaises(ValueError):
                configure(*args[:-1], args[-1] + "\n[default]")

    def test_regional_portal(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "config"
            portal = "https://ssoins-1234567890abcdef.portal.us-west-2.app.aws"
            args = (path, self.account, self.region, "us-east-1")
            with self.assertRaises(ValueError):
                configure(*args, portal + ".example.org")
            configure(*args, portal)
            self.assertEqual(load_config(str(path))["sso_sessions"][PROFILE]["sso_region"],
                             "us-west-2")

    def test_wrong_identity(self):
        client = Mock()
        for account, arn in [(self.account, "wrong"), ("000000000000", "wrong")]:
            client.reset_mock()
            client.return_value.get_caller_identity.return_value = dict(Account=account, Arn=arn)
            with self.assertRaises(ValueError):
                list(discover(client, self.account, self.region))
            client.assert_called_once_with("sts")

    def test_discovery(self):
        client = Mock()
        api = client.return_value
        api.get_caller_identity.return_value = dict(
            Account=self.account,
            Arn=f"arn:aws:sts::{self.account}:assumed-role/AWSReservedSSO_{ROLE}_0123456789abcdef/user")
        api.get_paginator.return_value.paginate.return_value = [
            dict(InstanceSummaryList=[]), dict(InstanceSummaryList=[dict(Id="test")])]
        arn = f"arn:aws:connect:{self.region}:{self.account}:instance/test"
        api.describe_instance.return_value = dict(Instance=dict(Arn=arn, InstanceStatus="ACTIVE"))
        self.assertEqual(list(discover(client, self.account, self.region)), [(arn, "ACTIVE")])
        api.describe_instance.return_value["Instance"]["Arn"] = "wrong"
        with self.assertRaises(ValueError):
            list(discover(client, self.account, self.region))
