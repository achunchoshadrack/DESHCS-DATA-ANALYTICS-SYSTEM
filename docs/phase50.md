# Phase 50 — Event-Driven Processing & Real-Time Analytics Automation

## Delivered
- Workspace-scoped alert-rule management with CSRF-protected create, enable/disable and delete actions.
- Rules match an event type (or `*`), numeric metric, comparison (`gt`, `gte`, `lt`, `lte`, `eq`) and threshold.
- Configurable info, warning or critical severity and per-rule cooldown (0–86,400 seconds).
- Python CLI processor consumes Phase 49 JSONL events using a persistent byte-offset cursor.
- Triggered alerts are appended to `storage/phase50/<uid>/<workspace>/alerts.jsonl`.
- Per-rule cooldown state and cumulative processed/failed counters are persisted atomically.
- Malformed complete events are isolated in `deadletter.jsonl`; the cursor advances so one bad event cannot block the stream. An incomplete trailing line is left at the cursor until the ingester finishes writing it.
- Dashboard polls rule and alert status every ten seconds.

## Install and run
1. Back up the project and extract this package over the existing application, preserving folders.
2. Keep the existing `storage/.htaccess` deny rule in place. Phase 50 rule/state/alert files are stored under `storage/phase50/` and must not be served directly.
3. Open `phase50.php?id=<24-hex Phase 43 workspace ID>` while signed in.
4. Create rules matching metric keys emitted by Phase 49. Example: metric `revenue`, event type `sales.order`, operator `gt`, threshold `100`.
5. Run from the project root:

```powershell
python scripts/phase50_worker.py --uid 1 --workspace 0123456789abcdef01234567
```

Replace the example user and workspace identifiers with the authenticated user's ID and actual workspace ID. Schedule the command in Windows Task Scheduler (for example, every minute). For lower alert latency, invoke it after each ingestion batch from a trusted server-side scheduler. Do not expose the CLI worker as a public web endpoint.

## Storage layout
- `storage/phase49/<uid>/<workspace>/events.jsonl` — input event stream.
- `storage/phase50/<uid>/<workspace>/rules.json` — alert rule configuration.
- `state.json` — processed byte offset, cooldown timestamps and counters.
- `alerts.jsonl` — generated alerts.
- `deadletter.jsonl` — malformed or unprocessable event records.

## Operational behavior and limitations
- Processing is at-least-once around process crashes: an alert may be duplicated if the process stops after appending an alert but before atomically saving its cursor. Use `alert_id` for downstream deduplication.
- This is a local file-backed sequential worker, not a distributed queue. Run only one worker per user/workspace at a time; concurrent workers are not coordinated by a cross-process lease.
- Cooldown timestamps are shared per rule, not per dimension or event type.
- The processor evaluates threshold rules only; statistical anomaly detection and rolling-window rules are future extensions.
- Email/SMS/push delivery is not included. Alerts are persisted and shown in the application.
- The dashboard refreshes every ten seconds; alert creation requires the CLI worker to run.
- Live Laragon, browser, multi-user and production concurrency tests were not performed in this build environment.
