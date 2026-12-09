# Phase 28 — Automated Data Lineage, Metadata Discovery & Intelligence

## Delivered

- Authenticated Phase 28 workspace at `phase28.php`.
- Schema discovery against the user's saved Phase 21 connections (MySQL/MariaDB, PostgreSQL, SQL Server when the matching PDO driver is installed).
- Reads database table and column metadata only; it does not fetch business records.
- Registers discovered tables in the Phase 27 asset catalogue, associating each with its saved connection/database identity.
- Upserts column type, nullability and primary-key metadata into the Phase 27 column dictionary.
- Synchronizes configured Phase 22 ETL pipelines, Phase 24 warehouse load jobs and Phase 25 incremental job definitions into Phase 27 lineage edges.
- Best-effort `FROM`/`JOIN` source table recognition for simple SELECT statements.
- Search across asset names, system names and column names.
- CSV data dictionary export.
- Phase 27 audit entries for schema scans and lineage synchronization.

## Installation

1. Back up the existing project and `deshcs_data_analytics` database.
2. Merge the Phase 28 project folder into the existing project, preserving local configuration and uploads.
3. No new database migration is required. Phase 28 extends the Phase 27 catalogue and audit tables.
4. Ensure Phase 21 migrations and the Phase 27 migration have already been imported.
5. Ensure `DESHCS_DB_VAULT_KEY` is configured and OpenSSL is enabled. Install the PDO driver for each external database engine you intend to scan.
6. Sign in and open `http://deshcs-data-analytics-system.test/phase28.php`.
7. Select a saved Phase 21 connection and run a schema scan. Then synchronize ETL/warehouse lineage.

## Important boundaries

- The SQL dependency recognizer is deliberately a limited regex-based recognizer, not a full dialect-aware SQL parser. It may miss CTEs, nested queries, complex quoted/schema-qualified names, dynamic SQL, functions and vendor-specific syntax. Validate the graph before audit/compliance use.
- Phase 22/24/25 lineage is reconstructed from configured job definitions; it does not inspect database query logs or prove that a particular run completed successfully.
- Phase 28 does not infer column-to-column transformations, perform data masking, enforce sensitivity labels, or crawl stored procedures/triggers.
- Scans require database metadata permissions and a working PDO driver/network path.
- Repeated schema scans update existing discovered column metadata. Manually authored business definitions and sensitivity labels are preserved.
- No live external database connection was available in the build environment; verify scans against a test database in the user's Laragon environment.
