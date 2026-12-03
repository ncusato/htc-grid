# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

import json
import os
import pathlib
import sys

from fdk import response


def _ensure_import_paths():
    current = pathlib.Path(__file__).resolve()
    control_plane_python = current.parents[1]
    repo_root = current.parents[4]
    lambda_root = control_plane_python / "lambda"
    client_api_root = repo_root / "source" / "client" / "python" / "api-v0.1"
    client_utils_root = repo_root / "source" / "client" / "python" / "utils"

    for p in [lambda_root, client_api_root, client_utils_root]:
        p_str = str(p)
        if p_str not in sys.path:
            sys.path.insert(0, p_str)


def _parse_data_bytes(data):
    if data is None:
        return None

    raw = data.getvalue() if hasattr(data, "getvalue") else data
    if raw is None:
        return None

    if isinstance(raw, bytes):
        decoded = raw.decode("utf-8")
    else:
        decoded = str(raw)

    if decoded == "":
        return None

    try:
        return json.loads(decoded)
    except Exception:
        return decoded


def _extract_query_param(ctx, key):
    if ctx is None:
        return None

    request_url = None
    try:
        request_url = ctx.RequestURL()
    except Exception:
        request_url = None

    if request_url is None:
        return None

    try:
        from urllib.parse import parse_qs, urlsplit

        parsed = urlsplit(request_url)
        query_map = parse_qs(parsed.query)
        values = query_map.get(key)
        return values[-1] if values else None
    except Exception:
        return None


def normalize_event(ctx, data):
    parsed_data = _parse_data_bytes(data)
    submission_content = _extract_query_param(ctx, "submission_content")
    if submission_content is not None:
        return {"queryStringParameters": {"submission_content": submission_content}}

    if isinstance(parsed_data, dict):
        return parsed_data

    if parsed_data is None:
        return {}

    return {"body": parsed_data}


def to_fdk_response(ctx, handler_result):
    status_code = int(handler_result.get("statusCode", 500))
    body = handler_result.get("body", "")
    if not isinstance(body, str):
        body = json.dumps(body)

    return response.Response(
        ctx,
        response_data=body,
        headers={"Content-Type": "application/json"},
        status_code=status_code,
    )


def ensure_region_env():
    # The existing handlers read REGION at import time.
    os.environ.setdefault("REGION", os.environ.get("OCI_RESOURCE_PRINCIPAL_REGION", "us-phoenix-1"))
