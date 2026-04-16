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
