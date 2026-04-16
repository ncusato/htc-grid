# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

data "oci_identity_availability_domains" "ads" {
  compartment_id = var.compartment_ocid
}

resource "oci_containerengine_cluster" "htc" {
  compartment_id     = var.compartment_ocid
  kubernetes_version = var.kubernetes_version
  name               = "htc-oke-${local.deployment_suffix}"
  vcn_id             = oci_core_vcn.htc.id

  endpoint_config {
    is_public_ip_enabled = true
    subnet_id            = oci_core_subnet.public.id
  }

  options {
    service_lb_subnet_ids = [oci_core_subnet.public.id]
  }
}

resource "oci_containerengine_node_pool" "htc" {
  compartment_id     = var.compartment_ocid
  cluster_id         = oci_containerengine_cluster.htc.id
  kubernetes_version = var.kubernetes_version
  name               = "htc-worker-${local.deployment_suffix}"
  node_shape         = var.node_shape

  dynamic "node_shape_config" {
    for_each = var.node_shape == "VM.Standard.E4.Flex" ? [1] : []
    content {
      ocpus         = var.node_ocpus
      memory_in_gbs = var.node_memory_gbs
    }
  }

  node_config_details {
    size = var.node_pool_size

    placement_configs {
      availability_domain = data.oci_identity_availability_domains.ads.availability_domains[0].name
      subnet_id           = oci_core_subnet.private.id
    }
  }

  node_source_details {
    image_id    = var.node_image_id
    source_type = "IMAGE"
  }

  ssh_public_key = var.ssh_public_key
}
