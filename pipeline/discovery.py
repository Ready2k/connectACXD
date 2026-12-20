"""Configure a separate CLI file and check the provisioned discovery assignment."""

import argparse
from pathlib import Path
import re

import boto3

from .config import require

PROFILE = "connect-acxd"
ROLE = "ConnectACXDDiscovery"


def configure(path, account, region, home, portal):
    require(re.fullmatch(r"[0-9]{12}", account), "Expected a 12-digit target account")
    require(region in ("eu-west-2", "us-east-1", "us-west-2"), "Unsupported Connect region")
    require(re.fullmatch(r"[a-z]{2}(-[a-z]+)+-[0-9]+", home), "Invalid SSO region")
    regional = re.fullmatch(
        r"https://ssoins-[a-z0-9]{16}\.portal\.([a-z]{2}(?:-[a-z]+)+-[0-9]+)\.app\.aws/?",
        portal,
    )
    login_region = regional.group(1) if regional else home
    require(regional or re.fullmatch(r"https://[a-z0-9-]+\.awsapps\.com/start/?", portal),
            "Use the AWS access portal start URL")
    data = f"""[sso-session {PROFILE}]
sso_start_url = {portal}
sso_region = {login_region}
sso_registration_scopes = sso:account:access

[profile {PROFILE}]
sso_session = {PROFILE}
sso_account_id = {account}
sso_role_name = {ROLE}
region = {region}
"""
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.exists():
        require(path.read_text() == data, "Existing config differs. Review before replacing.")
        return
    with path.open("x") as output:
        path.chmod(0o600)
        output.write(data)


def discover(client, account, region):
    caller = client("sts").get_caller_identity()
    prefix = f"arn:aws:sts::{account}:assumed-role/AWSReservedSSO_{ROLE}_"
    require(caller["Account"] == account and re.fullmatch(re.escape(prefix) + r"[a-f0-9]{16}/[^/]+", caller["Arn"]),
            "Unexpected account or role")
    connect = client("connect")
    for page in connect.get_paginator("list_instances").paginate():
        for item in page["InstanceSummaryList"]:
            instance = connect.describe_instance(InstanceId=item["Id"])["Instance"]
            arn = f"arn:aws:connect:{region}:{account}:instance/{item['Id']}"
            require(instance["Arn"] == arn, "Unexpected Connect instance ARN")
            yield arn, instance["InstanceStatus"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=["configure", "check"])
    parser.add_argument("--account", required=True)
    parser.add_argument("--region", required=True)
    parser.add_argument("--home", required=True, help="Identity Center primary region")
    parser.add_argument("--portal", required=True)
    args = parser.parse_args()
    path = Path.home() / ".aws" / "connect-acxd.config"
    configure(path, args.account, args.region, args.home, args.portal)
    if args.operation == "check":
        import os
        os.environ["AWS_CONFIG_FILE"] = str(path)
        session = boto3.Session(profile_name=PROFILE, region_name=args.region)
        rows = list(discover(session.client, args.account, args.region))
        for arn, status in rows:
            print(arn, status)
        require(any(status == "ACTIVE" for _, status in rows), "No ACTIVE instance found")


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        raise SystemExit(str(error)) from None
