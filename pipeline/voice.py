"""Stage 8 discovery and offline WebRTC contract. Never starts a contact."""
import json
import os
import re
from decimal import Decimal
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.session import Session
from botocore.validate import validate_parameters

from .config import UUID, require, validate


def audio_request(instance, flow, attempt):
    """All IDs must come from the server. Reuse attempt on a transport retry."""
    require(all(re.fullmatch(UUID, v) for v in (instance, flow, attempt)), "Expected UUIDs")
    request = dict(InstanceId=instance, ContactFlowId=flow, ClientToken=attempt,
                   ParticipantDetails={"DisplayName": "Junior demo adult"})
    model = Session().get_service_model("connect").operation_model("StartWebRTCContact")
    validate_parameters(request, model.input_shape)
    return request


def inspect(c, client):
    validate(c, stage="hosting")
    require(client("sts").get_caller_identity()["Account"] == c["account"], "Wrong account")
    instance = client("connect").describe_instance(InstanceId=c["instance"].split("/")[-1])["Instance"]
    require(instance["Arn"] == c["instance"] and instance["InstanceStatus"] == "ACTIVE",
            "Unexpected or inactive Connect instance")
    require(instance.get("InboundCallsEnabled") is True, "Inbound calls disabled")
    print("Target and inbound setting verified. WebRTC not exercised.")
    card = json.loads(Path("finops/junior.json").read_text(), parse_float=Decimal)
    rates = card["rates"]
    cost = 3 * (rates["voice_minute"] + rates["web_audio_minute"])
    print(f"Reference only ({card['region']}), three minutes USD {cost}, ten calls USD {10*cost}")
    require(c["workspace_id"], "Blocked: isolated ACXD workspace ID missing")
    print("Workspace ID configured. Separate workspace probe and call approval required.")


if __name__ == "__main__":
    target = json.loads(Path(".release/target.local.json").read_text())
    os.environ["AWS_CONFIG_FILE"] = str(Path.home() / ".aws/connect-acxd.config")
    session = boto3.Session(profile_name="connect-acxd", region_name=target["region"])
    config = Config(ignore_configured_endpoint_urls=True, retries={"total_max_attempts": 2})
    try:
        inspect(target, lambda service: session.client(service, config=config))
    except ValueError as error:
        raise SystemExit(str(error)) from None
