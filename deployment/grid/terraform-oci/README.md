# HTC-Grid Terraform OCI Scaffold

This directory is the OCI-native Terraform entrypoint for HTC-Grid migration.

## Status
- Current state: partial implementation.
- Implemented in this folder:
  - VCN, internet/NAT gateways, route tables, security lists, public/private subnets
  - OKE cluster + worker node pool
  - OCI-compatible `agent_config` file generation
- Remaining:
  - OCI Queue, NoSQL table, Object Storage, API Gateway, IAM policies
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
- `task_queue_name` and `task_queue_dlq_name` (queue IDs/placeholders for now)
- `public_api_gateway_url` and `private_api_gateway_url` (placeholders until API stack lands)

## Design Notes
- Keep `agent_config` schema close to the AWS deployment output so existing client and agent wiring can be migrated incrementally.
- OCI runtime selectors:
  - `task_queue_service = "OCI_QUEUE"`
  - `state_table_service = "OCI_NOSQL"`
  - `grid_storage_service = "OCI_OBJECT_STORAGE"`
