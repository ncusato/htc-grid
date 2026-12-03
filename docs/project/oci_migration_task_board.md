# HTC-Grid OCI Migration Task Board

## Goal
Adapt HTC-Grid from AWS-specific infrastructure and SDK integrations to OCI while preserving current API behavior (`/submit`, `/result`, `/cancel`) and task lifecycle semantics.

Reconciled with the repository on **2026-12-03**. See the [OCI pickup handoff](oci/handoff.md) for evidence, deployment blockers, validation results, and the ordered next steps. Checked boxes below mean source implementation exists; they do not establish a working OCI deployment. The selected control-plane target is **OCI Functions**; the HTTP container is an optional development/fallback path.

## Workstreams

### 1. Adapter Layer (In Progress)
- [x] Define initial OCI backend extension points in client managers.
- [x] Implement initial `QueueOCI` backend for task queue operations.
- [x] Implement initial `StateTableOCI` backend for core state operations.
- [x] Add optimistic concurrency (`if-match`/etag) checks for `StateTableOCI` updates.
- [x] Add compare-and-swap retry loop to reconcile concurrent state transitions.
- [ ] Replace remaining read paths with server-side conditional mutations where feasible in OCI NoSQL API.
- [x] Implement initial `InOutOCIObjectStorage` adapter for payload and stdout/stderr storage.
- [ ] Wire an OCI Object Storage endpoint/auth path into real handler and agent calls (current wrapper requires an injected S3-compatible resource).
- [ ] Support OCI resource/workload principal authentication for Queue and NoSQL (current adapters call `oci.config.from_file()`).
- [x] Add unit tests for `StateTableOCI` CAS retry/condition paths.
- [ ] Add integration tests for each OCI adapter.

Acceptance criteria:
- No behavior change for existing AWS backends.
- OCI backends can be selected via configuration strings.

### 2. Control Plane Runtime Port
- [x] Refactor handlers to support runtime-agnostic request shapes (query/body/direct payload).
- [x] Add OCI/HTTP runtime adapter that routes `/submit`, `/result`, `/cancel` to existing handlers.
- [x] Add container HTTP service entrypoint for OKE runtime (`http_control_plane_service.py`).
- [x] Add OCI control-plane container packaging (`Dockerfile.oci`) and local smoke script.
- [x] Add OCI Functions entrypoints (`func.py`) for submit/get-results/cancel.
- [x] Add OCI API Gateway route wiring for `ORACLE_FUNCTIONS_BACKEND` with function OCIDs.
- [ ] Package and deploy the three OCI Functions, including shared handlers, API/utils packages, and OCI SDK dependencies.
- [ ] Verify request/response contract against current OpenAPI payloads through OCI API Gateway.
- [x] Reduce AWS-specific event assumptions in handlers.
- [x] Add parser/adapter contract tests for runtime portability.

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
- [x] Add OCI Make targets, input preflight script, and function environment contract documentation.
- [ ] Make config generation preserve edited inputs and serialize deployment prerequisites; align preflight and Terraform validation conditions.

Acceptance criteria:
- Fresh environment can be created and destroyed via Terraform.

### 4. Compute Plane + Helm
- [x] Add provider-aware agent chart toggles (AWS defaults + OCI override profile).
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

## Immediate Sprint Plan (Reconciled 2026-12-03)
1. Complete Functions build contexts/dependencies, principal authentication, and real OCI Object Storage wiring.
2. Repair config preservation and preflight coverage; define infrastructure/function deployment ordering and IAM permissions.
3. Run adapter/FDK tests, deploy the control-plane Functions, and verify gateway request/response behavior.
4. Bootstrap workers on OKE with explicit OCI chart settings; validate submit -> queue -> worker -> result plus cancel/retry/TTL.
5. Finish connector auth, scaling, observability, and the remaining OCI documentation.

## Risks To Track
- Queue visibility timeout and retry semantics mismatch.
- Conditional update semantics for state table claims and TTL refresh.
- Auth migration from Cognito assumptions in connector.
- Metrics and autoscaling behavior drift.
