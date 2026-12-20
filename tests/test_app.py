import contextlib
from datetime import datetime, timezone
import io
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import yaml


class JuniorApp(TestCase):
    def setUp(self):
        self.access = yaml.load(Path("infra/access/app-deploy.yaml").read_text(),
                                Loader=yaml.BaseLoader)["Resources"]
        template = yaml.load(Path("infra/junior/app.yaml").read_text(), Loader=yaml.BaseLoader)
        self.assertEqual(set(template["Resources"]), {"DocumentRules"})
        self.props = template["Resources"]["DocumentRules"]["Properties"]
        self.ns = {}
        exec(self.props["Code"]["ZipFile"], self.ns)
        self.now = datetime(2026, 12, 20, tzinfo=timezone.utc)

    @patch.dict("os.environ", EXPIRES_AT="2027-01-19T10:44:00Z")
    def test_policy_and_expiry(self):
        evaluate = self.ns["evaluate"]
        for fixture, outcome in dict(cropped="retake", old="replace", other="review",
                                     matching="address_complete").items():
            self.assertEqual(evaluate({"fixture": fixture}, self.now)[0], outcome)
        end = datetime.fromisoformat("2027-01-19T10:44:00Z")
        self.assertEqual(evaluate({"fixture": "matching"}, end)[0], "expired")

    @patch.dict("os.environ", EXPIRES_AT="2099-01-01T00:00:00Z")
    def test_only_fixture_ids(self):
        for event in [None, [], {"fixture": []}, {"fixture": "private-data"},
                      {"fixture": "matching", "name": "private-data"}]:
            with contextlib.redirect_stdout(io.StringIO()) as log:
                result = self.ns["handler"](event, None)
            self.assertEqual(result["outcome"], "invalid")
            self.assertNotIn("private-data", str(result) + log.getvalue())

    def test_separation(self):
        self.assertEqual(len(self.access), 8)
        for role, action in [("Planner", "cloudformation:CreateChangeSet"),
                             ("Approver", "cloudformation:ExecuteChangeSet"),
                             ("Tester", "lambda:InvokeFunction")]:
            props = self.access[role]["Properties"]
            self.assertEqual(props["SessionDuration"], "PT1H")
            policy = props["InlinePolicy"]["Statement"]
            writes = [s for s in policy if isinstance(s["Action"], str)
                      and not s["Action"].startswith(("connect:Describe", "cloudformation:Describe"))]
            expected = {action}
            if role == "Planner":
                expected.update({"s3:PutObject", "iam:PassRole"})
            self.assertEqual({s["Action"] for s in writes}, expected)
            for statement in writes:
                self.assertNotEqual(statement["Resource"], "*")
                self.assertEqual(statement["Condition"]["DateLessThan"]["aws:CurrentTime"], "ExpiresAt")
        runtime = self.access["Runtime"]["Properties"]
        self.assertIn(runtime["RoleName"], self.props["Role"])
        log = runtime["Policies"][0]["PolicyDocument"]["Statement"]
        self.assertEqual(len(log), 1)
        self.assertEqual(set(log[0]["Action"]), {"logs:CreateLogStream", "logs:PutLogEvents"})
        self.assertIn(self.props["LoggingConfig"]["LogGroup"], log[0]["Resource"])
        self.assertNotIn("dynamodb:", str(self.access))
        self.assertNotIn("secretsmanager:", str(self.access))
