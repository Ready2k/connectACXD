"""Single-tester, synthetic demo only. API Gateway REST Lambda proxy."""
from datetime import datetime
from hashlib import sha256
from http.cookies import SimpleCookie, CookieError
import json
import os
import re
import secrets
import time

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

LOGIN = "__LOGIN_PAGE__"
COOKIE = "__Host-sprig"
CONFIG = Config(connect_timeout=2, read_timeout=12, retries={"total_max_attempts": 1})
KEY = {"id": {"S": "phone"}}
SIGN_OUT = """
<button class="ghost" id="exitDemo">Sign out</button>
<script>
const exitDemo=document.querySelector('#exitDemo')
exitDemo.onclick=async()=>{
 exitDemo.disabled=true
 try{
 const r=await fetch(location.pathname,{method:'POST',headers:{'Content-Type':'application/json'},body:'{"logout":true}'})
 if(r.ok || r.status===401){location.replace(location.pathname);return}
 }catch{}
 exitDemo.textContent='Sign out failed · Retry';exitDemo.disabled=false
}
addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
</script>
"""


def digest(value):
    return sha256(value.encode()).hexdigest()


def reply(status, body="", html=False, cookie=None, age=0):
    nonce = secrets.token_hex(16)
    headers = {
        "Content-Type": ("text/html" if html else "application/json") + "; charset=utf-8",
        "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
        "Strict-Transport-Security": "max-age=31536000",
        "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
        "Content-Security-Policy": f"default-src 'none'; script-src 'nonce-{nonce}'; "
                                   "style-src 'unsafe-inline'; connect-src 'self'; form-action 'none'; "
                                   "base-uri 'none'; frame-ancestors 'none'",
    }
    if html:
        body = body.replace("<script>", f'<script nonce="{nonce}">')
    if cookie is not None:
        headers["Set-Cookie"] = (f"{COOKIE}={cookie}; Path=/; Secure; HttpOnly; "
                                 f"SameSite=Strict; Max-Age={age}")
    return {"statusCode": status, "headers": headers, "body": body}


def update(condition, expression, values):
    db = boto3.client("dynamodb", config=CONFIG)
    try:
        db.update_item(TableName=os.environ["TABLE"], Key=KEY,
                       UpdateExpression=expression, ConditionExpression=condition,
                       ExpressionAttributeValues=values)
        return True
    except ClientError as error:
        if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise


def mobile(payload):
    api = boto3.client("lambda", config=CONFIG)
    result = api.invoke(FunctionName="connect-demos-junior-mobile", Payload=json.dumps(payload).encode())
    if "FunctionError" in result:
        raise ValueError("Mobile unavailable")
    return json.load(result["Payload"])


def handle(event):
    now = int(time.time())
    end = int(datetime.fromisoformat(os.environ["EXPIRES_AT"]).timestamp())
    if now >= end:
        return reply(410, "Demo expired", True, "")
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    host = os.environ["HOST"]
    if headers.get("host") != host or event.get("queryStringParameters"):
        return reply(400)
    method = event["httpMethod"]
    values = {":now": {"N": str(now)}}
    if method == "POST":
        if headers.get("origin") != "https://" + host or headers.get("content-type") != "application/json":
            return reply(403)
        raw = event.get("body") or ""
        if len(raw) > 96 or event.get("isBase64Encoded"):
            return reply(400)
        try:
            data = json.loads(raw)
        except ValueError:
            return reply(400)
        if type(data) is not dict or len(data) != 1:
            return reply(400)
        if "code" in data:
            code = data["code"]
            if not isinstance(code, str) or not re.fullmatch("[A-Z2-7]{16}", code):
                return reply(401)
            token = secrets.token_urlsafe(32)
            age = min(900, end - now)
            values.update({":code": {"S": digest(code)}, ":sid": {"S": digest(token)},
                           ":end": {"N": str(now + age)}, ":quota": {"N": "40"}})
            ok = update("codeHash = :code AND expiresAt > :now",
                        "SET sessionHash=:sid, expiresAt=:end, remainingCalls=:quota REMOVE codeHash",
                        values)
            return reply(200, "{}", cookie=token, age=age) if ok else reply(401)
        logout = data.get("logout") is True
        if not logout and data.get("fixture") not in ("matching", "other", "cropped", "old"):
            return reply(400)
    elif method == "GET":
        logout = False
        data = {"page": "home"}
    else:
        return reply(405)

    cookies = SimpleCookie()
    try:
        cookies.load(headers.get("cookie", ""))
    except CookieError:
        return reply(400)
    token = cookies[COOKIE].value if COOKIE in cookies else ""
    valid = False
    if re.fullmatch("[A-Za-z0-9_-]{43}", token):
        values[":sid"] = {"S": digest(token)}
        condition = "sessionHash = :sid AND expiresAt > :now"
        if logout:
            valid = update(condition, "SET expiresAt=:now REMOVE sessionHash", values)
        else:
            values[":one"] = {"N": "1"}
            valid = update(condition + " AND remainingCalls >= :one",
                           "SET remainingCalls=remainingCalls-:one", values)
    if not valid:
        return reply(200, LOGIN, True, "") if method == "GET" else reply(401, cookie="")
    if logout:
        return reply(200, "{}", cookie="")
    result = mobile(data)
    if method == "GET":
        page = result["html"]
        if "fetch('/check'," not in page:
            return reply(503)
        page = page.replace("fetch('/check',", "fetch(location.pathname,")
        page = page.replace("if(!r.ok)", "if(r.status===401){location.reload();return} if(!r.ok)")
        response = reply(200, page.replace("</main>", SIGN_OUT + "</main>"), True)
        response["headers"]["Permissions-Policy"] = "camera=(), microphone=(self), geolocation=()"
        return response
    if result.get("policy") != "v1" or result.get("outcome") not in (
            "retake", "replace", "review", "address_complete"):
        return reply(503)
    return reply(200, json.dumps({k: result[k] for k in ("message", "policy", "outcome")}))


def handler(event, context):
    try:
        response = handle(event)
    except Exception as error:
        response = reply(503)
        # Class name only. Messages can carry request values or identifiers.
        print(json.dumps({"event": "junior.hosting.error", "type": type(error).__name__}))
    print(json.dumps({"event": "junior.hosting", "status": response["statusCode"]}))
    return response
