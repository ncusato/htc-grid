# HTC-Grid Terraform OCI Scaffold

This directory is the OCI-native Terraform entrypoint for HTC-Grid migration.

## Status
- Current state: partial implementation.
- Implemented in this folder:
  - VCN, internet/NAT gateways, route tables, security lists, public/private subnets
  - OKE cluster + worker node pool
  - Managed data-plane resources: OCI Queue (+DLQ), OCI NoSQL table (+indexes), Object Storage bucket
  - Optional managed API Gateway scaffold (`create_managed_apigateway`)
  - Optional managed IAM policy scaffold (`create_managed_iam_policy`)
  - OCI-compatible `agent_config` file generation
- Remaining:
  - Finalize least-privilege IAM policies and dynamic group strategy
  - Helm/Kubernetes bootstrap for HTC workloads

## Usage
```bash
terraform init
terraform plan -var-file grid_config_oci.tfvars
```

`grid_config_oci.tfvars` must define at least:
- `region`
- `compartment_ocid`
- `node_image_id`
- For `create_managed_dataplane = false`, provide `task_queue_name` and `task_queue_dlq_name`
- `public_api_gateway_url` and `private_api_gateway_url` (placeholders until API stack lands)

## Managed vs External Data Plane
- `create_managed_dataplane = true` (default): this stack creates Queue, NoSQL, and Object Storage.
- `create_managed_dataplane = false`: provide existing queue IDs/table/bucket values via variables.

## Design Notes
- Keep `agent_config` schema close to the AWS deployment output so existing client and agent wiring can be migrated incrementally.
- OCI runtime selectors:
  - `task_queue_service = "OCI_QUEUE"`
  - `state_table_service = "OCI_NOSQL"`
  - `grid_storage_service = "OCI_OBJECT_STORAGE"`
