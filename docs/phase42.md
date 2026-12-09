# Phase 42 — Advanced Scheduling, Resource Allocation & Automated Recovery

## Included
- Recurring schedules for existing Phase 22 ETL and Phase 25 warehouse automation jobs.
- Due-schedule dispatcher, enabled/paused controls, and per-user schedule listing.
- Per-organization running-job concurrency cap (default 2) and queue-depth cap (default 100).
- Stale worker lease recovery after 15 minutes; jobs retry when attempts remain, otherwise fail.
- Worker peak PHP memory and last-job duration telemetry.
- `phase42.php` scheduling dashboard and `scripts/phase42_scheduler.php` maintenance command.
- Phase 41 worker invokes schedule dispatch and stale recovery every 30 seconds.

## Installation
1. Back up the database.
2. Import `database/migrations/phase42.sql` after Phase 41.
3. Deploy the files while preserving the project directory structure.
4. Keep `php scripts/phase41_worker.php` running under a process supervisor or Windows service.
5. Open `phase42.php` to create recurring schedules.

## Important operational notes
- Schedules repeat an existing legacy job record; verify that the underlying ETL/warehouse job is safe to rerun and idempotent before scheduling it.
- A schedule is disabled automatically if dispatch fails, to prevent an endless error loop; inspect and re-enable it after correcting the cause.
- The default tenant limits apply to tenant-linked jobs. Unlinked legacy jobs retain the legacy queue behavior.
- The stale lease is 900 seconds. Jobs that legitimately run longer than this need a future heartbeat extension mechanism; otherwise they may be recovered while still executing.
- Concurrency is enforced at claim time using MySQL queries; no distributed broker or cross-database global lock is provided.
- CPU is not sampled. Memory telemetry is PHP peak memory for the worker process, and duration is per job.
- Live MySQL concurrency, browser, ETL source, and warehouse integration tests were not run in this build environment.
