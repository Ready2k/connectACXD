"""Loopback-only, single-use Junior audio client. Default mode never contacts AWS."""
import argparse
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import threading
import time
from uuid import uuid4

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from .config import require
from .voice import audio_request
from .voice_verify import verify

HOST = "127.0.0.1:8788"
ORIGIN = "http://" + HOST


class Call:
    def __init__(self, connect, instance, flow, expires, receipt):
        self.connect, self.instance, self.flow = connect, instance, flow
        self.deadline = min(expires - 120, time.time() + 300)
        self.receipt = receipt
        self.lock = threading.Lock()
        self.used = False
        self.contact = None

    def ready(self):
        return not self.used and not self.receipt.exists() and time.time() < self.deadline

    def start(self):
        with self.lock:
            require(self.ready(), "Call unavailable")
            self.used = True
            request = audio_request(self.instance, self.flow, str(uuid4()))
            with self.receipt.open("x") as file:
                json.dump({"attempt": request["ClientToken"], "time": int(time.time())}, file)
            result = self.connect.start_web_rtc_contact(**request)
            self.contact = result["ContactId"]
            timer = threading.Timer(90, self.stop)
            timer.daemon = True
            timer.start()
            data = result["ConnectionData"]
            return {key: data[key] for key in ("Meeting", "Attendee")}

    def stop(self):
        with self.lock:
            self.used = True
            if not self.contact:
                return
            try:
                self.connect.stop_contact(InstanceId=self.instance, ContactId=self.contact)
            except ClientError as exc:
                if exc.response["Error"]["Code"] != "ContactNotFoundException":
                    print("Stop unconfirmed. Check the contact in Connect.", flush=True)
                    return
            self.contact = None


def live():
    target = json.loads(Path(".release/target.local.json").read_text())
    os.environ["AWS_CONFIG_FILE"] = str(Path.home() / ".aws/connect-acxd-laptop.config")
    session = boto3.Session(profile_name="connect-acxd-laptop-tester", region_name=target["region"])
    settings = Config(ignore_configured_endpoint_urls=True, connect_timeout=4, read_timeout=10,
                      retries={"total_max_attempts": 1})
    def client(service):
        return session.client(service, config=settings)
    arn = client("sts").get_caller_identity()["Arn"]
    require(arn.startswith(f"arn:aws:sts::{target['account']}:assumed-role/AWSReservedSSO_ConnectACXDJuniorLaptopTester_"),
            "Unexpected role")
    stack = client("cloudformation").describe_stacks(StackName="connect-demos-junior-laptop")["Stacks"][0]
    connect = client("connect")
    flow, content = verify(target, stack, connect, "laptop")
    require(any(a["Type"] in ("ConnectParticipantWithLexBot", "TransferContactToQueue")
                for a in content["Actions"]), "No conversation destination")
    return Call(connect, target["instance"].split("/")[-1], flow.split("/")[-1],
                datetime.fromisoformat(target["expires_utc"]).timestamp(),
                Path(".release/laptop-attempt.local.json"))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, body=b"{}", mime="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Permissions-Policy", "camera=(), microphone=(self), display-capture=()")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; "
                         "style-src 'unsafe-inline'; media-src 'self' blob:; frame-ancestors 'none'; "
                         "connect-src 'self' https://*.chime.aws wss://*.chime.aws; worker-src blob:")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") != HOST:
            return self.reply(403)
        if self.path == "/":
            return self.reply(200, self.server.html, "text/html; charset=utf-8")
        if self.path == "/client.js":
            return self.reply(200, self.server.script, "text/javascript")
        if self.path == "/ready" and self.server.call and self.server.call.ready():
            return self.reply(200)
        self.reply(404)

    def do_POST(self):
        if (self.headers.get("Host") != HOST or self.headers.get("Origin") != ORIGIN
                or self.headers.get("X-Junior") != "call" or self.headers.get("Content-Length") != "0"
                or "Transfer-Encoding" in self.headers or not self.server.call):
            return self.reply(403)
        try:
            if self.path == "/stop":
                self.server.call.stop()
                return self.reply(200)
            if self.path == "/start":
                return self.reply(200, json.dumps(self.server.call.start()).encode())
            self.reply(404)
        except Exception:
            self.server.call.stop()
            self.reply(503)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    with ThreadingHTTPServer(("127.0.0.1", 8788), Handler) as server:
        server.html = Path("infra/junior/laptop/index.html").read_bytes()
        server.script = Path(".release/laptop-client.js").read_bytes()
        server.call = live() if args.live else None
        print(ORIGIN, "single call" if server.call else "preview", flush=True)
        try:
            server.serve_forever()
        finally:
            if server.call:
                server.call.stop()
