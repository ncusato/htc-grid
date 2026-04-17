# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

data "oci_objectstorage_namespace" "this" {
  compartment_id = var.compartment_ocid
}

resource "oci_queue_queue" "task_queue" {
  count = var.create_managed_dataplane ? 1 : 0

  compartment_id = var.compartment_ocid
  display_name   = "htc-task-queue-${local.deployment_suffix}"
}

resource "oci_queue_queue" "task_queue_dlq" {
  count = var.create_managed_dataplane ? 1 : 0

  compartment_id = var.compartment_ocid
  display_name   = "htc-task-queue-dlq-${local.deployment_suffix}"
}

resource "oci_nosql_table" "tasks_state" {
  count = var.create_managed_dataplane ? 1 : 0

  compartment_id = var.compartment_ocid
  name           = "${var.state_table_name}-${local.deployment_suffix}"
  ddl_statement  = "CREATE TABLE IF NOT EXISTS ${var.state_table_name}-${local.deployment_suffix}(task_id STRING, session_id STRING, task_status STRING, heartbeat_expiration_timestamp LONG, task_owner STRING, task_completion_timestamp LONG, retries INTEGER, task_priority INTEGER, sqs_handler_id STRING, parent_session_id STRING, submission_timestamp LONG, PRIMARY KEY(task_id))"
}

resource "oci_nosql_index" "session_index" {
  count = var.create_managed_dataplane ? 1 : 0

  name             = "gsi_session_index_${local.deployment_suffix}"
  table_name_or_id = oci_nosql_table.tasks_state[0].name
  is_if_not_exists = true

  keys {
    column_name = "session_id"
  }

  keys {
    column_name = "task_status"
  }
}

resource "oci_nosql_index" "ttl_index" {
  count = var.create_managed_dataplane ? 1 : 0

  name             = "gsi_ttl_index_${local.deployment_suffix}"
  table_name_or_id = oci_nosql_table.tasks_state[0].name
  is_if_not_exists = true

  keys {
    column_name = "task_status"
  }

  keys {
    column_name = "heartbeat_expiration_timestamp"
  }
}

resource "oci_objectstorage_bucket" "data_bucket" {
  count = var.create_managed_dataplane ? 1 : 0

  compartment_id = var.compartment_ocid
  namespace      = data.oci_objectstorage_namespace.this.namespace
  name           = "${var.object_storage_bucket_name}-${local.deployment_suffix}"
  access_type    = "NoPublicAccess"
  storage_tier   = "Standard"
}
