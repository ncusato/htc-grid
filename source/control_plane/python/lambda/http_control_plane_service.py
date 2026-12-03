# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from http_control_plane_adapter import dispatch_http_request


def _extract_request_body(raw_body: bytes):
    if not raw_body:
        return None

    decoded = raw_body.decode("utf-8")
    try:
        return json.loads(decoded)
    except Exception:
        return decoded


class ControlPlaneHttpHandler(BaseHTTPRequestHandler):
    def _dispatch(self, method: str):
        parsed = urlsplit(self.path)
        query_params = {k: v[-1] for k, v in parse_qs(parsed.query).items()}

        content_len = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(content_len) if content_len > 0 else b""
        body = _extract_request_body(raw_body)

        response = dispatch_http_request(
            path=parsed.path,
            method=method,
            query_params=query_params if query_params else None,
            body=body,
        )

        response_status = int(response.get("statusCode", 500))
        response_body = response.get("body", "")
        if not isinstance(response_body, str):
            response_body = json.dumps(response_body)

        encoded_body = response_body.encode("utf-8")
        self.send_response(response_status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded_body)))
        self.end_headers()
        self.wfile.write(encoded_body)

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def log_message(self, *_args):
        # Keep service logs focused on handler-level output.
        return


def main():
    host = os.environ.get("HTC_GRID_CONTROL_PLANE_HOST", "0.0.0.0")
    port = int(os.environ.get("HTC_GRID_CONTROL_PLANE_PORT", "8080"))
    server = ThreadingHTTPServer((host, port), ControlPlaneHttpHandler)
    print(f"Starting HTC-Grid control-plane service at http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
