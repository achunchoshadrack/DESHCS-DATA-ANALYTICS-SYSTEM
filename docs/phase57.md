# Phase 57 — Enterprise Streaming Observability & Operations Intelligence

Phase 57 adds a workspace-scoped observability layer over the Phase 56 outbox, delivery audit, dead-letter records and broker health observations.

## Features
- Queue depth and cumulative pending/delivered/dead-letter counts.
- Last-hour delivered/retry/failure counts and observed failure percentage.
- Average, p95 and maximum end-to-end delivery latency from completed outbox records.
- Per-broker latest health observation registry through a Python API.
- Worker heartbeat and historical metric snapshots.
- Configurable queue, dead-letter, failure-rate, latency and stale-worker thresholds.
- Responsive PHP dashboard with periodic refresh and alert-rule editing.

## Run the worker

```powershell
python scripts/phase57_observability_worker.py --uid USER_ID --workspace WORKSPACE_ID --once
python scripts/phase57_observability_worker.py --uid USER_ID --workspace WORKSPACE_ID --interval 15
```

Open `http://deshcs-data-analytics-system.test/phase57.php?id=WORKSPACE_ID`.

## Broker health integration

Call `record_broker_health(root, uid, workspace, broker_id, status, latency_ms, detail)` from a server-side health-check routine. This phase deliberately does not probe broker endpoints automatically: health checks require credentials, network policy and protocol-specific timeouts, and must be configured explicitly.

## Data and interpretation
- All records are stored under `storage/phase56/<uid>/<workspace>/` and are scoped to the authenticated user's dataset workspace.
- Throughput/failure rates use Phase 56 delivery-audit events in the preceding 60 minutes.
- Latency uses delivered outbox rows and is a historical sample, not a live percentile stream.
- The history chart shows pending queue depth per observability-worker snapshot.
- Alerts are dashboard evaluations; this phase does not send SMS/email, pause workers, or automatically scale brokers.
- Broker health remains empty until an integration records health observations.
- No database migration or external monitoring vendor is required.

## Operational notes
The worker is a separate process and should be supervised by Windows Task Scheduler or an approved process manager. Start one observability worker per workspace. The underlying Phase 56 file-backed queue remains a single-shared-filesystem design, not a distributed telemetry store.
