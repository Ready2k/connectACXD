"""Non-interactive CloudFormation change set pipeline. Run from the repository root."""

import argparse
import json
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError, WaiterError

from .bundle import bundle
from .config import STACKS, require, spec, validate

# A completed rollback is the last good state. Tags, parameters and outputs are still checked.
READY = {"CREATE_COMPLETE", "UPDATE_COMPLETE", "UPDATE_ROLLBACK_COMPLETE"}
OUT = Path(".release")
WAITER = {"Delay": 5, "MaxAttempts": 120}


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n")


def stack(cf, stage):
    name = STACKS[stage][0]
    try:
        return cf.describe_stacks(StackName=name)["Stacks"][0]
    except ClientError as exc:
        err = exc.response["Error"]
        if (
            err["Code"] == "ValidationError"
            and err["Message"] == f"Stack with id {name} does not exist"
        ):
            return None
        raise


def outputs(current):
    return {item["OutputKey"]: item["OutputValue"] for item in current.get("Outputs", [])}


def check_stack(current, c, stage, exact=True):
    require(current and current["StackStatus"] in READY, f"{stage} missing or not ready")
    tags, params = spec(c, stage)
    actual = {t["Key"]: t["Value"] for t in current["Tags"]}
    required = (
        tags
        if exact
        else {k: tags[k] for k in ("Project", "Demo", "Environment", "Component", "ManagedBy")}
    )
    require(required.items() <= actual.items(), f"{stage} ownership or tags differ")
    if "InstanceArn" in params:
        require(
            outputs(current).get("ProtectedInstance") == c["instance"], "Wrong protected instance"
        )
    if exact:
        actual_params = {
            p["ParameterKey"]: p["ParameterValue"] for p in current.get("Parameters", [])
        }
        for key, value in params.items():
            if key != "AlertEmail":  # AWS masks NoEcho values on readback.
                require(actual_params.get(key) == value, f"{stage} parameter mismatch for {key}")
    return outputs(current)


def preflight(client, c, stage):
    require(client("sts").get_caller_identity()["Account"] == c["account"], "Wrong AWS account")
    instance = client("connect").describe_instance(InstanceId=c["instance"].split("/")[-1])[
        "Instance"
    ]
    require(
        instance["Arn"] == c["instance"] and instance["InstanceStatus"] == "ACTIVE",
        "Expected active Connect instance not found",
    )
    cf = client("cloudformation")
    deps = {}
    for name in list(STACKS)[: list(STACKS).index(stage)]:
        current = stack(cf, name)
        deps[name] = dict(
            id=current["StackId"] if current else None, outputs=check_stack(current, c, name)
        )
    return cf, deps


def guard_omni(cf, client):
    if stack(cf, "omni"):
        return
    omni = client("cloudwatchomni")
    for listing in (omni.list_domains, omni.list_spaces):
        result = listing()
        require(
            not result["items"] and not result.get("nextToken"),
            "Existing Omni configuration detected. Resolve shared ownership before setup",
        )


def archive(client, c, bucket, checksum, data):
    try:
        client("s3").put_object(
            Bucket=bucket,
            Key=f"releases/{checksum}.zip",
            Body=data,
            ChecksumAlgorithm="SHA256",
            ExpectedBucketOwner=c["account"],
            IfNoneMatch="*",
        )
    except ClientError as error:
        if error.response["Error"]["Code"] != "PreconditionFailed":
            raise
        # This key is content-addressed. Never execute code from the archive.
        print("Archive key already present. Rebuilt release from Git.")


def describe(cf, arn, name):
    result = cf.describe_change_set(ChangeSetName=arn, StackName=name)
    require(
        result["StackName"] == name and result["ChangeSetId"] == arn, "Change set target mismatch"
    )
    require(not result.get("NextToken"), "Oversized change set. Review manually")
    return result


