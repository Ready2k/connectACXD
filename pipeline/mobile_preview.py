"""Loopback-only demo. Default to local HTML with the deployed Stage 5 rules."""
import argparse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path

import boto3
from botocore.config import Config

from .config import require, validate

HOST = "127.0.0.1:8765"
FIXTURES = ("cropped", "old", "other", "matching")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--deployed", action="store_true")
    args = parser.parse_args()
    c = json.loads(Path(".release/target.local.json").read_text())
    validate(c, stage="mobile")
    stage = "mobile" if args.deployed else "app"
    session = boto3.Session(profile_name=f"connect-acxd-{stage}-tester", region_name=c["region"])
    settings = Config(ignore_configured_endpoint_urls=True, retries={"total_max_attempts": 1},
                      connect_timeout=3, read_timeout=12)
    caller = session.client("sts", config=settings).get_caller_identity()["Arn"]
    prefix = f"arn:aws:sts::{c['account']}:assumed-role/AWSReservedSSO_ConnectACXDJunior{stage.title()}Tester_"
    require(caller.startswith(prefix), "Unexpected tester")
    api = session.client("lambda", config=settings)
    function = "mobile" if args.deployed else "document-rules"
    arn = f"arn:aws:lambda:{c['region']}:{c['account']}:function:connect-demos-junior-{function}"
    expiry = datetime.fromisoformat(c["expires_utc"])
    remaining = 40

    def invoke(event):
        nonlocal remaining
        require(remaining > 0 and datetime.now(timezone.utc) < expiry, "Demo limit reached")
        remaining -= 1
        response = api.invoke(FunctionName=arn, Payload=json.dumps(event).encode())
        require("FunctionError" not in response, "Service unavailable")
        return json.load(response["Payload"])

    page = Path("infra/junior/mobile/index.html").read_text()
    if args.deployed:
        require(invoke({"page": "home"})["html"] == page, "Mobile release differs")

    class Preview(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, status, data="", kind="application/json"):
            body = data.encode()
            self.send_response(status)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; "
                             "style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path != "/" or self.headers.get("Host") != HOST:
                return self.reply(404)
            if datetime.now(timezone.utc) >= expiry:
                return self.reply(410)
            self.reply(200, page, "text/html")

        def do_POST(self):
            if (self.headers.get("Origin") != "http://" + HOST or self.headers.get("Host") != HOST
                    or self.path != "/check" or self.headers.get("Content-Type") != "application/json"):
                return self.reply(403)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                require(0 < size <= 64, "Invalid size")
                event = json.loads(self.rfile.read(size))
                require(event in [{"fixture": f} for f in FIXTURES], "Invalid sample")
            except (ValueError, UnicodeError):
                return self.reply(400)
            try:
                result = invoke(event)
                require(result.get("outcome") in ("retake", "replace", "review", "address_complete")
                        and result.get("policy") == "v1" and isinstance(result.get("message"), str),
                        "Unexpected response")
                self.reply(200, json.dumps({k: result[k] for k in ("policy", "outcome", "message")}))
            except Exception:
                self.reply(503)

    with HTTPServer(("127.0.0.1", 8765), Preview) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
