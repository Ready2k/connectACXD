"""Issue or revoke a single demo login. Never write codes to logs or receipts."""
import argparse
import base64
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import secrets
import sys
import time

import boto3
from botocore.config import Config

from .config import require, validate


def issue(db, table, end):
    code = base64.b32encode(secrets.token_bytes(10)).decode()
    now = int(time.time())
    require(now < end, "Expired sandbox")
    db.put_item(TableName=table, Item={
        "id": {"S": "phone"},
        "codeHash": {"S": hashlib.sha256(code.encode()).hexdigest()},
        "expiresAt": {"N": str(min(end, now + 300))}})
    return " ".join(code[i:i+4] for i in range(0, 16, 4))


def tester():
    c = json.loads(Path(".release/target.local.json").read_text())
    validate(c, stage="hosting")
    os.environ["AWS_CONFIG_FILE"] = str(Path.home() / ".aws/connect-acxd-hosting.config")
    session = boto3.Session(profile_name="connect-acxd-hosting-tester", region_name=c["region"])
    config = Config(ignore_configured_endpoint_urls=True, retries={"total_max_attempts": 1})
    arn = session.client("sts", config=config).get_caller_identity()["Arn"]
    require(arn.startswith(f"arn:aws:sts::{c['account']}:assumed-role/AWSReservedSSO_ConnectACXDJuniorHostingTester_"),
            "Unexpected tester role")
    db = session.client("dynamodb", config=config)
    table = "connect-demos-junior-phone-session"
    return c, db, table


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=("issue", "revoke"))
    args = parser.parse_args()
    c, db, table = tester()
    if args.operation == "issue":
        require(sys.stdout.isatty(), "Display codes in a private interactive terminal only")
        print(issue(db, table, int(datetime.fromisoformat(c["expires_utc"]).timestamp())))
    else:
        db.delete_item(TableName=table, Key={"id": {"S": "phone"}})
        print("Phone access revoked.")


if __name__ == "__main__":
    main()