def review(change, fingerprint):
    require(
        change["Status"] == "CREATE_COMPLETE" and change["ExecutionStatus"] == "AVAILABLE",
        "Change set unavailable",
    )
    require(change.get("Description") == fingerprint, "Change set belongs to another release")
    return [
        {
            "action": r["Action"],
            "resource": r["LogicalResourceId"],
            "type": r["ResourceType"],
            "replacement": r.get("Replacement"),
            "scope": r.get("Scope", []),
        }
        for r in (entry["ResourceChange"] for entry in change["Changes"])
    ]


def template_body(stage):
    text = Path(STACKS[stage][1]).read_text()
    if stage == "hosting":
        folder = Path("infra/junior/hosting")
        marker = '          raise RuntimeError("Render through pipeline.release")'
        source = (folder / "handler.py").read_text()
        require(text.count(marker) == 1 and source.count('"__LOGIN_PAGE__"') == 1,
                "Missing hosting source marker")
        source = source.replace('"__LOGIN_PAGE__"', json.dumps((folder / "login.html").read_text()))
        compile(source, "index.py", "exec")
        text = text.replace(marker, "\n".join("          " + line if line else ""
                                              for line in source.splitlines()))
        require(len(text.encode()) <= 51200, "Inline template too large")
    if stage == "mobile":
        marker = '"__MOBILE_PAGE__"'
        require(text.count(marker) == 1, "Missing mobile entry point")
        page = Path("infra/junior/mobile/index.html").read_text()
        text = text.replace(marker, json.dumps(page, ensure_ascii=False))
        require(len(text.encode()) <= 51200, "Inline template too large")
    return text


def plan(cf, c, stage, fingerprint, role):
    name, template = STACKS[stage]
    current = stack(cf, stage)
    if current:
        check_stack(current, c, stage, exact=False)
        if role:
            require(current.get("RoleARN") == role, "Unexpected execution role")
    action = "UPDATE" if current else "CREATE"
    tags, params = spec(c, stage)
    request = dict(
        StackName=name,
        ChangeSetType=action,
        Description=fingerprint,
        ChangeSetName="junior-" + uuid4().hex,
        TemplateBody=template_body(stage),
        Parameters=[dict(ParameterKey=k, ParameterValue=v) for k, v in params.items()],
        Tags=[dict(Key=k, Value=v) for k, v in tags.items()],
    )
    if role:
        request["RoleARN"] = role
    if stage in ("bootstrap", "omni"):
        request["Capabilities"] = ["CAPABILITY_IAM"]
    arn = cf.create_change_set(**request)["Id"]
    try:
        cf.get_waiter("change_set_create_complete").wait(
            ChangeSetName=arn, StackName=name, WaiterConfig=WAITER
        )
    except WaiterError:
        result = describe(cf, arn, name)
        reason = result.get("StatusReason", "")
        if (
            action == "UPDATE"
            and result["Status"] == "FAILED"
            and reason.startswith(
                (
                    "The submitted information didn't contain changes.",
                    "No updates are to be performed.",
                )
            )
        ):
            check_stack(current, c, stage)
            return None
        raise
    change = describe(cf, arn, name)
    return dict(
        arn=arn,
        action=action,
        stack=change["StackId"],
        changes=review(change, fingerprint),
        fingerprint=fingerprint,
    )


def apply(cf, c, stage, fingerprint, receipt, approval):
    require(
        approval == digest(receipt) and receipt["fingerprint"] == fingerprint,
        "Approval, target or bundle changed. Re-plan",
    )
    name = STACKS[stage][0]
    arn = receipt["arn"]
    change = describe(cf, arn, name)
    current = stack(cf, stage)
    require(
        current and change["StackId"] == current["StackId"] == receipt["stack"], "Stack changed"
    )
    require(review(change, fingerprint) == receipt["changes"], "Change set changed")
    if receipt["action"] == "CREATE":
        require(current["StackStatus"] == "REVIEW_IN_PROGRESS", "Unexpected create state")
    else:
        check_stack(current, c, stage, exact=False)
    cf.execute_change_set(ChangeSetName=arn, StackName=name, ClientRequestToken="apply-" + approval)
    waiter = "stack_" + receipt["action"].lower() + "_complete"
    cf.get_waiter(waiter).wait(StackName=name, WaiterConfig={"Delay": 10, "MaxAttempts": 180})


