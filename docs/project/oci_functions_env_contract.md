# OCI Functions Environment Contract

Status as of 2026-12-03: this is an inventory of handler environment reads, not a sufficient deployment contract. Queue and NoSQL still load a local OCI config file; `OCI_RESOURCE_PRINCIPAL_REGION` only supplies a region and does not configure authentication. `GRID_STORAGE_SERVICE=OCI_OBJECT_STORAGE` still needs an OCI-compatible client injected by the caller, which the current Functions handlers do not provide. See the [pickup handoff](oci/handoff.md) for packaging, authentication, and storage blockers.

This document defines the required environment variables for HTC-Grid control-plane OCI Functions:

- `/submit` -> `source/control_plane/python/oci_functions/submit/func.py`
- `/result` -> `source/control_plane/python/oci_functions/result/func.py`
- `/cancel` -> `source/control_plane/python/oci_functions/cancel/func.py`

The handlers reuse existing control-plane logic, so they expect the same runtime variables used by the AWS/Lambda handlers.

## Required For All Three Functions

- `REGION`
- `STATE_TABLE_SERVICE`
- `STATE_TABLE_CONFIG`
- `STATE_TABLE_NAME`

Recommended values for OCI:

- `STATE_TABLE_SERVICE=OCI_NOSQL`
- `STATE_TABLE_CONFIG={"compartment_id":"<compartment_ocid>"}`

## Required For Submit Function

- `TASK_QUEUE_SERVICE`
- `TASK_QUEUE_CONFIG`
- `TASKS_QUEUE_NAME`
- `METRICS_ARE_ENABLED`
- `METRICS_SUBMIT_TASKS_LAMBDA_CONNECTION_STRING`
- `METRICS_GRAFANA_PRIVATE_IP`
- `TASK_INPUT_PASSED_VIA_EXTERNAL_STORAGE`
- `GRID_STORAGE_SERVICE`
- `S3_BUCKET`
- `REDIS_URL`
- `REDIS_PASSWORD`

Recommended values for OCI:

- `TASK_QUEUE_SERVICE=OCI_QUEUE`
- `GRID_STORAGE_SERVICE=OCI_OBJECT_STORAGE`
- `TASK_QUEUE_CONFIG={'priorities':3}`
- `METRICS_ARE_ENABLED=0` (until OCI monitoring path is fully wired)

## Required For Result Function

- `METRICS_ARE_ENABLED`
- `METRICS_GET_RESULTS_LAMBDA_CONNECTION_STRING`
- `METRICS_GRAFANA_PRIVATE_IP`

## Required For Cancel Function

No extra variables beyond the shared state table variables.

## Notes

1. Keep variable names unchanged for compatibility with existing handler code.
2. If metrics are disabled, still provide metric connection env vars with placeholder values to keep startup behavior deterministic.
3. If `TASK_INPUT_PASSED_VIA_EXTERNAL_STORAGE=1`, ensure storage variables are valid and reachable by the function.
