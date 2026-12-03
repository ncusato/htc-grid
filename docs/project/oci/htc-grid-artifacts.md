# OCI HTC-Grid Artifacts

**Pending OCI rewrite:** `make happy-path`, ECR, DynamoDB, and EKS instructions below belong to the AWS workflow. OCI uses `generated/grid_config_oci.tfvars`; the Functions/OCIR build and OKE workload workflow is incomplete. Read the [OCI handoff](handoff.md) before using these commands.

This page describes artifact generation for OCI-aligned HTC-Grid deployments, including package builds, container assets, and generated runtime configuration.

## Building HTC-Grid Artifacts

HTC-Grid artifacts typically include:

- Python packages (for example, Connector Library outputs)
- Docker images (for sample or supporting applications)
- Deployment configuration assets (HTC + Kubernetes)

Use the following command to build and prepare artifacts:

```bash
make happy-path TAG=$TAG REGION=$HTCGRID_REGION
```

### Defaults

If not provided:

- `TAG` defaults to `mainline`
- `REGION` defaults to `eu-west-1`

## Generated Outputs

Artifacts are generated under:

- `~/environment/htc-grid/generated`

Common output files:

- `grid_config.json` — primary deployment/runtime configuration
- `single-task-test.yaml` — validation workload for one task
- `batch-task-test.yaml` — validation workload for multi-task execution

## Runtime Configuration (`grid_config.json`)

`grid_config.json` is the central deployment contract for tuning data, control, and compute behavior.

### Data Plane and Control Plane Settings

Representative settings include:

- `grid_storage_service` — selects data-plane backend (for example, Redis)
- `max_htc_agents` — upper bound of worker agents
- `min_htc_agents` — minimum baseline workers
- `dynamodb_default_read_capacity`
- `dynamodb_default_write_capacity`

For high-volume, short-duration workloads, DynamoDB capacity usually requires tuning upward to avoid throughput bottlenecks.

### Compute Plane (EKS Worker Configuration)

The default deployment model uses EKS worker capacity with Spot-backed EC2 nodes for cost efficiency and elastic scale.

Typical characteristics:

- Multiple worker node groups (small/medium/large instance classes)
- Spot capacity for each group
- Per-group sizing controls:
  - `min_size`
  - `max_size`
  - `desired_size`
- Scaling coordination via Kubernetes Cluster Autoscaler

!!! warning "Production Tuning"
    For real workloads, tune worker instance mix, agent limits, and DynamoDB capacity based on measured throughput, latency, and failure/retry patterns.

### HTC-Agent Resource Profile

Agent/runtime definitions specify per-task resource envelopes.

Typical baseline:

- ~1 vCPU per task
- ~2 GiB memory per task

Lambda/runtime settings define CPU and memory limits, reference packaged code artifacts (for example `lambda.zip` in object storage), and rely on the configured runtime type.

## Networking and Access

Deployment is designed for private workload execution with controlled network boundaries.

Common configuration patterns:

- Private subnet enablement for compute execution
- VPC segmentation with public/private CIDR ranges
- IAM role bindings for agents/runtimes to access required services

## Key Takeaways

- A single build flow can generate required artifacts and deployment configs
- `grid_config.json` is the primary tuning surface for deployment behavior
- Typical stack composition includes:
  - Redis for data-plane patterns
  - DynamoDB for control/state persistence
  - EKS + Spot capacity for elastic compute
- The architecture is optimized for cost-aware, scalable task execution
