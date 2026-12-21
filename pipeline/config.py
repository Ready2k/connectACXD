"""Only an isolated junior sandbox is supported in this first release."""

import re
from datetime import datetime, timezone
from decimal import Decimal

STACKS = {
    "budget": ("connect-demos-junior-budget", "infra/finops/monthly-budget.yaml"),
    "bootstrap": ("connect-demos-junior-foundation", "infra/foundation/bootstrap.yaml"),
    "omni": ("connect-demos-omni", "infra/foundation/omni.yaml"),
    "junior": ("connect-demos-junior-accounts-sandbox", "infra/junior/sandbox.yaml"),
    "app": ("connect-demos-junior-app", "infra/junior/app.yaml"),
    "mobile": ("connect-demos-junior-mobile", "infra/junior/mobile.yaml"),
    "hosting": ("connect-demos-junior-hosting", "infra/junior/hosting.yaml"),
    "voice": ("connect-demos-junior-voice", "infra/junior/voice.yaml"),
    "laptop": ("connect-demos-junior-laptop", "infra/junior/laptop.yaml"),
}
UUID = r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(c, *, allow_expired=False, stage=None):
    expected = {
        "account",
        "region",
        "instance",
        "customer_full_confirmed",
        "owner",
        "cost_center",
        "expires_utc",
        "monthly_usd",
        "alert_email",
        "planner_arn",
        "approver_arn",
        "observer_arn",
        "workspace_id",
    }
    require(isinstance(c, dict) and set(c) == expected, "Use only the target.example.json fields")

    def matches(key, regex):
        require(isinstance(c[key], str) and re.fullmatch(regex, c[key]), f"Invalid {key}")

    matches("account", "[0-9]{12}")
    require(c["account"] != "000000000000", "Replace example target")
    require(c["region"] in ("eu-west-2", "us-east-1", "us-west-2"), "Region outside lint matrix")
    matches("instance", f"arn:aws:connect:{c['region']}:{c['account']}:instance/{UUID}")
    require(c["customer_full_confirmed"] is True, "Confirm full Connect Customer offering")
    matches("owner", "[a-zA-Z0-9_-]{2,64}")
    matches("cost_center", "[a-zA-Z0-9_-]{1,64}")
    matches("monthly_usd", r"(?:0|[1-9][0-9]*)(?:[.][0-9]{1,2})?")
    require(Decimal(c["monthly_usd"]) > 0, "Supply a positive monthly budget")
    matches("alert_email", r"[^@\s]+@[^@\s]+[.][^@\s]+")
    # A shared billing stack outlives the sandbox and grants no deployment access.
    if stage == "budget":
        return
    if stage == "omni":
        validate(c, stage="bootstrap")
        if c["observer_arn"] is not None:
            matches("observer_arn", f"arn:aws:iam::{c['account']}:role/[a-zA-Z0-9_+=,.@/-]+")
        return
    # The shared foundation can precede sandbox expiry and Omni onboarding.
    if stage == "bootstrap":
        if c["planner_arn"] is None and c["approver_arn"] is None:
            return
        for key in ("planner_arn", "approver_arn"):
            matches(key, f"arn:aws:iam::{c['account']}:role/[a-zA-Z0-9_+=,.@/-]+")
        require(c["planner_arn"] != c["approver_arn"], "Separate plan and approval roles")
        return
    matches("expires_utc", r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
    expires = datetime.fromisoformat(c["expires_utc"])
    require(allow_expired or expires > datetime.now(timezone.utc), "Expired sandbox")
    for role in ("planner_arn", "approver_arn", "observer_arn"):
        if role == "observer_arn" and stage in ("junior", "app", "mobile", "hosting", "voice", "laptop") and c[role] is None:
            continue  # A locked Omni reader grants no visibility to the sandbox.
        matches(role, f"arn:aws:iam::{c['account']}:role/[a-zA-Z0-9_+=,.@/-]+")
    require(c["planner_arn"] != c["approver_arn"], "Separate plan and approval roles")
    if c["workspace_id"] is not None:
        matches("workspace_id", UUID)


def spec(c, stage):
    tags = dict(
        Project="connect-demos",
        Demo="junior-accounts",
        Owner=c["owner"],
        CostCenter=c["cost_center"],
        Environment="shared",
        Component=stage,
        ManagedBy="cloudformation",
    )
    if stage == "junior":
        tags.update(Environment="sandbox", ExpiresAt=c["expires_utc"], Component="onboarding")
    elif stage in ("voice", "hosting", "laptop"):
        tags.update(Environment="sandbox", ExpiresAt=c["expires_utc"], Component=stage)
    elif stage == "mobile":
        tags.update(Environment="sandbox", ExpiresAt=c["expires_utc"], Component="mobile")
    elif stage == "app":
        tags.update(Environment="sandbox", ExpiresAt=c["expires_utc"], Component="document-rules")
    elif stage == "omni":
        tags.update(Demo="shared")
    elif stage == "budget":
        tags.update(Component="finops")
    params = {
        "budget": dict(
            Demo=tags["Demo"],
            MonthlyLimitUSD=c["monthly_usd"],
            AlertEmail=c["alert_email"],
            Owner=c["owner"],
            CostCenter=c["cost_center"],
        ),
        "bootstrap": dict(
            InstanceArn=c["instance"],
            SandboxStack=STACKS["junior"][0],
            PlannerArn=c["planner_arn"] or "LOCKED",
            ApproverArn=c["approver_arn"] or "LOCKED",
        ),
        "omni": dict(ObserverRoleArn=c["observer_arn"] or "LOCKED"),
        "junior": dict(InstanceArn=c["instance"]),
        "hosting": dict(InstanceArn=c["instance"], ExpiresAt=c["expires_utc"]),
        "laptop": dict(InstanceArn=c["instance"], ExpiresAt=c["expires_utc"],
                       Owner=c["owner"], CostCenter=c["cost_center"]),
        "voice": dict(InstanceArn=c["instance"], ExpiresAt=c["expires_utc"],
                      Owner=c["owner"], CostCenter=c["cost_center"]),
        "mobile": dict(InstanceArn=c["instance"], ExpiresAt=c["expires_utc"]),
        "app": dict(InstanceArn=c["instance"], ExpiresAt=c["expires_utc"]),
    }
    return tags, params[stage]
