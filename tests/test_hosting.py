from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import time
from unittest import TestCase
from unittest.mock import Mock, patch

import boto3
from moto import mock_aws
import yaml

from pipeline.phone import issue
from pipeline.release import template_body


class Hosting(TestCase):
    def setUp(self):
        self.env = patch.dict("os.environ", HOST="phone.example", TABLE="sessions",
                              AWS_DEFAULT_REGION="us-west-2", EXPIRES_AT="2099-01-01T00:00:00Z")
        self.env.start()
        self.addCleanup(self.env.stop)
        mock = mock_aws()
        mock.start()
        self.addCleanup(mock.stop)
        self.db = boto3.client("dynamodb")
        self.db.create_table(TableName="sessions", BillingMode="PAY_PER_REQUEST",
            KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}])
        self.resources = yaml.load(template_body("hosting"), Loader=yaml.BaseLoader)["Resources"]
        self.ns = {}
        exec(self.resources["Hosting"]["Properties"]["Code"]["ZipFile"], self.ns)
        self.ns["mobile"] = Mock(return_value={"html": Path("infra/junior/mobile/index.html").read_text()})
        self.log = StringIO()
        self.cookie = ""
        self.code = self.new_code()

    def new_code(self):
        return issue(self.db, "sessions", int(time.time())+3600).replace(" ", "")

    def request(self, data=None, origin="https://phone.example"):
        event = dict(httpMethod="GET" if data is None else "POST",
                     headers={"Host": "phone.example", "Cookie": self.cookie,
                              "Content-Type": "application/json", "Origin": origin},
                     body=json.dumps(data))
        with redirect_stdout(self.log):
            return self.ns["handler"](event, None)

    def login(self):
        response = self.request({"code": self.code})
        self.assertEqual(response["statusCode"], 200)
        cookie = response["headers"]["Set-Cookie"]
        for flag in ("__Host-", "HttpOnly", "Secure", "SameSite=Strict", "Max-Age=900"):
            self.assertIn(flag, cookie)
        self.cookie = cookie.split(";")[0]

    def test_login_replay_check_logout(self):
        login = self.request()
        self.assertIn("Access code", login["body"])
        self.assertIn("microphone=()", login["headers"]["Permissions-Policy"])
        self.assertEqual(self.request({"fixture": "old"})["statusCode"], 401)
        self.ns["mobile"].assert_not_called()
        self.login()
        self.assertEqual(self.request({"code": self.code})["statusCode"], 401)
        page = self.request()
        self.assertIn("Sign out", page["body"])
        self.assertEqual(page["headers"]["Permissions-Policy"],
                         "camera=(), microphone=(self), geolocation=()")
        self.assertNotIn("fetch('/check'", page["body"])
        self.assertIn("nonce-", page["headers"]["Content-Security-Policy"])
        self.ns["mobile"].return_value = dict(policy="v1", outcome="retake", message="Retry")
        self.assertEqual(json.loads(self.request({"fixture":"cropped"})["body"])["outcome"], "retake")
        self.assertEqual(self.request({"logout": True})["statusCode"], 200)
        self.assertEqual(self.request({"fixture":"old"})["statusCode"], 401)
        for secret in (self.cookie.split("=")[1], self.code):
            self.assertNotIn(secret, self.log.getvalue())

    def test_origin_expiry_and_revocation(self):
        self.assertEqual(self.request({"code":self.code}, "https://other.example")["statusCode"], 403)
        now = time.time()
        with patch("time.time", return_value=now+301):
            self.assertEqual(self.request({"code":self.code})["statusCode"], 401)
        self.code = self.new_code()
        self.login()
        with patch("time.time", return_value=now+905):
            self.assertEqual(self.request({"fixture":"old"})["statusCode"], 401)
        self.new_code()
        self.assertEqual(self.request({"fixture":"old"})["statusCode"], 401)
        with patch.dict("os.environ", EXPIRES_AT="2020-01-01T00:00:00Z"):
            self.assertEqual(self.request()["statusCode"], 410)
        self.ns["mobile"].assert_not_called()

    def test_quota_and_invalid_request(self):
        self.login()
        self.assertEqual(self.request({"fixture":"old","name":"private"})["statusCode"], 400)
        self.db.update_item(TableName="sessions", Key=self.ns["KEY"],
                            UpdateExpression="SET remainingCalls=:zero",
                            ExpressionAttributeValues={":zero":{"N":"0"}})
        self.assertEqual(self.request({"fixture":"matching"})["statusCode"], 401)
        self.ns["mobile"].assert_not_called()

    def test_failure_logs_type_only(self):
        self.login()
        self.ns["mobile"].side_effect = ValueError("private-detail")
        self.assertEqual(self.request({"fixture": "old"})["statusCode"], 503)
        self.assertIn('"type": "ValueError"', self.log.getvalue())
        self.assertNotIn("private-detail", self.log.getvalue())

    def test_access_scope(self):
        access = yaml.load(Path("infra/access/hosting-deploy.yaml").read_text(),
                           Loader=yaml.BaseLoader)["Resources"]
        self.assertEqual(len(access), 8)
        self.assertNotIn("ExecuteChangeSet", str(access["Planner"]))
        self.assertNotIn("CreateChangeSet", str(access["Approver"]))
        self.assertNotIn("lambda:InvokeFunction", str(access["Tester"]))
        for name in ("Runtime", "Tester"):
            self.assertIn("dynamodb:LeadingKeys", str(access[name]))
            self.assertNotIn("sandbox-applications", str(access[name]))
        self.assertIn("aws:ResourceTag/Component", str(access["Execution"]))
        statements = access["Execution"]["Properties"]["Policies"]
        tagging = [rule for policy in statements for rule in policy["PolicyDocument"]["Statement"]
                   if "/tags/arn%3Aaws%3Aapigateway%3A" in str(rule["Resource"])]
        self.assertEqual(len(tagging), 1)
        self.assertEqual(set(tagging[0]["Action"]), {"apigateway:GET", "apigateway:PUT"})
        self.assertTrue(tagging[0]["Resource"].endswith("%3A%3A%2Frestapis%2F*"))
        self.assertEqual(tagging[0]["Condition"]["StringEqualsIfExists"]["aws:ResourceTag/Component"],
                         "hosting")
        self.assertNotIn("DataTraceEnabled: true", template_body("hosting"))
