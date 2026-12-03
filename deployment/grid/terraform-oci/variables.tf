# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

variable "region" {
  description = "OCI region identifier, e.g. us-phoenix-1"
  type        = string
}

variable "project_name" {
  description = "HTC-Grid project/environment name"
  type        = string
  default     = "htc"
}

variable "compartment_ocid" {
  description = "OCI compartment OCID for HTC-Grid resources"
  type        = string
}

variable "agent_configuration_filename" {
  description = "Filename for generated agent configuration"
  type        = string
  default     = "agent_config_oci.json"
}

variable "task_queue_service" {
  description = "Task queue backend selector"
  type        = string
  default     = "OCI_QUEUE"
}

variable "state_table_service" {
  description = "State table backend selector"
  type        = string
  default     = "OCI_NOSQL"
}

variable "grid_storage_service" {
  description = "Data plane storage backend selector"
  type        = string
  default     = "OCI_OBJECT_STORAGE"
}

variable "task_queue_name" {
  description = "OCI Queue ID when using external resources (create_managed_dataplane=false)"
  type        = string
  default     = "TODO_QUEUE_ID"
}

variable "task_queue_dlq_name" {
  description = "OCI DLQ Queue ID when using external resources (create_managed_dataplane=false)"
  type        = string
  default     = "TODO_DLQ_QUEUE_ID"
}

variable "state_table_name" {
  description = "OCI NoSQL table name"
  type        = string
  default     = "htc_tasks_state_table"
}

variable "object_storage_bucket_name" {
  description = "Object Storage bucket name for managed resource or external reference"
  type        = string
  default     = "htc-data-bucket"
}

variable "create_managed_dataplane" {
  description = "Create OCI Queue/NoSQL/Object Storage resources in this stack"
  type        = bool
  default     = true
}

variable "redis_url" {
  description = "Optional redis URL for hybrid data-plane modes"
  type        = string
  default     = ""
}

variable "redis_password" {
  description = "Optional redis password for hybrid data-plane modes"
  type        = string
  default     = ""
  sensitive   = true
}

variable "public_api_gateway_url" {
  description = "Public API endpoint URL"
  type        = string
  default     = "TODO_PUBLIC_API_URL"
}

variable "private_api_gateway_url" {
  description = "Private API endpoint URL"
  type        = string
  default     = "TODO_PRIVATE_API_URL"
}

variable "create_managed_apigateway" {
  description = "Create OCI API Gateway resources in this stack"
  type        = bool
  default     = false
}

variable "apigateway_path_prefix" {
  description = "Path prefix for the managed OCI API Gateway deployment"
  type        = string
  default     = "/v1"
}

variable "api_backend_url" {
  description = "Backend URL for managed OCI API Gateway routes"
  type        = string
  default     = "http://example.com"
}

variable "apigateway_backend_mode" {
  description = "Managed API Gateway backend type: ORACLE_FUNCTIONS_BACKEND or HTTP_BACKEND"
  type        = string
  default     = "ORACLE_FUNCTIONS_BACKEND"

  validation {
    condition     = contains(["ORACLE_FUNCTIONS_BACKEND", "HTTP_BACKEND"], var.apigateway_backend_mode)
    error_message = "apigateway_backend_mode must be ORACLE_FUNCTIONS_BACKEND or HTTP_BACKEND."
  }
}

variable "submit_function_id" {
  description = "OCID of OCI Function used by /submit route when apigateway_backend_mode=ORACLE_FUNCTIONS_BACKEND"
  type        = string
  default     = ""

  validation {
    condition     = var.apigateway_backend_mode != "ORACLE_FUNCTIONS_BACKEND" || length(trimspace(var.submit_function_id)) > 0
    error_message = "submit_function_id must be provided when apigateway_backend_mode is ORACLE_FUNCTIONS_BACKEND."
  }
}

variable "result_function_id" {
  description = "OCID of OCI Function used by /result route when apigateway_backend_mode=ORACLE_FUNCTIONS_BACKEND"
  type        = string
  default     = ""

  validation {
    condition     = var.apigateway_backend_mode != "ORACLE_FUNCTIONS_BACKEND" || length(trimspace(var.result_function_id)) > 0
    error_message = "result_function_id must be provided when apigateway_backend_mode is ORACLE_FUNCTIONS_BACKEND."
  }
}

