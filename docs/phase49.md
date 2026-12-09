# Phase 49 — Real-Time Analytics & Streaming Data Foundation

## Delivered
- Authenticated HTTP event ingestion for Phase 43 dataset workspaces.
- JSON event batches (1–50 events, 32 KB request cap), CSRF protection, numeric metric validation, and exclusive file locking.
- Per-user/per-workspace append-only JSONL event logs.
- Live event counts, event-type counts, metric count/average/min/max and recent-event display.
- Browser polling every five seconds; no WebSocket broker is required.
- Offline Python stream summarizer and tests.

## Install
1. Back up the application and extract this package over the existing project, preserving folders.
2. Confirm `storage/` remains inaccessible from the web (the existing `.htaccess` deny rule should remain).
3. Sign in and open `phase49.php?id=YOUR_24_HEX_PHASE43_WORKSPACE_ID`.
4. Submit a test event, or POST JSON to `api/phase49_stream.php?id=...` using the same authenticated session and `X-CSRF-Token` header.

Example JSON body:
```json
{"event_type":"sales.order","metrics":{"revenue":125.5,"items":3},"dimensions":{"region":"Northwest"}}
```

## API behavior
- GET returns aggregates over the event log and recent events newer than the optional `since` epoch-seconds watermark. The dashboard retains and deduplicates the latest 50 events while polling.
- POST accepts one event or `{"events":[...]}`. At most 50 events per request.
- Event types and metric keys have strict character/length validation. Metrics must be finite numeric values.
- Every request must be authenticated and CSRF-protected. This is an interactive user-session API, not a public unauthenticated ingestion endpoint.

## Important limitations
This phase is a streaming foundation, not a distributed streaming platform. It uses local append-only files and browser polling; it does not implement WebSockets, Kafka, RabbitMQ, Redis Streams, replay partitions, retention automation, or cross-server replication. A growing log is read to compute summaries, so high-volume deployments should move to a database/message broker and incremental aggregation in later phases. Live MySQL/browser/load testing has not been performed.
