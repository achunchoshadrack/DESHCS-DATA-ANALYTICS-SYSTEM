# Phase 51 — Advanced Real-Time Monitoring & Intelligent Alerting

## Overview
Phase 51 builds on the Phase 49 JSONL event stream and Phase 50 event automation. It adds deterministic rolling-window summaries, adaptive statistical baselines, anomaly records, event-type correlation and an authenticated anomaly lifecycle interface.

## Installation
1. Back up the existing DESHCS-DATA-ANALYTICS-SYSTEM project.
2. Extract this phase package over the existing project, preserving folders.
3. Ensure the web server can write to `storage/phase51` (the existing `storage/.htaccess` denies direct web access).
4. Sign in and open a Phase 43 workspace, then visit `phase51.php?id=<24-hex-workspace-id>`.
5. Configure the rolling window, minimum baseline samples, z-score sensitivity and event-correlation window.

No database migration or additional Python package is required.

## Worker
Run once after ingestion:

```powershell
python scripts/phase51_worker.py --uid USER_ID --workspace WORKSPACE_ID
```

Run continuously:

```powershell
python scripts/phase51_worker.py --uid USER_ID --workspace WORKSPACE_ID --watch --interval 10
```

Use the actual numeric user ID and 24-character lowercase hexadecimal workspace ID. The worker takes a per-workspace process lock. On Windows it uses `msvcrt`; on POSIX systems it uses `fcntl`.

## Storage
All files are scoped under `storage/phase51/<user-id>/<workspace-id>/`:
- `config.json`: monitoring configuration.
- `state.json`: byte cursor, cumulative counters and bounded metric/event history.
- `snapshot.json`: latest rolling-window metric summary.
- `anomalies.json`: bounded anomaly, correlation and processing-error records.
- `worker.lock`: worker exclusion lock.

The input stream is read from the matching Phase 49 workspace. The worker maintains a byte offset to avoid reprocessing already consumed complete lines. Each event contributes to the rolling baseline only after it has been checked against prior values.

## Detection method
For each numeric metric, the worker compares the new value with up to `window_size` prior observations. It calculates the historical mean and population standard deviation, then flags values whose absolute z-score reaches the configured threshold. A median/MAD fallback handles near-zero standard deviation; a value different from a perfectly constant baseline receives a high anomaly score. Severity is warning or critical based on the score relative to the configured threshold.

Event correlation is intentionally lightweight: when two or more distinct event types occur inside the configured time window, a correlation record is appended. This indicates temporal co-occurrence, not proof of causation.

## API
`GET api/phase51_monitor.php?id=<workspace-id>` returns the current configuration, processor counters, latest metric snapshot and recent monitoring records.

`POST api/phase51_monitor.php?id=<workspace-id>` requires a valid logged-in session and `X-CSRF-Token` header. Supported actions:
- `config`: update detection settings.
- `status`: mark an anomaly `acknowledged` or `resolved`.

## Limitations and operations
- Processing is local file-backed and single-worker per workspace; this is not a distributed stream processor or message broker.
- Dashboard polling occurs every 10 seconds; it is not a WebSocket push channel.
- Statistical anomalies are signals for review, not guaranteed incidents. Tune sensitivity and baseline size to the data.
- Event correlation reports time-window co-occurrence only.
- A long-running worker should be supervised by Windows Task Scheduler or another process manager. For scheduled execution, omit `--watch`.
- Live Laragon/MySQL/browser deployment tests are separate from the automated local tests.

The dashboard includes compact sparkline bars for each metric's most recent rolling observations. These are rendered from the snapshot values and refresh through authenticated same-origin polling.
