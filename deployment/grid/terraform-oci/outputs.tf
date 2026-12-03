# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

output "agent_config" {
  description = "Path to generated OCI-compatible agent configuration"
  value       = abspath(local_file.agent_config_file.filename)
}

output "deployment_suffix" {
  description = "Generated unique suffix for this OCI deployment scaffold"
  value       = local.deployment_suffix
}

output "vcn_id" {
  description = "OCI VCN ID used by HTC-Grid"
  value       = oci_core_vcn.htc.id
}

output "oke_cluster_id" {
  description = "OKE cluster OCID"
  value       = oci_containerengine_cluster.htc.id
}

output "oke_node_pool_id" {
  description = "OKE node pool OCID"
  value       = oci_containerengine_node_pool.htc.id
}

output "task_queue_id" {
  description = "OCI Queue OCID used for task ingestion"
  value       = local.effective_task_queue_id
}

output "task_queue_dlq_id" {
  description = "OCI Queue OCID used as dead-letter queue"
  value       = local.effective_task_queue_dlq_id
}

output "nosql_table_name" {
  description = "OCI NoSQL table name for task state"
  value       = local.effective_state_table_name
}

output "object_storage_bucket_name" {
  description = "Object Storage bucket name for payloads and outputs"
  value       = local.effective_bucket_name
}

output "public_api_gateway_url" {
  description = "Public API URL used by the generated agent configuration"
  value       = local.effective_public_api_gateway_url
}

output "apigateway_backend_mode" {
  description = "Backend mode configured for managed OCI API Gateway routes"
  value       = var.apigateway_backend_mode
}

output "submit_function_id" {
  description = "OCI Function OCID used for /submit when ORACLE_FUNCTIONS_BACKEND is enabled"
  value       = var.submit_function_id
}

output "result_function_id" {
  description = "OCI Function OCID used for /result when ORACLE_FUNCTIONS_BACKEND is enabled"
  value       = var.result_function_id
}

output "cancel_function_id" {
  description = "OCI Function OCID used for /cancel when ORACLE_FUNCTIONS_BACKEND is enabled"
  value       = var.cancel_function_id
}

output "iam_policy_id" {
  description = "OCI IAM policy OCID when create_managed_iam_policy=true"
  value       = var.create_managed_iam_policy ? oci_identity_policy.htc[0].id : ""
}
