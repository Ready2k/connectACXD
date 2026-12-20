"""Read back the isolated Connect audio check without placing a call."""
import json
import os
from pathlib import Path

import boto3
import yaml

from .config import spec, validate, require
from .junior_access import SETTINGS
from .release import check_stack, template_body


def verify(c, stack, connect):
    validate(c, stage="voice")
    arn = check_stack(stack, c, "voice")["AudioFlow"]
    require(arn.startswith(c["instance"] + "/contact-flow/"), "Unexpected flow instance")
    actual = connect.describe_contact_flow(
        InstanceId=c["instance"].split("/")[-1], ContactFlowId=arn.split("/")[-1]
    )["ContactFlow"]
    tags, _ = spec(c, "voice")
    template = yaml.load(template_body("voice"), Loader=yaml.BaseLoader)
    expected = template["Resources"]["AudioCheck"]["Properties"]
    content = expected["Content"].replace("${Owner}", c["owner"]).replace("${CostCenter}", c["cost_center"])
    require(actual["Arn"] == arn and actual["Name"] == expected["Name"]
            and actual["Type"] == expected["Type"], "Unexpected contact flow")
    require(actual["State"] == "ACTIVE" and actual["Status"] == "PUBLISHED", "Flow unavailable")
    require(tags.items() <= actual["Tags"].items(), "Flow tags differ")
    require(json.loads(actual["Content"]) == json.loads(content), "Flow content differs")


if __name__ == "__main__":
    target = json.loads(Path(".release/target.local.json").read_text())
    validate(target, stage="voice")
    os.environ["AWS_CONFIG_FILE"] = str(Path.home() / ".aws/connect-acxd-voice.config")
    session = boto3.Session(profile_name="connect-acxd-voice-tester", region_name=target["region"])
    cf = session.client("cloudformation", config=SETTINGS)
    current = cf.describe_stacks(StackName="connect-demos-junior-voice")["Stacks"][0]
    verify(target, current, session.client("connect", config=SETTINGS))
    print("Verified active published audio flow, identity, tags and content. No contact started.")
