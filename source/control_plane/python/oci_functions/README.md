# HTC-Grid OCI Functions Entrypoints

Status: entrypoint scaffolding, not deployable function artifacts. Per-function build manifests/containers are absent, `requirements.txt` does not include `oci`, and shared imports assume the repository directory layout. Queue/NoSQL principal auth and real Object Storage client wiring remain open. See the [OCI handoff](../../../../docs/project/oci/handoff.md) before attempting deployment.

This directory contains OCI Functions handlers for HTC-Grid control-plane routes:

- `submit/func.py`
- `result/func.py`
- `cancel/func.py`

Each handler:
1. Normalizes OCI Function input into the runtime-agnostic event shape used by existing handlers.
2. Calls the corresponding control-plane handler from `source/control_plane/python/lambda/*`.
3. Returns an HTTP response through FDK (`status_code` + JSON body).

## Runtime Requirements

Install dependencies from:

```text
requirements.txt
```

## Expected Environment

The same handler environment variables used by existing submit/get/cancel code are required
(for queue/state/storage/metrics configuration). `REGION` is defaulted from
`OCI_RESOURCE_PRINCIPAL_REGION` when not explicitly set.

Detailed env var contract:

- `docs/project/oci_functions_env_contract.md`
