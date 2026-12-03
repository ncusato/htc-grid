# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

resource "random_string" "suffix" {
  length  = 5
  special = false
  upper   = false
}

locals {
  deployment_suffix                 = "${var.project_name}-${random_string.suffix.result}"
  effective_task_queue_id           = var.create_managed_dataplane ? oci_queue_queue.task_queue[0].id : var.task_queue_name
  effective_task_queue_dlq_id       = var.create_managed_dataplane ? oci_queue_queue.task_queue_dlq[0].id : var.task_queue_dlq_name
  effective_state_table_name        = var.create_managed_dataplane ? oci_nosql_table.tasks_state[0].name : var.state_table_name
  effective_bucket_name             = var.create_managed_dataplane ? oci_objectstorage_bucket.data_bucket[0].name : var.object_storage_bucket_name
  effective_public_api_gateway_url  = var.create_managed_apigateway ? oci_apigateway_deployment.htc_public[0].endpoint : var.public_api_gateway_url
  effective_private_api_gateway_url = var.private_api_gateway_url

  # OCI backend selectors wired in client managers.
  # Keep config field names aligned with existing agent/client consumers.
  agent_config = {
    region                                 = var.region
    compartment_ocid                       = var.compartment_ocid
    sqs_endpoint                           = "https://cell-1.queue.messaging.${var.region}.oci.oraclecloud.com"
    sqs_queue                              = local.effective_task_queue_id
    sqs_dlq                                = local.effective_task_queue_dlq_id
    ddb_state_table                        = local.effective_state_table_name
    s3_bucket                              = local.effective_bucket_name
    s3_kms_key_id                          = ""
    redis_url                              = var.redis_url
    redis_password                         = var.redis_password
    grid_storage_service                   = var.grid_storage_service
    task_queue_service                     = var.task_queue_service
    task_queue_config                      = "{'priorities':3}"
    tasks_queue_name                       = local.effective_task_queue_id
    state_table_service                    = var.state_table_service
    state_table_config                     = jsonencode({ compartment_id = var.compartment_ocid })
    public_api_gateway_url                 = local.effective_public_api_gateway_url
    private_api_gateway_url                = local.effective_private_api_gateway_url
    apigateway_backend_mode                = var.apigateway_backend_mode
    submit_function_id                     = var.submit_function_id
    result_function_id                     = var.result_function_id
    cancel_function_id                     = var.cancel_function_id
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
