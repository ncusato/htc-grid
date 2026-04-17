# HTC-Grid OCI Migration Task Board

## Goal
Adapt HTC-Grid from AWS-specific infrastructure and SDK integrations to OCI while preserving current API behavior (`/submit`, `/result`, `/cancel`) and task lifecycle semantics.

## Workstreams

### 1. Adapter Layer (In Progress)
- [x] Define initial OCI backend extension points in client managers.
- [x] Implement initial `QueueOCI` backend for task queue operations.
- [x] Implement initial `StateTableOCI` backend for core state operations.
- [x] Add optimistic concurrency (`if-match`/etag) checks for `StateTableOCI` updates.
- [x] Add compare-and-swap retry loop to reconcile concurrent state transitions.
- [ ] Replace remaining read paths with server-side conditional mutations where feasible in OCI NoSQL API.
- [x] Implement initial `InOutOCIObjectStorage` adapter for payload and stdout/stderr storage.
- [ ] Add integration tests for each OCI adapter.

Acceptance criteria:
- No behavior change for existing AWS backends.
- OCI backends can be selected via configuration strings.

### 2. Control Plane Runtime Port
- [ ] Move Lambda handlers to OCI runtime target (containerized service on OKE or OCI Functions).
- [ ] Keep request/response contract identical to current OpenAPI payloads.
- [ ] Replace AWS-specific auth and event assumptions in handlers.

Acceptance criteria:
- Submit/get-results/cancel end-to-end flow works with OCI data-plane services.

### 3. OCI Terraform Stack
- [x] Create `deployment/grid/terraform-oci/` root stack scaffold.
- [x] Provision VCN/subnets/security controls (initial implementation).
- [x] Provision OKE + worker pools (initial implementation).
- [x] Provision OCI API Gateway (initial managed scaffold).
- [x] Provision OCI IAM policy scaffold.
- [ ] Finalize OCI IAM least-privilege policies and dynamic groups.
- [x] Provision OCI Queue, NoSQL, and Object Storage (initial implementation).
- [x] Emit an OCI version of `agent_config` (placeholder contract).

Acceptance criteria:
- Fresh environment can be created and destroyed via Terraform.

### 4. Compute Plane + Helm
- [ ] Rewire chart values for OCI registry and endpoints.
- [ ] Replace AWS-oriented scaling/metrics wiring with OCI equivalents.
- [ ] Validate htc-agent behavior on OKE worker nodes.

Acceptance criteria:
- Pods autoscale and process queue messages in OCI.

### 5. Auth + Client
- [ ] Implement OCI auth path in connector (phased migration).
- [ ] Preserve private/public endpoint modes.
- [ ] Validate API client generation and usage against OCI API Gateway.

Acceptance criteria:
- Existing examples run with OCI config and without AWS credentials.

### 6. Observability + Ops
- [ ] Replace CloudWatch/X-Ray dependency paths with OCI Logging/Monitoring (and optional APM).
- [ ] Port dashboards/alerts for queue depth, task throughput, task failures, and TTL/retry activity.
- [ ] Update runbooks and troubleshooting docs.

Acceptance criteria:
- Operations visibility is functionally equivalent for day-2 support.

## Immediate Sprint Plan (Started)
1. Land OCI adapter scaffolding in Python API layer.
2. Add config toggles for OCI backends.
3. Implement first concrete adapter (`InOutOCIObjectStorage`) and unit tests.
4. Implement queue and state adapters with parity tests.

## Risks To Track
- Queue visibility timeout and retry semantics mismatch.
- Conditional update semantics for state table claims and TTL refresh.
- Auth migration from Cognito assumptions in connector.
- Metrics and autoscaling behavior drift.
