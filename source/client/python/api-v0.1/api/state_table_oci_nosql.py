# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

import logging
import json
import hashlib
import random
import time
import copy

from utils.state_table_common import StateTableException
from utils.state_table_common import (
    TASK_STATE_CANCELLED,
    TASK_STATE_PENDING,
    TASK_STATE_FAILED,
    TASK_STATE_PROCESSING,
    TASK_STATE_FINISHED,
)


logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(filename)s - %(funcName)s  - %(lineno)d - %(message)s",
    datefmt="%H:%M:%S",
    level=logging.INFO,
)


class StateTableOCINoSQL:
    """OCI NoSQL backend.

    NOTE:
    Updates use an optimistic compare-and-swap loop with etag/if-match to
    handle concurrent writers and preserve expected state transitions.
    """

    def __init__(self, state_table_config, tasks_state_table_name, region=None):
        self.state_table_config = state_table_config
        self.tasks_state_table_name = tasks_state_table_name
        self.region = region
        self.config = {}
        self.compartment_id = None
        self._oci = None
        self._client = None
        self.MAX_WRITE_BATCHS_SIZE = 500
        self.RETRIEVE_EXPIRED_TASKS_LIMIT = 200
        self.MAX_STATE_PARTITIONS = 32
        self.MAX_CONDITIONAL_UPDATE_RETRIES = 3

        if state_table_config:
            try:
                self.config = json.loads(state_table_config)
            except Exception:
                self.config = {}
        self.compartment_id = self.config.get("compartment_id")
        logging.info(
            "Initializing StateTableOCINoSQL table=%s region=%s",
            tasks_state_table_name,
            region,
        )
        self._init_client()

    def _init_client(self):
        try:
            import oci
        except Exception as e:
            raise StateTableException(
                e,
                "StateTableOCINoSQL requires OCI Python SDK. Install package `oci` "
                "to use state_table_service=OCI_NOSQL.",
            )
        self._oci = oci

        try:
            config = oci.config.from_file()
            self._client = oci.nosql.NosqlClient(config=config)
        except Exception as e:
            raise StateTableException(
                e,
                "StateTableOCINoSQL failed to initialize OCI NoSQL client.",
            )

    def _not_implemented(self, method_name):
        raise StateTableException(
            NotImplementedError(f"{method_name} is not implemented yet"),
            "StateTableOCINoSQL backend initialization is complete, but method "
            f"`{method_name}` is not implemented yet.",
        )

    def batch_write(self, entries=None):
        if entries is None:
            entries = []
        tasks_batches = [
            entries[x : x + self.MAX_WRITE_BATCHS_SIZE]
            for x in range(0, len(entries), self.MAX_WRITE_BATCHS_SIZE)
        ]
        for batch in tasks_batches:
            for entry in batch:
                self._upsert_row(entry)

    def get_task_by_id(self, task_id, consistent_read=False):
        row, _ = self._get_task_by_id_with_etag(task_id, consistent_read)
        return row

    def _get_task_by_id_with_etag(self, task_id, consistent_read=False):
        try:
            response = self._client.get_row(
                self.tasks_state_table_name,
                [f"task_id:{task_id}"],
                compartment_id=self.compartment_id,
                consistency="ABSOLUTE" if consistent_read else "EVENTUAL",
            )
            row = response.data.value if response and response.data else None
            etag = response.headers.get("etag") if response and response.headers else None
            return row, etag
        except Exception as e:
            raise StateTableException(e, f"Failed to get row for task_id [{task_id}]")

    def update_task_status_to_failed(self, task_id):
        self.__finalize_tasks_state(task_id, TASK_STATE_FAILED)

    def update_task_status_to_cancelled(self, task_id):
        self.__finalize_tasks_state(task_id, TASK_STATE_CANCELLED)

    def query_expired_tasks(self):
        count = 0
        starting_state_id = random.randint(0, self.MAX_STATE_PARTITIONS - 1)
        while count < self.MAX_STATE_PARTITIONS:
            partition_to_check = self.__get_state_partition_at_index(
                starting_state_id % self.MAX_STATE_PARTITIONS
            )
            yield self.__get_expired_tasks_for_partition(partition_to_check)
            count += 1
            starting_state_id += 1

    def retry_task(self, task_id, new_retry_count):
        session_id = self.__get_session_id_from_task_id(task_id)
        expected_status = self.__make_task_state_from_session_id(
            TASK_STATE_PROCESSING, session_id
        )

        def validate(row):
            return row.get("task_status") == expected_status

        def mutate(row):
            row["task_owner"] = "None"
            row["task_status"] = self.__make_task_state_from_session_id(
                TASK_STATE_PENDING, session_id
            )
            row["retries"] = new_retry_count
            return row

        self._conditional_update(
            task_id=task_id,
            validate_fn=validate,
            mutate_fn=mutate,
            failed_condition_message="Task is no longer in processing state",
        )

    def claim_task_for_agent(
        self, task_id, queue_handle_id, agent_id, expiration_timestamp
    ):
        session_id = self.__get_session_id_from_task_id(task_id)
        expected_status = self.__make_task_state_from_session_id(
            TASK_STATE_PENDING, session_id
        )

        def validate(row):
            return (
                row.get("task_status") == expected_status
                and row.get("task_owner") == "None"
            )

        def mutate(row):
            row["task_owner"] = agent_id
            row["task_status"] = self.__make_task_state_from_session_id(
                TASK_STATE_PROCESSING, session_id
            )
            row["heartbeat_expiration_timestamp"] = expiration_timestamp
            row["sqs_handler_id"] = queue_handle_id
            return row

        return self._conditional_update(
            task_id=task_id,
            validate_fn=validate,
            mutate_fn=mutate,
            failed_condition_message="Could not acquire task due to state/owner mismatch",
        )

    def refresh_ttl_for_ongoing_task(self, task_id, agent_id, new_expirtaion_timestamp):
        session_id = self.__get_session_id_from_task_id(task_id)
        expected_status = self.__make_task_state_from_session_id(
            TASK_STATE_PROCESSING, session_id
        )

        def validate(row):
            return (
                row.get("task_status") == expected_status
                and row.get("task_owner") == agent_id
            )

        def mutate(row):
            row["heartbeat_expiration_timestamp"] = new_expirtaion_timestamp
            return row

        return self._conditional_update(
            task_id=task_id,
            validate_fn=validate,
            mutate_fn=mutate,
            failed_condition_message="Could not refresh TTL due to state/owner mismatch",
        )

    def update_task_status_to_finished(self, task_id, agent_id):
        session_id = self.__get_session_id_from_task_id(task_id)
        expected_status = self.__make_task_state_from_session_id(
            TASK_STATE_PROCESSING, session_id
        )

        def validate(row):
            return (
                row.get("task_status") == expected_status
                and row.get("task_owner") == agent_id
            )

        def mutate(row):
            row["task_status"] = self.__make_task_state_from_session_id(
                TASK_STATE_FINISHED, session_id
            )
            row["task_completion_timestamp"] = int(round(time.time() * 1000))
            return row

        return self._conditional_update(
            task_id=task_id,
            validate_fn=validate,
            mutate_fn=mutate,
            failed_condition_message="Could not set completion state due to state/owner mismatch",
        )

    def make_task_state_from_session_id(self, task_state, session_id):
        return self.__make_task_state_from_session_id(task_state, session_id)

    def get_tasks_by_state(self, session_id, task_status):
        statement = (
            f"SELECT * FROM {self.tasks_state_table_name} "
            "WHERE session_id = $session_id AND task_status = $task_status"
        )
        rows = self._query(
            statement=statement,
            variables={
                "$session_id": session_id,
                "$task_status": self.__make_task_state_from_session_id(
                    task_status, session_id
                ),
            },
        )
        return {"Items": rows}

    def _query(self, statement, variables=None):
        if variables is None:
            variables = {}
        if not self.compartment_id:
            raise StateTableException(
                Exception("Missing compartment_id"),
                "state_table_config for OCI_NOSQL must include compartment_id",
            )
        query_details = self._oci.nosql.models.QueryDetails(
            compartment_id=self.compartment_id,
            statement=statement,
            consistency=self._oci.nosql.models.QueryDetails.CONSISTENCY_EVENTUAL,
            variables=variables,
        )
        response = self._client.query(query_details=query_details)
        if response and response.data and response.data.items:
            return response.data.items
        return []

    def _upsert_row(self, value, if_match=None):
        details = self._oci.nosql.models.UpdateRowDetails(
            value=value,
            compartment_id=self.compartment_id,
        )
        kwargs = {}
        if if_match:
            kwargs["if_match"] = if_match
        try:
            self._client.update_row(self.tasks_state_table_name, details, **kwargs)
        except Exception as e:
            msg = str(e)
            if "412" in msg or "PreconditionFailed" in msg or "if-match" in msg.lower():
                raise StateTableException(
                    e,
                    "Conditional update failed due to concurrent row modification",
                    caused_by_condition=True,
                )
            raise

    def _conditional_update(self, task_id, validate_fn, mutate_fn, failed_condition_message):
        attempt = 0
        while attempt < self.MAX_CONDITIONAL_UPDATE_RETRIES:
            attempt += 1
            row, etag = self._get_task_by_id_with_etag(task_id, consistent_read=True)
            if row is None:
                raise StateTableException(
                    Exception("Task not found"), f"Task [{task_id}] not found"
                )

            if not validate_fn(row):
                raise StateTableException(
                    Exception("Condition failed"),
                    failed_condition_message,
                    caused_by_condition=True,
                )

            mutated = mutate_fn(copy.deepcopy(row))
            try:
                self._upsert_row(mutated, if_match=etag)
                return True
            except StateTableException as e:
                if e.caused_by_condition and attempt < self.MAX_CONDITIONAL_UPDATE_RETRIES:
                    continue
                raise

        raise StateTableException(
            Exception("Condition failed"),
            f"Exceeded conditional update retries for task [{task_id}]",
            caused_by_condition=True,
        )

    def __get_expired_tasks_for_partition(self, state_partition):
        now = int(time.time())
        statement = (
            f"SELECT * FROM {self.tasks_state_table_name} "
            "WHERE task_status = $task_status "
            "AND heartbeat_expiration_timestamp < $now"
        )
        rows = self._query(
            statement=statement,
            variables={
                "$task_status": self.__make_task_state_from_state_and_partition(
                    TASK_STATE_PROCESSING, state_partition
                ),
                "$now": now,
            },
        )
        return rows[: self.RETRIEVE_EXPIRED_TASKS_LIMIT]

    def __get_state_partition_from_task_id(self, task_id):
        return self.__get_state_partition_from_session_id(
            self.__get_session_id_from_task_id(task_id)
        )

    def __get_session_id_from_task_id(self, task_id):
        return task_id.split("_")[0]

    def __get_state_partition_from_session_id(self, session_id):
        return self.__get_state_partition_at_index(
            int(hashlib.md5(session_id.encode()).hexdigest(), 16)
        )

    def __get_state_partition_at_index(self, index):
        return index % self.MAX_STATE_PARTITIONS

    def __make_task_state_from_task_id(self, task_state, task_id):
        return self.__make_task_state_from_session_id(
            task_state, self.__get_session_id_from_task_id(task_id)
        )

    def __make_task_state_from_session_id(self, task_state, session_id):
        return self.__make_task_state_from_state_and_partition(
            task_state, self.__get_state_partition_from_session_id(session_id)
        )

    def __make_task_state_from_state_and_partition(self, task_state, partition_id):
        return f"{task_state}{partition_id}"

    def __finalize_tasks_state(self, task_id, new_task_state):
        def validate(_row):
            return True

        def mutate(row):
            row["task_owner"] = "None"
            row["task_status"] = self.__make_task_state_from_task_id(
                new_task_state, task_id
            )
            return row

        self._conditional_update(
            task_id=task_id,
            validate_fn=validate,
            mutate_fn=mutate,
            failed_condition_message=f"Could not finalize task [{task_id}]",
        )
