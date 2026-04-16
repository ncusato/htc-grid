# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

import logging
import traceback

from utils.task_queue_common import TaskQueueException


logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(filename)s - %(funcName)s  - %(lineno)d - %(message)s",
    datefmt="%H:%M:%S",
    level=logging.INFO,
)


class QueueOCI:
    """OCI Queue backend.

    The implementation uses lazy OCI SDK imports so existing AWS deployments
    are not impacted when OCI SDK dependencies are not installed.
    """

    def __init__(self, endpoint, queue_name, region):
        self.endpoint = endpoint
        self.queue_name = queue_name
        self.region = region
        self._client = None
        self._queue_id = None
        logging.info(
            "Initializing QueueOCI endpoint=%s queue=%s region=%s",
            endpoint,
            queue_name,
            region,
        )
        self._init_client()

    def _init_client(self):
        try:
            import oci
        except Exception as e:
            msg = (
                "QueueOCI requires OCI Python SDK. Install package `oci` to use "
                "task_queue_service=OCI_QUEUE."
            )
            raise TaskQueueException(e, msg, traceback.format_exc())

        try:
            config = oci.config.from_file()
            self._client = oci.queue.QueueClient(
                config=config, service_endpoint=self.endpoint
            )
            self._queue_id = self.queue_name
        except Exception as e:
            msg = (
                f"QueueOCI initialization failed for queue_name [{self.queue_name}] "
                f"region [{self.region}] endpoint [{self.endpoint}]"
            )
            raise TaskQueueException(e, msg, traceback.format_exc())

    def send_messages(self, message_bodies=None, message_attributes=None):
        if message_bodies is None:
            message_bodies = []
        if message_attributes is None:
            message_attributes = {}

        try:
            import oci

            messages = [
                oci.queue.models.PutMessagesDetailsEntry(content=entry["MessageBody"])
                for entry in message_bodies
            ]
            details = oci.queue.models.PutMessagesDetails(messages=messages)
            response = self._client.put_messages(self._queue_id, details)
            return {"Successful": response.data.messages, "Failed": []}
        except Exception as e:
            msg = f"QueueOCI failed to send {len(message_bodies)} messages"
            raise TaskQueueException(e, msg, traceback.format_exc())

    def receive_message(self, wait_time_sec=10):
        try:
            response = self._client.get_messages(
                self._queue_id, timeout_in_seconds=wait_time_sec, limit=1
            )
            messages = response.data.messages
            if not messages:
                return {}
            message = messages[0]
            return {
                "body": message.content,
                "properties": {"message_handle_id": message.receipt},
            }
        except Exception as e:
            msg = "QueueOCI failed to receive a message"
            raise TaskQueueException(e, msg, traceback.format_exc())

    def delete_message(self, message_handle_id, task_priority=None):
        try:
            self._client.delete_message(self._queue_id, message_handle_id)
        except Exception as e:
            msg = f"QueueOCI failed to delete message by handle id {message_handle_id}"
            raise TaskQueueException(e, msg, traceback.format_exc())

    def change_visibility(
        self, message_handle_id, visibility_timeout_sec, task_priority=None
    ):
        try:
            self._client.update_message(
                self._queue_id,
                message_handle_id,
                visibility_in_seconds=visibility_timeout_sec,
            )
        except Exception as e:
            msg = (
                "QueueOCI failed to change visibility "
                f"for message handle id {message_handle_id}"
            )
            raise TaskQueueException(e, msg, traceback.format_exc())

    def get_queue_length(self):
        try:
            stats = self._client.get_stats(self._queue_id).data
            return int(getattr(stats, "visible_messages", 0))
        except Exception as e:
            msg = "QueueOCI failed to retrieve queue length"
            raise TaskQueueException(e, msg, traceback.format_exc())
