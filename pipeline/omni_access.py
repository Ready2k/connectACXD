"""Read-only Stage 3 checks before packaging or creating any change set."""
import json
from pathlib import Path
import re

import boto3
from botocore.config import Config

from .config import require, validate
from .release import guard_omni, preflight, stack


def check(client, target):
    validate(target, stage="omni")
    arn = client("sts").get_caller_identity()["Arn"]
    prefix = f"arn:aws:sts::{target['account']}:assumed-role/AWSReservedSSO_ConnectACXDOmniDeploy_"
    require(re.fullmatch(re.escape(prefix) + r"[0-9a-f]{16}/[^/]+", arn), "Unexpected Omni role")
    cf, _ = preflight(client, target, "omni")
    if stack(cf, "omni"):
        print("Omni stack exists. Review its ownership and status before updating.")
        return
    guard_omni(cf, client)
    print("Omni identity and dependencies verified. No visible domains or spaces.")


if __name__ == "__main__":
    target = json.loads(Path(".release/target.local.json").read_text())
    session = boto3.Session(profile_name="connect-acxd-omni", region_name=target["region"])
    settings = Config(ignore_configured_endpoint_urls=True, retries={"total_max_attempts": 3})
    check(lambda name: session.client(name, config=settings), target)
