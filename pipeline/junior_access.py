"""Prepare a private access stack and verify Identity Center entry roles."""
import argparse
from configparser import ConfigParser
import json
import os
from pathlib import Path
import re

import boto3
from botocore.config import Config

from .config import STACKS, require, validate
from .discovery import PROFILE
from .release import check_stack, stack

ROOT = Path(".release")
CONFIG = Path.home() / ".aws" / "connect-acxd-junior.config"
ROLES = {"Planner": "Planner", "Approver": "Deployer"}
SETTINGS = Config(ignore_configured_endpoint_urls=True, retries={"total_max_attempts": 3})


def role_name(account, role, arn):
    prefix = f"arn:aws:iam::{account}:role/connect-acxd/junior/"
    name = arn.removeprefix(prefix)
    expected = f"{STACKS['bootstrap'][0]}-{role}-"
    require(arn.startswith(prefix) and re.fullmatch(re.escape(expected) + "[A-Za-z0-9]+", name),
            "Unexpected foundation role")
    return name


def principal(account, primary, label, caller):
    prefix = f"arn:aws:sts::{account}:assumed-role/"
    name = caller["Arn"].removeprefix(prefix).split("/")[0]
    require(caller["Account"] == account and caller["Arn"].startswith(prefix)
            and re.fullmatch(f"AWSReservedSSO_ConnectACXDJunior{label}_[0-9a-f]{{16}}", name),
            "Unexpected Identity Center role or account")
    region_path = "" if primary == "us-east-1" else primary + "/"
    return f"arn:aws:iam::{account}:role/aws-reserved/sso.amazonaws.com/{region_path}{name}"


def prepare(c, primary):
    account, region = c["account"], c["region"]
    params = {p["ParameterKey"]: p["ParameterValue"]
              for p in json.loads((ROOT / "discovery.local.json").read_text())}
    require(params.pop("ConnectRegion") == region and params["TargetAccount"] == account,
            "Discovery target mismatch")
    params.update(PrimaryRegion=primary, Owner=c["owner"], CostCenter=c["cost_center"])
    session = boto3.Session(profile_name="connect-acxd-foundation", region_name=region)
    require(session.client("sts", config=SETTINGS).get_caller_identity()["Account"] == account,
            "Wrong foundation account")
    current = stack(session.client("cloudformation", config=SETTINGS), "bootstrap")
    outputs = check_stack(current, c, "bootstrap")
    evidence = json.loads((ROOT / "bootstrap-verified.local.json").read_text())
    require(current["StackId"] == evidence["stack"], "Foundation stack changed")
    source = ConfigParser(interpolation=None)
    source.read(CONFIG.with_name("connect-acxd.config"))
    profile = source[f"profile {PROFILE}"]
    require(profile["sso_account_id"] == account, "Profile account mismatch")
    config = ConfigParser(interpolation=None)
    section = "sso-session " + profile["sso_session"]
    config[section] = dict(source[section])
    for label, role in ROLES.items():
        arn = outputs[role + "Role"]
        params[role + "RoleName"] = role_name(account, role, arn)
        name = "connect-acxd-junior-" + label.lower()
        config[f"profile {name}-entry"] = dict(
            sso_session=profile["sso_session"], sso_account_id=account,
            sso_role_name="ConnectACXDJunior" + label, region=region)
        config[f"profile {name}"] = dict(
            source_profile=name + "-entry", role_arn=arn, region=region, duration_seconds="3600")
    template = Path("infra/access/junior-deploy.yaml").read_text()
    for key, value in params.items():
        marker = f"  {key}:\n    Type: String\n"
        require(template.count(marker) == 1, "Unknown template parameter")
        template = template.replace(marker, marker + f"    Default: {json.dumps(value)}\n")
    if CONFIG.exists():
        previous = ConfigParser(interpolation=None)
        previous.read(CONFIG)
        require(previous == config, "Existing Junior profile differs")
    else:
        with CONFIG.open("x") as stream:
            config.write(stream)
    (ROOT / "junior-deploy.local.yaml").write_text(template)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=["prepare", "check"])
    parser.add_argument("--primary-region", required=True)
    args = parser.parse_args()
    require(re.fullmatch(r"[a-z]{2}(-[a-z]+)+-[0-9]+", args.primary_region), "Invalid region")
    os.umask(0o077)
    c = json.loads((ROOT / "target.local.json").read_text())
    validate(c, stage="bootstrap")
    if args.operation == "prepare":
        prepare(c, args.primary_region)
        return
    for label in ROLES:
        session = boto3.Session(profile_name=f"connect-acxd-junior-{label.lower()}-entry")
        caller = session.client("sts", config=SETTINGS).get_caller_identity()
        c[label.lower() + "_arn"] = principal(c["account"], args.primary_region, label, caller)
    validate(c, stage="bootstrap")
    (ROOT / "junior-trust.local.json").write_text(json.dumps(c, indent=2) + "\n")
    print("Both entry identities verified. Review the proposed bootstrap target before planning.")


if __name__ == "__main__":
    main()
