"""Read back the isolated Connect audio check without placing a call."""
import json
import os
import re
from pathlib import Path

import boto3
import yaml

from .config import spec, validate, require
from .junior_access import SETTINGS
from .release import check_stack, template_body


def verify(c, stack, connect, stage="voice"):
    require(stage in ("voice", "laptop"), "Unknown audio stage")
    validate(c, stage=stage)
    outputs = check_stack(stack, c, stage)
    arn = outputs["AudioFlow"]
    require(arn.startswith(c["instance"] + "/contact-flow/"), "Unexpected flow instance")
    actual = connect.describe_contact_flow(
        InstanceId=c["instance"].split("/")[-1], ContactFlowId=arn.split("/")[-1]
    )["ContactFlow"]
    tags, _ = spec(c, stage)
    template = yaml.load(template_body(stage), Loader=yaml.BaseLoader)
    expected = template["Resources"]["AudioCheck" if stage == "voice" else "LaptopCall"]["Properties"]
    content = expected["Content"]
    if stage == "laptop":
        alias = outputs["SpeechAlias"]
        require(re.fullmatch(f"arn:aws:lex:{c['region']}:{c['account']}:bot-alias/[A-Za-z0-9]{{10}}/[A-Za-z0-9]{{10}}", alias),
                "Unexpected speech alias")
        content = content[0].replace("${AliasArn}", alias)
    content = content.replace("${Owner}", c["owner"]).replace("${CostCenter}", c["cost_center"])
    require(actual["Arn"] == arn and actual["Name"] == expected["Name"]
            and actual["Type"] == expected["Type"], "Unexpected contact flow")
    require(actual["State"] == "ACTIVE" and actual["Status"] == "PUBLISHED", "Flow unavailable")
    require(tags.items() <= actual["Tags"].items(), "Flow tags differ")
    require(json.loads(actual["Content"]) == json.loads(content), "Flow content differs")
    return arn, json.loads(content)


if __name__ == "__main__":
    target = json.loads(Path(".release/target.local.json").read_text())
    validate(target, stage="voice")
    os.environ["AWS_CONFIG_FILE"] = str(Path.home() / ".aws/connect-acxd-voice.config")
    session = boto3.Session(profile_name="connect-acxd-voice-tester", region_name=target["region"])
    arn = session.client("sts", config=SETTINGS).get_caller_identity()["Arn"]
    require(arn.startswith(f"arn:aws:sts::{target['account']}:assumed-role/AWSReservedSSO_ConnectACXDJuniorVoiceTester_"),
            "Unexpected role")
    cf = session.client("cloudformation", config=SETTINGS)
    current = cf.describe_stacks(StackName="connect-demos-junior-voice")["Stacks"][0]
    verify(target, current, session.client("connect", config=SETTINGS))
    print("Verified active published audio flow, identity, tags and content. No contact started.")
