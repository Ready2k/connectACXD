from io import BytesIO
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import yaml

from pipeline.release import template_body


class Mobile(TestCase):
    def setUp(self):
        template = yaml.load(template_body("mobile"), Loader=yaml.BaseLoader)
        self.assertEqual(set(template["Resources"]), {"Mobile"})
        self.props = template["Resources"]["Mobile"]["Properties"]
        self.ns = {}
        exec(self.props["Code"]["ZipFile"], self.ns)

    @patch.dict("os.environ", EXPIRES_AT="2099-01-01T00:00:00Z")
    @patch("boto3.client")
    def test_private_page_and_invalid_input(self, client):
        handler = self.ns["handler"]
        self.assertEqual(handler({"page": "home"}, None)["html"],
                         Path("infra/junior/mobile/index.html").read_text())
        for event in [None, {"fixture": ["old"]}, {"fixture": "real"},
                      {"fixture": "matching", "name": "unexpected"}]:
            self.assertEqual(handler(event, None), {"error": "invalid"})
        client.assert_not_called()

    @patch.dict("os.environ", EXPIRES_AT="2099-01-01T00:00:00Z")
    @patch("boto3.client")
    def test_rules_contract(self, client):
        invoke = client.return_value.invoke
        invoke.return_value = {"Payload": BytesIO(
            b'{"policy":"v1","outcome":"retake","message":"retry","extra":"private"}')}
        check = lambda: self.ns["handler"]({"fixture": "cropped"}, None)
        self.assertEqual(check(), dict(policy="v1", outcome="retake", message="retry"))
        self.assertEqual(invoke.call_args.kwargs["FunctionName"], "connect-demos-junior-document-rules")
        invoke.return_value = {"FunctionError": "Unhandled"}
        self.assertEqual(check(), {"error": "unavailable"})

    @patch.dict("os.environ", EXPIRES_AT="2020-01-01T00:00:00Z")
    @patch("boto3.client")
    def test_expired(self, client):
        for event in [{"page": "home"}, {"fixture": "matching"}]:
            self.assertEqual(self.ns["handler"](event, None), {"error": "expired"})
        client.assert_not_called()

    def test_scopes(self):
        resources = yaml.load(Path("infra/access/mobile-deploy.yaml").read_text(),
                              Loader=yaml.BaseLoader)["Resources"]
        self.assertEqual(len(resources), 8)
        self.assertIn(resources["Runtime"]["Properties"]["RoleName"], self.props["Role"])
        self.assertNotIn("secretsmanager:", str(resources))
        self.assertNotIn("dynamodb:", str(resources))
        self.assertNotIn("ExecuteChangeSet", str(resources["Planner"]))
        self.assertNotIn("CreateChangeSet", str(resources["Approver"]))
        for label in ("Tester", "Runtime"):
            self.assertIn("lambda:InvokeFunction", str(resources[label]))
            self.assertIn("ExpiresAt", str(resources[label]))
        self.assertNotIn("document-rules", str(resources["Tester"]))
        self.assertIn("junior-document-rules", str(resources["Runtime"]))
