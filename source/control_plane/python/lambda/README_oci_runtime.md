# HTC-Grid Control Plane OCI Runtime (Local)

This folder now includes an OCI-friendly HTTP runtime wrapper that exposes:
- `POST /submit`
- `GET|POST /result`
- `POST /cancel`

The implementation reuses existing Lambda handler logic through:
- `http_control_plane_adapter.py`
- `http_control_plane_service.py`

## Build Container

From repository root:

```powershell
docker build -t htc-grid-control-plane:oci-local -f source/control_plane/python/lambda/Dockerfile.oci .
```

Or from `source/control_plane/python/lambda`:

```powershell
make docker-build-oci
```

## Run Local Smoke Test

```powershell
powershell -ExecutionPolicy Bypass -File source/control_plane/python/lambda/scripts/smoke_test_control_plane.ps1
```

The smoke test verifies:
1. Unknown path rejection (`404`)
2. `/cancel` JSON body routing (`200`)
3. `/result` base64 query payload routing (`200`)

## Notes

- This runtime adapter keeps the existing response shape (`statusCode`, `body`).
- Production OCI deployment wiring (OKE service + API Gateway backend) is still pending.
