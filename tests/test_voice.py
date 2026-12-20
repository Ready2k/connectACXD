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
