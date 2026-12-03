# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

resource "oci_apigateway_gateway" "htc_public" {
  count = var.create_managed_apigateway ? 1 : 0

  compartment_id = var.compartment_ocid
  endpoint_type  = "PUBLIC"
  subnet_id      = oci_core_subnet.public.id
  display_name   = "htc-apigw-${local.deployment_suffix}"
}

resource "oci_apigateway_deployment" "htc_public" {
  count = var.create_managed_apigateway ? 1 : 0

  compartment_id = var.compartment_ocid
  gateway_id     = oci_apigateway_gateway.htc_public[0].id
  path_prefix    = var.apigateway_path_prefix
  display_name   = "htc-apigw-deployment-${local.deployment_suffix}"

  specification {
    routes {
      path = "/submit"
      methods = [
        "POST",
      ]
      backend {
        type        = var.apigateway_backend_mode
        url         = var.apigateway_backend_mode == "HTTP_BACKEND" ? var.api_backend_url : null
        function_id = var.apigateway_backend_mode == "ORACLE_FUNCTIONS_BACKEND" ? var.submit_function_id : null
      }
    }

    routes {
      path = "/result"
      methods = [
        "GET",
      ]
      backend {
        type        = var.apigateway_backend_mode
        url         = var.apigateway_backend_mode == "HTTP_BACKEND" ? var.api_backend_url : null
        function_id = var.apigateway_backend_mode == "ORACLE_FUNCTIONS_BACKEND" ? var.result_function_id : null
      }
    }

    routes {
      path = "/cancel"
      methods = [
        "POST",
      ]
      backend {
        type        = var.apigateway_backend_mode
        url         = var.apigateway_backend_mode == "HTTP_BACKEND" ? var.api_backend_url : null
        function_id = var.apigateway_backend_mode == "ORACLE_FUNCTIONS_BACKEND" ? var.cancel_function_id : null
      }
    }
  }
}
