"""Verify both live Junior sessions and the two forbidden cross-role paths."""
from datetime import datetime, timezone
import json
import os

import boto3
from botocore.exceptions import ClientError

from .config import require, validate
from .junior_access import ROOT, ROLES, SETTINGS, role_name
from .release import preflight, save, stack


def expect_denied(sts, arn):
    try:
        sts.assume_role(RoleArn=arn, RoleSessionName="JuniorSeparationCheck", DurationSeconds=900)
    except ClientError as error:
        if error.response["Error"]["Code"] == "AccessDenied":
            return
        raise
    raise ValueError("Cross-role assumption succeeded unexpectedly")


def main():
    os.umask(0o077)
    c = json.loads((ROOT / "junior-trust.local.json").read_text())
    validate(c, stage="omni")
    evidence = {}
    for label, role in ROLES.items():
        name = "connect-acxd-junior-" + label.lower()
        session = boto3.Session(profile_name=name, region_name=c["region"])

        def client(service):
            return session.client(service, config=SETTINGS)

        cf, deps = preflight(client, c, "junior")
        outputs = deps["bootstrap"]["outputs"]
        expected = role_name(c["account"], role, outputs[role + "Role"])
        caller = client("sts").get_caller_identity()["Arn"]
        prefix = f"arn:aws:sts::{c['account']}:assumed-role/"
        require(caller.startswith(prefix + expected + "/"), "Unexpected chained role")
        other = "Deployer" if role == "Planner" else "Planner"
        arn = outputs[other + "Role"]
        role_name(c["account"], other, arn)
        entry = boto3.Session(profile_name=name + "-entry", region_name=c["region"])
        sts = entry.client("sts", config=SETTINGS)
        identity = sts.get_caller_identity()["Arn"]
        require(identity.startswith(prefix + c[label.lower() + "_arn"].split("/")[-1] + "/"),
                "Unexpected entry identity")
        expect_denied(sts, arn)
        current = stack(cf, "junior")
        evidence[label] = dict(role=expected, denied=other, sandbox=current and current["StackStatus"],
                               dependencies={k: v["id"] for k, v in deps.items()})
        print(label, "assumed", role, "denied", other, "sandbox", evidence[label]["sandbox"])
    save(ROOT / "junior-separation.local.json",
         dict(utc=datetime.now(timezone.utc).isoformat(), checks=evidence))


if __name__ == "__main__":
    main()
