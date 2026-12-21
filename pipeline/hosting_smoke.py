"""Live Stage 7 check. Replaces and revokes the single phone session."""
from datetime import datetime
from http.client import HTTPSConnection
import json
import re
import time

import boto3
from botocore.config import Config

from .phone import issue, tester
from .config import require


def main():
    c, db, table = tester()
    planner = boto3.Session(profile_name="connect-acxd-hosting-planner", region_name=c["region"])
    settings = Config(ignore_configured_endpoint_urls=True, retries={"total_max_attempts": 3})
    arn = planner.client("sts", config=settings).get_caller_identity()["Arn"]
    require(arn.startswith(f"arn:aws:sts::{c['account']}:assumed-role/AWSReservedSSO_ConnectACXDJuniorHostingPlanner_"),
            "Unexpected planner role")
    stack = planner.client("cloudformation", config=settings).describe_stacks(
        StackName="connect-demos-junior-hosting")["Stacks"][0]
    require(stack["StackId"].split(":")[4] == c["account"] and
            stack["StackStatus"] in ("CREATE_COMPLETE", "UPDATE_COMPLETE"), "Unexpected stack")
    url = next(o["OutputValue"] for o in stack["Outputs"] if o["OutputKey"] == "PhoneUrl")
    require(re.fullmatch(r"https://[a-z0-9]+\.execute-api\." + re.escape(c["region"]) +
                         r"\.amazonaws\.com/demo/", url), "Unexpected phone URL")
    origin = url.removesuffix("/demo/")

    def check(label, expected, payload=None, cookie="", source=origin):
        headers = {"Origin": source, "Content-Type": "application/json"}
        if cookie:
            headers["Cookie"] = cookie
        conn = HTTPSConnection(origin[8:], timeout=20)
        try:
            conn.request("GET" if payload is None else "POST", "/demo/",
                         None if payload is None else json.dumps(payload), headers)
            result = conn.getresponse()
            body = result.read()
            require(result.status == expected, f"{label} returned {result.status}")
            print(label, result.status)
            return body, result.getheader("Set-Cookie", "")
        finally:
            conn.close()
            time.sleep(2.2)

    fixture = {"fixture": "cropped"}
    require(b"Access code" in check("Login page", 200)[0], "Missing login")
    check("Anonymous", 401, fixture)
    code = issue(db, table, int(datetime.fromisoformat(c["expires_utc"]).timestamp()))
    try:
        login = {"code": code.replace(" ", "")}
        check("Foreign origin", 403, login, source="https://other.example")
        _, header = check("Login", 200, login)
        require(all(flag in header for flag in ("Secure", "HttpOnly", "SameSite=Strict", "Path=/")),
                "Missing cookie flags")
        cookie = header.split(";")[0]
        check("Replay", 401, login)
        require(b"Sign out" in check("Home", 200, cookie=cookie)[0], "Missing home")
        require(json.loads(check("Sample", 200, fixture, cookie)[0])["outcome"] == "retake",
                "Unexpected sample outcome")
        check("Logout", 200, {"logout": True}, cookie)
        check("Revoked", 401, fixture, cookie)
    finally:
        db.delete_item(TableName=table, Key={"id": {"S": "phone"}})


if __name__ == "__main__":
    main()
