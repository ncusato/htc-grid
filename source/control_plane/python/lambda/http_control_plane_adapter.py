# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

import json
from typing import Any, Optional, Tuple

from cancel_tasks.cancel_tasks import lambda_handler as cancel_tasks_handler
from get_results.get_results import lambda_handler as get_results_handler
from submit_tasks.submit_tasks import lambda_handler as submit_tasks_handler

_ROUTE_TO_HANDLER = {
    "/submit": submit_tasks_handler,
    "/result": get_results_handler,
    "/cancel": cancel_tasks_handler,
}

_ROUTE_TO_METHODS = {
    "/submit": {"POST"},
    "/result": {"GET", "POST"},
    "/cancel": {"POST"},
}

_DIRECT_EVENT_KEYS = {"tasks_list", "session_id", "session_ids_to_cancel"}


def _build_event(query_params: Optional[dict], body: Any) -> dict:
    event: dict = {}
    if query_params is not None:
        event["queryStringParameters"] = query_params
        return event

    if isinstance(body, dict) and any(k in body for k in _DIRECT_EVENT_KEYS):
        return body

    if body is not None:
        event["body"] = body

    return event


def _json_error_response(status_code: int, message: str) -> dict:
    return {
        "statusCode": status_code,
        "body": json.dumps({"message": message}),
    }


def dispatch_http_request(
    path: str,
    method: str,
    query_params: Optional[dict] = None,
    body: Any = None,
) -> dict:
    normalized_path = (path or "").split("?")[0]
    normalized_method = (method or "GET").upper()

    if normalized_path not in _ROUTE_TO_HANDLER:
        return _json_error_response(404, "Unsupported path")

    allowed_methods = _ROUTE_TO_METHODS[normalized_path]
    if normalized_method not in allowed_methods:
        return _json_error_response(405, "Unsupported method")

    event = _build_event(query_params=query_params, body=body)
    return _ROUTE_TO_HANDLER[normalized_path](event=event, context=None)


def parse_http_request(
    path_with_query: str, method: str, query_params: Optional[dict], body: Any
) -> Tuple[str, str, Optional[dict], Any]:
    parsed_path = (path_with_query or "").split("?")[0]
    return parsed_path, (method or "GET").upper(), query_params, body
