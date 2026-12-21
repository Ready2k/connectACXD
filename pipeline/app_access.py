"""Generate Stage 5–8 access from the deployed Junior sandbox and verify SSO profiles."""
import argparse
from configparser import ConfigParser
import json
import os
from pathlib import Path
import re

import boto3

from .config import require, validate
from .discovery import PROFILE
from .junior_access import ROOT, SETTINGS
from .release import preflight

CONFIG = Path.home() / ".aws" / "connect-acxd-app.config"
LABELS = ("Planner", "Approver", "Tester")


def prepare(c, primary, stage="app"):
    path = CONFIG.with_name(f"connect-acxd-{stage}.config")
    previous_stage = {"app": "junior", "mobile": "app", "hosting": "mobile", "voice": "hosting", "laptop": "voice"}[stage]
    require(re.fullmatch(r"[a-z]{2}(-[a-z]+)+-[0-9]+", primary), "Invalid primary region")
    session = boto3.Session(profile_name=f"connect-acxd-{previous_stage}-planner", region_name=c["region"])
    _, deps = preflight(lambda service: session.client(service, config=SETTINGS), c, stage)
    record = json.loads((ROOT / f"{previous_stage}-verified.local.json").read_text())
    require(record["stack"] == deps[previous_stage]["id"] and record["expires"] == c["expires_utc"],
            "Sandbox inventory mismatch")
    params = {p["ParameterKey"]: p["ParameterValue"]
              for p in json.loads((ROOT / "discovery.local.json").read_text())}
    require(params["ConnectRegion"] == c["region"] and params["TargetAccount"] == c["account"],
            "Discovery target mismatch")
    params.update(PrimaryRegion=primary, Owner=c["owner"], CostCenter=c["cost_center"],
                  InstanceArn=c["instance"], ExpiresAt=c["expires_utc"],
                  ArtifactBucket=deps["bootstrap"]["outputs"]["ArtifactBucket"])
    template = Path(f"infra/access/{stage}-deploy.yaml").read_text()
    for key, value in params.items():
        marker = f"  {key}:\n    Type: String\n"
        require(template.count(marker) == 1, "Unknown template parameter")
        template = template.replace(marker, marker + f"    Default: {json.dumps(value)}\n")
    source = ConfigParser(interpolation=None)
    source.read(CONFIG.with_name("connect-acxd.config"))
    profile = source[f"profile {PROFILE}"]
    require(profile["sso_account_id"] == c["account"], "Profile account mismatch")
    config = ConfigParser(interpolation=None)
    section = "sso-session " + profile["sso_session"]
    config[section] = dict(source[section])
    for label in LABELS:
        config[f"profile connect-acxd-{stage}-" + label.lower()] = dict(
            sso_session=profile["sso_session"], sso_account_id=c["account"],
            sso_role_name="ConnectACXDJunior" + stage.title() + label, region=c["region"])
    if path.exists():
        previous = ConfigParser(interpolation=None)
        previous.read(path)
        require(previous == config, "Existing application profile differs")
    else:
        with path.open("x") as stream:
            config.write(stream)
    (ROOT / f"{stage}-deploy.local.yaml").write_text(template)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=["prepare", "check"])
    parser.add_argument("--primary-region", default="")
    parser.add_argument("--stage", choices=("app", "mobile", "hosting", "voice", "laptop"), default="app")
    args = parser.parse_args()
    stage = args.stage
    os.umask(0o077)
    c = json.loads((ROOT / "target.local.json").read_text())
    validate(c, stage=stage)
    if args.operation == "prepare":
        prepare(c, args.primary_region, stage)
        return
    for label in LABELS:
        session = boto3.Session(profile_name=f"connect-acxd-{stage}-" + label.lower(), region_name=c["region"])
        arn = session.client("sts", config=SETTINGS).get_caller_identity()["Arn"]
        prefix = f"arn:aws:sts::{c['account']}:assumed-role/AWSReservedSSO_ConnectACXDJunior{stage.title()}{label}_"
        require(re.fullmatch(re.escape(prefix) + r"[a-f0-9]{16}/[^/]+", arn), "Unexpected app identity")
        if label != "Tester":
            preflight(lambda service: session.client(service, config=SETTINGS), c, stage)
        print(label, "identity verified")


if __name__ == "__main__":
    main()
