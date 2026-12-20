"""Offline-tested admission component. No contact sender or provisioned table."""
from datetime import datetime, timezone
import re

from .config import UUID, require


def reserve(db, table, attempt, *, now, expires, hold_seconds, cents, enabled=False):
    """Trusted backend inputs only. Propagate every failure to prevent admission.

    Pre-funded UTC budget rows hold integer cents. A missing row disables calls.
    Charge before sending. Leave uncertain attempts reserved for reconciliation.
    """
    require(enabled is True, "Voice disabled")
    require(all(type(n) is int and n > 0 for n in (now, expires, hold_seconds, cents)),
            "Invalid voice limits")
    require(now + hold_seconds <= expires, "Insufficient sandbox lifetime")
    require(re.fullmatch(UUID, attempt), "Invalid attempt")
    utc = datetime.fromtimestamp(now, timezone.utc)
    month = utc.strftime("%Y-%m")
    day = utc.strftime("%Y-%m-%d")

    def debit(key, amount):
        return {"Update": dict(TableName=table, Key={"id": {"S": key}},
            UpdateExpression="SET remaining = remaining - :cost",
            ConditionExpression="remaining >= :cost",
            ExpressionAttributeValues={":cost": {"N": str(amount)}})}

    db.transact_write_items(TransactItems=[
        debit("portfolio#" + month, cents),
        debit("junior#" + month, cents),
        debit("voice-runs#" + day, 1),
        {"Put": dict(TableName=table, Item={
            "id": {"S": "voice#lease"}, "untilTime": {"N": str(now + hold_seconds)}},
            ConditionExpression="attribute_not_exists(id) OR untilTime <= :now",
            ExpressionAttributeValues={":now": {"N": str(now)}})},
        {"Put": dict(TableName=table, Item={
            "id": {"S": "attempt#" + attempt}, "cents": {"N": str(cents)},
            "reservedAt": {"N": str(now)}}, ConditionExpression="attribute_not_exists(id)")},
    ])
