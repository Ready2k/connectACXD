import unittest
from unittest.mock import Mock
from uuid import uuid4

from pipeline.voice import audio_request, inspect
from test_pipeline import target


class VoiceTests(unittest.TestCase):
    def setUp(self):
        self.c = dict(target(), workspace_id=None)
        self.api = Mock()
        self.api.get_caller_identity.return_value = {"Account": self.c["account"]}
        self.instance = dict(Arn=self.c["instance"], InstanceStatus="ACTIVE", InboundCallsEnabled=True)
        self.api.describe_instance.return_value = {"Instance": self.instance}

    def test_discovery_stops_before_contact(self):
        with self.assertRaisesRegex(ValueError, "workspace ID missing"):
            inspect(self.c, lambda _: self.api)
        self.assertEqual([call[0] for call in self.api.method_calls],
                         ["get_caller_identity", "describe_instance"])

    def test_wrong_account(self):
        self.api.get_caller_identity.return_value = {"Account": "999999999999"}
        with self.assertRaisesRegex(ValueError, "Wrong account"):
            inspect(self.c, lambda _: self.api)
        self.api.describe_instance.assert_not_called()

    def test_inbound_disabled(self):
        self.instance["InboundCallsEnabled"] = False
        with self.assertRaisesRegex(ValueError, "disabled"):
            inspect(self.c, lambda _: self.api)

    def test_audio_contract(self):
        ids = [str(uuid4()) for _ in range(3)]
        request = audio_request(*ids)
        self.assertEqual(request, audio_request(*ids))
        self.assertEqual(set(request), {"InstanceId", "ContactFlowId", "ClientToken", "ParticipantDetails"})
        self.assertEqual(request["ClientToken"], ids[2])
        with self.assertRaises(ValueError):
            audio_request(ids[0], "untrusted", ids[2])

    def test_flow_access(self):
        import yaml
        from pathlib import Path
        access = yaml.load(Path("infra/access/voice-deploy.yaml").read_text(),
                           Loader=yaml.BaseLoader)["Resources"]
        self.assertEqual(len(access), 7)
        self.assertNotIn("ExecuteChangeSet", str(access["Planner"]))
        self.assertNotIn("CreateChangeSet", str(access["Approver"]))
        self.assertNotIn("iam:PassRole", str(access["Tester"]))
        for forbidden in ("StartWebRTCContact", "GetSecretValue", "UpdateContactFlow",
                          "AssociatePhoneNumberContactFlow", "UpdateInstance"):
            self.assertNotIn(forbidden, str(access))
        grant = access["Execution"]["Properties"]["Policies"][0]["PolicyDocument"]["Statement"][0]
        self.assertIn("connect:TagResource", grant["Action"])
        self.assertEqual(grant["Condition"]["StringEqualsIfExists"]["aws:ResourceTag/Component"], "voice")

    def test_isolated_audio(self):
        import yaml
        import json
        from pipeline.release import template_body
        resources = yaml.load(template_body("voice"), Loader=yaml.BaseLoader)["Resources"]
        self.assertEqual(list(resources), ["AudioCheck"])
        flow = json.loads(resources["AudioCheck"]["Properties"]["Content"])
        actions = flow["Actions"]
        self.assertEqual([a["Type"] for a in actions],
                         ["TagContact", "MessageParticipant", "DisconnectParticipant"])
        self.assertEqual(len(actions[0]["Parameters"]["Tags"]), 6)
        self.assertEqual(flow["StartAction"], "tag")
        for action, dest in zip(actions, ["welcome", "end"]):
            self.assertEqual(action["Transitions"]["NextAction"], dest)
            self.assertEqual(action["Transitions"]["Errors"][0]["NextAction"], "end")
        self.assertEqual(actions[-1]["Transitions"], {})
