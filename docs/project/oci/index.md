# OCI Introduction

**Implementation status (2026-12-03): partial.** This page describes the target architecture; scaling, recovery, authentication, and full task execution on OCI are not validated. Read the [OCI pickup handoff](handoff.md) for the repository's actual state. The prerequisites, dependency-copy, and artifact pages below still contain inherited AWS workflows and are marked accordingly.

This page introduces the HTC-Grid architecture from an OCI-ready, cloud-native perspective. HTC-Grid is designed as a modular distributed system for high-throughput task execution, with clear separation of client interfaces, scheduling/state management, data handling, and compute execution.

## Design Goals

HTC-Grid emphasizes:

- Cloud-native patterns using serverless and managed services
- High performance and horizontal scalability
- High availability and fault tolerance
- Cost optimization through elastic scaling
- Operational simplicity through managed infrastructure

## Core Components

HTC-Grid is built from four primary components:

1. **Connector Library (GCL)**
   API layer used by client applications to submit work, check status, and retrieve results.

2. **Data Plane**
   Stores payloads, dependencies, and outputs using configurable storage backends.

3. **Control Plane**
   Scheduler and state manager responsible for task tracking, retries, scaling signals, and error handling.

4. **Compute Plane**
   Elastic worker layer that executes tasks on scalable compute resources.

Because components communicate via standardized APIs, each layer can evolve independently and be adapted to different infrastructure environments.

## Compute Model: Lambda-Style Units of Compute

HTC-Grid uses a Lambda-compatible task model to keep execution simple, portable, and language-flexible.

- Worker code follows a Lambda handler-style interface
- Runtime is containerized for portability
- The same execution model can map to different backends (for example Kubernetes, containers, or VM-based execution)

### EKS-style Execution Pattern

In the current implementation, each worker pod contains:

- **HTC-Agent**: orchestrates task lifecycle on the worker
- **Lambda runtime container**: executes task logic

The agent pulls tasks from the queue and invokes the local runtime over HTTP.

## Task Lifecycle

At a high level:

1. Client submits task(s) via GCL
2. Payload is stored in the Data Plane
3. Task metadata/state is written by the Control Plane
4. Task is queued for execution
5. Agent pulls task and executes payload
6. Results are written back to the Data Plane
7. Completion/status is surfaced back to the client

HTC-Grid groups one or more tasks into a **session** (`session_id`). Sessions progress through states such as pending, running, failed, and completed.

## Failure Detection and Recovery

HTC-Grid is designed for resilient distributed processing:

- Agents claim tasks and send periodic heartbeats
- Missing heartbeat indicates a stale/failed execution
- A recovery workflow scans stale tasks and applies retry logic
- Tasks exceeding retry limits move to a dead-letter path

This provides **at-least-once execution** semantics, with observability for failures and recovery actions.

## Data Plane Options

The Data Plane supports flexible storage strategies per workload:

- Object storage (for durable payload/result storage)
- In-memory cache (for low-latency data access)
- Hybrid patterns combining cache + durable storage

Small payloads can also be passed inline when appropriate.

## Control Plane Responsibilities

The Control Plane acts as source of truth for task state and orchestration:

- Task queuing and dispatch flow
- Status transitions (pending → running → finished/failed)
- Retry and timeout handling
- Session aggregation and completion logic

## Elastic Scaling Model

Compute capacity scales based on queue depth and workload demand:

- Queue metrics drive scaling signals
- Worker replicas scale horizontally
- Underlying node capacity scales with worker demand
- Graceful scale-down allows in-flight work to finish before termination

## Why This Architecture Works

HTC-Grid’s architecture is intentionally modular and cloud-native:

- Decoupled data, control, and compute layers
- Queue-based distributed execution model
- Fault-tolerant processing and automatic recovery
- Managed-service oriented operations model
- Strong scalability for bursty, high-throughput workloads

For a deeper system view, continue to the [Architecture Overview](../architecture/architecture.md).
