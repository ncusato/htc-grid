# OCI Copy Dependencies to ECR

**Pending OCI rewrite:** this page documents the existing AWS ECR workflow. An OCIR image-copy/build workflow is not implemented here. Use the [OCI handoff](handoff.md) for current work remaining.

This page describes how to copy container dependencies into Amazon ECR before deployment. Pre-staging images in your own registry reduces external pull dependency during provisioning and improves deployment reliability.

## Why Copy Dependencies to ECR

HTC-Grid uses containerized external dependencies. Rather than pulling from Docker Hub (or other external registries) on every deployment, required images are copied into private ECR repositories.

Benefits include:

- Faster deployment execution
- Reduced repeated external downloads
- Better control over dependency availability
- Improved reliability during infrastructure provisioning

## Docker Hub Rate Limit Considerations

Anonymous pulls from Docker Hub are rate-limited. If limits are reached, image transfer steps may fail.

### Common Symptoms

- Terraform or image transfer step is throttled
- Pull failures caused by registry limits

### Workarounds

1. Wait briefly and retry the failed command
2. Authenticate with Docker Hub:
   - Create a Docker Hub account
   - Run `docker login` in your environment before transfer

## Copy Images Workflow

### 1) Initialize image repository infrastructure

```bash
make init-images TAG=$TAG REGION=$HTCGRID_REGION
```

This prepares Terraform configuration and state for image repository setup.

### 2) Transfer dependency images into ECR

```bash
make auto-transfer-images TAG=$TAG REGION=$HTCGRID_REGION
```

This step pulls dependency images from external sources and pushes them into ECR. Typical runtime is approximately **10–15 minutes**.

## Handling Transient Failures

External registry fetches can fail temporarily (for example, intermittent repository fetch errors).

If this occurs:

- Re-run the same command
- Retry until transfer completes successfully

## Verify ECR Repositories

List repository URIs:

```bash
aws ecr describe-repositories --query "repositories[*].repositoryUri" --region $HTCGRID_REGION
```

You can also validate repository creation in the AWS Console.

## Image Build and Cache Behavior

During transfer, images may be built locally and then pushed to ECR. Docker layer caching is used to speed up repeated runs.

To force runtime image rebuilds:

```bash
make transfer-images TAG=$TAG REGION=$HTCGRID_REGION REBUILD_RUNTIMES=true
```

## Key Takeaways

- Copying dependencies to private ECR improves speed, consistency, and control
- Expect and handle Docker Hub pull limits in shared/anonymous environments
- Transient transfer failures are usually resolved by retrying
- Use forced rebuild only when you need fresh runtime images
