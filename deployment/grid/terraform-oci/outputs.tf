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
