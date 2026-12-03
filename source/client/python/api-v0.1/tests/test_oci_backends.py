# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

import os
import sys

import pytest
from moto import mock_s3
from moto.s3.responses import DEFAULT_REGION_NAME
import boto3

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from api.in_out_manager import in_out_manager  # noqa: E402
from api.queue_manager import queue_manager  # noqa: E402
from api.state_table_manager import state_table_manager  # noqa: E402
from utils.task_queue_common import TaskQueueException  # noqa: E402
from utils.state_table_common import StateTableException  # noqa: E402
from api.state_table_oci_nosql import StateTableOCINoSQL  # noqa: E402


def test_in_out_manager_can_select_oci_object_storage_with_custom_resource():
    with mock_s3():
        mock_s3_resource = boto3.resource("s3", region_name=DEFAULT_REGION_NAME)
        mock_s3_resource.create_bucket(Bucket="test-bucket")

        inout = in_out_manager(
            grid_storage_service="OCI_OBJECT_STORAGE",
            s3_bucket="test-bucket",
            redis_url="",
            redis_password="",
            s3_region=DEFAULT_REGION_NAME,
            s3_custom_resource=mock_s3_resource,
        )

        inout.put_output_from_bytes("task-1", b"aGVsbG8=")
        result = inout.get_output_to_bytes("task-1")
        assert result == b"aGVsbG8="


def test_queue_manager_oci_requires_oci_sdk():
    try:
        queue_manager(
            task_queue_service="OCI_QUEUE",
            task_queue_config="{'priorities':1}",
            tasks_queue_name="ocid1.queue.oc1..example",
            region="us-phoenix-1",
        )
    except TaskQueueException as exc:
        assert "OCI Python SDK" in str(exc)


def test_state_table_manager_oci_requires_oci_sdk():
    try:
        state_table = state_table_manager(
            state_table_service="OCI_NOSQL",
            state_table_config="{}",
            tasks_state_table_name="htc_tasks_state_table",
            region="us-phoenix-1",
        )
        with pytest.raises(StateTableException):
            state_table.get_tasks_by_state("session-1", "pending")
    except StateTableException as exc:
        assert "OCI Python SDK" in str(exc) or "compartment_id" in str(exc)


class _ConflictOnce:
    def __init__(self):
        self.calls = 0

    def __call__(self, _row, if_match=None):
        self.calls += 1
        if self.calls == 1:
            raise StateTableException(
                Exception("412"),
                "Conditional update failed due to concurrent row modification",
                caused_by_condition=True,
            )
        return None


def _new_state_table_for_logic_tests():
    table = StateTableOCINoSQL.__new__(StateTableOCINoSQL)
    table.MAX_CONDITIONAL_UPDATE_RETRIES = 3
    return table


def test_oci_state_table_conditional_update_retries_on_conflict():
    table = _new_state_table_for_logic_tests()
    seq = {"n": 0}

    def fake_get(_task_id, consistent_read=False):
        seq["n"] += 1
        return {"task_status": "processing1", "task_owner": "agent-a"}, f"etag-{seq['n']}"

    table._get_task_by_id_with_etag = fake_get
    conflict_once = _ConflictOnce()
    table._upsert_row = conflict_once

    result = table._conditional_update(
        task_id="session_1",
        validate_fn=lambda row: row["task_status"] == "processing1",
        mutate_fn=lambda row: row,
        failed_condition_message="bad state",
    )
    assert result is True
    assert conflict_once.calls == 2


def test_oci_state_table_conditional_update_fails_when_condition_invalid():
    table = _new_state_table_for_logic_tests()
    table._get_task_by_id_with_etag = (
        lambda _task_id, consistent_read=False: (
            {"task_status": "finished1", "task_owner": "agent-a"},
            "etag-1",
        )
    )
    table._upsert_row = lambda _row, if_match=None: None

    with pytest.raises(StateTableException) as exc:
        table._conditional_update(
            task_id="session_1",
            validate_fn=lambda row: row["task_status"] == "processing1",
            mutate_fn=lambda row: row,
            failed_condition_message="bad state",
        )
    assert exc.value.caused_by_condition
    assert "bad state" in str(exc.value)


def test_oci_state_table_conditional_update_exhausts_retries():
    table = _new_state_table_for_logic_tests()
    table.MAX_CONDITIONAL_UPDATE_RETRIES = 2
    table._get_task_by_id_with_etag = (
        lambda _task_id, consistent_read=False: (
            {"task_status": "processing1", "task_owner": "agent-a"},
            "etag-1",
        )
    )

    def always_conflict(_row, if_match=None):
        raise StateTableException(
            Exception("412"),
            "Conditional update failed due to concurrent row modification",
            caused_by_condition=True,
        )

    table._upsert_row = always_conflict

    with pytest.raises(StateTableException) as exc:
        table._conditional_update(
            task_id="session_1",
            validate_fn=lambda row: True,
            mutate_fn=lambda row: row,
            failed_condition_message="bad state",
        )
    assert exc.value.caused_by_condition
    assert "Exceeded conditional update retries" in str(exc.value)
