# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

import base64
import importlib
import json
import os
import sys
import types
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[5]


def _set_required_env():
    os.environ.setdefault("REGION", "us-phoenix-1")
    os.environ.setdefault("TASK_QUEUE_SERVICE", "SQS")
    os.environ.setdefault("TASK_QUEUE_CONFIG", "{'priorities':1}")
    os.environ.setdefault("TASKS_QUEUE_NAME", "dummy-queue")
    os.environ.setdefault("STATE_TABLE_SERVICE", "DYNAMODB")
    os.environ.setdefault("STATE_TABLE_CONFIG", "{}")
    os.environ.setdefault("STATE_TABLE_NAME", "dummy-table")
    os.environ.setdefault("METRICS_ARE_ENABLED", "0")
    os.environ.setdefault(
        "METRICS_SUBMIT_TASKS_LAMBDA_CONNECTION_STRING", "influxdb 8086 db submit_tasks"
    )
    os.environ.setdefault(
        "METRICS_GET_RESULTS_LAMBDA_CONNECTION_STRING", "influxdb 8086 db get_results"
    )
    os.environ.setdefault("METRICS_GRAFANA_PRIVATE_IP", "127.0.0.1")
    os.environ.setdefault("TASK_INPUT_PASSED_VIA_EXTERNAL_STORAGE", "0")
    os.environ.setdefault("GRID_STORAGE_SERVICE", "S3")
    os.environ.setdefault("S3_BUCKET", "dummy-bucket")
    os.environ.setdefault("REDIS_URL", "redis://dummy")
    os.environ.setdefault("REDIS_PASSWORD", "")


def _install_stubs():
    api_pkg = types.ModuleType("api")
    api_pkg.__path__ = []  # Mark as package for submodule imports.
    sys.modules["api"] = api_pkg

    utils_perf = types.ModuleType("utils.performance_tracker")

    class _NoOpCounter:
        def __init__(self, *_args, **_kwargs):
            return

        def increment(self, *_args, **_kwargs):
            return

    class _NoOpPerfTracker:
        def add_metric_sample(self, *_args, **_kwargs):
            return

        def submit_measurements(self):
            return

    def _perf_tracker_initializer(*_args, **_kwargs):
        return _NoOpPerfTracker()

    utils_perf.EventsCounter = _NoOpCounter
    utils_perf.performance_tracker_initializer = _perf_tracker_initializer
    sys.modules["utils.performance_tracker"] = utils_perf

    queue_mod = types.ModuleType("api.queue_manager")

    class _Queue:
        def send_messages(self, message_bodies, message_attributes=None):
            return {"Successful": message_bodies, "Failed": None}

    def _queue_manager(*_args, **_kwargs):
        return _Queue()

    queue_mod.queue_manager = _queue_manager
    sys.modules["api.queue_manager"] = queue_mod
    api_pkg.queue_manager = queue_mod

    state_mod = types.ModuleType("api.state_table_manager")

    class _StateTable:
        def batch_write(self, *_args, **_kwargs):
            return

        def make_task_state_from_session_id(self, state, session_id):
            return f"{state}{session_id}"

        def get_tasks_by_state(self, *_args, **_kwargs):
            return {"Items": []}

        def update_task_status_to_cancelled(self, *_args, **_kwargs):
            return

    def _state_manager(*_args, **_kwargs):
        return _StateTable()

    state_mod.state_table_manager = _state_manager
    sys.modules["api.state_table_manager"] = state_mod
    api_pkg.state_table_manager = state_mod

    in_out_mod = types.ModuleType("api.in_out_manager")

    class _InOut:
        def get_payload_to_utf8_string(self, session_id):
            return session_id

    def _in_out_manager(*_args, **_kwargs):
        return _InOut()

    in_out_mod.in_out_manager = _in_out_manager
    sys.modules["api.in_out_manager"] = in_out_mod
    api_pkg.in_out_manager = in_out_mod


def _import_runtime_modules():
    root = _repo_root()
    lambda_root = root / "source" / "control_plane" / "python" / "lambda"
    utils_root = root / "source" / "client" / "python" / "utils"

    if str(lambda_root) not in sys.path:
        sys.path.insert(0, str(lambda_root))
    if str(utils_root) not in sys.path:
        sys.path.insert(0, str(utils_root))

    for module_name in [
        "submit_tasks.submit_tasks",
        "get_results.get_results",
        "cancel_tasks.cancel_tasks",
        "http_control_plane_adapter",
    ]:
        if module_name in sys.modules:
            del sys.modules[module_name]

    submit_tasks = importlib.import_module("submit_tasks.submit_tasks")
    get_results = importlib.import_module("get_results.get_results")
    cancel_tasks = importlib.import_module("cancel_tasks.cancel_tasks")
    adapter = importlib.import_module("http_control_plane_adapter")

    return submit_tasks, get_results, cancel_tasks, adapter


