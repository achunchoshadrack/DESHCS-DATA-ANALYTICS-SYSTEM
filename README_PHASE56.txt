DESHCS COMPUTER SOLUTION — DESHCS-DATA-ANALYTICS-SYSTEM
PHASE 56: ENTERPRISE STREAMING OPERATIONS & DELIVERY RELIABILITY

Open the dashboard:
  http://deshcs-data-analytics-system.test/phase56.php?id=YOUR_WORKSPACE_ID

Prerequisites:
- Existing DESHCS project through Phase 55
- Phase 55 broker profiles configured and enabled
- Same DESHCS_DB_VAULT_KEY in PHP and Python for encrypted broker credentials
- Optional Kafka/RabbitMQ packages from requirements-brokers.txt when connecting externally

Start the worker:
  python scripts/phase56_delivery_worker.py --uid USER_ID --workspace WORKSPACE_ID --interval 5 --batch-size 50

One batch:
  python scripts/phase56_delivery_worker.py --uid USER_ID --workspace WORKSPACE_ID --once

Replay dead-letter delivery:
  python scripts/phase56_delivery_worker.py --uid USER_ID --workspace WORKSPACE_ID --replay-dead-letter DELIVERY_ID

Delivery semantics:
- Primary/fallback broker routing, exponential retry and dead-letter handling.
- At-least-once delivery; consumers should deduplicate using delivery_id.
- Use one worker per user/workspace. Locking coordinates PHP enqueue and worker activity on a local/shared filesystem.
- This is not a distributed lock service or exactly-once transaction across broker and filesystem.

See docs/phase56.md for API, storage and operational details.
