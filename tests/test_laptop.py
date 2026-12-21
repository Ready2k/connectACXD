from pathlib import Path
from unittest import TestCase

import yaml


class LaptopAccess(TestCase):
    def test_recovery_is_one_literal_contact(self):
        template = yaml.load(Path("infra/access/laptop-deploy.yaml").read_text(), Loader=yaml.BaseLoader)
        grants = template["Resources"]["Tester"]["Properties"]["InlinePolicy"]["Statement"]
        contact = template["Parameters"]["RecoveryContact"]
        self.assertNotRegex("*", contact["AllowedPattern"])
        self.assertEqual(contact["Default"], "00000000-0000-0000-0000-000000000000")
        scoped, = [s for s in grants if "RecoveryContact" in s["Resource"]]
        self.assertEqual(scoped["Resource"], "${InstanceArn}/contact/${RecoveryContact}")
        self.assertEqual(scoped["Condition"]["DateLessThan"]["aws:CurrentTime"], "ExpiresAt")
        self.assertEqual(set(scoped["Action"]), {"connect:DescribeContact", "connect:StopContact"})

    def test_tagging_cannot_claim_other_components(self):
        access = yaml.load(Path("infra/access/laptop-deploy.yaml").read_text(),
                           Loader=yaml.BaseLoader)["Resources"]
        grant = access["Execution"]["Properties"]["Policies"][0]["PolicyDocument"]["Statement"][0]
        self.assertIn("connect:TagResource", grant["Action"])
        self.assertEqual(grant["Condition"]["StringEqualsIfExists"]["aws:ResourceTag/Component"], "laptop")

    def test_separate_roles(self):
        access = yaml.load(Path("infra/access/laptop-deploy.yaml").read_text(),
                           Loader=yaml.BaseLoader)["Resources"]
        self.assertEqual(len(access), 7)
        for label in ("Planner", "Approver", "Tester"):
            role = access[label]["Properties"]
            self.assertEqual(role["Name"], "ConnectACXDJuniorLaptop" + label)
            self.assertEqual(role["SessionDuration"], "PT1H")
            assignment = access[label + "Assignment"]["Properties"]
            self.assertEqual(assignment["PrincipalId"], "UserId")
            self.assertEqual(assignment["PrincipalType"], "USER")
        self.assertNotIn("ExecuteChangeSet", str(access["Planner"]))
        self.assertNotIn("CreateChangeSet", str(access["Approver"]))
        for name in ("Planner", "Approver", "Execution"):
            self.assertNotIn("StartWebRTCContact", str(access[name]))
        for action in ("UpdateInstance", "AssociatePhoneNumber", "GetSecretValue", "StartOutboundVoiceContact"):
            self.assertNotIn(action, str(access))
        tester = access["Tester"]["Properties"]["InlinePolicy"]["Statement"]
        for operation, resource in (("StartWebRTCContact", "contact-flow"), ("StopContact", "contact")):
            grant, = [s for s in tester if "connect:" + operation in s["Action"] and s["Resource"].endswith("/*")]
            self.assertEqual(grant["Resource"], "${InstanceArn}/" + resource + "/*")
            condition = grant["Condition"]
            self.assertEqual(condition["StringEquals"]["aws:ResourceTag/Component"], "laptop")
            self.assertEqual(condition["DateLessThan"]["aws:CurrentTime"], "ExpiresAt")


