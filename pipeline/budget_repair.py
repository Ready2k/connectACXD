"""Review and repair the initially untagged Stage 1 stack and billing keys."""
import argparse
import json
import os
import re
from uuid import uuid4

import boto3
from botocore.config import Config

from .budget_access import CONFIG, DEPLOY, ROLE, ROOT, inputs
from .config import require, spec
from .release import check_stack, digest, review, WAITER

KEYS = ("Project", "Demo")
PLAN = ROOT / "budget-repair.local.json"


def inactive(ce):
    rows = {}
    args = dict(TagKeys=list(KEYS), Type="UserDefined")
    while True:
        page = ce.list_cost_allocation_tags(**args)
        for row in page.get("CostAllocationTags", []):
            key = row["TagKey"]
            require(key in KEYS and key not in rows, "Unexpected or ambiguous billing key")
            rows[key] = row["Status"]
        if not page.get("NextToken"):
            break
        args["NextToken"] = page["NextToken"]
    require(set(rows) == set(KEYS) and set(rows.values()) <= {"Active", "Inactive"},
            "Billing keys missing or pending")
    return [key for key in KEYS if rows[key] == "Inactive"]


def inspect_stack(cf, arn, c):
    stack = cf.describe_stacks(StackName=arn)["Stacks"][0]
    require(stack["StackId"] == arn and not stack.get("RoleARN"), "Unexpected stack or service role")
    tags, _ = spec(c, "budget")
    actual = {x["Key"]: x["Value"] for x in stack.get("Tags", [])}
    require(actual.items() <= tags.items(), "Unexpected or conflicting stack tags")
    desired = [dict(Key=k, Value=v) for k, v in tags.items()]
    # Validate all other ownership evidence before a one-time tag repair.
    check_stack(dict(stack, Tags=desired), c, "budget", budget_repair=True)
    inventory = cf.list_stack_resources(StackName=arn)
    resources = inventory["StackResourceSummaries"]
    require(not inventory.get("NextToken") and len(resources) == 1
            and resources[0]["LogicalResourceId"] == "DemoBudget"
            and resources[0]["ResourceType"] == "AWS::Budgets::Budget"
            and resources[0]["PhysicalResourceId"] == "connect-demos-junior-accounts-monthly",
            "Unexpected stack inventory")
    return stack, desired if tags != actual else []


def inspect_change(cf, plan):
    change = cf.describe_change_set(StackName=plan["stack"], ChangeSetName=plan["change"])
    require(change["StackId"] == plan["stack"] and change["ChangeSetId"] == plan["change"]
            and not change.get("NextToken"), "Wrong or incomplete change set")
    changes = review(change, plan["description"])
    for item in change["Changes"]:
        r = item["ResourceChange"]
        require(r["Action"] == "Modify" and r["LogicalResourceId"] == "DemoBudget"
                and r["ResourceType"] == "AWS::Budgets::Budget"
                and r.get("Replacement") == "False" and set(r.get("Scope", [])) <= {"Tags"},
                "Change exceeds tag repair")
    return changes


def run(op):
    os.umask(0o077)
    c, arn = inputs()
    os.environ["AWS_CONFIG_FILE"] = str(CONFIG)
    session = boto3.Session(profile_name=DEPLOY)
    config = Config(ignore_configured_endpoint_urls=True, retries={"total_max_attempts": 3})
    caller = session.client("sts", config=config).get_caller_identity()
    expected = f"arn:aws:sts::{c['account']}:assumed-role/AWSReservedSSO_{ROLE}_"
    require(re.fullmatch(re.escape(expected) + r"[a-f0-9]{16}/[^/]+", caller["Arn"]),
            "Unexpected deployment identity")
    cf = session.client("cloudformation", region_name=c["region"], config=config)
    ce = session.client("ce", region_name="us-east-1", config=config)
    if op in ("activate", "recover"):
        plan = json.loads(PLAN.read_text())
        require(os.environ.get("APPROVAL") == digest(plan) and plan["stack"] == arn
                and plan["target"] == digest(c), "Wrong recovery target or approval")
        current = cf.describe_stacks(StackName=arn)["Stacks"][0]
        require(current["StackId"] == arn and not current.get("RoleARN")
                and current["StackStatus"] == "UPDATE_ROLLBACK_FAILED",
                "Expected failed rollback on the approved stack")
        if op == "recover":
            cf.continue_update_rollback(StackName=arn)
            cf.get_waiter("stack_rollback_complete").wait(StackName=arn, WaiterConfig=WAITER)
            return
        keys = inactive(ce)
        require(set(keys) <= set(plan["activate"]), "Unapproved allocation keys")
        if keys:
            activate(ce, keys)
        print("Pending billing keys:", inactive(ce))
        return
    stack, tags = inspect_stack(cf, arn, c)
    keys = inactive(ce)
    state = dict(stack=arn, tags=tags, activate=keys, revision=str(stack.get("LastUpdatedTime")
                 or stack["CreationTime"]), target=digest(c))
    print("Stack tags to add:", tags, "Billing keys to activate:", keys)
    if op == "verify":
        require(not tags and not keys, "Stage 1 verification pending")
        check_stack(stack, c, "budget")
        return
    if op == "plan":
        if not tags and not keys:
            print("No changes")
            return
        if tags:
            state["description"] = "Stage 1 tag repair " + digest(state)
            state["change"] = cf.create_change_set(StackName=arn, ChangeSetType="UPDATE",
                ChangeSetName="junior-tags-" + uuid4().hex, UsePreviousTemplate=True,
                Parameters=[dict(ParameterKey=p["ParameterKey"], UsePreviousValue=True)
                            for p in stack["Parameters"]], Tags=tags, Description=state["description"])["Id"]
            cf.get_waiter("change_set_create_complete").wait(StackName=arn,
                ChangeSetName=state["change"], WaiterConfig=WAITER)
            state["review"] = inspect_change(cf, state)
        PLAN.write_text(json.dumps(state, indent=2))
        print("Review", PLAN, "approval", digest(state))
        return
    plan = json.loads(PLAN.read_text())
    require(os.environ.get("APPROVAL") == digest(plan) and state.items() <= plan.items(),
            "Stale or unapproved plan")
    if tags:
        require(inspect_change(cf, plan) == plan["review"], "Review changed")
        cf.execute_change_set(StackName=arn, ChangeSetName=plan["change"])
        cf.get_waiter("stack_update_complete").wait(StackName=arn, WaiterConfig=WAITER)
        require(not inspect_stack(cf, arn, c)[1], "Tag repair incomplete")
    if keys:
        activate(ce, keys)


def activate(ce, keys):
    require(set(keys) <= set(KEYS), "Unexpected key")
    response = ce.update_cost_allocation_tags_status(
        CostAllocationTagsStatus=[dict(TagKey=k, Status="Active") for k in keys])
    require(not response.get("Errors"), "Billing activation incomplete. Recheck before retry.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=["plan", "apply", "verify", "activate", "recover"])
    run(parser.parse_args().operation)
