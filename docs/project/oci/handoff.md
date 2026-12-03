# OCI adaptation pickup handoff

Reconciled on **2026-12-03** against the full [Plan OCI adaptation chat](thread://019d9466-8dc9-7ac0-bd26-84fba30c6f53?hostId=local) and the local repository. This document records implementation evidence and work remaining; it does not claim an OCI deployment has succeeded.

## Repository and scope

- Workspace: `C:\Users\ncusato\Documents\GitHub\htc-grid`.
- Branch at reconciliation: `main`.
- Starting HEAD: `4b1de0f3374707e6fe46d5797b49a40b23dd2852` (`Modify for OCI deployment`), preceded by `2b50f02` (`oci scaffold`).
- Personal remote: `origin` = `https://github.com/ncusato/htc-grid.git`. Its `main` matched starting HEAD in a live `git ls-remote` check.
- FINOS remote: `upstream` = `https://github.com/finos/htc-grid.git`. The user's instruction is to keep this work in the personal repository. Publish only to `origin`; do not push to `upstream` or open an upstream PR.
- At intake, 22 tracked files were modified and 22 files were untracked. They included the chat's later runtime, Functions, Helm, Make, preflight, and documentation changes. Those files were present locally but absent from the starting commit; preserve them together when checkpointing this work. Generated configuration, Terraform state, provider caches, and credentials must stay out of the commit.

## Decisions carried forward

The user will test on **OCI only**. The selected control plane is **OCI Functions**, with OCI API Gateway routes for `POST /submit`, `GET /result`, and `POST /cancel`. The HTTP container adapter remains a local development or optional fallback path; it does not replace the Functions target. Task workers are intended to run on OKE, using OCI Queue, OCI NoSQL, and OCI Object Storage.

Shared AWS defaults remain in the shared chart/module. The OCI override profile sets `cloudProvider: OCI`, `awsCompatibilityEnv: false`, and `hpa.enabled: false`. The OCI Terraform root does not yet install that chart, so those overrides are not automatically applied to an OCI cluster. The workers' local Lambda-compatible task interface is separate from the control plane's OCI Functions hosting choice.

## Chat-to-repository reconciliation

| Area | Evidence in this checkout | Actual status |
| --- | --- | --- |
| Backend selectors and adapters | `source/client/python/api-v0.1/api/{queue_manager,state_table_manager,in_out_manager}.py`; `task_queue_oci_queue.py`, `state_table_oci_nosql.py`, `in_out_oci_object_storage.py` | Present. Queue and NoSQL contain initial operations; NoSQL has compare-and-swap retry logic. Storage is an S3-compatible wrapper requiring further wiring. |
| Adapter tests | `source/client/python/api-v0.1/tests/test_oci_backends.py` | Present, including mocked storage and CAS retry/condition cases. No real OCI adapter integration suite demonstrated. |
| Portable handlers | `source/control_plane/python/lambda/{submit_tasks,get_results,cancel_tasks}/` | Query/body/direct-event parsing exists. Compatibility is intended, not verified end to end through OCI Gateway. |
| HTTP runtime | `source/control_plane/python/lambda/http_control_plane_{adapter,service}.py`, `Dockerfile.oci`, `scripts/smoke_test_control_plane.ps1` | Present. Container build/smoke execution not verified in this session. |
| Functions | `source/control_plane/python/oci_functions/{submit,result,cancel}/func.py`, `common.py` | FDK entrypoints exist. Function build/deploy artifacts and runtime auth/storage support are incomplete. |
| OCI infrastructure | `deployment/grid/terraform-oci/{network,oke,dataplane,apigateway,iam}.tf` | Source exists for networking, OKE, queues, NoSQL, bucket, optional public gateway and policy. Terraform validation passes; provisioning and task execution remain unverified. |
| Deployment workflow | Root `Makefile`, OCI stack `Makefile`, `examples/configurations/grid_config_oci.tfvars.tpl`, `deployment/grid/scripts/shell/oci_preflight_check.sh` | Targets and basic preflight exist. They do not build/deploy Functions or bootstrap workers. Config preservation and validation gaps remain. |
| Helm portability | `deployment/grid/charts/agent-htc-lambda/values-oci.yaml`, templates, shared `terraform/htc-agent` module | Provider toggles exist. OCI root integration, registry, metrics, scaler, and worker runtime migration remain open. |
| Auth and operations | `api/connector.py`, `source/compute_plane/python/agent/agent.py` | AWS/Cognito/boto3 assumptions remain. OCI auth, observability, failure recovery, and lifecycle validation are unfinished. |

The chat's latest deliverables (environment contract and preflight) are all present. Its old immediate sprint list was behind the implementation, and its checked API compatibility claim lacked deployment evidence. The task board now reflects those distinctions.

## Blockers to address first

1. **Functions packaging and dependencies.** There are no per-function `func.yaml` files or function container definitions. `common.py` builds import paths from the source repository layout; copying only a function directory will omit `common.py`, the reused handlers, and API/utils modules. Both the Functions requirements and HTTP runtime requirements omit the `oci` SDK. Create reproducible build contexts that include all required packages, pin/test dependencies, and import each FDK entrypoint in its actual image.
2. **Service authentication.** `QueueOCI._init_client()` and `StateTableOCINoSQL._init_client()` call `oci.config.from_file()`. They do not select resource/workload principal signers. `ensure_region_env()` supplies a region only. Implement and test the identity strategy for Functions and OKE rather than assuming a local profile will exist in either runtime.
3. **Object Storage is not wired to OCI in production callers.** `InOutOCIObjectStorage` extends `InOutS3`; without a custom resource, `InOutS3` creates `boto3.resource("s3")`. The Functions' submit handler does not inject an OCI-compatible endpoint/client. Select a native OCI adapter or wire the S3-compatible endpoint, namespace, and credentials throughout handlers, workers, and clients. Changing `GRID_STORAGE_SERVICE` alone is insufficient.
4. **Make/config safety and preflight coverage.** `generated-oci` copies the template unconditionally. `deploy-oci-runtime`, `deploy-oci-runtime-checked`, auto-deploy, and full-destroy shortcuts depend on `config-oci`, so they overwrite operator edits. Their prerequisites also have no explicit serialization for `make -j`. The preflight default root resolves to `deployment/`, not the repository root (the root Make target supplies an explicit path). Preflight checks only five required keys plus conditional function IDs; it does not parse complete HCL or validate all placeholders, services, IAM, images, or environment configuration.
5. **Gateway validation and infrastructure ordering.** Terraform validates nonempty Function IDs whenever backend mode is `ORACLE_FUNCTIONS_BACKEND`, even with gateway creation disabled. Preflight requires IDs only when gateway creation is enabled. Align these conditions and define a staged infrastructure -> Functions -> gateway workflow. Current defaults disable managed gateway and IAM creation. All three IDs must reference real deployed Functions before routing can be tested; placeholder strings passing a nonempty check are not evidence.
6. **IAM and API access.** `iam.tf` only creates a supplied policy. There is no dynamic-group resource, and the default statement manages objects across the tenancy. Add scoped policies for the chosen identities and gateway-to-function invocation. `apigateway.tf` contains no authentication policy; the `api_gateway_key` output/config field does not enforce an API key. Resolve connector authentication and public/private access before treating the API as complete.
7. **Compute and lifecycle.** OCI Terraform creates an OKE cluster/node pool but no HTC Helm releases. The agent still initializes boto3 SQS/Lambda clients; chart flags do not remove those calls. Finish worker startup, OCIR image handling, queue endpoints, permissions, and the task runtime. Validate priority handling (the Queue adapter currently ignores `message_attributes`), receipts/visibility/retries, NoSQL conditional operations against the real SDK, and dead-letter behavior (Terraform creates a second queue but does not wire a retry/redrive workflow).

Additional infrastructure checks before apply: verify the configured OKE version and worker image are available in the selected region; inspect NoSQL table/index naming and schema against the adapter's stored fields; replace the hard-coded `cell-1` Queue endpoint with the actual resource endpoint where needed. Static Terraform validation cannot prove these service behaviors.

## Safe workflow for resuming

Work from the repository root. Existing Make recipes require a Bash-compatible environment with GNU Make and Unix tools; the current Windows shell has neither Make nor Docker on PATH. `make all`, `make happy-path`, `init-grid-state`, and the ECR image-transfer targets follow the AWS workflow.

Use the individual OCI targets while the overwrite issue remains open:

```bash
# Run once for a new configuration only; this overwrites an existing file.
make config-oci
# Edit generated/grid_config_oci.tfvars: replace all template placeholders,
# including project/bucket/node settings, and select gateway/backend settings.

make oci-preflight
make init-grid-deployment-oci
make plan-oci-runtime
# After the runtime/IAM blockers above are resolved and the plan is reviewed:
make apply-oci-runtime
make get-agent-configuration-oci
make get-public-api-url-oci
```

Direct PowerShell-compatible static checks (no deployment):

```powershell
terraform -chdir=deployment/grid/terraform-oci validate -no-color
terraform fmt -check deployment/grid/terraform-oci
```

On a fresh checkout, initialize providers with `terraform -chdir=deployment/grid/terraform-oci init -backend=false` before validation. The reviewed workspace already had a provider cache. No valid operator tfvars were present at intake, and `config-oci` only copies an unresolved template; it does not perform placeholder substitution.

After packaging/auth fixes, add a function deployment stage that returns `submit_function_id`, `result_function_id`, and `cancel_function_id`. Configure each function using the [environment inventory](../oci_functions_env_contract.md), together with the implemented identity/storage settings. There is currently no working one-command function deployment target to invoke here.

## Validation at reconciliation

| Check | Result |
| --- | --- |
| Full referenced chat | Read all 26 turns across three pages; later user choice of Functions takes precedence over the early OKE-service suggestion. |
| Personal remote | Live `git ls-remote origin refs/heads/main` matched starting HEAD. No upstream write performed. |
| Terraform | `terraform -chdir=deployment/grid/terraform-oci validate -no-color` passed with Terraform 1.14.7 and cached providers. |
| Terraform formatting | `terraform fmt -check deployment/grid/terraform-oci` passed. |
| Existing diff whitespace | `git diff --check` passed before handoff edits. Final documentation/commit checks are recorded in the pickup chat. |
| Python tests | Not run: `python` and `py` were not found on PATH; no interpreter was found under the usual per-user Python install directory. |
| Helm / Docker / Fn | Not found on PATH; chart rendering, image builds, Functions packaging, and smoke tests not run. |
| Cloud validation | No Terraform plan/apply/destroy, deployed Function invocation, or OCI end-to-end task flow run. OCI CLI is on PATH; tenancy readiness was not checked. |

When Python/dependencies are available, run the existing suites separately (the portability suite installs module stubs):

```powershell
python -m pytest source/control_plane/python/lambda/tests/test_control_plane_runtime_portability.py
$env:PYTHONPATH = "$PWD/source/client/python/utils;$PWD/source/client/python/api-v0.1"
python -m pytest source/client/python/api-v0.1/tests/test_oci_backends.py
```

The adapter suite imports `pytest`, `boto3`, and the legacy `moto.mock_s3` API; use a compatible test dependency set. These are existing mock/parser tests, not OCI integration tests. Add FDK normalization and image import tests, then real service tests for submit -> queue -> worker claim/heartbeat -> result, cancel, retry, contention, visibility expiration, and failure recovery. Record resource IDs and actual test outcomes without committing credentials or Terraform state.

## Ordered next session

1. Finish function build contexts, SDK dependencies, principal auth, and Object Storage wiring. Acceptance: all three function images import and invoke their handlers without local OCI profiles or AWS credentials.
2. Repair config preservation/preflight and implement infrastructure/function/gateway sequencing plus least-privilege IAM. Acceptance: a reviewed plan uses resolved inputs and a repeat invocation preserves config.
3. Deploy Functions and validate the three routes with the existing API payloads, including status codes and error responses. Acceptance: a real OCI-backed submit/result/cancel integration test passes.
4. Install the worker chart on OKE with explicit OCI settings and complete remaining agent/runtime changes. Acceptance: a real task finishes and cancel/retry/TTL paths behave correctly.
5. Complete client auth, autoscaling, Logging/Monitoring, recovery services, documentation, and load/failure testing. Acceptance: OCI examples run without AWS credentials and operations have tested dashboards/runbooks.

The inherited [prerequisites](prerequisites.md), [dependency-copy](copy-dependencies.md), and [artifact](htc-grid-artifacts.md) pages have been marked as AWS reference material pending rewrite. The [task board](../oci_migration_task_board.md), root README, Terraform README, Functions README, and environment inventory now point to this reconciled state.

Suggested pickup prompt: “Read `docs/project/oci/handoff.md` and the task board. Continue with function packaging, principal auth, and OCI Object Storage wiring. Keep all commits/pushes in `origin` (`ncusato/htc-grid`), preserve the existing OCI work, and validate locally before provisioning resources.”
