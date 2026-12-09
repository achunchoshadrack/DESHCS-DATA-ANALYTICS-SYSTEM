# Phase 56 — Enterprise Streaming Operations & Delivery Reliability

Phase 56 adds a workspace-scoped delivery outbox on top of Phase 55 broker profiles.

## Capabilities
- Ordered primary/fallback routing across enabled Phase 55 Kafka/RabbitMQ profiles.
- Persistent outbox with generated delivery IDs and duplicate enqueue protection.
- Broker failover within a delivery attempt.
- Exponential retry scheduling with bounded delay and configurable maximum attempts.
- Dead-letter isolation and operator-triggered replay.
- Delivery audit log and dashboard counters.
- Authenticated PHP route/event API with CSRF validation and workspace ownership checks.
- Single-worker coordination lock on a shared local filesystem.

## Setup
1. Install Phase 55 optional broker dependencies when using Kafka/RabbitMQ (`pip install -r requirements-brokers.txt`).
2. Keep the same `DESHCS_DB_VAULT_KEY` configured in PHP and Python as required by Phase 55.
3. Create and test broker profiles in `phase55.php`.
4. Open `phase56.php?id=WORKSPACE_ID`, create a route and choose brokers in primary/fallback order.
5. Enqueue an event from the dashboard or authenticated API.
6. Run the delivery worker:

```powershell
python scripts/phase56_delivery_worker.py --uid USER_ID --workspace WORKSPACE_ID --interval 5 --batch-size 50
```

Run one batch:

```powershell
python scripts/phase56_delivery_worker.py --uid USER_ID --workspace WORKSPACE_ID --once
```

Replay a dead-letter item:

```powershell
python scripts/phase56_delivery_worker.py --uid USER_ID --workspace WORKSPACE_ID --replay-dead-letter DELIVERY_ID
```

## API
- `GET api/phase56_operations.php?id=WORKSPACE_ID`: routes, enabled broker profile metadata and outbox counts.
- `POST api/phase56_operations.php?id=WORKSPACE_ID` with `X-CSRF-Token`:
  - `{"action":"save_routes","routes":[...]}`
  - `{"action":"enqueue","route_id":"...","event":{"event_type":"...","value":1}}`

## Storage
`storage/phase56/USER_ID/WORKSPACE_ID/` contains `routes.json`, `outbox.jsonl`, `delivery-audit.jsonl`, `dead-letter.jsonl`, and worker lock files. The storage directory is denied direct web access.

## Delivery semantics and limitations
- Delivery is **at-least-once**, not exactly-once. Use `delivery_id` for receiver-side deduplication.
- Broker failover is attempted in the configured order. On retry, the starting broker rotates through the list.
- The worker uses a lock on the local/shared filesystem; run one worker per user/workspace. This is not a distributed lease service and is not suitable for multiple machines with non-coherent storage.
- Kafka/RabbitMQ client connections require reachable external services and optional packages. No live broker connection or production load test is included.
- Broker publish acknowledgements depend on the underlying Phase 55 Kafka producer flush/get and RabbitMQ publisher confirms.
- The worker's outbox rewrite and broker publish cannot be one atomic transaction; a crash after publish but before state commit can cause duplicate delivery.
