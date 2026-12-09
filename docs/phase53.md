# Phase 53 — Advanced Stream Processing, Event Replay & Broker Integration

## Overview
Phase 53 builds on the Phase 52 eight-partition JSONL broker. It adds reusable schema validation, deterministic event transformations, event-time tumbling-window aggregates, consumer lag reporting, dead-letter replay with an audit trail, retry backoff helpers, retention/compaction maintenance, and optional Kafka/RabbitMQ adapter classes.

## Installation
1. Back up the complete project and `storage/phase52` directory.
2. Extract this package over the existing project, preserving directory structure.
3. Ensure the PHP and Python service accounts can write to `storage/phase52`.
4. Sign in and open `phase53.php?id=<24-hex-workspace-id>` from a Phase 43 dataset workspace.

No SQL migration or mandatory third-party Python dependency is required.

## Schema contract
Use the Phase 53 dashboard to save required event fields and metric types. The schema is stored in `storage/phase52/<uid>/<workspace>/phase53-schema.json`. Supported metric types are `number` and `string`. The Python `validate_schema(event, schema)` function enforces required fields and numeric finiteness. Existing Phase 52 ingestion remains backward compatible; the contract is enforced by Phase 53 processing utilities and dead-letter replay, not retroactively on the Phase 52 publishing endpoint.

## Transformations and time windows
`python_engine/phase53_stream.py` exposes `transform_event(event, config)` for metric renaming/scaling and optional field removal, plus `aggregate_windows(events, window_seconds)` for event-time tumbling windows. Generate a stored report:

```powershell
python scripts/phase53_maintenance.py --uid USER_ID --workspace WORKSPACE_ID --window-report --window-seconds 60
```

The result is written to `storage/phase52/<uid>/<workspace>/phase53-window-report.json`.

## Dead-letter replay
The dashboard lists recent dead-letter records. Replay appends a validated payload to its original partition and records an audit entry in `phase53-replay-audit.jsonl`. The original dead-letter record is not deleted. Replayed events can be seen again by a consumer only if that consumer's offset has not already advanced beyond the new appended record; normal Phase 52 workers process newly appended bytes on their next pass. Event IDs and downstream consumers should remain idempotent.

## Consumer lag and groups
The dashboard reports per-partition event counts and analytics consumer lag and lists discovered consumer groups. Phase 52 remains responsible for actual consumer-group offset management and partition locking. Lag is a line-count estimate relative to the `analytics` group's processed count; it is not broker-grade byte-accurate lag telemetry.

## Retention and compaction
Always stop every Phase 52 worker and back up `storage/phase52` before compaction. Run a dry-run first:

```powershell
python scripts/phase53_maintenance.py --uid USER_ID --workspace WORKSPACE_ID --compact --retention-seconds 604800
```

After reviewing the report, commit:

```powershell
python scripts/phase53_maintenance.py --uid USER_ID --workspace WORKSPACE_ID --compact --retention-seconds 604800 --commit
```

Retention is event-time based. On commit, retained partition files are atomically replaced and all discovered consumer-group offsets/aggregate states are reset so consumers can rebuild from the retained logs. Do not run compaction concurrently with publishers or workers. This is a local filesystem maintenance operation, not a transactional broker compactor.

## Optional Kafka/RabbitMQ adapters
`python_engine/phase53_adapters.py` provides adapter classes. To use Kafka, install `kafka-python`; to use RabbitMQ, install `pika`. Configure broker endpoints and credentials outside source control. The classes are optional publish adapters only; this phase does not automatically migrate existing file-broker traffic, provide broker provisioning, or claim a live external broker connection.

## Security and operational boundaries
- PHP admin endpoints require an authenticated session, CSRF token for writes, a valid workspace ID, and a Phase 43 source file owned by the current user.
- Schema and replay records remain in the user's Phase 52 storage directory.
- The original DLQ is retained after replay for audit.
- Retention commit requires an operator-run CLI command and an offline maintenance window.
- Retry backoff is exposed as a deterministic helper; it is not yet wired into automatic Phase 52 consumer redelivery.
- Transform and window utilities are callable processing primitives; Phase 52's existing consumer is not silently replaced by a new processing topology.
- Live Laragon, browser, Kafka and RabbitMQ tests are not claimed unless run in the target environment.