def inventory(cf, c, stage, fingerprint, role):
    current = stack(cf, stage)
    check_stack(current, c, stage)
    if role:
        require(current.get("RoleARN") == role, "Unexpected execution role")
    resources = []
    for page in cf.get_paginator("list_stack_resources").paginate(StackName=current["StackId"]):
        for item in page["StackResourceSummaries"]:
            require(item["ResourceStatus"] in READY, "Resource not ready")
            resources.append(
                {k: item[k] for k in ("LogicalResourceId", "PhysicalResourceId", "ResourceType")}
            )
    require(resources, "Empty stack inventory")
    return dict(
        stack=current["StackId"],
        resources=sorted(resources, key=lambda r: r["LogicalResourceId"]),
        fingerprint=fingerprint,
        expires=c["expires_utc"] if stage in ("junior", "app", "mobile", "hosting", "voice", "laptop") else None,
    )


def verify(cf, c, stage, fingerprint, role):
    record = inventory(cf, c, stage, fingerprint, role)
    save(OUT / f"{stage}.inventory.json", record)
    print(f"{stage} stack parameters, tags and {len(record['resources'])} resource states verified")
    if stack(cf, stage)["StackStatus"] == "UPDATE_ROLLBACK_COMPLETE":
        print("The last update rolled back. The stack is on its previous template.")
    if stage == "junior":
        print("Sandbox inventory SHA-256", digest(record))


