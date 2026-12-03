# HTC-Grid Terraform OCI Scaffold

This directory is the OCI-native Terraform entrypoint for HTC-Grid migration.

Current pickup status, validation evidence, and remaining blockers: [OCI handoff](../../../docs/project/oci/handoff.md).

## Status
- Current state: partial implementation.
- Implemented in this folder:
  - VCN, internet/NAT gateways, route tables, security lists, public/private subnets
  - OKE cluster + worker node pool
  - Managed data-plane resources: OCI Queue (+DLQ), OCI NoSQL table (+indexes), Object Storage bucket
  - Optional managed API Gateway scaffold (`create_managed_apigateway`)
  - Managed API Gateway supports OCI Functions backends (`ORACLE_FUNCTIONS_BACKEND`) or HTTP backend fallback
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

### Makefile Workflow (Repo Root)
Use AWS-style orchestration targets for OCI:

```bash
make config-oci
make oci-preflight
make init-grid-deployment-oci
make plan-oci-runtime
make apply-oci-runtime
```

The following shortcut currently regenerates `generated/grid_config_oci.tfvars`, overwriting operator edits. Use the individual targets above after editing the file. These targets deploy Terraform infrastructure; they do not package/deploy Functions or install HTC workers.

```bash
make deploy-oci-runtime
```

Useful outputs:

```bash
make get-agent-configuration-oci
make get-public-api-url-oci
```

The following preflight + deploy shortcut has the same config overwrite limitation. Preflight checks only selected nonempty inputs, not deployment readiness:

```bash
make deploy-oci-runtime-checked
```

`grid_config_oci.tfvars` must define at least:
- `region`
- `compartment_ocid`
- `node_image_id`
- For `create_managed_dataplane = false`, provide `task_queue_name` and `task_queue_dlq_name`
- `public_api_gateway_url` when using an external gateway; `private_api_gateway_url` when using an external private endpoint (this stack creates only a public gateway)
- For `apigateway_backend_mode = "ORACLE_FUNCTIONS_BACKEND"`, current Terraform validation requires these IDs even when `create_managed_apigateway = false`:
  - `submit_function_id`
  - `result_function_id`
  - `cancel_function_id`

## Managed vs External Data Plane
- `create_managed_dataplane = true` (default): this stack creates Queue, NoSQL, and Object Storage.
- `create_managed_dataplane = false`: provide existing queue IDs/table/bucket values via variables.

## API Gateway Backend Mode
- `apigateway_backend_mode = "ORACLE_FUNCTIONS_BACKEND"` (default): routes call OCI Functions by OCID.
- `apigateway_backend_mode = "HTTP_BACKEND"`: routes proxy to `api_backend_url`.

## Design Notes
- Keep `agent_config` schema close to the AWS deployment output so existing client and agent wiring can be migrated incrementally.
- OCI runtime selectors:
  - `task_queue_service = "OCI_QUEUE"`
  - `state_table_service = "OCI_NOSQL"`
  - `grid_storage_service = "OCI_OBJECT_STORAGE"`
