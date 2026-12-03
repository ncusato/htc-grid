# Copyright 2024 Amazon.com, Inc. or its affiliates.
# SPDX-License-Identifier: Apache-2.0
# Licensed under the Apache License, Version 2.0 https://aws.amazon.com/apache-2-0/

param(
  [string]$ImageName = "htc-grid-control-plane:oci-local",
  [int]$HostPort = 18080
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..\..\..\..")
$containerName = "htc-grid-control-plane-smoke"

Write-Host "Building OCI control-plane image: $ImageName"
docker build `
  -t $ImageName `
  -f "$repoRoot\source\control_plane\python\lambda\Dockerfile.oci" `
  $repoRoot

Write-Host "Starting container: $containerName"
docker rm -f $containerName 2>$null | Out-Null

$envArgs = @(
  "-e", "REGION=us-phoenix-1",
  "-e", "TASK_QUEUE_SERVICE=SQS",
  "-e", "TASK_QUEUE_CONFIG={'priorities':1}",
  "-e", "TASKS_QUEUE_NAME=dummy-queue",
  "-e", "STATE_TABLE_SERVICE=DYNAMODB",
  "-e", "STATE_TABLE_CONFIG={}",
  "-e", "STATE_TABLE_NAME=dummy-table",
  "-e", "METRICS_ARE_ENABLED=0",
  "-e", "METRICS_SUBMIT_TASKS_LAMBDA_CONNECTION_STRING=influxdb 8086 db submit_tasks",
  "-e", "METRICS_GET_RESULTS_LAMBDA_CONNECTION_STRING=influxdb 8086 db get_results",
  "-e", "METRICS_GRAFANA_PRIVATE_IP=127.0.0.1",
  "-e", "TASK_INPUT_PASSED_VIA_EXTERNAL_STORAGE=0",
  "-e", "GRID_STORAGE_SERVICE=S3",
  "-e", "S3_BUCKET=dummy-bucket",
  "-e", "REDIS_URL=redis://dummy",
  "-e", "REDIS_PASSWORD="
)

docker run -d `
  --name $containerName `
  -p "${HostPort}:8080" `
  @envArgs `
  $ImageName | Out-Null

try {
  Start-Sleep -Seconds 2

  Write-Host "Smoke check 1/3: invalid path returns 404"
  $res404 = Invoke-WebRequest -Method Post -Uri "http://localhost:$HostPort/unknown" -ContentType "application/json" -Body "{}" -SkipHttpErrorCheck
  if ($res404.StatusCode -ne 404) {
    throw "Expected 404 for unknown path, got $($res404.StatusCode)"
  }

  Write-Host "Smoke check 2/3: cancel route accepts direct JSON body"
  $cancelBody = @{
    session_ids_to_cancel = @("session-local-smoke")
  } | ConvertTo-Json -Depth 3
  $resCancel = Invoke-WebRequest -Method Post -Uri "http://localhost:$HostPort/cancel" -ContentType "application/json" -Body $cancelBody -SkipHttpErrorCheck
  if ($resCancel.StatusCode -ne 200) {
    throw "Expected 200 for /cancel, got $($resCancel.StatusCode)"
  }

  Write-Host "Smoke check 3/3: result route supports encoded query payload"
  $resultPayload = @{
    session_id = "session-local-smoke"
  } | ConvertTo-Json -Compress
  $encoded = [System.Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($resultPayload)).Replace("+", "-").Replace("/", "_")
  $encoded = [System.Uri]::EscapeDataString($encoded)
  $uri = "http://localhost:$HostPort/result?submission_content=$encoded"
  $resResult = Invoke-WebRequest -Method Get -Uri $uri -SkipHttpErrorCheck
  if ($resResult.StatusCode -ne 200) {
    throw "Expected 200 for /result query invocation, got $($resResult.StatusCode)"
  }

  Write-Host "Smoke test completed successfully."
}
finally {
  docker rm -f $containerName 2>$null | Out-Null
}
