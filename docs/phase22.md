# Phase 22 — Enterprise ETL and Data Pipelines

## Scope
Phase 22 adds user-owned ETL pipeline definitions, queued execution, field mapping, basic string/null transformations, batch inserts, and execution history. It uses the encrypted database connections configured in Phase 21.

## Installation
1. Back up the project and database.
2. Merge this package over the Phase 21 project.
3. Import `database/migrations/phase22.sql` into `deshcs_data_analytics` after Phase 21's migration.
4. Confirm `DESHCS_DB_VAULT_KEY` remains configured and unchanged.
5. Confirm the PHP PDO drivers required by your source and destination database engines are installed.
6. Open `http://deshcs-data-analytics-system.test/phase22.php`.
7. Create two Phase 21 connections, preferably using separate least-privilege accounts. The source account should be SELECT-only; the destination account should have only the required CREATE/INSERT rights in its target schema.

## Creating a pipeline
Choose a source connection, destination connection, a single SELECT/WITH query, and a destination table name. The worker creates a missing destination table using text columns. Optional JSON mapping supports source-to-destination names and transforms:

```json
{
  "customer_name": {"name": "customer", "transform": "trim"},
  "status": {"name": "status_normalized", "transform": "upper"},
  "amount": "sales_amount"
}
```

Supported transforms: `trim`, `lower`, `upper`, `null_if_empty`. Omitted mappings preserve the source column name. Batch size is capped at 2,000.

## Running jobs
Queue a pipeline in the UI, then run the CLI worker:

```powershell
cd C:\laragon\www\deshcs-data-analytics-system
php phase22_worker.php --limit=5
```

The worker is CLI-only. Windows Task Scheduler can run it periodically. Do not expose it through a public URL.

## Important limitations
- The current load mode appends rows. Re-running a full query can duplicate data.
- No incremental watermark, upsert/merge, deduplication, truncate-before-load, automatic schema type inference, or visual transformation designer yet.
- Destination table creation uses text-like columns for broad compatibility; refine target types and indexes for production workloads.
- Cross-database transactions are not atomic. A failure rolls back the current destination transaction, but the design does not coordinate distributed transactions.
- SQL query validation is a guardrail, not a security boundary. Enforce least-privilege source and destination database accounts and network restrictions.
- Live database-to-database execution requires PDO drivers, credentials, reachable database servers, and the Phase 21 vault key. These are environment-dependent and must be tested locally.