variable "cancel_function_id" {
  description = "OCID of OCI Function used by /cancel route when apigateway_backend_mode=ORACLE_FUNCTIONS_BACKEND"
  type        = string
  default     = ""

  validation {
    condition     = var.apigateway_backend_mode != "ORACLE_FUNCTIONS_BACKEND" || length(trimspace(var.cancel_function_id)) > 0
    error_message = "cancel_function_id must be provided when apigateway_backend_mode is ORACLE_FUNCTIONS_BACKEND."
  }
}

variable "create_managed_iam_policy" {
  description = "Create an OCI IAM policy in this stack"
  type        = bool
  default     = false
}

variable "iam_policy_name" {
  description = "Name for managed IAM policy"
  type        = string
  default     = "htc-grid-policy"
}

variable "iam_policy_description" {
  description = "Description for managed IAM policy"
  type        = string
  default     = "IAM policy scaffold for HTC-Grid OCI resources"
}

variable "iam_policy_statements" {
  description = "OCI IAM policy statements"
  type        = list(string)
  default = [
    "Allow dynamic-group htc-grid-dg to manage objects in tenancy"
  ]
}

variable "api_gateway_key" {
  description = "API key for private endpoint mode"
  type        = string
  default     = ""
  sensitive   = true
}

variable "user_pool_id" {
  description = "Compatibility field for existing client config; replace with OCI auth metadata later"
  type        = string
  default     = ""
}

variable "cognito_userpool_client_id" {
  description = "Compatibility field for existing client config; replace with OCI auth metadata later"
  type        = string
  default     = ""
}

variable "empty_task_queue_backoff_timeout_sec" {
  description = "Agent backoff timeout in seconds"
  type        = number
  default     = 0.5
}

variable "work_proc_status_pull_interval_sec" {
  description = "Agent work processing poll interval in seconds"
  type        = number
  default     = 0.5
}

variable "task_ttl_expiration_offset_sec" {
  description = "Task TTL expiration offset in seconds"
  type        = number
  default     = 30
}

variable "task_ttl_refresh_interval_sec" {
  description = "Task TTL refresh interval in seconds"
  type        = number
  default     = 5
}

variable "dynamodb_results_pull_interval_sec" {
  description = "Compatibility field; client polling interval in seconds"
  type        = number
  default     = 0.5
}

variable "agent_task_visibility_timeout_sec" {
  description = "Message visibility timeout in seconds"
  type        = number
  default     = 3600
}

variable "task_input_passed_via_external_storage" {
  description = "Whether task payloads are stored externally"
  type        = number
  default     = 1
}

variable "vcn_cidr" {
  description = "CIDR block for HTC VCN"
  type        = string
  default     = "10.0.0.0/16"
}

variable "public_subnet_cidr" {
  description = "CIDR block for public subnet"
  type        = string
  default     = "10.0.1.0/24"
}

variable "private_subnet_cidr" {
  description = "CIDR block for private subnet"
  type        = string
  default     = "10.0.2.0/24"
}

variable "kubernetes_version" {
  description = "OKE Kubernetes version"
  type        = string
  default     = "v1.29.1"
}

variable "node_pool_size" {
  description = "Number of worker nodes in the node pool"
  type        = number
  default     = 1
}

variable "node_shape" {
  description = "Compute shape for OKE worker nodes"
  type        = string
  default     = "VM.Standard.E4.Flex"
}

variable "node_ocpus" {
  description = "OCPUs for flex worker shape"
  type        = number
  default     = 2
}

variable "node_memory_gbs" {
  description = "Memory (GB) for flex worker shape"
  type        = number
  default     = 16
}

variable "node_image_id" {
  description = "OKE worker node image OCID"
  type        = string
  default     = "TODO_NODE_IMAGE_OCID"
}

variable "ssh_public_key" {
  description = "SSH public key for OKE worker nodes"
  type        = string
  default     = ""
}
