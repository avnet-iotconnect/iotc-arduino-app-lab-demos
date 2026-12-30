#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (C) 2026 Avnet
"""Runs the portal on this PC, to try the pages before deploying the Lambda.

  IOTC_SOLUTION_KEY=... IOTC_ADMIN_USER=... IOTC_ADMIN_PASS=... EVENT_CODE=... HOST_KEY=... \\
    python local_server.py [port]          then open http://127.0.0.1:8090/ and http://127.0.0.1:8090/fleet

It turns each request into the event API Gateway (HTTP API, payload v2) gives the Lambda. With IOTC_SOLUTION_KEY
in the environment the Lambda code reads its credentials from there and does not use AWS.
"""
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from lambda_function import lambda_handler


class Handler(BaseHTTPRequestHandler):
    def _handle(self):
        url = urllib.parse.urlsplit(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        event = {"version": "2.0", "rawPath": url.path, "headers": dict(self.headers.items()),
                 "queryStringParameters": dict(urllib.parse.parse_qsl(url.query)) or None,
                 "requestContext": {"http": {"method": self.command, "path": url.path,
                                             "sourceIp": self.client_address[0]}, "stage": "$default"},
                 "body": self.rfile.read(length).decode("utf-8", "replace") if length else None,
                 "isBase64Encoded": False}
        out = lambda_handler(event, None)
        body = (out.get("body") or "").encode("utf-8")
        self.send_response(out["statusCode"])
        for k, v in (out.get("headers") or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_GET = do_POST = do_OPTIONS = _handle

    def log_message(self, fmt, *args):
        print("%s %s" % (self.command, self.path.split("?")[0]))


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8090
    print("Portal on http://127.0.0.1:%d/  (fleet view: /fleet)" % port)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