def destroy_sandbox(cf, c, fingerprint, role, approved, record):
    require(approved == digest(record), "Review and approve the sandbox inventory")
    current = inventory(cf, c, "junior", fingerprint, role)
    require(record == current, "Inventory changed. Stop cleanup")
    name = STACKS["junior"][0]
    expected = {
        ("Applications", "AWS::DynamoDB::Table", f"{name}-applications"),
        ("Events", "AWS::Logs::LogGroup", f"/connect-demos/{name}/events"),
    }
    actual = {
        (r["LogicalResourceId"], r["ResourceType"], r["PhysicalResourceId"])
        for r in current["resources"]
    }
    require(actual == expected, "Unexpected resources. Stop cleanup")
    cf.delete_stack(StackName=current["stack"], ClientRequestToken="remove-" + approved)
    cf.get_waiter("stack_delete_complete").wait(
        StackName=current["stack"], WaiterConfig={"Delay": 10, "MaxAttempts": 180}
    )
    print("Junior sandbox removed. Shared stacks retained.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "operation", choices=["package", "validate", "plan", "apply", "verify", "probe", "draft-plan", "draft-apply", "destroy"]
    )
    parser.add_argument("--target", type=Path)
    parser.add_argument("--stage", choices=list(STACKS))
    parser.add_argument("--approval")
    args = parser.parse_args()
    os.umask(0o077)
    OUT.mkdir(exist_ok=True)
    if args.operation == "package":
        checksum, data = bundle()
        path = OUT / f"{checksum}.zip"
        path.write_bytes(data)
        print(path)
        return
    require(args.target, "Supply --target")
    designer = args.operation in ("probe", "draft-plan", "draft-apply")
    c = json.loads(args.target.read_text())
    validate(c, allow_expired=args.operation == "destroy",
             stage="voice" if designer else args.stage)
    if args.operation == "validate":
        print("Target syntax and expiry checked offline")
        return

    stage = "bootstrap" if designer else args.stage
    require(stage, "Supply --stage")
    require(args.operation != "destroy" or stage == "junior", "Only the sandbox can be removed")
    checksum, data = bundle()
    session = boto3.Session(region_name=c["region"])
    settings = Config(
        connect_timeout=5,
        read_timeout=30,
        retries={"total_max_attempts": 3},
        ignore_configured_endpoint_urls=True,
    )

    def client(service):
        return session.client(service, config=settings)

    cf, deps = preflight(client, c, stage)
    if designer:
        require(c["workspace_id"], "Set workspace_id to probe ACXD")
        secret = check_stack(stack(cf, stage), c, stage)["SecretArn"]
        prefix = f"arn:aws:sts::{c['account']}:assumed-role/AWSReservedSSO_ConnectACXDJuniorDesignerDraft_"
        require(client("sts").get_caller_identity()["Arn"].startswith(prefix), "Unexpected Designer identity")
        secrets = client("secretsmanager")
        versions = secrets.describe_secret(SecretId=secret).get("VersionIdsToStages", {})
        require(any("AWSCURRENT" in labels for labels in versions.values()),
                "No current Junior workspace credential. Complete first-key provisioning.")
        version = next(key for key, labels in versions.items() if "AWSCURRENT" in labels)
        plan_file = OUT / "designer.plan.json"
        change = dict(bundle=checksum, target=digest(c), credential=digest([secret, version]),
                      operations=["CreateFlow", "CreateApplication"], initial="empty")
        if args.operation != "probe":
            require(not (OUT / "designer.inventory.json").exists(), "Review previous draft attempt")
        if args.operation == "draft-apply":
            require(plan_file.exists() and json.loads(plan_file.read_text()) == change
                    and args.approval == digest(change), "Review and approve the exact Designer plan")
        value = secrets.get_secret_value(SecretId=secret, VersionId=version,
                                         VersionStage="AWSCURRENT")["SecretString"]
        subprocess.run(
            ["node", "acxd/probe.mjs", c["region"], c["workspace_id"], args.operation, args.approval or ""],
            input=value,
            text=True,
            check=True,
            timeout=85,
        )
        if args.operation == "draft-plan":
            save(plan_file, change)
            print("CreateFlow and CreateApplication only. Review SHA-256", digest(change))
        return

    bootstrap = deps.get("bootstrap", {}).get("outputs", {})
    role = bootstrap["ExecutionRole"] if stage == "junior" else None
    if stage == "laptop":
        role = f"arn:aws:iam::{c['account']}:role/connect-acxd/laptop/ConnectACXDJuniorLaptopExecution"
    if stage == "voice":
        role = f"arn:aws:iam::{c['account']}:role/connect-acxd/voice/ConnectACXDJuniorVoiceExecution"
    if stage == "hosting":
        role = f"arn:aws:iam::{c['account']}:role/connect-acxd/hosting/ConnectACXDJuniorHostingExecution"
    if stage == "mobile":
        role = f"arn:aws:iam::{c['account']}:role/connect-acxd/mobile/ConnectACXDJuniorMobileExecution"
    if stage == "app":
        role = f"arn:aws:iam::{c['account']}:role/connect-acxd/app/ConnectACXDJuniorAppExecution"
    fingerprint = f"junior-v1 {stage} {checksum} {digest(c)} {digest(deps)}"
    if args.operation == "destroy":
        record = json.loads((OUT / "junior.inventory.json").read_text())
        destroy_sandbox(cf, c, fingerprint, role, args.approval, record)
        return
    receipt = OUT / f"{stage}.plan.json"
    if args.operation == "plan":
        receipt.unlink(missing_ok=True)
        if stage == "omni":
            guard_omni(cf, client)
        if role:
            archive(client, c, bootstrap["ArtifactBucket"], checksum, data)
        result = plan(cf, c, stage, fingerprint, role)
        if result:
            save(receipt, result)
            print(json.dumps(result["changes"], indent=2))
            print("Review", result["arn"], "and approve SHA-256", digest(result))
            return
        print("No CloudFormation changes")
    elif args.operation == "apply":
        require(receipt.is_file(), "Missing reviewed plan")
        apply(cf, c, stage, fingerprint, json.loads(receipt.read_text()), args.approval)
    verify(cf, c, stage, fingerprint, role)


if __name__ == "__main__":
    try:
        main()
    except ClientError as error:
        sys.exit(f"AWS {error.operation_name} failed with {error.response['Error']['Code']}")
    except (BotoCoreError, subprocess.SubprocessError, KeyError, OSError) as error:
        sys.exit(f"Release stopped ({type(error).__name__}). Check runner and stack events.")
    except ValueError as error:
        sys.exit(str(error))
