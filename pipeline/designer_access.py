"""Render the first Designer credential reader using the verified voice planner."""
import argparse
import json
import os
from configparser import ConfigParser
from pathlib import Path
import re

import boto3

from .config import require, validate
from .junior_access import ROOT, SETTINGS
from .release import preflight, check_stack, stack


def prepare(primary):
    require(re.fullmatch(r"[a-z]{2}(-[a-z]+)+-[0-9]+", primary), "Invalid primary region")
    c = json.loads((ROOT / "target.local.json").read_text())
    validate(c, stage="voice")
    require(c["workspace_id"], "Missing workspace")
    session = boto3.Session(profile_name="connect-acxd-voice-planner", region_name=c["region"])
    cf, deps = preflight(lambda name: session.client(name, config=SETTINGS), c, "voice")
    check_stack(stack(cf, "voice"), c, "voice")
    params = {p["ParameterKey"]: p["ParameterValue"]
              for p in json.loads((ROOT / "discovery.local.json").read_text())}
    require(params["TargetAccount"] == c["account"] and params["ConnectRegion"] == c["region"],
            "Discovery mismatch")
    params.update(PrimaryRegion=primary, Owner=c["owner"], CostCenter=c["cost_center"],
                  InstanceArn=c["instance"], ExpiresAt=c["expires_utc"],
                  SecretArn=deps["bootstrap"]["outputs"]["SecretArn"])
    body = Path("infra/access/designer-deploy.yaml").read_text()
    for key, value in params.items():
        marker = f"  {key}:\n    Type: String\n"
        require(body.count(marker) == 1, "Bad parameter")
        body = body.replace(marker, marker + f"    Default: {json.dumps(value)}\n")
    (ROOT / "designer-deploy.local.yaml").write_text(body)
    source = ConfigParser(interpolation=None)
    source.read(Path.home() / ".aws/connect-acxd-voice.config")
    profile = source["profile connect-acxd-voice-planner"]
    require(profile["sso_account_id"] == c["account"], "Profile mismatch")
    config = ConfigParser(interpolation=None)
    section = "sso-session " + profile["sso_session"]
    config[section] = dict(source[section])
    config["profile connect-acxd-designer-draft"] = dict(profile, sso_role_name="ConnectACXDJuniorDesignerDraft")
    path = Path.home() / ".aws/connect-acxd-designer.config"
    if path.exists():
        previous = ConfigParser(interpolation=None)
        previous.read(path)
        require(previous == config, "Designer configuration differs")
    else:
        with path.open("x") as stream:
            config.write(stream)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("--primary-region", required=True)
    prepare(parser.parse_args().primary_region)
