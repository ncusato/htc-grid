#!/usr/bin/env bash
# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
TFVARS_PATH="${1:-$ROOT_DIR/generated/grid_config_oci.tfvars}"

echo "[OCI preflight] Using tfvars: $TFVARS_PATH"

if ! command -v terraform >/dev/null 2>&1; then
  echo "[OCI preflight] FAIL: terraform is not installed or not in PATH."
  exit 1
fi

if [[ ! -f "$TFVARS_PATH" ]]; then
  echo "[OCI preflight] FAIL: tfvars file not found: $TFVARS_PATH"
  echo "[OCI preflight] Run: make config-oci"
  exit 1
fi

required_keys=(
  region
  compartment_ocid
  node_image_id
  create_managed_apigateway
  apigateway_backend_mode
)

function_id_keys=(
  submit_function_id
  result_function_id
  cancel_function_id
)

missing=0

has_key() {
  local key="$1"
  grep -Eq "^[[:space:]]*${key}[[:space:]]*=" "$TFVARS_PATH"
}

value_for_key() {
  local key="$1"
  grep -E "^[[:space:]]*${key}[[:space:]]*=" "$TFVARS_PATH" | head -n1 | cut -d= -f2- | xargs
}

is_placeholder_or_empty() {
  local value="$1"
  [[ -z "$value" || "$value" == "\"\"" || "$value" == "''" || "$value" == *"{{"* || "$value" == *"TODO"* ]]
}

for key in "${required_keys[@]}"; do
  if ! has_key "$key"; then
    echo "[OCI preflight] FAIL: missing key '$key'"
    missing=1
    continue
  fi

  value="$(value_for_key "$key")"
  if is_placeholder_or_empty "$value"; then
    echo "[OCI preflight] FAIL: key '$key' has placeholder/empty value: $value"
    missing=1
  fi
done

apigw_enabled="$(value_for_key create_managed_apigateway || true)"
backend_mode="$(value_for_key apigateway_backend_mode || true)"

if [[ "$apigw_enabled" =~ true|\"true\" ]] && [[ "$backend_mode" =~ ORACLE_FUNCTIONS_BACKEND ]]; then
  for key in "${function_id_keys[@]}"; do
    if ! has_key "$key"; then
      echo "[OCI preflight] FAIL: missing key '$key' (required for ORACLE_FUNCTIONS_BACKEND)"
      missing=1
      continue
    fi
    value="$(value_for_key "$key")"
    if is_placeholder_or_empty "$value"; then
      echo "[OCI preflight] FAIL: key '$key' has placeholder/empty value: $value"
      missing=1
    fi
  done
fi

if [[ "$missing" -ne 0 ]]; then
  echo "[OCI preflight] One or more checks failed."
  exit 1
fi

echo "[OCI preflight] PASS: basic OCI deployment inputs look valid."
