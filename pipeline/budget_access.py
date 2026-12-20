"""Prepare the one-time management account upload and independent CLI profile."""
import json
import os
from configparser import ConfigParser
from pathlib import Path

from .config import STACKS, require, validate
from .discovery import PROFILE

DEPLOY = "connect-acxd-budget"
ROLE = "ConnectACXDBudgetDeploy"
CONFIG = Path.home() / ".aws" / "connect-acxd-budget.config"
ROOT = Path(".release")


def inputs():
    c = json.loads((ROOT / "target.local.json").read_text())
    validate(c, stage="budget")
    arn = json.loads((ROOT / "budget-observation.local.json").read_text())["stack"]
    prefix = f"arn:aws:cloudformation:{c['region']}:{c['account']}:stack/{STACKS['budget'][0]}/"
    require(arn.startswith(prefix), "Observed stack does not match target")
    return c, arn


def prepare(*, foundation=False, omni=False, primary_region=None):
    os.umask(0o077)
    c, arn = inputs()
    params = {p["ParameterKey"]: p["ParameterValue"]
              for p in json.loads((ROOT / "discovery.local.json").read_text())}
    require(params.pop("ConnectRegion") == c["region"] and params["TargetAccount"] == c["account"],
            "Discovery target mismatch")
    params.update(BudgetStackArn=arn, Owner=c["owner"], CostCenter=c["cost_center"])
    name, deploy, role, path = "budget", DEPLOY, ROLE, CONFIG
    require(not (foundation and omni), "Choose one access stack")
    if foundation or omni:
        import re

        require(primary_region and re.fullmatch(r"[a-z]{2}(-[a-z]+)+-[0-9]+", primary_region),
                "Supply the verified Identity Center --primary-region")
        params["PrimaryRegion"] = primary_region
        evidence = json.loads((ROOT / "budget-verified.local.json").read_text())
        require(evidence["stack"] == arn and evidence["status"] in ("CREATE_COMPLETE", "UPDATE_COMPLETE"),
                "Expected verified budget")
        params["ConnectRegion"] = c["region"]
        params["InstanceArn"] = c["instance"]
        if omni:
            stack = json.loads((ROOT / "bootstrap-verified.local.json").read_text())["stack"]
            prefix = f"arn:aws:cloudformation:{c['region']}:{c['account']}:stack/{STACKS['bootstrap'][0]}/"
            require(stack.startswith(prefix), "Foundation target mismatch")
            params["FoundationStackArn"] = stack
        name = "omni" if omni else "foundation"
        deploy = "connect-acxd-" + name
        role = "ConnectACXD" + name.title() + "Deploy"
        path = CONFIG.with_name(deploy + ".config")
    template = Path(f"infra/access/{name}-deploy.yaml").read_text()
    for key, value in params.items():
        marker = f"  {key}:\n    Type: String\n"
        require(template.count(marker) == 1, "Unknown parameter")
        template = template.replace(marker, marker + f"    Default: {json.dumps(value)}\n")
    (ROOT / f"{name}-deploy.local.yaml").write_text(template)

    source = ConfigParser(interpolation=None)
    source.read(CONFIG.with_name("connect-acxd.config"))
    profile = source[f"profile {PROFILE}"]
    require(profile["sso_account_id"] == c["account"], "Profile account mismatch")
    config = ConfigParser(interpolation=None)
    session = "sso-session " + profile["sso_session"]
    config[session] = dict(source[session])
    config[f"profile {deploy}"] = dict(sso_session=profile["sso_session"],
        sso_account_id=c["account"], sso_role_name=role, region=c["region"])
    if path.exists():
        old = ConfigParser(interpolation=None)
        old.read(path)
        require(old == config, "Existing deployment config differs")
    else:
        with path.open("x") as stream:
            config.write(stream)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    stage = parser.add_mutually_exclusive_group()
    stage.add_argument("--foundation", action="store_true")
    stage.add_argument("--omni", action="store_true")
    parser.add_argument("--primary-region", default=os.getenv("SSO_REGION"))
    args = parser.parse_args()
    prepare(foundation=args.foundation, omni=args.omni, primary_region=args.primary_region)
