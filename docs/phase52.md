# Phase 52 — Enterprise Real-Time Data Streaming & Distributed Processing

## Overview
Phase 52 introduces a broker abstraction using eight append-only JSONL partitions, authenticated event publishing, consumer groups, competing workers, partition locks, per-partition offsets, idempotent aggregate processing, dead-letter isolation and replay.

## Installation
1. Back up the existing DESHCS-DATA-ANALYTICS-SYSTEM project.
2. Extract this package over the existing project, preserving folders.
3. Ensure PHP and Python can write to `storage/phase52`.
4. Sign in and open a Phase 43 dataset workspace, then visit `phase52.php?id=<24-hex-workspace-id>`.

No SQL migration or third-party Python package is required.

## Publishing
`POST api/phase52_broker.php?id=<workspace-id>` accepts a JSON event or an `events` array (1–50 entries), with a logged-in session and `X-CSRF-Token` header. Numeric metrics are validated and each event is routed by SHA-256 of `event_type|partition_key` into one of eight partitions. `GET` returns partition/consumer status.

## Workers
Run one worker:

```powershell
python scripts/phase52_worker.py --uid USER_ID --workspace WORKSPACE_ID
```

Run continuously:

```powershell
python scripts/phase52_worker.py --uid USER_ID --workspace WORKSPACE_ID --watch --interval 2
```

Run multiple processes with the same workspace and consumer group to allow competing workers to acquire different partition locks. Only one worker may process a given group/partition at a time. Use distinct consumer group names for independent downstream consumers.

## Replay

```powershell
python scripts/phase52_worker.py --uid USER_ID --workspace WORKSPACE_ID --replay
```

Replay resets the analytics consumer group's offsets and aggregate state; the next worker run rebuilds aggregates from the retained partition logs. It does not delete or rewrite source events. Replaying intentionally redoes downstream processing, so do not attach non-idempotent external side effects to this sample consumer.

## Storage layout
`storage/phase52/<uid>/<workspace>/` contains `partition-00.jsonl` through `partition-07.jsonl`, `groups/<consumer-group>/partition-N.json`, partition locks, aggregate snapshots and `dead-letter.jsonl`.

## Delivery and operational guarantees
- Partition append uses exclusive file locks and flushes writes before returning success.
- Consumer offsets are advanced after each complete line; incomplete trailing lines wait for the next run.
- A partition lock prevents simultaneous processing by two workers in the same consumer group.
- Duplicate event IDs are ignored in aggregate calculation within the retained bounded ID history.
- Invalid JSON or invalid event structures are isolated in a dead-letter file so later events can continue.
- This is an at-least-once local-file design with idempotent sample aggregation, not a fully transactional distributed broker. A crash between a side effect and offset commit can cause re-delivery.

## Limitations
This is a local broker foundation, not Apache Kafka, RabbitMQ or Redis Streams. It uses shared filesystem locking and is intended for one host/shared local disk, not multiple servers or network filesystems. Eight partitions are fixed in this version. Dead-letter replay UI, broker retention/compaction, TLS client authentication for external publishers, and real multi-machine coordination are future work. Live Laragon/browser/load tests were not performed.
