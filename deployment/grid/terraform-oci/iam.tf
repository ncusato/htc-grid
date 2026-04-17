# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

resource "oci_identity_policy" "htc" {
  count = var.create_managed_iam_policy ? 1 : 0

  compartment_id = var.compartment_ocid
  name           = "${var.iam_policy_name}-${local.deployment_suffix}"
  description    = var.iam_policy_description
  statements     = var.iam_policy_statements
}
