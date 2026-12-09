# Phase 25 — Incremental Warehouse Automation

## Install
1. Back up the Phase 24 project and database.
2. Merge this project folder into the existing Laragon project.
3. Import `database/migrations/phase25.sql` into `deshcs_data_analytics`.
4. Ensure the Phase 21 credential vault key is available to both PHP web and CLI environments as `DESHCS_DB_VAULT_KEY` (64 hexadecimal characters).
5. Sign in and open `phase25.php`.

## Configure a job
- Choose a Phase 23 warehouse model.
- Choose source and MySQL/MariaDB destination connections.
- Provide one read-only SELECT query that returns all model columns plus a reliable watermark column.
- Choose a watermark column included in the model. Choose a natural key for SCD Type 1/2 dimensions.
- Set an interval of 5–10,080 minutes.

## Scheduling
Run `php phase25_worker.php` from Windows Task Scheduler at a five-minute cadence. The worker executes at most 20 due jobs per invocation. The CLI PHP environment must have the same vault key and database configuration as the web server.

## Behavior and limits
- Initial run reads the base query; later runs filter rows using `watermark > last_successful_max`.
- The maximum watermark is committed only after a successful load.
- Phase 24's 10,000-row cap applies per run. If more than 10,000 rows are eligible, repeat runs may be needed; the watermark design is best used with source queries/windowing that keep each batch within the cap. A production-grade paged cursor is future work.
- Facts and SCD-none dimensions append; SCD1 updates by natural key; SCD2 preserves prior versions.
- Source deletes are not reconciled. A watermark must be monotonic and stable; late-arriving rows with older watermark values can be missed.
- This phase records run history and failures. It does not send notifications or guarantee exactly-once distributed transactions.
- External database drivers, credentials, schema permissions, MySQL behavior, and Windows Task Scheduler execution must be validated in the target environment.
- Row-level quarantine/rejection is not yet implemented: a row-level loading error fails and rolls back the current batch, records the error, and retains the previous watermark. The `rows_rejected` counter is reserved and currently remains zero.
- Configure a watermark that is unique or sufficiently granular at batch boundaries. Rows sharing an identical watermark across a 10,000-row boundary may require a composite cursor in a later release.
- The worker does not currently use a distributed job lock; configure one Task Scheduler instance and avoid overlapping manual/CLI runs for the same job.