class LaptopCall(TestCase):
    def setUp(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import Mock
        from uuid import uuid4
        import time
        from pipeline.laptop import Call

        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.api = Mock()
        self.api.start_web_rtc_contact.return_value = dict(
            ContactId="test-contact", ParticipantToken="private",
            ConnectionData=dict(Meeting={"MeetingId": "test"}, Attendee={"AttendeeId": "test"}))
        self.call = Call(self.api, str(uuid4()), str(uuid4()), time.time()+600,
                         Path(folder.name) / "receipt")

    def test_single_call_and_timeout(self):
        from unittest.mock import patch
        with patch("pipeline.laptop.threading.Timer") as timer:
            self.assertEqual(set(self.call.start()), {"Meeting", "Attendee"})
            timer.assert_called_once_with(90, self.call.stop)
            timer.return_value.start.assert_called_once()
            with self.assertRaises(ValueError):
                self.call.start()
            self.call.stop()
            self.call.stop()
            self.api.stop_contact.assert_called_once_with(
                InstanceId=self.call.instance, ContactId="test-contact")
            self.assertNotIn("private", self.call.receipt.read_text())

    def test_sdk_disconnect_needs_no_stop(self):
        from unittest.mock import patch
        self.call.contact = "test-contact"
        self.api.describe_contact.return_value = {"Contact": {"DisconnectTimestamp": "ended"}}
        with patch("pipeline.laptop.time.sleep"):
            self.assertTrue(self.call.finish())
        self.api.stop_contact.assert_not_called()
        self.assertFalse(self.call.ready())

    def test_failed_stop_is_not_reported_as_success(self):
        from unittest.mock import patch
        from botocore.exceptions import ClientError
        self.call.contact = "test-contact"
        self.api.describe_contact.return_value = {"Contact": {}}
        self.api.stop_contact.side_effect = ClientError({"Error": {"Code": "AccessDenied"}}, "StopContact")
        with patch("pipeline.laptop.time.sleep"):
            self.assertFalse(self.call.finish())
        self.assertEqual(self.call.contact, "test-contact")
        self.api.stop_contact.assert_called_once()

    def test_network_failure_falls_back_to_stop(self):
        from unittest.mock import patch
        from botocore.exceptions import ReadTimeoutError
        self.call.contact = "test-contact"
        self.api.describe_contact.side_effect = ReadTimeoutError(endpoint_url="https://example.invalid")
        with patch("pipeline.laptop.time.sleep"):
            self.assertTrue(self.call.finish())
        self.api.stop_contact.assert_called_once()

    def test_network_failure_on_stop_keeps_contact(self):
        from botocore.exceptions import EndpointConnectionError
        self.call.contact = "test-contact"
        self.api.stop_contact.side_effect = EndpointConnectionError(endpoint_url="https://example.invalid")
        self.assertFalse(self.call.stop())
        self.assertEqual(self.call.contact, "test-contact")

    def test_uncertain_start_blocks_replay(self):
        self.api.start_web_rtc_contact.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            self.call.start()
        self.call.used = False
        with self.assertRaises(ValueError):
            self.call.start()
        self.api.start_web_rtc_contact.assert_called_once()

    def test_expired_and_cancelled(self):
        self.call.deadline = 0
        with self.assertRaises(ValueError):
            self.call.start()
        self.call.stop()
        self.assertFalse(self.call.ready())
        self.api.start_web_rtc_contact.assert_not_called()

    def test_denied_requests(self):
        from pipeline.laptop import Handler, HOST, ORIGIN
        from unittest.mock import Mock
        headers = {"Host": HOST, "Origin": ORIGIN, "X-Junior": "call", "Content-Length": "0"}
        for key in headers:
            handler = Mock(path="/start", headers={**headers, key: "wrong"})
            handler.server.call = self.call
            Handler.do_POST(handler)
            handler.reply.assert_called_once_with(403)
        self.api.start_web_rtc_contact.assert_not_called()


class SpeechFlow(TestCase):
    def test_bot_and_flow_match(self):
        import json
        from pipeline.laptop_bot import render
        from test_pipeline import target
        bot = yaml.load(render(target()), Loader=yaml.BaseLoader)["Resources"]
        self.assertEqual(set(bot), {"SpeechRole", "Bot", "Version", "Alias", "Association"})
        self.assertEqual(bot["Association"]["Properties"]["IntegrationType"], "LEX_BOT")
        self.assertNotIn("ConversationLogSettings", str(bot))
        locale, = bot["Bot"]["Properties"]["BotLocales"]
        names = {i["Name"] for i in locale["Intents"] if "SampleUtterances" in i}
        template = yaml.load(Path("infra/junior/laptop.yaml").read_text(), Loader=yaml.BaseLoader)
        body, variables = template["Resources"]["LaptopCall"]["Properties"]["Content"]
        self.assertEqual(variables["AliasArn"], "connect-demos-junior-laptop-alias")
        flow = json.loads(body)
        actions = {a["Identifier"]: a for a in flow["Actions"]}
        self.assertEqual(flow["StartAction"], "tag")
        self.assertEqual(actions["tag"]["Parameters"]["Tags"]["Component"], "laptop")
        ask = actions["ask"]
        self.assertEqual(ask["Type"], "ConnectParticipantWithLexBot")
        self.assertEqual(ask["Parameters"]["LexV2Bot"]["AliasArn"], "${AliasArn}")
        self.assertEqual({c["Condition"]["Operands"][0] for c in ask["Transitions"]["Conditions"]}, names)
        self.assertEqual(actions["end"]["Type"], "DisconnectParticipant")
        for name in ("card", "bill", "retry"):
            self.assertEqual(actions[name]["Type"], "MessageParticipant")
            self.assertEqual(actions[name]["Transitions"]["NextAction"], "end")
