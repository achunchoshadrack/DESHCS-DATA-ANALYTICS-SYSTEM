# Phase 41 — Enterprise Background Job Management

## Install
1. Back up the application directory and `deshcs_data_analytics` database.
2. Import `database/migrations/phase41.sql` after migrations 37–40.
3. Deploy the files in this archive over the existing project.
4. Sign in and open `phase41.php`.
5. Start a worker from the project root: `php scripts/phase41_worker.php --sleep=3 --worker=laragon-worker-1`.

## Included
- Central queue for Phase 22 ETL transfers and Phase 25 warehouse automation jobs.
- Priority ordering (1 highest through 9 lowest), bounded retry attempts and exponential backoff (30 seconds to one hour).
- Atomic row claiming using a transaction and `SELECT ... FOR UPDATE` to prevent two workers claiming the same queued row.
- Tenant resource authorization is checked at enqueue time and again immediately before execution.
- Worker heartbeat records and per-user queue history/status.
- CLI one-shot mode for scheduled tasks: `php scripts/phase41_worker.php --once`.

## Operational guidance
- Use a dedicated process supervisor or Windows service in production; do not expose the worker as a web endpoint.
- Use one queue migration and keep the application database on InnoDB. Multiple Phase 41 workers can safely claim distinct queue rows through row locking. Disable legacy ETL and warehouse automation workers for any source jobs routed through this queue; those workers do not coordinate claims with Phase 41.
- The current worker executes ETL transfers and Phase 25 warehouse automation only. It does not yet orchestrate every legacy report, analysis, email, or Phase 24 manual-load job.
- The queue is centralized in one MySQL database; this is not a distributed broker such as RabbitMQ or Redis. No automatic stale-worker lease recovery is enabled, so inspect and manually reconcile jobs left in `running` after a machine crash.
- Job payloads contain internal job references, not database passwords. Existing Phase 21 connection ownership rules still apply.
- Priority affects claim order among currently eligible jobs; it is not a preemptive scheduler. Resource quotas and per-tenant concurrency caps remain future work.

## Tests and limits
`tests/php/phase41_queue_test.php` covers pure priority and retry-delay helpers. PHP syntax and ZIP integrity checks are run during packaging. Live MySQL locking, multi-worker race tests, external database execution, Windows service installation, and full end-to-end ETL/warehouse execution must be tested in the target Laragon environment.
