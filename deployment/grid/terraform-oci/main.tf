# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

resource "random_string" "suffix" {
  length  = 5
  special = false
  upper   = false
}

locals {
  deployment_suffix = "${var.project_name}-${random_string.suffix.result}"

  # OCI backend selectors wired in client managers.
  # Keep config field names aligned with existing agent/client consumers.
  agent_config = {
    region                                 = var.region
    compartment_ocid                       = var.compartment_ocid
    sqs_endpoint                           = "https://cell-1.queue.messaging.${var.region}.oci.oraclecloud.com"
    sqs_queue                              = var.task_queue_name
    sqs_dlq                                = var.task_queue_dlq_name
    ddb_state_table                        = var.state_table_name
    s3_bucket                              = var.object_storage_bucket_name
    s3_kms_key_id                          = ""
    redis_url                              = var.redis_url
    redis_password                         = var.redis_password
    grid_storage_service                   = var.grid_storage_service
    task_queue_service                     = var.task_queue_service
    task_queue_config                      = "{'priorities':3}"
    tasks_queue_name                       = var.task_queue_name
    state_table_service                    = var.state_table_service
    state_table_config                     = jsonencode({ compartment_id = var.compartment_ocid })
    public_api_gateway_url                 = var.public_api_gateway_url
    private_api_gateway_url                = var.private_api_gateway_url
    api_gateway_key                        = var.api_gateway_key
    user_pool_id                           = var.user_pool_id
    cognito_userpool_client_id             = var.cognito_userpool_client_id
    empty_task_queue_backoff_timeout_sec   = var.empty_task_queue_backoff_timeout_sec
    work_proc_status_pull_interval_sec     = var.work_proc_status_pull_interval_sec
    task_ttl_expiration_offset_sec         = var.task_ttl_expiration_offset_sec
    task_ttl_refresh_interval_sec          = var.task_ttl_refresh_interval_sec
    dynamodb_results_pull_interval_sec     = var.dynamodb_results_pull_interval_sec
    agent_task_visibility_timeout_sec      = var.agent_task_visibility_timeout_sec
    task_input_passed_via_external_storage = var.task_input_passed_via_external_storage
  }
}

resource "local_file" "agent_config_file" {
  filename = "${path.module}/${var.agent_configuration_filename}"
  content  = jsonencode(local.agent_config)
}
