from unittest import TestCase
from uuid import uuid4

import boto3
from botocore.exceptions import ClientError
from moto import mock_aws

from pipeline.voice_meter import reserve


@mock_aws
class VoiceMeter(TestCase):
    def setUp(self):
        self.db = boto3.client("dynamodb", region_name="us-west-2")
        self.db.create_table(TableName="meter", BillingMode="PAY_PER_REQUEST",
            KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}])
        self.limits = dict(now=1735689600, expires=1735693200, hold_seconds=180,
                           cents=20, enabled=True)
        self.keys = ["portfolio#2025-01", "junior#2025-01", "voice-runs#2025-01-01"]
        for key, value in zip(self.keys, [60, 40, 3]):
            self.fund(key, value)

    def fund(self, key, value):
        self.db.put_item(TableName="meter", Item={"id":{"S":key}, "remaining":{"N":str(value)}})

    def balances(self):
        return [int(self.db.get_item(TableName="meter", Key={"id":{"S":key}})
                    ["Item"]["remaining"]["N"]) for key in self.keys]

    def test_lease_replay_and_monthly_budget(self):
        first = str(uuid4())
        reserve(self.db, "meter", first, **self.limits)
        with self.assertRaises(ClientError):
            reserve(self.db, "meter", str(uuid4()), **self.limits)
        self.limits["now"] += 180
        with self.assertRaises(ClientError):
            reserve(self.db, "meter", first, **self.limits)
        self.assertEqual(self.balances(), [40, 20, 2])
        reserve(self.db, "meter", str(uuid4()), **self.limits)
        self.limits["now"] += 180
        with self.assertRaises(ClientError):
            reserve(self.db, "meter", str(uuid4()), **self.limits)
        self.assertEqual(self.balances(), [20, 0, 1])

    def test_disabled_expiry_and_invalid_cost(self):
        for bad in [dict(enabled=False), dict(expires=self.limits["now"]+1), dict(cents=-1)]:
            with self.assertRaises(ValueError):
                reserve(self.db, "meter", str(uuid4()), **(self.limits | bad))
        self.assertEqual(self.balances(), [60, 40, 3])

    def test_portfolio_and_daily_exhaustion(self):
        for key in (self.keys[0], self.keys[2]):
            self.fund(key, 0)
            before = self.balances()
            with self.assertRaises(ClientError):
                reserve(self.db, "meter", str(uuid4()), **self.limits)
            self.assertEqual(self.balances(), before)
            self.fund(key, 60)
