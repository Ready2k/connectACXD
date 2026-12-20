"""Invoke only the four built-in synthetic documents with the tester session."""
import json

import boto3
from botocore.config import Config

from .config import require, validate
from .junior_access import ROOT


def main():
    c = json.loads((ROOT / "target.local.json").read_text())
    validate(c, stage="app")
    session = boto3.Session(profile_name="connect-acxd-app-tester", region_name=c["region"])
    settings = Config(ignore_configured_endpoint_urls=True, retries={"total_max_attempts": 1})
    identity = session.client("sts", config=settings).get_caller_identity()
    require(identity["Arn"].startswith(
        f"arn:aws:sts::{c['account']}:assumed-role/AWSReservedSSO_ConnectACXDJuniorAppTester_"),
        "Unexpected tester identity")
    api = session.client("lambda", config=settings)
    function = f"arn:aws:lambda:{c['region']}:{c['account']}:function:connect-demos-junior-document-rules"
    for fixture, outcome in dict(cropped="retake", old="replace", other="review",
                                 matching="address_complete").items():
        result = api.invoke(FunctionName=function, InvocationType="RequestResponse",
                            Payload=json.dumps({"fixture": fixture}).encode())
        require(result["StatusCode"] == 200 and "FunctionError" not in result, "Invocation failed")
        reply = json.load(result["Payload"])
        require(reply.get("policy") == "v1" and reply.get("outcome") == outcome,
                "Unexpected document outcome")
        print(fixture, outcome)


if __name__ == "__main__":
    main()
