# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

resource "oci_core_vcn" "htc" {
  compartment_id = var.compartment_ocid
  cidr_blocks    = [var.vcn_cidr]
  display_name   = "htc-vcn-${local.deployment_suffix}"
  dns_label      = "htcvcn"
}

resource "oci_core_internet_gateway" "htc" {
  compartment_id = var.compartment_ocid
  display_name   = "htc-igw-${local.deployment_suffix}"
  vcn_id         = oci_core_vcn.htc.id
  enabled        = true
}

resource "oci_core_nat_gateway" "htc" {
  compartment_id = var.compartment_ocid
  display_name   = "htc-nat-${local.deployment_suffix}"
  vcn_id         = oci_core_vcn.htc.id
}

resource "oci_core_route_table" "public" {
  compartment_id = var.compartment_ocid
  vcn_id         = oci_core_vcn.htc.id
  display_name   = "htc-public-rt-${local.deployment_suffix}"

  route_rules {
    destination       = "0.0.0.0/0"
    destination_type  = "CIDR_BLOCK"
    network_entity_id = oci_core_internet_gateway.htc.id
  }
}

resource "oci_core_route_table" "private" {
  compartment_id = var.compartment_ocid
  vcn_id         = oci_core_vcn.htc.id
  display_name   = "htc-private-rt-${local.deployment_suffix}"

  route_rules {
    destination       = "0.0.0.0/0"
    destination_type  = "CIDR_BLOCK"
    network_entity_id = oci_core_nat_gateway.htc.id
  }
}

resource "oci_core_security_list" "public" {
  compartment_id = var.compartment_ocid
  vcn_id         = oci_core_vcn.htc.id
  display_name   = "htc-public-sl-${local.deployment_suffix}"

  egress_security_rules {
    protocol    = "all"
    destination = "0.0.0.0/0"
  }

  ingress_security_rules {
    protocol = "6"
    source   = "0.0.0.0/0"
    tcp_options {
      min = 22
      max = 22
    }
  }

  ingress_security_rules {
    protocol = "6"
    source   = "0.0.0.0/0"
    tcp_options {
      min = 443
      max = 443
    }
  }
}

resource "oci_core_security_list" "private" {
  compartment_id = var.compartment_ocid
  vcn_id         = oci_core_vcn.htc.id
  display_name   = "htc-private-sl-${local.deployment_suffix}"

  egress_security_rules {
    protocol    = "all"
    destination = "0.0.0.0/0"
  }

  ingress_security_rules {
    protocol = "all"
    source   = var.vcn_cidr
  }
}

resource "oci_core_subnet" "public" {
  compartment_id             = var.compartment_ocid
  vcn_id                     = oci_core_vcn.htc.id
  cidr_block                 = var.public_subnet_cidr
  display_name               = "htc-public-sn-${local.deployment_suffix}"
  dns_label                  = "publicsn"
  route_table_id             = oci_core_route_table.public.id
  security_list_ids          = [oci_core_security_list.public.id]
  prohibit_public_ip_on_vnic = false
}

resource "oci_core_subnet" "private" {
  compartment_id             = var.compartment_ocid
  vcn_id                     = oci_core_vcn.htc.id
  cidr_block                 = var.private_subnet_cidr
  display_name               = "htc-private-sn-${local.deployment_suffix}"
  dns_label                  = "privatesn"
  route_table_id             = oci_core_route_table.private.id
  security_list_ids          = [oci_core_security_list.private.id]
  prohibit_public_ip_on_vnic = true
}