def _load_modules_under_test():
    _set_required_env()
    _install_stubs()
    return _import_runtime_modules()


def test_submit_extract_submission_event_direct_payload():
    submit_tasks, _, _, _ = _load_modules_under_test()
    event = {"session_id": "session-1", "tasks_list": {"tasks": ["task-1"]}}
    assert submit_tasks._extract_submission_event(event) == event


def test_submit_extract_submission_event_query_payload():
    submit_tasks, _, _, _ = _load_modules_under_test()
    payload = {"session_id": "session-2", "tasks_list": {"tasks": ["task-2"]}}
    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8")).decode(
        "utf-8"
    )
    event = {"queryStringParameters": {"submission_content": encoded}}
    assert submit_tasks._extract_submission_event(event) == payload


def test_submit_extract_submission_event_from_json_body():
    submit_tasks, _, _, _ = _load_modules_under_test()
    payload = {"session_id": "session-body", "tasks_list": {"tasks": ["task-body"]}}
    event = {"body": json.dumps(payload)}
    assert submit_tasks._extract_submission_event(event) == payload


def test_submit_extract_submission_event_from_data_wrapper():
    submit_tasks, _, _, _ = _load_modules_under_test()
    payload = {"session_id": "session-data", "tasks_list": {"tasks": ["task-data"]}}
    event = {"data": json.dumps(payload)}
    assert submit_tasks._extract_submission_event(event) == payload


def test_submit_extract_submission_event_rejects_non_object_event():
    submit_tasks, _, _, _ = _load_modules_under_test()
    try:
        submit_tasks._extract_submission_event("not-an-object")
        assert False, "expected exception for invalid event type"
    except Exception as exc:
        assert "event must be a JSON object" in str(exc)


def test_get_results_extracts_session_id_from_http_body():
    _, get_results, _, _ = _load_modules_under_test()
    event = {"body": json.dumps({"session_id": "session-3"})}
    assert get_results.get_session_id_from_event(event) == "session-3"


def test_get_results_extracts_session_id_from_data_wrapper():
    _, get_results, _, _ = _load_modules_under_test()
    event = {"data": json.dumps({"session_id": "session-3-data"})}
    assert get_results.get_session_id_from_event(event) == "session-3-data"


def test_cancel_extracts_session_ids_from_http_body():
    _, _, cancel_tasks, _ = _load_modules_under_test()
    event = {"body": {"session_ids_to_cancel": ["session-4", "session-5"]}}
    assert cancel_tasks.get_session_id_from_event(event) == ["session-4", "session-5"]


def test_cancel_extracts_session_ids_from_data_wrapper():
    _, _, cancel_tasks, _ = _load_modules_under_test()
    event = {"data": json.dumps({"session_ids_to_cancel": ["session-data"]})}
    assert cancel_tasks.get_session_id_from_event(event) == ["session-data"]


def test_get_results_rejects_non_object_event():
    _, get_results, _, _ = _load_modules_under_test()
    try:
        get_results.get_session_id_from_event("invalid")
        assert False, "expected exception for invalid event type"
    except Exception as exc:
        assert "Unsupported request shape" in str(exc)


def test_cancel_rejects_non_object_event():
    _, _, cancel_tasks, _ = _load_modules_under_test()
    try:
        cancel_tasks.get_session_id_from_event("invalid")
        assert False, "expected exception for invalid event type"
    except Exception as exc:
        assert "Unsupported request shape" in str(exc)


def test_http_adapter_routes_cancel_to_handler():
    _, _, _, adapter = _load_modules_under_test()

    response = adapter.dispatch_http_request(
        path="/cancel",
        method="POST",
        body={"session_ids_to_cancel": ["session-6"]},
    )
    assert response["statusCode"] == 200


def test_http_adapter_rejects_invalid_method():
    _, _, _, adapter = _load_modules_under_test()

    response = adapter.dispatch_http_request(path="/cancel", method="GET", body={})
    assert response["statusCode"] == 405


def test_http_adapter_rejects_unknown_path():
    _, _, _, adapter = _load_modules_under_test()

    response = adapter.dispatch_http_request(path="/unknown", method="POST", body={})
    assert response["statusCode"] == 404
